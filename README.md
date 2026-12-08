# simbreak: where a physics simulator stops agreeing with physics

simbreak is a conformance suite that compares the MuJoCo simulator with closed-form classical
mechanics: 28 small test cases, each with a derived analytic answer, run across integrators,
timesteps and contact settings. It reports the error, how the error scales with the timestep, and
which settings move the answer most. Simulation only.

It is a characterisation, not a bug list. Where MuJoCo departs from rigid-body mechanics by design
(soft contacts, a convex friction model) the report says so and cites the documentation.

## Example

```
$ simbreak run pendulum_period incline_creep --out demo/results.json
pendulum_period: 6.6 s
incline_creep: 0.1 s
2 of 2 cases pass at the recommended setting; wrote demo/results.json (51 rows, 6.7 s)
$ simbreak report --results demo/results.json --out demo/REPORT.md
wrote demo/REPORT.md
```

Two rows of the report it writes, for a block that should be stuck on a 10 degree slope (rigid
Coulomb friction gives zero speed; MuJoCo's documented soft friction gives a small creep, which
the formula derived in the docs predicts):

```
| Variant  | Integrator | h [ms] | Measured      | Analytic      | Error     | Result |
| elliptic | Euler      | 1      | 0.00170348862 | 0.00170348862 | 8.848e-10 | pass   |
| elliptic | implicit   | 1      | 0.00170348836 | 0.00170348862 | 1.521e-07 | pass   |
```

The same case from Python (`python examples/run_one_case.py`, output from this machine, MuJoCo
4.1.0, shortened):

```
Pendulum period at finite amplitude - period [s]
  Euler        h =  4.00 ms   measured 2.679174358950   analytic 2.679167139745   error 2.69e-06
  Euler        h =  1.00 ms   measured 2.679167590993   analytic 2.679167139745   error 1.68e-07
  Euler        h =  0.25 ms   measured 2.679167167947   analytic 2.679167139745   error 1.05e-08
  RK4          h = 40.00 ms   measured 2.679150127709   analytic 2.679167139745   error 6.35e-06
  RK4          h =  1.00 ms   measured 2.679167139746   analytic 2.679167139745   error 2.73e-13
  measured order, Euler: 2.00
  measured order, RK4: 5.60
```

The analytic value is `4 sqrt(J / m g l) K(sin(theta0 / 2))` with the complete elliptic integral
`K`. Euler's order of 2 is derived in the docs. The RK4 slope of 5.6 at this amplitude (2 rad) is
not: at 0.1 rad the same fit gives the textbook 4.0.

## What it found (MuJoCo 4.1.0)

