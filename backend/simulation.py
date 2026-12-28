import math

import numpy as np

from physics import accelerations, angular_momentum, momentum, total_energy


class Simulation:
    def __init__(self, mass, pos, vel, h: float, eps: float = 0.0) -> None:
        self.mass = np.array(mass, dtype=float)
        self.pos = np.array(pos, dtype=float)
        self.vel = np.array(vel, dtype=float)
        if self.pos.ndim != 2 or self.pos.shape[1] != 2:
            raise ValueError('pos must have shape (N, 2)')
        if self.vel.shape != self.pos.shape:
            raise ValueError('vel must have the same shape as pos')
        if self.mass.shape != (self.pos.shape[0],):
            raise ValueError('mass must have shape (N,)')
        self.h = float(h)
        self.eps = float(eps)
        self.t = 0.0
        self.steps = 0
        self.acc = accelerations(self.pos, self.mass, self.eps)

    def step(self) -> None:
        self.vel += 0.5 * self.h * self.acc
        self.pos += self.h * self.vel
        self.acc = accelerations(self.pos, self.mass, self.eps)
        self.vel += 0.5 * self.h * self.acc
        self.t += self.h
        self.steps += 1

    def recompute(self) -> None:
        self.acc = accelerations(self.pos, self.mass, self.eps)

    def energy(self) -> float:
        return total_energy(self.pos, self.vel, self.mass, self.eps)

    def momentum(self) -> np.ndarray:
        return momentum(self.vel, self.mass)

    def angular_momentum(self) -> float:
        return angular_momentum(self.pos, self.vel, self.mass)


def measure_period(sim: Simulation, i: int, j: int, max_steps: int) -> float:
    d = sim.pos[i] - sim.pos[j]
    prev = math.atan2(d[1], d[0])
    theta = 0.0
    for _ in range(max_steps):
        sim.step()
        d = sim.pos[i] - sim.pos[j]
        cur = math.atan2(d[1], d[0])
        theta += (cur - prev + math.pi) % (2.0 * math.pi) - math.pi
        prev = cur
        if abs(theta) >= 2.0 * math.pi:
            return sim.t
    raise ValueError(f'no full revolution of body {i} around {j} in {max_steps} steps')
