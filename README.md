# simbreak: how closely MuJoCo matches closed-form mechanics, setting by setting

simbreak is a conformance suite that compares the MuJoCo simulator with closed-form classical
mechanics: 29 small test cases, each with a derived analytic answer, run across integrators,
timesteps and contact settings. It reports the error, how the error scales with the timestep, and
which settings move the answer most, so that a user can choose settings for the quantity they
care about. Simulation only.

It is a characterisation, not a defect list. Every departure from rigid-body mechanics reported
here follows from a choice that MuJoCo documents (soft convex contact, a pyramidal approximation of
the friction cone, semi-implicit integration), and the text cites the documentation section each
time. No behaviour that contradicts MuJoCo's documentation was found in version 4.1.0.

## Example

```
$ simbreak run pendulum_period incline_creep --out demo/results.json
pendulum_period: 2.9 s
incline_creep: 0.1 s
2 of 2 cases pass at the recommended setting; wrote demo/results.json (51 rows, 3.4 s)
$ simbreak report --results demo/results.json --out demo/REPORT.md
wrote demo/REPORT.md
```

Two rows of the report it writes, for a block that should be stuck on a 10 degree slope (rigid
Coulomb friction gives zero speed; MuJoCo's documented soft friction gives a small creep, which
the formula derived in the docs predicts):

```
| Variant  | Integrator | h [ms] | Measured      | Analytic      | Error     | Result |
| elliptic | Euler      | 1      | 0.00170348862 | 0.00170348862 | 8.848e-10 | within |
| elliptic | implicit   | 1      | 0.00170348836 | 0.00170348862 | 1.521e-07 | within |
```

The same kind of run from Python (`python examples/run_one_case.py`, output from this machine,
MuJoCo 4.1.0, shortened):

```
Pendulum period at finite amplitude - period [s]
  Euler        h =  4.00 ms   measured 2.679174358950   analytic 2.679167139745   error 2.69e-06
  Euler        h =  1.00 ms   measured 2.679167590993   analytic 2.679167139745   error 1.68e-07
  Euler        h =  0.25 ms   measured 2.679167167947   analytic 2.679167139745   error 1.05e-08
  RK4          h = 40.00 ms   measured 2.679150127709   analytic 2.679167139745   error 6.35e-06
  RK4          h =  1.00 ms   measured 2.679167139746   analytic 2.679167139745   error 2.73e-13
  fitted slope, Euler: 2.00 +/- 0.00 over 5 points
  fitted slope, RK4: 5.60 +/- 0.50 over 4 points
  fitted slope, RK4 (theta0=0.1): 4.00 +/- 0.00 over 5 points
```

The analytic value is `4 sqrt(J / m g l) K(sin(theta0 / 2))` with the complete elliptic integral
`K`. Euler's order of 2 is derived in the docs. The RK4 slope of 5.6 at this amplitude (2 rad) is
not an order of convergence: the signed error is an `h^4` term and an `h^5` term of opposite sign
that cancel near 5 ms (derivation D14, with a test), which the wide interval flags. At 0.1 rad the
same fit gives the textbook 4.00.

## Practical guidance

