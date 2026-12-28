import math

import numpy as np
from fastapi.testclient import TestClient

from main import Session, app
from simulation import Simulation

client = TestClient(app)
DAY = 86400.0
R_EARTH_ORBIT = 1.496e11


def make_session(preset_id: str = 'sun-earth') -> Session:
    s = Session()
    s.load(preset_id)
    return s


def test_recompute_updates_accelerations() -> None:
    sim = Simulation(
        [1.989e30, 5.972e24],
        [[0.0, 0.0], [R_EARTH_ORBIT, 0.0]],
        [[0.0, 0.0], [0.0, 29780.0]],
        3600.0,
    )
    acc_before = sim.acc[1, 0]
    sim.pos[1, 0] = R_EARTH_ORBIT / 4.0
    sim.recompute()
    assert abs(sim.acc[1, 0]) > 15.0 * abs(acc_before)


def test_edit_updates_state_and_energy_baseline() -> None:
    s = make_session()
    s.handle({'type': 'pause'})
    s.handle({'type': 'edit', 'index': 1, 'vel': [0.0, 32000.0]})
    st = s.state_payload()
    assert st['bodies'][1]['vel'] == [0.0, 32000.0]
    assert st['E'] == st['E0']
    assert st['bodies'][1]['mass'] == 5.972e24


def test_edit_earth_speed_grows_orbit_apogee() -> None:
    s = make_session()
    s.handle({'type': 'pause'})
    r_max_before = 0.0
    for _ in range(200):
        s.sim.step()
        r_max_before = max(r_max_before, float(np.linalg.norm(s.sim.pos[1] - s.sim.pos[0])))
    s.handle({'type': 'edit', 'index': 1, 'vel': [0.0, 29780.0 * 1.1]})
    r_max_after = 0.0
    for _ in range(600 * 24):
        s.sim.step()
        r_max_after = max(r_max_after, float(np.linalg.norm(s.sim.pos[1] - s.sim.pos[0])))
    assert r_max_before < 1.6e11
    assert r_max_after > 2.0e11


def test_add_body_appends_with_metadata() -> None:
    s = make_session()
    s.handle({'type': 'add', 'name': 'Probe', 'mass': 1e22, 'pos': [2.0e11, 0.0], 'vel': [0.0, 25000.0]})
    st = s.state_payload()
    assert len(st['bodies']) == 3
    probe = st['bodies'][2]
    assert probe['name'] == 'Probe'
    assert probe['mass'] == 1e22
    assert probe['color'].startswith('#')
    assert 2.0 <= probe['radius'] <= 12.0
    assert st['E'] == st['E0']


def test_add_body_autonames_and_dedups() -> None:
    s = make_session()
    s.handle({'type': 'add'})
    s.handle({'type': 'add', 'name': 'Earth'})
    st = s.state_payload()
    assert st['bodies'][2]['name'] == 'Body 1'
    assert st['bodies'][3]['name'] == 'Earth 2'


def test_remove_body() -> None:
    s = make_session('solar-system')
    s.handle({'type': 'add', 'name': 'Probe', 'mass': 1e22, 'pos': [0.0, 0.0], 'vel': [0.0, 0.0]})
    names = [b['name'] for b in s.state_payload()['bodies']]
    probe_idx = names.index('Probe')
    s.handle({'type': 'remove', 'index': probe_idx})
    st = s.state_payload()
    assert len(st['bodies']) == 10
    assert all(b['name'] != 'Probe' for b in st['bodies'])
    assert st['E'] == st['E0']


def test_remove_last_body_forbidden() -> None:
    s = make_session()
    s.handle({'type': 'remove', 'index': 0})
    s.handle({'type': 'remove', 'index': 1})
    st = s.state_payload()
    assert len(st['bodies']) == 1


def test_params_h_and_eps() -> None:
    s = make_session()
    s.handle({'type': 'params', 'h': 1800.0, 'eps': 1e8})
    st = s.state_payload()
    assert st['h'] == 1800.0
    assert st['eps'] == 1e8
    assert st['E'] == st['E0']
    s.handle({'type': 'params', 'h': -5.0, 'eps': -1.0})
    st = s.state_payload()
    assert st['h'] == 1800.0
    assert st['eps'] == 1e8


def test_invalid_edits_ignored() -> None:
    s = make_session()
    s.handle({'type': 'pause'})
    original = s.state_payload()
    for bad in (
        {'type': 'edit', 'index': 99, 'vel': [0.0, 1.0]},
        {'type': 'edit', 'index': 1, 'mass': -5.0},
        {'type': 'edit', 'index': 1, 'vel': ['nan', 1.0]},
        {'type': 'edit', 'index': 1, 'pos': [1.0]},
        {'type': 'edit', 'index': 'x'},
        {'type': 'add', 'mass': -1.0},
        {'type': 'remove', 'index': 'x'},
    ):
        s.handle(bad)
    st = s.state_payload()
    assert st['bodies'] == original['bodies']


def test_softening_prevents_singular_acceleration() -> None:
    s = make_session()
    s.handle({'type': 'pause'})
    s.handle({'type': 'params', 'eps': 1e9})
    s.handle({'type': 'edit', 'index': 1, 'pos': [0.0, 0.0]})
    st = s.state_payload()
    assert all(math.isfinite(a) for b in st['bodies'] for a in b['acc'])


def test_ws_add_and_remove_flow() -> None:
    with client.websocket_connect('/ws') as ws:
        st = ws.receive_json()
        assert st['type'] == 'state'

        def recv_until(pred, limit=50):
            for _ in range(limit):
                m = ws.receive_json()
                if pred(m):
                    return m
            raise AssertionError('expected state not received')

        ws.send_json({'type': 'pause'})
        recv_until(lambda m: m['running'] is False)

        ws.send_json({'type': 'add', 'name': 'Probe', 'mass': 1e22, 'pos': [2e11, 0.0], 'vel': [0.0, 25000.0]})
        st = recv_until(lambda m: len(m['bodies']) == 11)
        assert st['bodies'][10]['name'] == 'Probe'

        ws.send_json({'type': 'edit', 'index': 10, 'vel': [100.0, 200.0]})
        st = recv_until(lambda m: m['bodies'][10]['vel'] == [100.0, 200.0])
        assert st['E'] == st['E0']

        ws.send_json({'type': 'remove', 'index': 10})
        st = recv_until(lambda m: len(m['bodies']) == 10)
        assert all(b['name'] != 'Probe' for b in st['bodies'])

        ws.send_json({'type': 'params', 'h': 7200.0})
        st = recv_until(lambda m: m['h'] == 7200.0)
        assert st['type'] == 'state'
