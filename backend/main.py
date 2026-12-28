import asyncio
import math
import time
from contextlib import suppress
from pathlib import Path

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from starlette.staticfiles import StaticFiles

from presets import PRESETS, BodyDef, to_simulation
from physics import G

DAY = 86400.0
TICK = 1.0 / 30.0
MAX_STEPS_PER_TICK = 2000
SPEED_MIN_DAYS = 0.1
SPEED_MAX_DAYS = 365.0
DEFAULT_SPEED_DAYS = 2.0
DEFAULT_PRESET = 'solar-system'
H_MIN = 1.0
H_MAX = 86400.0
EPS_MAX = 1e10

PALETTE = ('#e07a7a', '#7ec8a0', '#c9a0dc', '#e0c07a', '#7adbe0', '#e08a5b', '#a0e07a', '#dc7ab8')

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
        self.bodies: list[BodyDef] = []
        self.e0 = 0.0
        self.remainder = 0.0
        self.added_count = 0
        self.track_i: int | None = None
        self.track_j: int | None = None
        self.track_theta = 0.0
        self.track_prev: float | None = None
        self.track_t0 = 0.0
        self.periods: list[float] = []
        self.theory_period = 0.0
        self.load(DEFAULT_PRESET)

    def load(self, preset_id: str) -> None:
        if preset_id not in PRESETS:
            return
        self.preset_id = preset_id
        self.preset = PRESETS[preset_id]
        self.sim = to_simulation(self.preset)
        self.bodies = list(self.preset.bodies)
        self.e0 = self.sim.energy()
        self.remainder = 0.0
        self.track_i = None
        self.track_j = None
        if len(self.bodies) == 2:
            masses = self.sim.mass
            lighter = 0 if masses[0] <= masses[1] else 1
            self.start_tracking(lighter, 1 - lighter)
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
        self._advance_steps(n)

    def _advance_steps(self, n: int) -> None:
        for _ in range(n):
            self.sim.step()
            if self.track_i is not None:
                self._track_step()

    def start_tracking(self, i: int, j: int) -> bool:
        n = len(self.bodies)
        if not (0 <= i < n and 0 <= j < n and i != j):
            return False
        self.track_i = i
        self.track_j = j
        self._reset_tracking()
        return True

    def stop_tracking(self) -> None:
        self.track_i = None
        self.track_j = None

    def _reset_tracking(self) -> None:
        if self.track_i is None or self.track_j is None:
            return
        d = self.sim.pos[self.track_i] - self.sim.pos[self.track_j]
        r0 = float(np.linalg.norm(d))
        mu = G * float(self.sim.mass[self.track_i] + self.sim.mass[self.track_j])
        self.theory_period = 2.0 * math.pi * math.sqrt(r0**3 / mu)
        self.track_theta = 0.0
        self.track_prev = None
        self.track_t0 = self.sim.t
        self.periods = []

    def _track_step(self) -> None:
        d = self.sim.pos[self.track_i] - self.sim.pos[self.track_j]
        cur = math.atan2(float(d[1]), float(d[0]))
        if self.track_prev is not None:
            delta = (cur - self.track_prev + math.pi) % (2.0 * math.pi) - math.pi
            self.track_theta += delta
        self.track_prev = cur
        if abs(self.track_theta) >= 2.0 * math.pi:
            self.periods.append(self.sim.t - self.track_t0)
            if len(self.periods) > 5:
                self.periods = self.periods[-5:]
            self.track_theta = 0.0
            self.track_t0 = self.sim.t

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
        elif mtype == 'edit':
            if not self._apply_edit(msg):
                return
        elif mtype == 'add':
            if not self._apply_add(msg):
                return
        elif mtype == 'remove':
            if not self._apply_remove(msg):
                return
        elif mtype == 'params':
            self._apply_params(msg)
        elif mtype == 'verify':
            i = msg.get('i')
            if i is None:
                self.stop_tracking()
            else:
                try:
                    j = int(msg['j'])
                    i = int(i)
                except (KeyError, TypeError, ValueError):
                    return
                if not self.start_tracking(i, j):
                    return
        else:
            return
        self.dirty = True

    def _apply_edit(self, msg: dict) -> bool:
        try:
            i = int(msg['index'])
        except (KeyError, TypeError, ValueError):
            return False
        if not (0 <= i < len(self.bodies)):
            return False
        if 'mass' in msg:
            try:
                mass = float(msg['mass'])
            except (TypeError, ValueError):
                return False
            if not (math.isfinite(mass) and mass > 0.0):
                return False
            self.sim.mass[i] = mass
        for key, target in (('pos', self.sim.pos), ('vel', self.sim.vel)):
            if key not in msg:
                continue
            try:
                x = float(msg[key][0])
                y = float(msg[key][1])
            except (TypeError, ValueError, IndexError, KeyError):
                return False
            if not (math.isfinite(x) and math.isfinite(y)):
                return False
            target[i, 0] = x
            target[i, 1] = y
        self.sim.recompute()
        self.e0 = self.sim.energy()
        if self.track_i is not None:
            self._reset_tracking()
        return True

    def _apply_add(self, msg: dict) -> bool:
        try:
            mass = float(msg.get('mass', 1e22))
            x = float(msg.get('pos', (0.0, 0.0))[0])
            y = float(msg.get('pos', (0.0, 0.0))[1])
            vx = float(msg.get('vel', (0.0, 0.0))[0])
            vy = float(msg.get('vel', (0.0, 0.0))[1])
        except (TypeError, ValueError, IndexError, KeyError):
            return False
        if not all(math.isfinite(v) for v in (mass, x, y, vx, vy)):
            return False
        if mass <= 0.0:
            return False
        self.added_count += 1
        base = str(msg.get('name') or '').strip() or f'Body {self.added_count}'
        name = self._unique_name(base)
        color = PALETTE[(len(self.bodies) + self.added_count) % len(PALETTE)]
        radius = min(12.0, max(2.5, 3.0 + math.log10(max(mass, 1.0) / 1e20)))
        self.sim.mass = np.append(self.sim.mass, mass)
        self.sim.pos = np.vstack([self.sim.pos, [x, y]])
        self.sim.vel = np.vstack([self.sim.vel, [vx, vy]])
        self.bodies.append(BodyDef(name, mass, color, radius, (x, y), (vx, vy)))
        self.sim.recompute()
        self.e0 = self.sim.energy()
        if self.track_i is not None:
            self._reset_tracking()
        return True

    def _apply_remove(self, msg: dict) -> bool:
        try:
            i = int(msg['index'])
        except (KeyError, TypeError, ValueError):
            return False
        if not (0 <= i < len(self.bodies)) or len(self.bodies) <= 1:
            return False
        self.sim.mass = np.delete(self.sim.mass, i)
        self.sim.pos = np.delete(self.sim.pos, i, axis=0)
        self.sim.vel = np.delete(self.sim.vel, i, axis=0)
        del self.bodies[i]
        self.sim.recompute()
        self.e0 = self.sim.energy()
        self.stop_tracking()
        return True

    def _apply_params(self, msg: dict) -> None:
        if 'h' in msg:
            try:
                h = float(msg['h'])
            except (TypeError, ValueError):
                h = None
            if h is not None and math.isfinite(h) and H_MIN <= h <= H_MAX:
                self.sim.h = h
        if 'eps' in msg:
            try:
                eps = float(msg['eps'])
            except (TypeError, ValueError):
                eps = None
            if eps is not None and math.isfinite(eps) and 0.0 <= eps <= EPS_MAX:
                self.sim.eps = eps
                self.sim.recompute()
                self.e0 = self.sim.energy()
                if self.track_i is not None:
                    self._reset_tracking()

    def _unique_name(self, base: str) -> str:
        names = {b.name for b in self.bodies}
        if base not in names:
            return base
        k = 2
        while f'{base} {k}' in names:
            k += 1
        return f'{base} {k}'

    def state_payload(self) -> dict:
        sim = self.sim
        bodies = []
        for b, mass, pos, vel, acc in zip(self.bodies, sim.mass, sim.pos, sim.vel, sim.acc):
            bodies.append({
                'name': b.name,
                'mass': float(mass),
                'color': b.color,
                'radius': b.display_radius,
                'pos': [float(pos[0]), float(pos[1])],
                'vel': [float(vel[0]), float(vel[1])],
                'acc': [float(acc[0]), float(acc[1])],
            })
        payload = {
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
        if self.track_i is not None and self.track_j is not None:
            periods = [float(p) for p in self.periods]
            payload['verif'] = {
                'i': self.track_i,
                'j': self.track_j,
                'names': [self.bodies[self.track_i].name, self.bodies[self.track_j].name],
                'theta': self.track_theta,
                'periods': periods,
                'last_period': periods[-1] if periods else None,
                'mean_period': sum(periods) / len(periods) if periods else None,
                'theory_period': float(self.theory_period),
            }
        return payload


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
