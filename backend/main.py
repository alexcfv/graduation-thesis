from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from starlette.staticfiles import StaticFiles

app = FastAPI(title="N-Body Simulation")

DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


@app.websocket("/ws")
async def ws_echo(ws: WebSocket) -> None:
    await ws.accept()
    try:
        while True:
            msg = await ws.receive_json()
            if msg.get("type") == "ping":
                await ws.send_json({"type": "pong", "t": msg.get("t")})
            else:
                await ws.send_json({"type": "echo", "data": msg})
    except WebSocketDisconnect:
        pass


if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="static")
