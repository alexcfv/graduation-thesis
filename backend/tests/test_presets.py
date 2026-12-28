import math

import numpy as np

from presets import PRESETS, M_MOON, solar_system, sun_earth, to_simulation
from simulation import measure_period

DAY = 86400.0


def body_index(preset, name: str) -> int:
    return next(i for i, b in enumerate(preset.bodies) if b.name == name)


def test_presets_registry() -> None:
    assert set(PRESETS) == {'sun-earth', 'solar-system'}


def test_solar_system_barycenter_at_rest() -> None:
    sim = to_simulation(solar_system())
    momentum_scale = 1.898e27 * 13060.0
    assert np.linalg.norm(sim.momentum()) < 1e-10 * momentum_scale


def test_solar_system_is_bound_and_finite() -> None:
    sim = to_simulation(solar_system())
    assert sim.energy() < 0.0
    assert np.all(np.isfinite(sim.pos))
    assert np.all(np.isfinite(sim.vel))
    assert np.all(np.isfinite(sim.acc))


def test_earth_year_in_full_system() -> None:
    p = solar_system()
    sim = to_simulation(p)
    t = measure_period(sim, body_index(p, 'Earth'), body_index(p, 'Sun'), 12_000)
    assert abs(t - 365.25 * DAY) < DAY


def test_sun_earth_preset_matches_thesis_spec() -> None:
    p = sun_earth()
    sim = to_simulation(p)
    t = measure_period(sim, 1, 0, 12_000)
    assert abs(t - 365.25 * DAY) < DAY


def test_moon_period_around_earth() -> None:
    p = solar_system()
    sim = to_simulation(p)
    t = measure_period(sim, body_index(p, 'Moon'), body_index(p, 'Earth'), 1_200)
    assert abs(t - 27.322 * DAY) < DAY


def test_moon_stays_bound_to_earth() -> None:
    p = solar_system()
    sim = to_simulation(p)
    i_earth = body_index(p, 'Earth')
    i_moon = body_index(p, 'Moon')
    for _ in range(60 * 24):
        sim.step()
        d = float(np.linalg.norm(sim.pos[i_moon] - sim.pos[i_earth]))
        assert d < 5.0e8
        assert d > 3.0e8
