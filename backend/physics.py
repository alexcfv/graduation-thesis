import numpy as np

G = 6.67430e-11


def accelerations(pos: np.ndarray, mass: np.ndarray, eps: float = 0.0) -> np.ndarray:
    pos = np.asarray(pos, dtype=float)
    mass = np.asarray(mass, dtype=float)
    diff = pos[None, :, :] - pos[:, None, :]
    d2 = np.einsum('ijk,ijk->ij', diff, diff) + eps * eps
    np.fill_diagonal(d2, 1.0)
    inv_d3 = d2 ** -1.5
    np.fill_diagonal(inv_d3, 0.0)
    return G * np.einsum('ij,ijk->ik', mass[None, :] * inv_d3, diff)


def kinetic_energy(vel: np.ndarray, mass: np.ndarray) -> float:
    vel = np.asarray(vel, dtype=float)
    mass = np.asarray(mass, dtype=float)
    return 0.5 * float(np.sum(mass * np.einsum('ij,ij->i', vel, vel)))


def potential_energy(pos: np.ndarray, mass: np.ndarray, eps: float = 0.0) -> float:
    pos = np.asarray(pos, dtype=float)
    mass = np.asarray(mass, dtype=float)
    diff = pos[None, :, :] - pos[:, None, :]
    d2 = np.einsum('ijk,ijk->ij', diff, diff) + eps * eps
    np.fill_diagonal(d2, 1.0)
    inv_d = 1.0 / np.sqrt(d2)
    np.fill_diagonal(inv_d, 0.0)
    return -0.5 * G * float(np.sum(mass[:, None] * mass[None, :] * inv_d))


def total_energy(pos: np.ndarray, vel: np.ndarray, mass: np.ndarray, eps: float = 0.0) -> float:
    return kinetic_energy(vel, mass) + potential_energy(pos, mass, eps)


def momentum(vel: np.ndarray, mass: np.ndarray) -> np.ndarray:
    vel = np.asarray(vel, dtype=float)
    mass = np.asarray(mass, dtype=float)
    return np.einsum('i,ij->j', mass, vel)


def angular_momentum(pos: np.ndarray, vel: np.ndarray, mass: np.ndarray) -> float:
    pos = np.asarray(pos, dtype=float)
    vel = np.asarray(vel, dtype=float)
    mass = np.asarray(mass, dtype=float)
    return float(np.sum(mass * (pos[:, 0] * vel[:, 1] - pos[:, 1] * vel[:, 0])))
