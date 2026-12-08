# How closely does MuJoCo match closed-form mechanics, and which settings matter?

Technical note for simbreak 0.1.0. MuJoCo 4.1.0 (pip), CPU, double precision, macOS on Apple
Silicon, 2026-12-07. **Simulation only**: nothing here was compared with a physical experiment.

## 1. Question

A simulator is trusted for different things by different users: energy by one, friction by
another, stacking by a third. This note asks, for 29 small test cases with a known answer, how
close MuJoCo comes, how the error depends on the timestep `h` and on the integrator (`Euler`,
`implicit`, `implicitfast`, `RK4`), and which settings move the answer most, so that a user can
pick settings for the quantity they care about (section 3.5). It is a characterisation. Where
MuJoCo departs from rigid-body mechanics on purpose (soft contacts, a convex friction model,
semi-implicit integration), the comparison is with the model MuJoCo documents, the documentation
section is cited, and the note says what rigid-body mechanics would give. Nothing that contradicts
the documentation was found in MuJoCo 4.1.0.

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
`solimp`, solver, iterations, `noslip`, one contact or four): 631 rows in all.

Reproduce everything below from a clone of the repository (the package is not on PyPI at the
time of writing):

```
pip install -e ".[test]"              # if imports fail afterwards, prefix commands with PYTHONPATH=src
simbreak run                          # 2 to 5 minutes; writes results/results.json
simbreak report                       # writes results/REPORT.md and results/plots/
python scripts/headline.py            # numbers taken from results.json (sections 3.1 to 3.4)
python scripts/fig_energy_drift.py    # Figure 1 and the energy-drift numbers in section 3.2
python scripts/repro_rk4_free_body.py # the version comparison in section 5
python scripts/doc_pendulum_check.py pendulum.xml   # the documentation's own example, section 3.2
pytest -q                             # two numbers below are test assertions and are marked so
```

All runs are deterministic: the same command gives the same numbers on this machine, so single
values carry no sampling interval. Three results depend on chaotic motion and are reported over
several initial conditions instead of one: the Lyapunov estimate (8 initial conditions, seed 0,
95% t-interval over those), the long-run energy of the double pendulum (12 initial conditions,
seed 1, reported as counts and ranges) and the sliding contact (26 settings, reported as ranges).
For those, the individual figures are sensitive to round-off and will differ on another platform.

A fitted order is the least-squares slope of log(error) against log(`h`) over the points above a
round-off floor of 1e-11, and is reported as slope +/- the 95% t-interval of that regression with
the number of points. Because the runs are deterministic the interval is not a sampling error; it
measures how straight the line is, and a wide one flags a slope that is not a clean order.

## 3. Results

At the recommended setting 25 of the 26 scored cases meet their predeclared tolerance (3 more are
report-only). Over all swept settings 346 of 609 scored rows are within tolerance; the sweep
includes coarse steps, first-order integrators and starved solvers on purpose. The full table is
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

`Euler`, `implicit` and `implicitfast` converge at fitted order 1.00 (0.99 to 1.01, intervals
+/- 0.01 or less, except the spring decay rate at +/- 0.09) in every state-like quantity: pendulum
angle, double-pendulum angle and energy, angular momentum and rotational energy of a free body,
damped frequency and decay rate of a spring. At `h = 1 ms` the errors are 0.05% to 1.3%. This is
what the documentation states for these single-step methods (Computation > Numerical integration).

RK4 slopes over the swept steps, with intervals:

| Quantity | Fitted slope | Points | Reading |
|---|---|---|---|
| Free-body angular momentum; top precession; spring frequency | 4.00, 4.00, 4.04 (+/- 0.01 or less) | 5 to 8 | order 4 |
| Pendulum period, 0.1 rad | 4.00 +/- 0.00 | 5 | order 4 |
| Pendulum angle at 5 s | 3.71 +/- 0.18 | 7 | step-to-step slopes rise 3.05, 3.69, 3.87, 3.92, 3.95, 3.96: order 4 in the limit |
| Double-pendulum angle at 1 s and 1.5 s | 3.82 +/- 0.11, 4.24 +/- 0.14 | 8, 5 | at 1 s the step-to-step slopes rise to 3.98: order 4 in the limit |
| Spring decay rate | 3.71 +/- 0.27 | 9 | noisy (step-to-step 1.8 to 4.6); the measurement, not the method |
| Free-body rotational energy | 4.18 +/- 1.20 | 3 | too few points above round-off to call |
| Pendulum energy over 100 periods | 4.96 +/- 0.01 | 7 | order 5, as derived for amplitude decay (D14) |
| Double-pendulum angle at 2 s and 2.5 s; energy at 2 s | 4.83 +/- 0.20, 4.79 +/- 0.08; 4.62 +/- 0.21 | 8, 5; 8 | between 4 and 5 and dependent on the end time. Not explained, and no order above 4 is claimed: the error of a fourth-order method is `c4 h^4 + c5 h^5 + ...`, and these slopes say only that the `h^5` term is not negligible over the swept steps. The energy slope falls towards 4 at the smallest steps (4.5, then 4.3); the angle at 2 s keeps a slope of 5.0 down to 0.25 ms |
| Pendulum period, 2 rad | 5.60 +/- 0.50 | 4 | not an order: an `h^4` and an `h^5` term of opposite sign cancel near 5 ms (D14) |

