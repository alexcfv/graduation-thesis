# N-Body Gravitational Simulation

**Simulacija gravitacione interakcije nebeskih tela primenom N-body metode** —
*Simulation of gravitational interaction of celestial bodies using the N-body method.*

An interactive web application that numerically simulates the motion of N bodies
under mutual Newtonian gravity, in SI units (m, kg, s). The physics runs on a
Python backend and is streamed to a TypeScript/Canvas frontend in real time.
No registration: opening the page gives you the full simulation, a live body
editor, and physics diagnostics.

<p>
  <img src="https://img.shields.io/badge/physics-Python%20%2B%20numpy-blue" alt="Python + numpy">
  <img src="https://img.shields.io/badge/render-TypeScript%20%2B%20Canvas%202D-teal" alt="TypeScript + Canvas">
  <img src="https://img.shields.io/badge/tests-41%20passed-green" alt="41 tests">
</p>

---

## 1. Physical model

All quantities are in SI units. The gravitational constant is

$$G = 6.67430 \times 10^{-11}\ \mathrm{\tfrac{m^3}{kg \cdot s^2}}$$

The gravitational force acting on body $i$ due to body $j$
(Newton's law of universal gravitation, vector form):

$$\vec F_{ij} = G\,\frac{m_i m_j}{|\vec r_j - \vec r_i|^3}\,(\vec r_j - \vec r_i)$$

Combining Newton's second law $\vec a_i = \frac{1}{m_i}\sum_{j \ne i} \vec F_{ij}$,
the acceleration of body $i$ is computed directly:

$$\vec a_i = G \sum_{\substack{j=1..N \\ j \ne i}} m_j\,\frac{\vec r_j - \vec r_i}{|\vec r_j - \vec r_i|^3}$$

where $\vec r_i$ is the position vector of body $i$ and $m_j$ the mass of the
*other* body. This is evaluated for **all bodies simultaneously** — no body is
fully updated while the others are still in an old state.

### Conserved quantities (correctness checks)

Total energy (kinetic + potential):

$$E = \sum_i \frac{m_i |\vec v_i|^2}{2} \; - \sum_{i<j} \frac{G\,m_i m_j}{|\vec r_i - \vec r_j|}$$

Total momentum and angular momentum (z-component, planar motion):

$$\vec P = \sum_i m_i \vec v_i, \qquad L_z = \sum_i m_i\,(x_i v_{iy} - y_i v_{ix})$$

For an isolated system all three are constants of motion. The application
displays them live in the diagnostics panel; the automated tests verify them.

### Softening (optional, for close encounters)

For systems with near-collisions the singularity at $|\vec r| = 0$ is
regularized by a softening length $\varepsilon$:

$$|\vec r|^3 \;\to\; \left(|\vec r|^2 + \varepsilon^2\right)^{3/2},
\qquad \frac{1}{|\vec r|} \;\to\; \frac{1}{\sqrt{|\vec r|^2 + \varepsilon^2}} \text{ (in } U\text{)}$$

With $\varepsilon = 0$ (default) the exact Newtonian interaction is recovered.
For the Sun–Earth test $\varepsilon = 0$ is used.

## 2. Time integration: leapfrog (velocity Verlet)

The integrator is the **kick–drift–kick** leapfrog scheme with a fixed step $h$:

$$
\begin{aligned}
1.\quad &\vec v_{n+1/2} = \vec v_n + \vec a_n\,\frac{h}{2} &&\text{(kick)}\\
2.\quad &\vec r_{n+1} = \vec r_n + \vec v_{n+1/2}\,h &&\text{(drift)}\\
3.\quad &\vec a_{n+1} = \vec a(\vec r_{n+1}) &&\text{(recompute forces)}\\
4.\quad &\vec v_{n+1} = \vec v_{n+1/2} + \vec a_{n+1}\,\frac{h}{2} &&\text{(kick)}
\end{aligned}
$$

Implementation details that matter:

- $\vec a_0$ is computed **once**, before the loop starts.
- $\vec a_{n+1}$ from step 3 is **reused** as $\vec a_n$ on the next step
  (one force evaluation per step, not two).
- Each stage is applied to all bodies at once (vectorized over the whole system).
- The step $h$ is kept constant.

Why leapfrog and not Euler or RK4: the scheme is **symplectic** and
time-reversible. Its energy error is bounded and oscillates around zero instead
of drifting secularly, which is exactly what long-term orbital mechanics needs.
Explicit Euler systematically gains/loses energy and orbits spiral in or out;
RK4 is accurate per step but not symplectic and still drifts over many orbits.

## 3. Computational complexity

Direct summation evaluates all pairwise interactions once per step:

$$C(N) = N(N-1) \ \text{interactions per step}, \qquad O(N^2)$$

| N    | interactions/step |
|------|-------------------|
| 10   | 90                |
| 100  | 9 900             |
| 1000 | 999 000           |

This is the intended "stage 1" direct method. For the interactive use case
(solar system, $N \approx 10$, a few thousand steps per second of wall time)
$O(N^2)$ is more than sufficient, so the Barnes–Hut $O(N \log N)$ optimization
is deliberately **not** included — it would add quadtree/octree machinery
(node accepted if $s/d < \theta$, $\theta \approx 0.5$) without any benefit at
this scale. The implementation is vectorized with numpy broadcasting, which
changes the constant factor, not the complexity class.

## 4. Initial conditions

### 4.1 Sun–Earth (the reference test)

| Parameter | Value |
|---|---|
| $M_{\odot}$ | $1.989 \times 10^{30}$ kg |
| $M_{\oplus}$ | $5.972 \times 10^{24}$ kg |
| Initial distance $r$ | $1.496 \times 10^{11}$ m (1 AU) |
| Earth velocity | $29\,780$ m/s, perpendicular to the radius |
| Sun velocity | $\vec v_\odot = -\frac{M_{\oplus}}{M_{\odot}}\,\vec v_{\oplus}$ |
| Step $h$ | 3600 s |
| Softening $\varepsilon$ | 0 |

The Sun's compensating velocity makes the total momentum zero, so the center of
mass of the system is stationary. The expected orbital period follows from
Kepler's third law:

$$T = 2\pi \sqrt{\frac{r^3}{G\,(M_{\odot} + M_{\oplus})}} \approx 365.2\ \text{days}$$

### 4.2 Solar system

All 8 planets plus the Moon. Planets start at their real semi-major axes $a$
and J2000 mean ecliptic longitudes $\lambda$ (NASA/JPL approximate elements):

$$\vec r_p = a\,(\cos\lambda, \sin\lambda), \qquad
\vec v_p = \sqrt{\frac{G\,(M_{\odot} + m_p)}{a}}\,(-\sin\lambda, \cos\lambda)$$

i.e. circular orbits in the ecliptic plane. The Moon starts $3.844 \times 10^8$ m
from Earth with relative speed $\sqrt{G(M_{\oplus}+M_{\leftmoon})/r} \approx 1024.6$ m/s.
The Sun receives the compensating velocity

$$\vec v_\odot = -\frac{\sum_i m_i \vec v_i}{M_{\odot}}$$

so the barycenter of the full system is at rest (generalization of the two-body
formula above).

## 5. Verification results

All checks below are automated in `backend/tests` (41 tests, `make test`).

| Check | Expected | Measured |
|---|---|---|
| Earth period, Sun–Earth preset | 365.2 d (theory) | 365.25 d |
| Earth period, full solar system | 365.25 d | 365.250 d |
| Moon sidereal month | 27.32 d | 27.58 d (≈1% — real solar perturbation, which at the Moon's distance is ~2.2× Earth's pull) |
| Energy, Sun–Earth, 10 orbits (87 651 steps) | bounded oscillation, no drift | max $\|\Delta E/E_0\| = 3.2\times10^{-12}$, final $2.8\times10^{-15}$ |
| Energy, full system, 720 days | bounded oscillation | stays below $3\times10^{-11}$ |
| Momentum drift, 5 orbits | 0 | $2.4\times10^{-14}$ relative |
| Angular momentum drift, 5 orbits | 0 | $1.5\times10^{-15}$ relative |
| Newton's third law | $\vec F_{ij} = -\vec F_{ji}$ | holds to machine precision |

Additional invariants checked by tests: Newton's third law pairwise; the
vectorized $O(N^2)$ kernel against a naive double loop; softening produces
finite forces for coincident bodies and converges to Newton at
$d \gg \varepsilon$; invalid user input (negative mass, NaN, bad indices) is
rejected; step $h$ and $\varepsilon$ are clamped to safe ranges.

The live **verification panel** (Sun–Earth preset) compares the theoretical
period with the measured one: the backend accumulates the unwrapped orbital
angle of the tracked pair and reports each completed revolution.

## 6. Architecture

```
Browser (TypeScript + Canvas 2D)          Python backend (FastAPI + numpy)
┌─────────────────────────────┐   JSON    ┌──────────────────────────────┐
│ render: bodies, trails,     │◄──────────│ session per WebSocket        │
│ velocity/acceleration       │  30 Hz    │ leapfrog loop, real-time     │
│ vectors, AU scale bar       │  state    │ pacing, energy/P/L, period   │
│ editor panel, diagnostics   │─────────► │ verification, presets,       │
│ charts, camera pan/zoom     │ control   │ body add/remove/edit         │
└─────────────────────────────┘  msgs     └──────────────────────────────┘
```

- **Physics runs only on the backend.** The frontend is a thin visualizer plus
  controls; it never integrates anything itself.
- Each WebSocket connection gets its own `Session` — no shared state, no
  accounts, no database.
- Real-time pacing: the client picks a speed in simulated days per real second;
  the backend converts it into steps per 33 ms tick using a fractional-step
  accumulator, so $h$ stays constant while the playback speed varies smoothly.
- The default step is $h = 3600$ s; the user can change $h$ and $\varepsilon$
  at runtime (clamped to 1 s … 86400 s and 0 … $10^{10}$ m).

### WebSocket protocol

Server → client (30 Hz while running, or on change while paused):

```jsonc
{
  "type": "state", "t": 123456.0, "steps": 34, "running": true,
  "speed": 2.0, "h": 3600.0, "eps": 0.0, "preset": "solar-system",
  "E": -5.2e33, "E0": -5.2e33, "P": 4.4e15, "L": 3.1e40,
  "bodies": [ { "name": "Sun", "mass": 1.989e30, "color": "#ffcc33",
                "radius": 14.0, "pos": [0.0, 0.0],
                "vel": [0.0, 0.0], "acc": [0.0, 0.0] } ],
  "verif": { "names": ["Earth", "Sun"], "theta": 1.2, "periods": [3.15e7],
             "last_period": 3.15e7, "mean_period": 3.15e7,
             "theory_period": 3.1555e7 }   // present when a pair is tracked
}
```

Client → server:

| Message | Effect |
|---|---|
| `play` / `pause` | start / stop advancing time |
| `speed {value}` | simulated days per real second (0.1–365) |
| `preset {id}` | load `sun-earth` or `solar-system` |
| `reset` | reload the current preset |
| `edit {index, mass, pos, vel}` | change a body live (recomputes forces, resets $E_0$ baseline) |
| `add {name, mass, pos, vel}` | add a body (auto name dedup, palette color, log-scaled display radius) |
| `remove {index}` | delete a body (never the last one) |
| `params {h?, eps?}` | change integrator step / softening |
| `verify {i, j}` / `verify {i: null}` | track / stop tracking orbital period of body i around j |

## 7. Interface

- **Top bar** — play/pause, preset selector, reset, speed slider (log scale,
  0.1–365 d/s), mission clock, connection status.
- **View bar** — camera focus (per body or free), fit-all, velocity and
  acceleration vector arrows with separate scale sliders.
- **Canvas** — not-to-scale bodies (log-scaled radii, glow for stars), motion
  trails in world coordinates, vectors, AU scale bar; pan by dragging, zoom
  with the wheel, double-click a body to focus it, single click to select it.
- **Editor panel** (right) — real-time editing of mass, position, velocity
  (fields + speed/direction sliders), add/remove bodies, step $h$, softening
  $\varepsilon$. Changes are applied live via WebSocket with debouncing.
- **Diagnostics panel** (left) — $\Delta E/E_0$ readout and time chart,
  $|\vec P|$, $|L_z|$, and the orbital-period verification panel.

## 8. Running

Prerequisites: Python ≥ 3.12 with [uv](https://docs.astral.sh/uv/), Node.js ≥ 20.

```bash
make setup        # create backend venv + install npm deps
make dev          # run backend (uvicorn, :8000) and frontend (vite, :5173)
make test         # run the 41 backend tests
```

Then open http://localhost:5173 (dev mode proxies `/ws` and `/api` to the
backend). The backend also serves a built frontend at `:8000` if
`frontend/dist` exists (`make build`).

## 9. Project structure

```
backend/
  main.py          FastAPI app: /ws session loop, /api endpoints, static files
  physics.py       pure physics: accelerations O(N^2), energy, P, L, softening
  simulation.py    Simulation (leapfrog KDK), orbital period measurement
  presets.py       initial conditions: Sun–Earth, Solar System (J2000)
  tests/           41 pytest tests: physics, presets, protocol, diagnostics
frontend/
  src/
    main.ts        wiring: UI events, state handling, render loop
    render.ts      canvas: bodies, trails, vectors, AU scale bar
    camera.ts      pan / zoom / follow camera
    trails.ts      per-body trails in world coordinates
    panel.ts       real-time body editor
    charts.ts      diagnostics: energy chart, verification panel
    ws.ts          WebSocket client with auto-reconnect
    types.ts       protocol types
Makefile           setup / dev / test / build
```

## License

MIT
