from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def recv_until(ws, pred, limit: int = 50):
    for _ in range(limit):
        msg = ws.receive_json()
        if pred(msg):
            return msg
    raise AssertionError('expected state message not received')


def test_health() -> None:
    r = client.get('/api/health')
    assert r.status_code == 200
    assert r.json() == {'status': 'ok'}


def test_presets_endpoint() -> None:
    r = client.get('/api/presets')
    assert r.status_code == 200
    presets = {p['id']: p['title'] for p in r.json()}
    assert presets == {'sun-earth': 'Sun and Earth', 'solar-system': 'Solar System'}


def test_ws_control_flow() -> None:
    with client.websocket_connect('/ws') as ws:
        st = recv_until(ws, lambda m: m['type'] == 'state' and m['steps'] == 0)
        assert st['running'] is True
        assert st['preset'] == 'solar-system'
        assert len(st['bodies']) == 10
        assert st['E0'] < 0.0
        for body in st['bodies']:
            assert body['color'].startswith('#')
            assert len(body['pos']) == 2

        ws.send_json({'type': 'pause'})
        st = recv_until(ws, lambda m: m['running'] is False)
        assert st['type'] == 'state'

        ws.send_json({'type': 'speed', 'value': 99_999.0})
        st = recv_until(ws, lambda m: m['speed'] != 2.0)
        assert st['speed'] == 365.0

        ws.send_json({'type': 'preset', 'id': 'sun-earth'})
        st = recv_until(ws, lambda m: m['preset'] == 'sun-earth')
        assert len(st['bodies']) == 2
        assert st['t'] == 0.0
        assert st['E'] == st['E0']

        ws.send_json({'type': 'reset'})
        st = recv_until(ws, lambda m: m['t'] == 0.0 and m['steps'] == 0)
        assert len(st['bodies']) == 2


def test_ws_ignores_unknown_messages() -> None:
    with client.websocket_connect('/ws') as ws:
        recv_until(ws, lambda m: m['type'] == 'state')
        ws.send_json({'type': 'nonsense'})
        ws.send_json({'type': 'preset', 'id': 'does-not-exist'})
        ws.send_json({'type': 'pause'})
        st = recv_until(ws, lambda m: m['running'] is False)
        assert st['preset'] == 'solar-system'
        assert len(st['bodies']) == 10