So RK4 is at least fourth order in every quantity, and exactly fourth wherever a clean asymptotic
slope can be read. Of the larger numbers, two have a derivation or a tested explanation (pendulum
energy, pendulum period at 2 rad) and one group does not (double pendulum at 2 s and later). The
signed errors behind these readings are printed by `python scripts/headline.py`.

Two things are better than first order for the Euler family, and both follow from its being the
leapfrog scheme in disguise (D5): the period of a pendulum released from rest converges at order
2.00 (error 1.7e-7 at 1 ms), and the pendulum's energy error stays bounded, with the same
amplitude in the last 10 of 100 periods as in the first 10.

That protection disappears as soon as there are velocity-dependent forces.

![Energy of a double pendulum by integrator](fig_energy_drift.png)

*Figure 1. Energy of an undamped double pendulum for 12 initial conditions at `h = 1 ms`
(`python scripts/fig_energy_drift.py`).*

Over 200 s at `h = 1 ms`, for 12 initial conditions (joint angles uniform in +/- 1.5 rad, released
from rest, seed 1), the energy as a multiple of its initial value ends at:

| Integrator | `h` | Range at 200 s | Median | Up / down | Changed by more than 10% | Diverged |
|---|---|---|---|---|---|---|
| `Euler` = `implicitfast` | 1 ms | 0.32 to 2.34 | 0.88 | 5 / 7 | 11 of 12 | 0 |
| `implicit` | 1 ms | 0.66 to 0.86 in the 4 that do not diverge | diverged | 8 / 4 | 12 of 12 | 8 |
| `Euler` = `implicitfast` | 0.25 ms | 0.55 to 1.17 | 0.92 | 6 / 6 | 7 of 12 | 0 |
| `implicit` | 0.25 ms | 0.88 to 2.68 | 1.43 | 8 / 4 | 8 of 12 | 0 |
| `RK4` | 1 ms, 0.25 ms | within 4e-8, 5e-11 of 1 | | | 0 | 0 |

"Diverged" means the energy passed 1000 times its initial value or became non-finite at some time
before 200 s (MuJoCo's automatic reset is disabled in these runs).

Three things follow. First, the long-run energy change of the first-order integrators is large
and its sign is not fixed: each of them gains energy for some initial conditions and loses it for
others. Second, single figures mean little. The motion is chaotic, and moving one initial angle by
1e-12 changes the `Euler` energy at 200 s from 0.25 to 1.12, 0.47, 1.16, 0.43 or 0.43 (five
perturbations); under `implicit` five of those six runs diverge and one ends at 5.9. The first version of
this note reported the unperturbed run ("`Euler` loses 75%", "`implicit` gains energy and diverges") as if
the directions were properties of the integrators; they are one draw. Third, a smaller step shrinks the changes roughly
in proportion, as first order predicts, but does not remove them.

Is this MuJoCo or the method? The method. MuJoCo's Euler is semi-implicit in the generalised
velocity, as its documentation states (Computation > Numerical integration: `v+ = v + h a`,
`q+ = q + h v+`). Our own implementation of that rule on the derived equations follows MuJoCo's
trajectory to 1e-10 over 5000 steps for `Euler` and for `implicit` (a test assertion) and shows
the same spread of energies over the 12 initial conditions (0.32 to 2.34). The model has no joint
damping, armature, friction loss, limits or contacts, and the energy computed here from positions
and velocities agrees with MuJoCo's own `mjData.energy` (both are test assertions on the compiled
model).
Symplectic Euler proper, which is semi-implicit in the canonical momentum `p = M(q) v` and is not a
MuJoCo integrator, keeps the energy of the same 12 runs within 0.2% at 200 s (within 0.9% at any
time in a 60 s test) at the same `h` (D6). The two rules coincide when the mass matrix is constant,
which is why a single pendulum is protected and a double pendulum is not.

The MuJoCo documentation makes the matching statement about its own example: `pendulum.xml`
diverges quickly under `Euler` or `implicitfast`, conserves energy well under `RK4`, and under
`implicit` loses energy instead of diverging (Choosing timestep and integrator). We
reran that model and found exactly that under both versions. On the double pendulum here
`implicit` gains energy until it diverges in 8 of 12 runs and loses 14% to 34% in the other 4, so its dissipation on the documentation's example should
not be read as a general property; the documentation does not claim that it is.

