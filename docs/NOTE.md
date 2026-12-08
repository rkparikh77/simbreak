# Where, and how fast, does MuJoCo stop agreeing with closed-form mechanics?

Technical note for simbreak 0.1.0. MuJoCo 4.1.0 (pip), CPU, double precision, macOS on Apple
Silicon, 2026-12-07. **Simulation only**: nothing here was compared with a physical experiment.

## 1. Question

A simulator is trusted for different things by different users: energy by one, friction by
another, stacking by a third. This note asks, for 28 small test cases with a known answer, how
close MuJoCo comes, how the error depends on the timestep `h` and on the integrator (`Euler`,
`implicit`, `implicitfast`, `RK4`), and which settings move the answer most. It is a
characterisation. Where MuJoCo departs from rigid-body mechanics on purpose (soft contacts, a
convex friction model), the comparison is with the model MuJoCo documents, and the note says what
rigid-body mechanics would give.

## 2. Method

Each case is a small MJCF model, an analytic value derived step by step in
[DERIVATIONS.md](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md), a measured
quantity, and a relative error `|measured - analytic| / |analytic|`. Every analytic formula has its
own test against an independent calculation (quadrature, an ODE solver, a small optimisation, an
eigenvalue computation), so a disagreement with MuJoCo cannot be a slip in the algebra going
unnoticed. Conserved quantities are computed from positions and velocities, not read from the
engine. Two cases have no closed form: the double pendulum's state (reference: an adaptive ODE
solve of the derived equations at tolerance 1e-13) and its Lyapunov exponent (reference: the same
estimator on those equations).

