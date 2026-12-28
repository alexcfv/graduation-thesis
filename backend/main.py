import asyncio
import time
from contextlib import suppress
from pathlib import Path

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from starlette.staticfiles import StaticFiles

from presets import PRESETS, to_simulation

DAY = 86400.0
TICK = 1.0 / 30.0
MAX_STEPS_PER_TICK = 2000
SPEED_MIN_DAYS = 0.1
SPEED_MAX_DAYS = 365.0
DEFAULT_SPEED_DAYS = 2.0
DEFAULT_PRESET = 'solar-system'

app = FastAPI(title='N-Body Simulation')

DIST = Path(__file__).resolve().parent.parent / 'frontend' / 'dist'


@app.get('/api/health')
async def health() -> dict:
    return {'status': 'ok'}


@app.get('/api/presets')
async def list_presets() -> list[dict]:
    return [{'id': p.id, 'title': p.title} for p in PRESETS.values()]


class Session:
    def __init__(self) -> None:
        self.running = True
        self.speed_days = DEFAULT_SPEED_DAYS
        self.dirty = True
        self.preset_id = ''
        self.sim = None
        self.preset = None
        self.e0 = 0.0
        self.remainder = 0.0
        self.load(DEFAULT_PRESET)

    def load(self, preset_id: str) -> None:
        if preset_id not in PRESETS:
            return
        self.preset_id = preset_id
        self.preset = PRESETS[preset_id]
        self.sim = to_simulation(self.preset)
        self.e0 = self.sim.energy()
        self.remainder = 0.0
        self.dirty = True

    def set_speed_days(self, days: float) -> None:
        self.speed_days = min(max(days, SPEED_MIN_DAYS), SPEED_MAX_DAYS)

    def advance(self, dt_real: float) -> None:
        if not self.running:
            return
        target = self.speed_days * DAY * dt_real + self.remainder
        n_full = int(target // self.sim.h)
        if n_full > MAX_STEPS_PER_TICK:
            n = MAX_STEPS_PER_TICK
            self.remainder = 0.0
        else:
            n = n_full
            self.remainder = target - n * self.sim.h
        for _ in range(n):
            self.sim.step()

    def handle(self, msg: dict) -> None:
        mtype = msg.get('type')
        if mtype == 'play':
            self.running = True
        elif mtype == 'pause':
            self.running = False
        elif mtype == 'speed':
            try:
                self.set_speed_days(float(msg['value']))
            except (KeyError, TypeError, ValueError):
                return
        elif mtype == 'preset':
            self.load(str(msg.get('id')))
        elif mtype == 'reset':
            self.load(self.preset_id)
        else:
            return
        self.dirty = True

    def state_payload(self) -> dict:
        sim = self.sim
        bodies = []
        for b, pos, vel, acc in zip(self.preset.bodies, sim.pos, sim.vel, sim.acc):
            bodies.append({
                'name': b.name,
                'mass': float(b.mass),
                'color': b.color,
                'radius': b.display_radius,
                'pos': [float(pos[0]), float(pos[1])],
                'vel': [float(vel[0]), float(vel[1])],
                'acc': [float(acc[0]), float(acc[1])],
            })
        return {
            'type': 'state',
            't': float(sim.t),
            'steps': sim.steps,
            'running': self.running,
            'speed': self.speed_days,
            'h': sim.h,
            'eps': sim.eps,
            'preset': self.preset_id,
            'E': sim.energy(),
            'E0': self.e0,
            'P': float(np.linalg.norm(sim.momentum())),
            'L': sim.angular_momentum(),
            'bodies': bodies,
        }


@app.websocket('/ws')
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    session = Session()
    lock = asyncio.Lock()
    closed = asyncio.Event()

    async def reader() -> None:
        try:
            while True:
                msg = await ws.receive_json()
                async with lock:
                    session.handle(msg)
        except (WebSocketDisconnect, RuntimeError):
            closed.set()

    reader_task = asyncio.create_task(reader())
    await ws.send_json(session.state_payload())
    last = time.monotonic()
    try:
        while not closed.is_set():
            await asyncio.sleep(TICK)
            now = time.monotonic()
            dt = min(now - last, 0.25)
            last = now
            payload = None
            async with lock:
                session.advance(dt)
                if session.running or session.dirty:
                    payload = session.state_payload()
                    session.dirty = False
            if payload is not None:
                await ws.send_json(payload)
    except Exception:
        pass
    finally:
        reader_task.cancel()
        with suppress(asyncio.CancelledError):
            await reader_task


if DIST.is_dir():
    app.mount('/', StaticFiles(directory=DIST, html=True), name='static')
