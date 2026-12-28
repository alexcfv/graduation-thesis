from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_ws_ping() -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "ping", "t": 42})
        assert ws.receive_json() == {"type": "pong", "t": 42}


def test_ws_echo() -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "hello", "x": 1})
        assert ws.receive_json() == {"type": "echo", "data": {"type": "hello", "x": 1}}
