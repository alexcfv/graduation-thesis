import math

import numpy as np

from main import Session
from physics import G

R = 1.496e11
DAY = 86400.0


def make(preset_id: str = 'sun-earth') -> Session:
    s = Session()
    s.load(preset_id)
    return s


def test_verif_auto_starts_for_two_body_preset() -> None:
    s = make()
    st = s.state_payload()
    assert 'verif' in st
    v = st['verif']
    assert v['names'] == ['Earth', 'Sun']
    mu = G * (1.989e30 + 5.972e24)
    theory = 2.0 * math.pi * math.sqrt(R**3 / mu)
    assert abs(v['theory_period'] - theory) / theory < 1e-9
    assert v['periods'] == []
    assert v['last_period'] is None


def test_verif_measures_period() -> None:
    s = make()
    s._advance_steps(9000)
    v = s.state_payload()['verif']
    assert len(v['periods']) >= 1
    assert abs(v['last_period'] - v['theory_period']) / v['theory_period'] < 0.01
    assert 360.0 * DAY < v['last_period'] < 370.0 * DAY


def test_verif_keeps_recent_periods() -> None:
    s = make()
    s._advance_steps(4 * 9000)
    v = s.state_payload()['verif']
    assert 1 <= len(v['periods']) <= 5
    assert v['mean_period'] is not None


def test_verif_message_on_full_system() -> None:
    s = make('solar-system')
    assert 'verif' not in s.state_payload()
    s.handle({'type': 'verify', 'i': 3, 'j': 0})
    st = s.state_payload()
    assert st['verif']['names'] == ['Earth', 'Sun']
    s._advance_steps(9000)
    v = s.state_payload()['verif']
    assert abs(v['last_period'] - 365.25 * DAY) < 1.5 * DAY
    s.handle({'type': 'verify', 'i': None})
    assert 'verif' not in s.state_payload()


def test_verif_ignores_invalid_pair() -> None:
    s = make('solar-system')
    s.handle({'type': 'verify', 'i': 0, 'j': 0})
    assert 'verif' not in s.state_payload()
    s.handle({'type': 'verify', 'i': 99, 'j': 0})
    assert 'verif' not in s.state_payload()


def test_edit_restarts_measurement() -> None:
    s = make()
    s._advance_steps(4000)
    assert s.state_payload()['verif']['theta'] > 2.0
    s.handle({'type': 'edit', 'index': 1, 'vel': [0.0, 32000.0]})
    v = s.state_payload()['verif']
    assert v['theta'] == 0.0
    assert v['periods'] == []
    s._advance_steps(10)
    assert abs(s.state_payload()['verif']['theta']) > 0.0


def test_remove_stops_tracking() -> None:
    s = make()
    s.handle({'type': 'add', 'name': 'Probe', 'mass': 1e22, 'pos': [2e11, 0.0], 'vel': [0.0, 25000.0]})
    assert 'verif' in s.state_payload()
    s.handle({'type': 'remove', 'index': 2})
    assert 'verif' not in s.state_payload()


def test_energy_drift_oscillates_without_trend() -> None:
    s = make('solar-system')
    e0 = s.sim.energy()
    s._advance_steps(720 * 24)
    net = abs(s.sim.energy() - e0) / abs(e0)
    assert net < 3e-11


def test_momentum_angular_momentum_reported() -> None:
    s = make('solar-system')
    st = s.state_payload()
    assert st['P'] < 1e17
    assert st['L'] > 3e40
    assert np.isfinite(st['E']) and st['E'] < 0
