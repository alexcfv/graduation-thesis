import math
from dataclasses import dataclass

import numpy as np

from physics import G
from simulation import Simulation

M_SUN = 1.989e30
M_EARTH = 5.972e24
M_MOON = 7.342e22


@dataclass(frozen=True)
class BodyDef:
    name: str
    mass: float
    color: str
    display_radius: float
    pos: tuple[float, float]
    vel: tuple[float, float]


@dataclass(frozen=True)
class Preset:
    id: str
    title: str
    h: float
    eps: float
    bodies: tuple[BodyDef, ...]


def sun_earth() -> Preset:
    r = 1.496e11
    v_earth = 29780.0
    v_sun = -(M_EARTH / M_SUN) * v_earth
    return Preset(
        id='sun-earth',
        title='Sun and Earth',
        h=3600.0,
        eps=0.0,
        bodies=(
            BodyDef('Sun', M_SUN, '#ffcc33', 14.0, (0.0, 0.0), (0.0, v_sun)),
            BodyDef('Earth', M_EARTH, '#6b93d6', 4.5, (r, 0.0), (0.0, v_earth)),
        ),
    )


def solar_system() -> Preset:
    planets = (
        ('Mercury', 3.301e23, '#b1adad', 3.0, 5.7909e10, 252.25084),
        ('Venus', 4.867e24, '#e8cda2', 4.5, 1.0821e11, 181.97973),
        ('Earth', 5.972e24, '#6b93d6', 4.5, 1.4960e11, 100.46435),
        ('Mars', 6.417e23, '#c1440e', 3.5, 2.2794e11, 355.45332),
        ('Jupiter', 1.898e27, '#d8ca9d', 9.0, 7.7857e11, 34.40438),
        ('Saturn', 5.683e26, '#e3e0c8', 8.0, 1.4335e12, 49.94432),
        ('Uranus', 8.681e25, '#a9d3e5', 6.0, 2.8725e12, 313.23218),
        ('Neptune', 1.024e26, '#5b5fc7', 6.0, 4.4951e12, 304.88003),
    )

    bodies: list[BodyDef] = [BodyDef('Sun', M_SUN, '#ffcc33', 14.0, (0.0, 0.0), (0.0, 0.0))]
    px = py = 0.0
    for name, mass, color, display_radius, a, lam_deg in planets:
        lam = math.radians(lam_deg)
        v = math.sqrt(G * (M_SUN + mass) / a)
        pos = (a * math.cos(lam), a * math.sin(lam))
        vel = (-v * math.sin(lam), v * math.cos(lam))
        px += mass * vel[0]
        py += mass * vel[1]
        bodies.append(BodyDef(name, mass, color, display_radius, pos, vel))

    earth = next(b for b in bodies if b.name == 'Earth')
    r_moon = 3.844e8
    lam_moon = math.radians(218.32)
    v_moon = math.sqrt(G * (M_EARTH + M_MOON) / r_moon)
    moon_pos = (
        earth.pos[0] + r_moon * math.cos(lam_moon),
        earth.pos[1] + r_moon * math.sin(lam_moon),
    )
    moon_vel = (
        earth.vel[0] - v_moon * math.sin(lam_moon),
        earth.vel[1] + v_moon * math.cos(lam_moon),
    )
    px += M_MOON * moon_vel[0]
    py += M_MOON * moon_vel[1]
    bodies.append(BodyDef('Moon', M_MOON, '#d0d0d0', 2.0, moon_pos, moon_vel))

    bodies[0] = BodyDef('Sun', M_SUN, '#ffcc33', 14.0, (0.0, 0.0), (-px / M_SUN, -py / M_SUN))

    return Preset('solar-system', 'Solar System', 3600.0, 0.0, tuple(bodies))


PRESETS = {p.id: p for p in (sun_earth(), solar_system())}


def to_simulation(preset: Preset) -> Simulation:
    mass = np.array([b.mass for b in preset.bodies])
    pos = np.array([b.pos for b in preset.bodies])
    vel = np.array([b.vel for b in preset.bodies])
    return Simulation(mass, pos, vel, preset.h, preset.eps)