Predictions, tolerances and order bands were committed in
[PREDICTIONS.md](https://github.com/rkparikh77/simbreak/blob/main/PREDICTIONS.md) before the first
run; its Outcome section scores them and lists every change made afterwards.

"Recommended setting" means RK4 at `h = 1 ms` for contact-free cases and `implicitfast` with the
elliptic cone at `h = 1 ms` for contact cases. The sweep covers `h` from 0.25 to 4 ms for all
integrators, plus 2.5 to 40 ms for RK4, and contact variants (cone type, `impratio`, `solref`,
`solimp`, solver, iterations): 603 rows in all.

Reproduce everything below from a clone of the repository (the package is not on PyPI at the
time of writing):

```
pip install -e ".[test]"              # if imports fail afterwards, prefix commands with PYTHONPATH=src
simbreak run                          # 4 to 5 minutes; writes results/results.json
simbreak report                       # writes results/REPORT.md and results/plots/
python scripts/headline.py            # numbers taken from results.json (sections 3.1 to 3.4)
python scripts/fig_energy_drift.py    # Figure 1 and the energy-drift numbers in section 3.2
python scripts/repro_rk4_free_body.py # the version comparison in section 5
pytest -q                             # two numbers below are test assertions and are marked so
```

All runs but one are deterministic, so they carry no sampling interval: the same command gives
the same numbers on this machine. The exception is the Lyapunov estimate, which is averaged over
8 initial conditions (seed 0) and reported with a 95% t-interval over those.

## 3. Results

At the recommended setting 25 of the 26 scored cases meet their predeclared tolerance (2 more are
report-only). Over all swept settings 337 of 586 scored rows pass. The full table is
[results/REPORT.md](https://github.com/rkparikh77/simbreak/blob/main/results/REPORT.md).

### 3.1 What holds to machine precision

| Quantity | Setting | Error |
|---|---|---|
| Linear momentum of a free body | every integrator, every `h` | exactly 0 |
| Total momentum through a two-body collision | every integrator, every `h` | at most 1.2e-15 |
| Projectile height after 1 s | RK4, every `h` up to 40 ms | at most 4.7e-14 |
| Projectile height deficit, Euler family | `h = 1 ms` | 4.905 mm, equal to `g T h / 2` to 1e-9 |
| Normal force of MuJoCo's contact model on a sliding block | any integrator | 1.3e-15 |
| Three Euler-family integrators on a single pendulum | `h = 1 ms`, 5 s | same trajectory to 1e-9 (test assertion) |

With RK4 at 1 ms the smooth cases are at or near round-off: pendulum period 2.7e-13, pendulum
energy over 100 periods 2.3e-12, symmetric-top precession 3.2e-13, angular momentum of an
asymmetric free body 2.2e-13, double-pendulum angle after 2 s 1.7e-11.

The soft-contact fixed points are exact in a different sense: they match MuJoCo's *documented
model*, not rigid-body physics. A resting sphere penetrates by `(1 - d) g tc^2` to 2.8e-8, for
every integrator and timestep; a stuck block creeps at `(1 - d) g sin(theta) tc / (2 impratio)` to
4e-7. A rigid contact would give zero for both. These are design choices (MuJoCo documentation,
Overview > Softness and slip; Modeling > Solver parameters).

### 3.2 What holds only to first order

`Euler`, `implicit` and `implicitfast` converge at measured order 1.00 (range 0.99 to 1.01) in
every state-like quantity: pendulum angle, double-pendulum angle and energy, angular momentum and
rotational energy of a free body, damped frequency and decay rate of a spring. At `h = 1 ms` the
errors are 0.05% to 1.3%. RK4 converges at order 3.7 to 4.2 in most quantities. It is faster in
pendulum energy (4.96; order 5 is what D14 derives for a linear oscillator), in the
double-pendulum cases at `T = 2 s` (4.6 and 4.8; 3.8 at `T = 1 s`), and in the pendulum period at
amplitude 2 rad (5.60). The last is not explained: at amplitude 0.1 rad the period order is 3.99.

Two things are better than first order for the Euler family, and both follow from its being the
leapfrog scheme in disguise (D5): the period of a pendulum released from rest converges at order
2.00 (error 1.7e-7 at 1 ms), and the pendulum's energy error stays bounded, with the same
amplitude in the last 10 of 100 periods as in the first 10.

That protection disappears as soon as there are velocity-dependent forces.

![Energy of a double pendulum by integrator](fig_energy_drift.png)

*Figure 1. Energy of an undamped double pendulum (`python scripts/fig_energy_drift.py`).*

On an undamped double pendulum at `h = 1 ms`, `Euler` and `implicitfast` (identical here) have
lost 31% of the energy after 50 s and 75% after 200 s. `implicit` gains energy and the simulation
diverges at about 133 s. At `h = 0.25 ms` the same drifts are slower (down 23%, up 41% at 200 s)
but have not gone away. RK4 holds the energy to within 1e-6 over 80 s (a test assertion). The
first-order convergence in `h` is exactly as expected; what is easy to miss is that the error
accumulates in time and that its sign differs between integrators. This is a property of the
methods, not of MuJoCo's implementation of them: our own implementation of the update rules that
the documentation states (Computation > Numerical integration, eq. 3 and 6), applied to the
derived equations, gives the same trajectory to 1e-10 over 5000 steps (a test assertion) and the
same drift. A stand-alone reproduction is in
[POSSIBLE_ISSUES.md](https://github.com/rkparikh77/simbreak/blob/main/docs/POSSIBLE_ISSUES.md).

The consequence for a chaotic system is in the last two cases. The largest Lyapunov exponent of
the double pendulum, estimated in MuJoCo with RK4, is 1.40 per second against 1.45 from the
reference equations (paired ratio 0.97, 95% interval half-width 0.08, 8 initial conditions). With
`Euler` or `implicitfast` at 1 ms it is 0.81 of the reference (half-width 0.13), because the
trajectory has drifted to lower energy; with `implicit` the run diverges. Two RK4 runs at `h` and
`h / 2` agree to 0.1 rad for 14 s at 1 ms, and each further halving of `h` buys about 1.5 s; for
Euler the figures are 2.3 s and 0.28 s. "Agreement" between simulators of a chaotic system can
therefore mean statistics (which RK4 reproduces) but not trajectories beyond a horizon that grows
only logarithmically with accuracy.

### 3.3 Stability boundaries

The largest stable timestep of a mass-spring-damper matches the derived limits (D14) in all 15
combinations, to between 1e-5 and 0.5%. Two facts are worth knowing. Joint damping *raises* the
stable step of `Euler` (0.200 s undamped, 0.324 s at `c = 10`) because MuJoCo integrates it
implicitly, and *lowers* it (to 0.124 s) when the `eulerdamp` flag is disabled. And `implicit` and
`implicitfast` have exactly the Euler limit for a spring: they are implicit in velocity only.

### 3.4 Which settings cause the largest departures

In decreasing order of size:

1. **A contact that is too stiff for the timestep creates energy.** With direct-format
   `solref = (-1e6, -200)` a bouncing ball leaves the floor at 4.0 times its impact speed at
   `h = 4 ms` and 1.9 times at 2 ms (the contact lasts 1 or 2 steps). At 6 or more steps per
   contact the restitution is within 1.7% of the model's prediction (D11). The positive `solref`
   format is protected by `refsafe`; the direct format is not. `simbreak run bounce`
2. **Too few solver iterations.** A stack of five boxes stands for 10 s with the Newton solver at
   every timestep tried up to 20 ms, drifting at most 0.31 mm. With one Newton iteration it falls
   at 2.9 s; with one or three PGS or CG iterations it falls within 5 s; PGS with 10 iterations
   drifts 23 mm. `simbreak run stack`
3. **The pyramidal cone is direction-dependent.** Along a contact-frame axis a block slips at
   `tan(theta) = mu`; at 45 degrees to the axes it slips at `mu / sqrt(2)`: measured 0.3548
   against 0.3546 for `mu = 0.5`, a 29% reduction in friction. The elliptic cone gives 0.5011 in
   both directions, the expected value for the 0.001 g threshold. `simbreak run incline_threshold`
4. **Sliding raises the normal force.** For one point contact sliding at 1 m/s with
   `solref = (0.02, 1)`, the contact model's normal force is 47.8 N on a body that weighs 9.81 N
   (formula in D8, matched to 1e-15). The body is thrown clear of the surface and slides in hops
   of up to 1.6 mm, so its acceleration over a 0.5 s window is off by 1% to 9% and does not improve
   with smaller `h`. This is the one case that fails its tolerance at the recommended setting.
   Averaged over a whole slide the friction is right: a box launched at 2 m/s stops within 0.2%
   of `v^2 / (2 mu g)`. The coupling is a documented property of the convex contact model
   (Computation > Soft contact model > Physical realism and soft contacts); the size of it for a
   single stiff contact may surprise. `simbreak run sliding_normal_force incline_acceleration sliding_stop`
5. **Creep below the friction threshold.** 1.7 mm/s on a 10 degree slope with default-like
   parameters; `impratio = 100` reduces it a hundredfold, exactly as the formula says. With the
   pyramidal cone the creep is 1.25 times larger here. `simbreak run incline_creep`
6. **`refsafe` changes the model, not just the accuracy.** `solref = (0.002, 1)` at `h = 2 ms` is
   silently run as `(0.004, 1)`: the resting depth is 4 times the nominal formula. A timestep
   sweep that crosses `tc = 2h` compares two different contacts. `simbreak run rest_penetration`
7. **Soft contact has a geometric footprint.** A rolling sphere accelerates 0.10% slower than
   `(5/7) g sin(theta)` at every timestep, consistent with the contact point lying about half
   the penetration depth inside the sphere. A box on four contacts sinks exactly a quarter as far
   as a sphere of the same mass on one. `simbreak run rolling rest_box`

## 4. Predictions

Of 19 predictions written before running, 14 were confirmed, 4 partly refuted and 1 refuted. The
refuted one (sliding acceleration within 1%) led to finding 4 above. The partly refuted ones were
my errors about numerical analysis, not surprises about MuJoCo: RK4's energy error is order 5,
not 4; the Euler frequency error is first order once there is damping; `Euler` and `implicitfast`
coincide on a double pendulum; and restitution error is not proportional to `h`. After the
results, two order bands were changed in the code (RK4 upper bound, Euler spring frequency), and
cases and variants were added; PREDICTIONS.md lists each change.

## 5. Limitations

- One engine and one machine. The numbers are for MuJoCo 4.1.0. The test suite was also run
  under Python 3.10, where pip installs MuJoCo 3.17.0: every verdict is the same except one. Under
  3.17.0, RK4 conserves the angular momentum of a free body at order 2.00 instead of 4.00 (drift
  2.1e-7 instead of 2.2e-13 at 1 ms). The MuJoCo 4.0.0 changelog records this as a fix.
  `python scripts/repro_rk4_free_body.py`
- The friction and soft-contact formulas are for a single point contact with constant impedance.
  Real models have many contacts and the default, depth-dependent impedance; only the resting
  depth was checked with the default `solimp`.
- "Analytic" for contact cases is MuJoCo's own documented model. Passing those cases shows the
  engine implements what it documents, not that the model describes any material.
- The tolerances are choices. Changing them changes the pass counts, not the measured errors.
- No noslip solver, no `discrete` integrator, no joint limits, tendons, actuators, equality
  constraints, meshes, multi-body articulated contact, GPU or MJX.
- The stack test uses one geometry and one stagger; the collapse times are single runs and
  should be read as "falls" or "stands".
- The chaos comparison uses 8 initial conditions and 100 s each; the interval reflects variation
  across initial conditions only.

## 6. What a reader should not conclude

- Not that MuJoCo is inaccurate. At sensible settings every smooth case is at round-off with RK4,
  and every contact case matches the documented model.
- Not that `implicit` is unsafe in general, or that MuJoCo implements it wrongly. The scheme, as
  documented, gains energy on one undamped model. Models with joint damping, which is most robot
  models, were not tested for this.
- Not that sliding friction is wrong. Its time average is right to 0.2%; its instantaneous normal
  force is not what a rigid model would give.
- Not that these numbers transfer to other engines, to other MuJoCo versions, or to physical
  systems. Nothing here was validated against hardware.
- Not that RK4 is the right default. It costs four evaluations per step and gives no benefit in
  contact, where the errors above are set by the contact model.