The consequence for a chaotic system is in the last two cases. The largest Lyapunov exponent of
the double pendulum, estimated in MuJoCo with RK4, is 1.40 per second against 1.45 from the
reference equations (paired ratio 0.97, 95% interval half-width 0.08, 8 initial conditions). With
`Euler` or `implicitfast` at 1 ms it is 0.81 of the reference (half-width 0.13); these runs also
change energy, which is the likely cause, but that was not isolated. With `implicit` the runs
diverge. Two RK4 runs at `h` and `h / 2` agree to 0.1 rad for 14 s at 1 ms, and each further
halving of `h` buys about 1.5 s; for Euler the figures are 2.3 s and 0.28 s. "Agreement" between
simulators of a chaotic system can therefore mean statistics (which RK4 reproduces) but not
trajectories beyond a horizon that grows only logarithmically with accuracy.

### 3.3 Stability boundaries

The largest stable timestep of a mass-spring-damper matches the derived limits (D14) in all 15
combinations, to between 1e-5 and 0.5%. Two facts are worth knowing. Joint damping *raises* the
stable step of `Euler` (0.200 s undamped, 0.324 s at `c = 10`) because MuJoCo integrates it
implicitly, and *lowers* it (to 0.124 s) when the `eulerdamp` flag is disabled. And `implicit` and
`implicitfast` have exactly the Euler limit for a spring: they are implicit in velocity only.