Each row is a measurement from this suite (MuJoCo 4.1.0) next to the MuJoCo documentation section
that describes the design choice behind it. Section names are from the
[MuJoCo documentation](https://mujoco.readthedocs.io/en/stable/overview.html) as read on 2026-12-07.

| If you care about | Setting to choose or check | What was measured here | MuJoCo documentation |
|---|---|---|---|
| Energy over long runs of a contact-free, undamped linkage | `RK4` | Double pendulum, 200 s, 1 ms, 12 initial conditions: RK4 keeps the energy to 4e-8. `Euler`, `implicitfast` and `implicit` change it by more than 10% in 11 or 12 of 12, up or down depending on the initial condition | Computation > Numerical integration, "Choosing timestep and integrator": recommends RK4 for energy-conserving systems |
| A general model with damping and contacts | `implicitfast` (MuJoCo's recommendation); expect first-order accuracy | Errors of 0.05% to 1.3% at 1 ms in state, energy and momentum of the smooth cases, halving with the timestep. Stability limits match theory for all 15 combinations | Same section: `implicitfast` is the recommended integrator |
| Rotation of free or ball-jointed bodies under `RK4` | MuJoCo 4.0.0 or later | Order 4.00 under 4.1.0, order 2.00 under 3.17.0 | Changelog, version 4.0.0, item 5 |
| Friction that is the same in every direction | `cone="elliptic"` | Pyramidal: slip at `tan(theta) = mu` along a contact axis and `mu / sqrt(2)` at 45 degrees (29% lower). Elliptic: `mu` in both | Computation > Friction cones: the pyramid's edges lie inside the elliptic cone it approximates |
| Little creep under a static load | elliptic cone, larger `impratio`, smaller `solref` time constant | Creep speed `(1 - d) g sin(theta) tc / (2 impratio)`, matched to 4e-7 | Modeling > Preventing slip, "Slow slippage"; Overview > Softness and slip |
| Contact force or acceleration of a body that is sliding | Fit a slope through every step of a window (0.5 s was used here); do not read single steps or difference two samples | With the default `solref = (0.02, 1)` a body sliding down a 35 degree slope is out of contact for 65% to 90% of steps (23 settings; 29% to 54% with a time constant of 0.1 s), so the normal force comes in bursts. For one contact the model's normal force at 1 m/s is 4.9 times the weight while the contact is active (formula D8, matched to 1e-15). Mean friction is right: least-squares acceleration within 0.6% in all 26 settings, stopping distance within 0.2%; a velocity difference between two samples 0.5 s apart scatters by 0.2% to 8.9% | Computation > Soft contact model > Physical realism and soft contacts |
| A restitution set with direct-format `solref` | Keep at least 6 timesteps inside one contact (`h sqrt(K)` well below 2) | Within 1.7% of the model from 6 steps per contact; at 1 or 2 steps the ball leaves 4.0 or 1.9 times faster than it arrived | Modeling > Solver parameters: `refsafe` enforces `timeconst >= 2 h` for the positive format |
| A timestep sweep with contacts | Keep `solref[0] >= 2 h` at every step of the sweep | `solref = (0.002, 1)` at `h = 2 ms` runs as `(0.004, 1)`: resting depth 4 times the nominal value | Modeling > Solver parameters (`refsafe`) |
| A stack that stays up | Newton solver with enough iterations | Five boxes stand for 10 s up to `h = 20 ms` with Newton; they fall with 1 Newton iteration or 1 to 3 PGS or CG iterations | Overview > Softness and slip: the Newton solver is the more accurate one |

## What it found (MuJoCo 4.1.0)

From `simbreak run` on this machine. The numbers below are printed by
`python scripts/headline.py`, except the double-pendulum energy figures, which are printed by
`python scripts/fig_energy_drift.py`. The write-up is
[docs/NOTE.md](https://github.com/rkparikh77/simbreak/blob/main/docs/NOTE.md) and the full table is
[results/REPORT.md](https://github.com/rkparikh77/simbreak/blob/main/results/REPORT.md).

- **25 of 26 scored cases meet their tolerance at the recommended setting.** Across all 609
  scored settings in the sweep, 346 are within tolerance; the sweep includes coarse steps,
  first-order integrators and starved solvers on purpose.
- **Exact to round-off:** linear momentum (drift exactly 0), momentum through a collision
  (1.2e-15), a projectile under RK4 (4.7e-14). With RK4 at 1 ms: pendulum period 2.7e-13, energy
  over 100 periods 2.3e-12.
- **First order, as documented:** `Euler`, `implicit` and `implicitfast` converge at fitted order
  1.00 (0.99 to 1.01) in state, energy and angular momentum; RK4 at fitted slopes of 3.7 to 5.0: order 4 where a clean
  slope can be read, order 5 for pendulum energy (derived), and slopes between 4 and 5 for the
  double pendulum at 2 s and later that are reported without a claim.
- **Long runs of an undamped double pendulum.** At 1 ms, over 12 initial conditions and 200 s,
  the energy under `Euler` and `implicitfast` (identical here) ends between 0.32 and 2.3 times its
  initial value (up in 5, down in 7); under `implicit` 8 of 12 gain energy until they diverge and the other 4 lose
  14% to 34%. RK4 holds it to 4e-8. The motion is chaotic, so single figures are not reproducible:
  moving one initial angle by 1e-12 changes the `Euler` result at 200 s from 0.25 to anything
  between 0.43 and 1.16. The change belongs to the documented update rule, not to its
  implementation: our own code for that rule gives the same trajectory, and symplectic Euler in
  canonical momenta, a different method, keeps the energy within 1% at the same step. The MuJoCo
  documentation says the same of its own example model, which was rerun here. See
  [docs/POSSIBLE_ISSUES.md](https://github.com/rkparikh77/simbreak/blob/main/docs/POSSIBLE_ISSUES.md).
- **Stability limits match theory** for all 15 integrator and damping combinations (worst 0.5%).
- **Contacts match MuJoCo's documented soft model, not rigid bodies:** resting depth
  `(1 - d) g tc^2` to 2.8e-8, creep `(1 - d) g sin(theta) tc / (2 impratio)` to 4e-7.
- **Settings that move the answer most:** a direct-format contact too stiff for the timestep
  returns a ball at 4.0 times its impact speed; the pyramidal cone lowers friction by 29% at 45
  degrees to the contact axes; a sliding contact chatters (see the guidance table), so the
  predeclared sliding-acceleration test, an end-point velocity difference over 0.5 s, misses its
  1% tolerance by a scatter of 0.2% to 8.9% although the mean friction is right; a stack of five
  boxes stands with the Newton solver and falls with 1 to 3 PGS or CG iterations.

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
simbreak list                              # the 29 cases
simbreak run                               # all cases, 1 to 5 minutes -> results/results.json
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
  round-off floor of 1e-11, reported with the 95% interval of the regression slope and the number
  of points. The runs are deterministic, so the interval measures how straight the line is; a wide
  one means the slope is not a clean order.
- Predictions were committed before the first run:
  [PREDICTIONS.md](https://github.com/rkparikh77/simbreak/blob/main/PREDICTIONS.md) (14 confirmed,
  4 partly refuted, 1 refuted, with every later change listed, including the two order bands
  that were changed after seeing results and the corrections made in review).

### Cases

| Area | Cases |
|---|---|
| Free flight | projectile; linear momentum, angular momentum and energy of a free asymmetric body |
| Rigid-body rotation | intermediate-axis instability growth rate; symmetric-top precession rate |
| Pendulum | period against the elliptic integral; state against the Jacobi solution; energy over 100 periods |
| Double pendulum | state and energy against a reference ODE solve; Lyapunov exponent; agreement horizon |
| Springs | damped frequency and decay rate; largest stable timestep per integrator |
| Friction | slip threshold by cone type and direction; sliding acceleration; creep; normal force while sliding; speed at which a sliding contact is lost; stopping distance; rolling without slipping |
| Normal contact | restitution implied by `solref`; resting penetration; box on four contacts; two-body collision; stack of five boxes |

## Tests

```
pytest -q
```

`110 passed in 41.67s` on this machine (Python 3.12, MuJoCo 4.1.0). The tests assert that each case meets its
tolerance at the recommended setting, that fitted orders are inside their bands, and that each
analytic formula matches an independent calculation. One case, `incline_acceleration`, is
asserted to be *outside* its predeclared tolerance, as a documented consequence of the contact
model. Under Python 3.10 pip installs MuJoCo 3.17.0, where the same suite gives `110 passed, 3 warnings in 41.45s`: the
tests expect one version difference there (RK4 is second-order for a free body's rotation under
3.17.0 and fourth-order from 4.0.0, as the MuJoCo changelog records; see
[docs/POSSIBLE_ISSUES.md](https://github.com/rkparikh77/simbreak/blob/main/docs/POSSIBLE_ISSUES.md)).
Python 3.13 was not run here.

Only macOS on Apple Silicon was run. The CI file runs the suite on Linux, which has not been
exercised yet. The margins that protect it from floating-point differences
are: at the recommended setting the limit is at least 9 times the measured error in every scored
case except four, namely the bounce (1.1% against 2%; a deterministic contact of 32 steps), the
stack (0.24 mm against 1 mm; 0.06 to 0.31 mm across the timesteps tried), the Lyapunov exponent
(3.4% against 25%, interval half-width 8%) and the sliding acceleration, which is asserted to be
outside its tolerance in at least 6 of 12 rows (it is in 12 of 12 under both MuJoCo versions).
Tests on chaotic motion (long-run energy, sliding chatter) assert counts over 12 initial
conditions or bounds a factor 2 or more from the measured value, never one trajectory's figure.

## Limitations

- One engine and, for the reported numbers, one version (MuJoCo 4.1.0) on one machine (macOS,
  Apple Silicon). Only 3.17.0 and 4.1.0 were run; `mujoco>=3.17` is required for that reason.
  Figures for chaotic motion (double-pendulum energy after 200 s, the hop sequence of a sliding
  body) will differ in detail on another platform; the counts and ranges should not.
- The long-run energy result is for one linkage (a double pendulum) and 12 initial conditions. It
  shows that the sign of the energy change is not fixed; it does not rank the integrators.
- The sliding-contact formulas are derived for one contact with the elliptic cone and constant
  impedance. That a box on four contacts, the pyramidal cone, the default `solimp` and `noslip`
  behave alike is measured (8 extra settings), not derived.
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
