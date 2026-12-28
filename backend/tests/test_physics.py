import math

import numpy as np
import pytest

from physics import G, accelerations, angular_momentum, momentum, potential_energy, total_energy
from simulation import Simulation, measure_period

M_SUN = 1.989e30
M_EARTH = 5.972e24
R_EARTH_ORBIT = 1.496e11
V_EARTH_REAL = 29780.0
DAY = 86400.0
H = 3600.0


def sun_earth(v_earth: float, h: float = H) -> Simulation:
    v_sun = -(M_EARTH / M_SUN) * v_earth
    mass = np.array([M_SUN, M_EARTH])
    pos = np.array([[0.0, 0.0], [R_EARTH_ORBIT, 0.0]])
    vel = np.array([[0.0, v_sun], [0.0, v_earth]])
    return Simulation(mass, pos, vel, h)


def theoretical_period() -> float:
    mu = G * (M_SUN + M_EARTH)
    return 2.0 * math.pi * math.sqrt(R_EARTH_ORBIT**3 / mu)


def test_newtons_third_law() -> None:
    rng = np.random.default_rng(1)
    mass = rng.uniform(1e20, 1e30, size=2)
    pos = rng.uniform(-1e11, 1e11, size=(2, 2))
    vel = np.zeros((2, 2))
    acc = accelerations(pos, mass)
    force = mass[:, None] * acc
    assert np.linalg.norm(force.sum(axis=0)) < 1e-10 * np.linalg.norm(force[0])


def test_single_body_no_acceleration() -> None:
    acc = accelerations(np.array([[1.5e11, -3.0e10]]), np.array([1.989e30]))
    assert acc.shape == (1, 2)
    assert np.all(acc == 0.0)


def test_accelerations_match_naive_sum() -> None:
    rng = np.random.default_rng(42)
    n = 7
    eps = 1.23e9
    mass = rng.uniform(1e20, 1e30, size=n)
    pos = rng.uniform(-3e11, 3e11, size=(n, 2))
    naive = np.zeros((n, 2))
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            diff = pos[j] - pos[i]
            r2 = float(diff @ diff) + eps * eps
            naive[i] += G * mass[j] * diff / r2**1.5
    fast = accelerations(pos, mass, eps)
    scale = np.linalg.norm(naive, axis=1).max()
    assert np.allclose(fast, naive, rtol=1e-12, atol=scale * 1e-12)


def test_softening_coincident_bodies_finite() -> None:
    pos = np.array([[0.0, 0.0], [0.0, 0.0]])
    mass = np.array([M_SUN, M_EARTH])
    acc = accelerations(pos, mass, eps=1e9)
    assert np.all(np.isfinite(acc))
    pe = potential_energy(pos, mass, eps=1e9)
    assert math.isfinite(pe)


def test_softening_converges_to_newton_at_large_distance() -> None:
    d = 1.0e12
    pos = np.array([[0.0, 0.0], [d, 0.0]])
    mass = np.array([M_SUN, M_EARTH])
    a_soft = abs(accelerations(pos, mass, eps=d / 100.0)[1, 0])
    a_newton = G * M_SUN / d**2
    assert abs(a_soft / a_newton - 1.0) < 5e-4


def test_sun_earth_period_circular_orbit() -> None:
    mu = G * (M_SUN + M_EARTH)
    v = math.sqrt(mu / R_EARTH_ORBIT)
    sim = sun_earth(v)
    t = measure_period(sim, 1, 0, 12_000)
    assert abs(t - theoretical_period()) / theoretical_period() < 1e-3


def test_sun_earth_period_realistic_speed() -> None:
    sim = sun_earth(V_EARTH_REAL)
    t = measure_period(sim, 1, 0, 12_000)
    assert abs(t - 365.25 * DAY) < DAY


def test_sun_earth_energy_drift_bounded() -> None:
    mu = G * (M_SUN + M_EARTH)
    v = math.sqrt(mu / R_EARTH_ORBIT)
    sim = sun_earth(v)
    e0 = sim.energy()
    n_steps = math.ceil(10.0 * theoretical_period() / H)
    max_dev = 0.0
    for _ in range(n_steps):
        sim.step()
        max_dev = max(max_dev, abs(sim.energy() - e0) / abs(e0))
    assert max_dev < 1e-4


def test_sun_earth_momentum_and_angular_momentum_conserved() -> None:
    mu = G * (M_SUN + M_EARTH)
    v = math.sqrt(mu / R_EARTH_ORBIT)
    sim = sun_earth(v)
    p0 = np.linalg.norm(sim.momentum())
    l0 = abs(sim.angular_momentum())
    n_steps = math.ceil(5.0 * theoretical_period() / H)
    for _ in range(n_steps):
        sim.step()
    p_scale = M_EARTH * v
    assert np.linalg.norm(sim.momentum()) - p0 < 1e-10 * p_scale
    assert abs(abs(sim.angular_momentum()) - l0) < 1e-10 * l0


def test_initial_conditions_have_stationary_barycenter() -> None:
    sim = sun_earth(V_EARTH_REAL)
    assert np.linalg.norm(sim.momentum()) < 1e-10 * M_EARTH * V_EARTH_REAL
    assert total_energy(sim.pos, sim.vel, sim.mass) < 0.0