### 3.4 Which settings move the answer most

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
4. **A sliding contact chatters.** Friction rows have a reference acceleration that tries to stop
   the sliding within the `solref` time constant; on the friction cone the only way to more
   friction is more normal force. For one contact (elliptic cone, constant impedance) D8 derives:
   friction proportional to speed below `v1 = mu g tc / 2` (0.049 m/s for the default
   `solref = (0.02, 1)`, `mu = 0.5`), a normal force above the weight beyond `v1`, and no steady
   contact at all beyond `v2 = g (1 - d + mu^2) tc / (2 mu)` (0.069 m/s; both speeds are for
   constant impedance `d = 0.9`). At 1 m/s the model's normal force at the resting depth is 47.8 N
   on a body that weighs 9.81 N (matched to 1e-15); this is the force while the contact is active,
   not a time average. Measured: a block dragged at a fixed
   speed never leaves the surface at 0.5 and 0.9 times `v2` and is out of contact for 13%, 37% and
   80% of steps at 1.5 and 3 times `v2` and at 1 m/s. On a 35 degree incline, across 26 settings,
   the body is out of contact for 29% to 97% of steps (65% to 90% in the 23 settings with the
   default `solref`) and hops by up to 1.6 mm.

   This is not specific to the test body or the cone:

   | Body, cone, setting (35 degree incline, `h = 1 ms`) | Steps without contact | End-point error | Least-squares error |
   |---|---|---|---|
   | one contact, elliptic | 86% | 4.6% | 0.10% |
   | one contact, pyramidal | 87% | 7.8% | 0.26% |
   | one contact, pyramidal, default `solimp` | 86% | 1.6% | 0.22% |
   | one contact, elliptic, `noslip` 10 iterations | 86% | 4.6% | 0.10% |
   | one contact, elliptic, `solref = (0.1, 1)` | 54% | 0.4% | 0.02% |
   | box on four contacts, elliptic | 65% | 2.8% | 0.11% |
   | box, pyramidal, default `solimp` (MuJoCo's default cone, `solref` and `solimp`; friction 0.5, not the default 1) | 66% | 4.1% | 0.13% |
   | box, pyramidal, `noslip` 10 iterations | 67% | 4.8% | 0.10% |
   | box, elliptic, `solref = (0.1, 1)` | 29% | 0.7% | 0.02% |

   "End-point error" is the predeclared measure, the velocity difference between 0.5 s and 1.0 s
   against `g (sin(theta) - mu cos(theta))`; "least-squares error" is the slope of a line through
   every step in the same window. The mean friction is right: the least-squares slope is within
   0.6% in all 26 settings, and a box launched at 2 m/s stops within 0.2% of `v^2 / (2 mu g)`. The
   end-point measure catches the bursts: it scatters between 0.2% and 8.9% with no trend in `h`,
   which is why this is the one case outside its tolerance at the recommended setting. A longer
   time constant reduces the chatter (and `v1`, `v2` grow in proportion to it); `noslip`
   iterations give identical numbers. So the departure is in the time structure of the contact force of a
   sliding body under the default `solref`, not in its average, and it comes from the documented
   convex contact model, in which complementarity can be violated, so that normal force and normal
   velocity can both be positive (Computation > Soft contact model > Physical realism and soft
   contacts). That section calls these effects "numerically small"; for
   sliding faster than a few centimetres per second with the default time constant the
   instantaneous effect is not small, although its time average is.
   `simbreak run sliding_normal_force sliding_contact_loss incline_acceleration sliding_stop`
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

### 3.5 Practical guidance

| If you care about | Choose or check | Section |
|---|---|---|
| Energy over long runs of a contact-free, undamped linkage | `RK4`, as the documentation advises | 3.2 |
| A general model with damping and contacts | `implicitfast` (the documented recommendation); first-order accurate | 3.2, 3.3 |
| Free or ball-jointed bodies under `RK4` | MuJoCo 4.0.0 or later | 5 |
| Direction-independent friction | elliptic cone | 3.4 item 3 |
| Little creep under static load | elliptic cone, larger `impratio`, smaller time constant | 3.4 item 5 |
| Force or acceleration of a sliding body | fit a slope through every step of a window (0.5 s here); do not read single steps or difference two samples | 3.4 item 4 |
| Restitution from a direct-format `solref` | at least 6 timesteps per contact | 3.4 item 1 |
| A timestep sweep with contacts | keep `solref[0] >= 2 h` throughout | 3.4 item 6 |
| Stacks | Newton solver, enough iterations | 3.4 item 2 |

The same table with the measurements and the documentation sections is in the
[README](https://github.com/rkparikh77/simbreak/blob/main/README.md).

## 4. Predictions

Of 19 predictions written before running, 14 were confirmed, 4 partly refuted and 1 refuted. The
refuted one (sliding acceleration within 1%) led to finding 4 above. The partly refuted ones were
my errors about numerical analysis, not surprises about MuJoCo: RK4's energy error is order 5,
not 4; the Euler frequency error is first order once there is damping; `Euler` and `implicitfast`
coincide on a double pendulum; and restitution error is not proportional to `h`. After the
results, two order bands were changed in the code and cases and variants were added. The two
bands: the RK4 band, predeclared as 3.5 to 4.5, is now 3.5 to 5.5 (energy-like quantities converge
at order 5), and the Euler-family band for the damped spring frequency, predeclared around 2, is
now around 1 (the prediction was wrong, D14). Under the predeclared bands four fitted slopes would
be out of band on the RK4 side and three on the spring side; PREDICTIONS.md gives each with its
original and changed band and the reason. Every error tolerance stated in the predictions is
unchanged in the code. Six tolerances were not stated there and first appear in a commit made
after the first results; none is binding (measured errors are 200 to 4000 times smaller). An independent
review then corrected two statements of the first version: the double-pendulum energy figures
(one run was reported as typical) and the unexplained RK4 period slope; see the review addendum in
PREDICTIONS.md.

## 5. Limitations

- One engine and one machine (macOS, Apple Silicon). Linux was not run. Results that depend on
  chaotic motion are given as counts and ranges for that reason. The numbers are for MuJoCo 4.1.0.
  The full sweep was also run under 3.17.0: of 631 rows, the within/outside verdict differs in 7,
  all of them the RK4 rows of `free_angular_momentum` described next. The test suite was also run
  under Python 3.10, where pip installs MuJoCo 3.17.0: every verdict is the same except one. Under
  3.17.0, RK4 conserves the angular momentum of a free body at order 2.00 instead of 4.00 (drift
  2.1e-7 instead of 2.2e-13 at 1 ms). The MuJoCo changelog for version 4.0.0 (item 5) records the
  change: RK4 "is now fourth-order accurate for the orientations of ball and free joints".
  (POSSIBLE_ISSUES.md, item 2, gives the entry.)
  `python scripts/repro_rk4_free_body.py`
- The friction and soft-contact formulas are for a single point contact with constant impedance.
  Real models have many contacts and the default, depth-dependent impedance; the resting depth
  was checked with the default `solimp`, and the sliding chatter was measured (not derived) for a
  box on four contacts, the pyramidal cone and the default `solimp`.
- The long-run energy result is one linkage and 12 initial conditions. It shows the sign of the
  change is not fixed; it does not rank the first-order integrators against each other.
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
- Not that `implicit`, `Euler` or `implicitfast` are unsafe in general, or that MuJoCo departs from
  what it documents. The first-order schemes, as documented, do not conserve the energy of one
  undamped linkage over hundreds of seconds, and the documentation says to use RK4 for such
  systems. Models with joint damping, which is most robot models, were not tested for this.
- Not that sliding friction is inaccurate. Its time average is right to 0.6% or better; the
  contact force of a sliding body arrives in bursts, which a rigid model would not give.
- Not that these numbers transfer to other engines, to other MuJoCo versions, or to physical
  systems. Nothing here was validated against hardware.
- Not that RK4 is the right default. It costs four evaluations per step and gives no benefit in
  contact, where the errors above are set by the contact model.