From `simbreak run` on this machine. The numbers below are printed by
`python scripts/headline.py`, except the double-pendulum energy figures, which are printed by
`python scripts/fig_energy_drift.py`. The write-up is
[docs/NOTE.md](https://github.com/rkparikh77/simbreak/blob/main/docs/NOTE.md) and the full table is
[results/REPORT.md](https://github.com/rkparikh77/simbreak/blob/main/results/REPORT.md).

- **25 of 26 scored cases meet their tolerance at the recommended setting.** Across all 591
  scored settings in the sweep, 340 pass.
- **Exact to round-off:** linear momentum (drift exactly 0), momentum through a collision
  (1.2e-15), a projectile under RK4 (4.7e-14). With RK4 at 1 ms: pendulum period 2.7e-13, energy
  over 100 periods 2.3e-12.
- **First order:** `Euler`, `implicit` and `implicitfast` converge at measured order 1.00 in
  state, energy and angular momentum (errors 0.05% to 1.3% at 1 ms); RK4 at order 3.7 to 5.6.
- **Energy drift on a double pendulum.** Undamped, at 1 ms, `Euler` and `implicitfast` lose 75% of
  the energy in 200 s. `implicit` gains energy and diverges at about 133 s. RK4 holds it. These
  drifts belong to the integration methods as MuJoCo documents them, not to its implementation:
  an independent implementation of the documented update rules gives the same trajectory. See
  [docs/POSSIBLE_ISSUES.md](https://github.com/rkparikh77/simbreak/blob/main/docs/POSSIBLE_ISSUES.md).
- **Stability limits match theory** for all 15 integrator and damping combinations (worst 0.5%).
- **Contacts match MuJoCo's documented soft model, not rigid bodies:** resting depth
  `(1 - d) g tc^2` to 2.8e-8, creep `(1 - d) g sin(theta) tc / (2 impratio)` to 4e-7.
- **Largest departures:** a contact too stiff for the timestep returns a ball at 4.0 times its
  impact speed; the pyramidal cone lowers friction by 29% at 45 degrees to the contact axes; a
  sliding point contact carries 4.9 times the body's weight in normal force at 1 m/s and moves in
  hops (the one case that fails its tolerance), though stopping distance is right to 0.2%; a stack
  of five boxes stands with the Newton solver and falls with 1 to 3 PGS or CG iterations.

![Energy of a double pendulum by integrator](https://github.com/rkparikh77/simbreak/blob/main/docs/fig_energy_drift.png?raw=true)

## Install

```
pip install simbreak
```

(Once published. Until then, from a clone: `pip install -e ".[test]"`.) Requires Python 3.10 or later, `mujoco`, `numpy`,
`scipy` and `matplotlib`. MuJoCo 4.x needs Python 3.11 or later; on Python 3.10 pip installs
MuJoCo 3.x.

## Usage

```
simbreak list                              # the 28 cases
simbreak run                               # all cases, 2 to 5 minutes -> results/results.json
simbreak run bounce stack                  # selected cases
simbreak report                            # results/REPORT.md and results/plots/*.png
```

`results.json` has one row per (case, variant, integrator, timestep) with the measured value, the
analytic value, the relative error, the tolerance and pass/fail, plus the fitted convergence
orders and the MuJoCo version.

From Python:

```python
from simbreak import CASES, run_case, measured_orders

rows = run_case(CASES["bounce"])
orders = measured_orders(rows)
```

## How it works

- A `Case` ([case.py](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/case.py)) holds
  a model file, an analytic function, a tolerance, a recommended setting, a sweep of settings and
  a `measure` function per engine. Everything except `measure` is engine-neutral, so a second
  engine needs one model file and one measure function per case. Only MuJoCo is implemented.
- Analytic values ([analytic.py](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/analytic.py))
  are derived in [docs/DERIVATIONS.md](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md)
  and each is tested against an independent calculation without the simulator.
- Models are in [src/simbreak/models](https://github.com/rkparikh77/simbreak/tree/main/src/simbreak/models):
  ten MJCF files of a few lines each.
- Convergence order is the slope of log(error) against log(timestep) over points above a
  round-off floor of 1e-11.
- Predictions were committed before the first run:
  [PREDICTIONS.md](https://github.com/rkparikh77/simbreak/blob/main/PREDICTIONS.md) (14 confirmed,
  4 partly refuted, 1 refuted, with every later change listed).

### Cases

| Area | Cases |
|---|---|
| Free flight | projectile; linear momentum, angular momentum and energy of a free asymmetric body |
| Rigid-body rotation | intermediate-axis instability growth rate; symmetric-top precession rate |
| Pendulum | period against the elliptic integral; state against the Jacobi solution; energy over 100 periods |
| Double pendulum | state and energy against a reference ODE solve; Lyapunov exponent; agreement horizon |
| Springs | damped frequency and decay rate; largest stable timestep per integrator |
| Friction | slip threshold by cone type and direction; sliding acceleration; creep; normal force while sliding; stopping distance; rolling without slipping |
| Normal contact | restitution implied by `solref`; resting penetration; box on four contacts; two-body collision; stack of five boxes |

## Tests

```
pytest -q
```

`99 passed in 62.29s (0:01:02)` on this machine (Python 3.12, MuJoCo 4.1.0). The tests assert that each
case meets its tolerance at the recommended setting, that measured orders are inside their bands,
and that each analytic formula matches an independent calculation. One case,
`incline_acceleration`, is asserted to *fail* its predeclared tolerance, as a documented
departure. Under Python 3.10 pip installs MuJoCo 3.17.0, where the same suite gives
`99 passed, 3 warnings in 53.11s`: the tests expect one version difference there (RK4 is second-order
for a free body's rotation under 3.17.0 and fourth-order from 4.0.0, as the MuJoCo changelog
records; see
[docs/POSSIBLE_ISSUES.md](https://github.com/rkparikh77/simbreak/blob/main/docs/POSSIBLE_ISSUES.md)).
Python 3.13 was not run here.

## Limitations

- One engine and, for the reported numbers, one version (MuJoCo 4.1.0) on one machine. Only 3.17.0
  and 4.1.0 were run; `mujoco>=3.17` is required for that reason.
- Simulation only. Nothing was compared with a physical experiment.
- For contact cases the "analytic" value is MuJoCo's documented soft-contact model for a single
  point contact with constant impedance. Agreement shows the engine implements what it documents.
- Tolerances are stated choices; pass counts depend on them, measured errors do not.
- Not covered: the noslip solver, the `discrete` integrator, joint limits, actuators, tendons,
  equality constraints, meshes, MJX and GPU back ends, other simulators.
- The chaos cases have no closed form; their reference is an independent integration of the
  derived equations.
- An editable install inside a folder managed by a file-sync provider can fail to import; run
  with `PYTHONPATH=src` in that case.

## Related work

Checked on 2026-12-07 with `gh search repos` and by opening the pages below.

- [leggedrobotics/SimBenchmark](https://github.com/leggedrobotics/SimBenchmark) compares RaiSim,
  Bullet, ODE, MuJoCo and DART on rolling, bouncing, many-ball and legged-robot tests. It targets
  MuJoCo 1.5, was last pushed in 2021, and compares engines with each other on speed and accuracy.
  simbreak differs in comparing one current engine with derived closed forms, per integrator and
  contact setting, with convergence orders.
- [MuJoCo's own engine tests](https://github.com/google-deepmind/mujoco/tree/main/test/engine)
  are C++ unit tests of the implementation (solvers, collision, derivatives). simbreak tests
  outcomes against mechanics from outside the engine and is not a substitute for them.
- The [MuJoCo documentation](https://mujoco.readthedocs.io/en/stable/computation/index.html)
  describes the soft-contact model, the friction cones and the integrators that several cases here
  quantify.

No pip-installable suite of analytic conformance tests for MuJoCo was found in that search. A
search of this kind does not prove that none exists.

## Licence

MIT.
