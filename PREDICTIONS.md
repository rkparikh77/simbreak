# Predictions

Written 2026-12-07, before any error was measured. Only API smoke checks were run first
(flag names, which frame `qvel` uses for a free joint, how `efc_R` is laid out). This file is not
edited after results exist; outcomes go in a dated "Outcome" section at the end.

Engine: MuJoCo 4.1.0 (pip `mujoco`), CPU, double precision. Simulation only.

Notation: `h` timestep, `T` final time, `g = 9.81`. "Euler family" means MuJoCo's `Euler`,
`implicit` and `implicitfast`. Relative error is `|measured - analytic| / |analytic|`; for a
conserved quantity it is the drift divided by the initial magnitude. A measured order is the
least-squares slope of `log(error)` against `log(h)` over the swept timesteps whose error is above
a round-off floor of `1e-11`. "Recommended setting" is RK4 at `h = 1e-3` for contact-free cases and
`implicitfast`, elliptic cone, `h = 1e-3` for contact cases.

All derivations are in `docs/DERIVATIONS.md`. Each prediction says what would refute it.

## Free flight

**P1 Projectile.** MuJoCo's Euler update is `v+ = v + h a`, `x+ = x + h v+`. Under constant
gravity this gives a height error at time `T` of exactly `g T h / 2` (too low), and no horizontal
error. So for the Euler family the measured height error equals `g T h / 2` to within `1e-9`
relative, and for RK4 the error is below `1e-11` m at every swept `h`.
Refuted if the Euler-family error coefficient differs from `g T / 2` by more than `1e-6` relative,
or RK4 shows an error that scales with `h`.

**P2 Momentum of a free spinning body** (inertias 1, 2, 3; no gravity). Linear momentum drift is
below `1e-12` relative for every integrator and timestep. Angular momentum (world frame) and
kinetic energy are not conserved exactly: their drift converges with order 1 for the Euler family
(band 0.7 to 1.3) and order 4 for RK4 (band 3.5 to 4.5).
Refuted if linear momentum drifts above `1e-10`, or an order falls outside its band.

**P3 Intermediate-axis instability.** Spinning about the middle axis with a small perturbation,
the perturbation grows as `exp(lambda t)` with
`lambda = w2 * sqrt((I2 - I1)(I3 - I2) / (I1 I3))`. Measured growth rate (log-linear fit over the
linear phase) is within 1% at the recommended setting.
Refuted if the error is above 1%.

**P4 Symmetric top.** For `I1 = I2 != I3`, the body-frame angular velocity circles the symmetry
axis at `Omega = w3 (I3 - I1) / I1`. Measured rate within `1e-6` relative at the recommended
setting. Refuted if not.

## Pendulum

**P5 Period.** Period at amplitude `theta0` is `4 sqrt(J / (m g l)) K(sin(theta0 / 2))` with `J`
the inertia about the hinge. At the recommended setting the relative error is below `1e-8` for
amplitudes 0.1, 1, 2 and 3 rad. For the Euler family the period converges with order 2, not 1
(band 1.7 to 2.3), because symplectic Euler is conjugate to a second-order method. The three
Euler-family integrators give the same pendulum trajectory to `1e-9`, because a single hinge has no
velocity-dependent force.
Refuted if the Euler period order is near 1, or the three differ.

**P6 State convergence.** Error in the angle at fixed `T` against the Jacobi-elliptic solution:
order 1 for the Euler family (band 0.7 to 1.3), order 4 for RK4 (band 3.5 to 4.5).

**P7 Energy.** Over 100 periods the Euler-family energy error is a bounded oscillation with
amplitude proportional to `h` (order band 0.7 to 1.3) and no secular drift: the maximum error in
the last 10 periods is within a factor 1.25 of the maximum in the first 10. RK4 loses energy
monotonically, with drift at fixed `T` of order 4 (band 3.5 to 4.5).
Refuted if Euler shows growth beyond the factor, or RK4 gains energy.

**P8 Double pendulum** (moderate energy, `T = 2 s`, reference from `scipy.integrate.solve_ivp` on
the equations derived in the docs, not from a fine MuJoCo run). State error: order 1 for the Euler
family, order 4 for RK4 (same bands). Energy error at fixed `T`: order 1 for the Euler family,
order 4 for RK4. Unlike the single pendulum, the three Euler-family integrators differ from each
other, because Coriolis terms are present. I do not predict the sign of any drift.

## Contact (single point contact unless stated)

The "block" is a sphere on three slide joints, so it cannot rotate and has exactly one contact;
the plane is flat and gravity is tilted by the incline angle. Impedance is constant
(`solimp` with `dmin = dmax = d`) unless stated.

**P9 Slip threshold.** Operational definition: the mean tangential acceleration over
`[0.5 s, 1.0 s]` (velocity difference divided by 0.5 s) crosses `a_c = 1e-3 g`. The analytic value
is the angle solving `g (sin(theta) - mu cos(theta)) = a_c`, just above `arctan(mu)`. With the
elliptic cone the measured threshold is within 0.5% (in `tan(theta)`) for motion along a contact
axis and at 45 degrees to it, and does not move with `impratio` or `solref`. With the pyramidal
cone it is `arctan(mu)` along an axis but `arctan(mu / sqrt(2))` at 45 degrees, because the pyramid
`|f1| + |f2| <= mu fn` is inscribed in the cone.
Refuted if the pyramidal 45-degree threshold is within 5% of `mu`, or the elliptic threshold moves
by more than 0.5% across settings.

**P10 Sliding acceleration.** Above threshold, `a = g (sin(theta) - mu cos(theta))` within 1%
(elliptic, both directions; pyramidal along an axis). For pyramidal at 45 degrees,
`a = g (sin(theta) - mu cos(theta) / sqrt(2))` within 1%.

**P11 Creep below threshold.** Friction is a soft constraint, so the block creeps at constant
velocity. For the elliptic cone with positive-format `solref = (tc, 1)`:
`v = (1 - d) g sin(theta) tc / (2 impratio)`, within 5%. So creep falls as `1 / impratio` and is
proportional to `tc`. For the pyramidal cone I predict creep exists and falls with `impratio`, but
I do not predict its coefficient.
Refuted if elliptic creep is off by more than 5% or does not scale as `1 / impratio`.

**P12 Rolling.** A solid sphere rolling without slipping accelerates at `(5/7) g sin(theta)`; a
thin shell at `(3/5) g sin(theta)`. Within 1% at the recommended setting with `mu = 1`,
`theta = 10 deg`. With `mu = 0.02`, below the no-slip requirement `(2/7) tan(theta)`, the sphere
slides and `a = g (sin(theta) - mu cos(theta))` within 1%.

**P13 Bounce.** With direct-format `solref = (-K, -B)` and constant impedance `d`, the contact is
the oscillator `r'' + B r' + K r = -(1 - d) g` while the force is positive, then free flight. The
restitution from that model (closed form plus one scalar root for the release time) matches the
measurement within 2% when the contact lasts at least 20 steps, and the error grows roughly in
proportion to `h` as the contact gets shorter in steps. Energy lost per bounce is `1 - e^2`.
With positive-format `solref = (tc, zeta)` the effective values are `K = 1 / (tc^2 zeta^2)`,
`B = 2 / tc`, with `tc` raised to `2 h` when it is smaller (`refsafe`), so a timestep sweep that
crosses `tc / 2` changes the physics being simulated, not only its accuracy.
Refuted if restitution is off by more than 2% at 20 or more steps per contact.

**P14 Elastic collision.** Two spheres on a line, `B = 0`. Total momentum drift below `1e-12`
relative for all settings. Post-collision velocities within 1% of the elastic formula when the
contact lasts at least 50 steps.

**P15 Resting penetration.** A sphere at rest penetrates by `(1 - d) g / K` (direct format) or
`(1 - d) g tc^2 zeta^2` (positive format), within `1e-6` relative, for every integrator and
timestep (a fixed point does not depend on `h`), except where `refsafe` raises `tc`, in which case
the formula holds with `tc = 2 h`. With the default `solimp` the depth solves
`r = (1 - d(r)) g dmax^2 tc^2 zeta^2 / d(r)^2`, within `1e-6`. For a box on four contacts the load
is shared but each contact keeps its own regulariser, so the depth is not the single-contact value;
reported, not pass/fail.

**P16 Stack of boxes** (no closed form beyond "a statically stable stack does not move";
reported, not pass/fail). With the Newton solver a stack of 5 stays up for 10 s at `h <= 5 ms`
with lateral drift of the top box below 1 mm. Drift and sag grow with `h` and with fewer solver
iterations, and PGS with few iterations is worse than Newton.

## Springs

**P17 Mass-spring-damper.** At the recommended setting, damped frequency
`sqrt(k/m - (c/2m)^2)` and decay rate `c / 2m` are matched within `1e-6`. For the Euler family the
frequency error is order 2 and the decay-rate error order 1.

**P18 Stability boundary.** Largest stable timestep, measured by bisection on "amplitude grows by
more than 10x in 5000 steps", within 1% of:
- Euler (damping implicit, the default), `implicit`, `implicitfast`:
  `h = (c + sqrt(c^2 + 4 k m)) / k`; with `c = 0` this is `2 / omega`.
- Euler with `eulerdamp` disabled: `h = (-c + sqrt(c^2 + 4 k m)) / k`.
- RK4: the root of `|R(h lambda)| = 1` with `R` the RK4 stability polynomial; `2 sqrt(2) / omega`
  for `c = 0`.
So damping enlarges the stable step when it is integrated implicitly and shrinks it when it is not.
Refuted if a measured boundary is off by more than 1%.

## Chaos (reported, with a consistency check, not a closed form)

**P19 Double pendulum at high energy.** The largest Lyapunov exponent estimated in MuJoCo
(two-trajectory renormalisation, RK4, `h = 1e-3`, 8 initial conditions) is positive and agrees
with the same estimator run on the reference ODE within 25%. The "agreement horizon" (first time
two runs differ by 0.1 rad) between a run at `h` and one at `h / 2` grows by about
`p ln(2) / lambda` each time `h` is halved (`p` the order), so accuracy buys agreement time only
logarithmically. Refuted if the horizon grows faster than twice that rate.

## Analysis plan

- Sweep `h` over `{4, 2, 1, 0.5, 0.25} ms` (case-specific where stated) for all four integrators.
- Deterministic: no random seeds except the 8 initial conditions of P19, drawn with
  `numpy.random.default_rng(0)`; the interval there is a 95% t-interval over initial conditions.
- About 19 predictions are checked, so one or two misses at fixed thresholds would not be
  surprising; every miss is reported in the Outcome section and in `docs/NOTE.md`.
- `discrete` (a fifth integrator in MuJoCo 4.1) is out of scope.

---

## Outcome (2026-12-07)

Everything above this line is as committed before the first run (commit `e650ad7`). Numbers below
are from `results/results.json`, produced by `simbreak run` with MuJoCo 4.1.0, and can be printed
with `python scripts/headline.py`.

Score: 14 confirmed, 4 partly refuted (P7, P8, P13, P17), 1 refuted (P10), out of 19. With 19 predictions checked against
fixed thresholds, the count is a summary, not a statistic.

| # | Prediction | Outcome |
|---|---|---|
| P1 | Euler height error is exactly `g T h / 2`; RK4 exact | **Confirmed.** Euler family at 1 ms: 4.905 mm measured and predicted (agree to 1e-9 relative). RK4 worst error 4.7e-14. |
| P2 | Linear momentum exact; angular momentum and energy order 1 / 4 | **Confirmed.** Linear momentum drift is exactly 0 in every run. Orders 1.00 (Euler family), 4.00 and 4.18 (RK4). |
| P3 | Intermediate-axis growth rate within 1% | **Confirmed.** Error 1.4e-6 (RK4, 1 ms). |
| P4 | Symmetric-top precession within 1e-6 | **Confirmed.** Error 3.2e-13. |
| P5 | Period below 1e-8 at four amplitudes; Euler period order 2; Euler family identical | **Confirmed.** Errors 2.7e-13 to 1.2e-12; Euler order 2.00; the three trajectories agree to 1e-9. |
| P6 | State order 1 / 4 | **Confirmed.** 1.00 and 3.71. |
| P7 | Euler energy bounded, order 1; RK4 loses energy monotonically, order 4 | **Partly refuted.** Euler: confirmed (late/early ratio 1.00, order 1.00). RK4: it loses energy on net, but not monotonically step by step, and the order is 4.96, not 4. Order 5 is the correct theory for the amplitude decay of RK4 on an oscillator (DERIVATIONS D14); my prediction confused it with the phase error. |
| P8 | Double pendulum: state and energy order 1 / 4; the three Euler-family integrators differ | **Partly refuted.** Euler-family orders 0.99 to 1.01: confirmed. RK4 at `T = 2 s`: 4.83 (state) and 4.62 (energy), outside the band 3.5 to 4.5; at `T = 1 s` the state order is 3.82. (The first version of this row concluded that the `T = 2 s` value "reflects a small leading coefficient at that time"; with 1.5 s and 2.5 s added that is not established, see the review addendum. No order above 4 is claimed.) `Euler` and `implicitfast` give *identical* trajectories (I predicted all three would differ); only `implicit` differs. **Not predicted at all:** over 100 s and more the energy changes by tens of percent under all three. (The first version of this row said "down for `Euler`/`implicitfast` and up for `implicit`"; that was one initial condition. Over 12 the sign is not fixed. See the review addendum below and docs/NOTE.md.) |
| P9 | Slip threshold: elliptic `mu` in all directions; pyramidal `mu / sqrt(2)` at 45 degrees | **Confirmed.** Elliptic errors 3e-8 to 8e-4 across variants; pyramidal 45 degrees: tan = 0.35478 against 0.35461. |
| P10 | Sliding acceleration within 1% | **Refuted** for the elliptic cone and for pyramidal along an axis: errors 1% to 9% over a 0.5 s window, with no trend in `h`. Cause: a sliding point contact does not stay on the surface (DERIVATIONS D8), it hops up to 1.6 mm, so a short-window acceleration is noisy. Confirmed only for pyramidal at 45 degrees (0.2%). The time-averaged friction is right: a box launched at 2 m/s stops within 0.2% of `v^2 / (2 mu g)` (case `sliding_stop`, added afterwards). |
| P11 | Elliptic creep `(1 - d) g sin(theta) tc / (2 impratio)` within 5% | **Confirmed**, to 4e-7 or better, including the `1 / impratio` and `tc` scaling. Pyramidal creep also scales as `1 / impratio`; its coefficient is 1.25 times the elliptic one here (not predicted, not derived). |
| P12 | Rolling: 5/7, 3/5, and sliding when `mu` is too small | **Confirmed.** Errors 0.10%, 0.15%, 0.008%. The 0.1% does not change with `h`; it is consistent with the contact point sitting about half the penetration depth inside the sphere, which shortens the rolling radius. |
| P13 | Restitution within 2% at 20 or more steps per contact; error roughly proportional to `h` | **Partly refuted.** Within 2% wherever the contact lasts 6 or more steps (worst 1.7%). But the error is not proportional to `h`: it scatters between 0.4% and 1.4% with no clean trend (fitted order 0.3). With an undamped contact the ball rebounds 1.3% *faster* than it arrived at 32 steps per contact. When the contact lasts 1 or 2 steps (`K = 1e6` at 4 and 2 ms) the ball leaves 4.0 and 1.9 times faster than it arrived. |
| P14 | Collision: momentum to 1e-12; velocity within 1% | **Confirmed.** Momentum drift at most 1.2e-15; velocity error 0.06% at 1 ms. |
| P15 | Resting depth within 1e-6, independent of integrator and `h`, following `refsafe` | **Confirmed.** Worst error 2.8e-8. With `solref = (0.002, 1)` at `h = 2 ms` the depth is 4 times the unclamped formula, as predicted. The box on four contacts sinks 0.2500 times as far as the single-contact value. |
| P16 | Stack of 5 stands with Newton; worse with fewer iterations and with PGS | **Confirmed.** Newton: no collapse up to `h = 20 ms`, drift at most 0.31 mm. Collapses: Newton with 1 iteration (2.9 s), PGS with 1 or 3 (0.9 s, 4.8 s), CG with 1 or 3 (3.3 s, 0.7 s). PGS with 10 iterations drifts 23 mm. |
| P17 | Spring frequency and decay within 1e-6; Euler frequency order 2, decay order 1 | **Partly refuted.** Values confirmed (7e-11, 3e-10). Euler decay order 1.00: confirmed. Euler frequency order is 0.99, not 2, when the damper is present; it is 2.00 only with `c = 0`. The one-step map predicts this (D14), and MuJoCo matches that map to 3e-7. |
| P18 | Stability boundaries within 1% | **Confirmed**, all 15. Worst error 0.50%, for the undamped Euler-family cases, where the measurement itself is biased by that amount (D14). |
| P19 | Lyapunov exponent within 25% of the reference; horizon grows at most about `p ln 2 / lambda` per halving | **Confirmed** for RK4: 1.40 against 1.45 (paired ratio 0.97, 95% interval half-width 0.08 over 8 initial conditions). Horizon gain per halving: 0.28 s (Euler), 1.5 s (RK4), against 0.48 s and 1.9 s. For `Euler` and `implicitfast` at 1 ms the exponent is 19% low (ratio 0.81, half-width 0.13); these runs also change energy, the likely but untested cause. With `implicit` the simulation diverges. Those are not part of the prediction but are reported. |

### Changes made after seeing results

These are departures from the analysis plan above. None changes a prediction's verdict in my
favour without being listed here.

- **RK4 timesteps.** At the planned steps (4 ms and below) RK4 was at round-off in most cases, so
  no order could be fitted. RK4 is now also run at 40, 20, 10, 5 and 2.5 ms.
- **RK4 order band widened from 3.5-4.5 to 3.5-5.7** in the code and tests. Order 4 is a lower
  bound. Under the original band `pendulum_period` (5.60), `pendulum_energy` (4.96),
  `double_pendulum_state` (4.83) and `double_pendulum_energy` (4.62) would be out of band, all on
  the fast side. Order 5 for the energy is derived for a linear oscillator (D14). The period order
  of 5.60 at amplitude 2 rad is not explained by a derivation: at amplitude 0.1 rad the same fit
  gives 4.00 (variant `theta0=0.1` in the report), so the slope at 2 rad is a property of that
  amplitude and step range, not a clean asymptotic order.
- **A reference implementation of the documented first-order updates was added**
  (`DoublePendulum.first_order_step`) to decide whether the energy drifts under P8 belong to the
  methods or to the implementation. They belong to the methods.
- **Euler-family band for `spring_frequency` changed from 2 to 1** (P17).
- **Cases added:** `sliding_normal_force` and `sliding_stop`, to pin down the cause of the P10
  failure; variants `T = 1 s` (double pendulum) and `c = 0` (spring) to separate explanations.
- **Lyapunov run length** set to 100 s per initial condition (not specified beforehand) to keep
  the test suite short. A first run at 200 s gave the same RK4 ratio (0.97, half-width 0.07);
  set `T_LYAP = 200.0` in `src/simbreak/cases/chaos.py` to repeat it.
- **Sampling.** Drift maxima are taken over samples every 4 ms of simulated time, not every step.
- **Stability criterion.** A first version also flagged large velocities, which biased the
  undamped Euler boundary by 2%; it was removed to match the definition stated in P18.
- **Test for `incline_acceleration`.** It fails its predeclared 1% tolerance. The tolerance was
  not relaxed; the test asserts that at least half of the 12 rows of its main sweep fail, as a
  known departure.
- **Variant added:** an RK4 sweep of the pendulum period at amplitude 0.1 rad.

### Review addendum (2026-12-07, independent review)

Nothing above the Outcome line was edited. Two Outcome rows (P8, P19) carry a correction marked in
place. The review reran everything under MuJoCo 4.1.0 and 3.17.0 and changed the following.

**The two order bands that were changed after seeing results, original and changed values.**

| Band | Predeclared (this file, P2, P6 to P8, P17) | First results | After the first results | After review | Reason |
|---|---|---|---|---|---|
| RK4, all order-scored cases | 3.5 to 4.5 | out of band on the fast side: `pendulum_period` 5.60, `pendulum_energy` 4.96, `double_pendulum_state` 4.83, `double_pendulum_energy` 4.62 | 3.5 to 5.7 | 3.5 to 5.5, and `pendulum_period` at 2 rad is no longer order-scored for RK4 | Order 4 is a lower bound. Energy-like quantities converge at order 5 (derived for a linear oscillator, D14). The upper limit 5.7 had been set just above the largest observed slope (5.60), and that slope is not an order (below), so it should not set a band |
| Euler family, `spring_frequency` | 1.7 to 2.3 (order 2) | 0.99 | 0.7 to 1.3 (order 1) | unchanged | The prediction was wrong: with a damper the one-step map is first-order in frequency (D14); order 2 holds only for `c = 0` (2.00 measured) |

Under the predeclared bands the score would be: four RK4 slopes and three Euler-family
`spring_frequency` slopes out of band. They are reported as such in the P7, P8 and P17 rows.

**Was any tolerance tuned to pass?** Every error tolerance stated in the predictions above is
unchanged in the code (P1 to P5, P9 to P19; checked one by one). One is looser in the code than
in the text: P1 says the RK4 projectile error is below 1e-11 m and the code scores 1e-10 relative
(9e-11 m); the measured 4.3e-14 m meets the stated value. Six tolerances are not stated in the
predictions and first appear in the code commit (`9533333`), which was made after the first
results, so the git history cannot show that they predate them: `free_angular_momentum` and
`free_kinetic_energy` (1e-9), `pendulum_state`, `pendulum_energy`, `double_pendulum_state` and
`double_pendulum_energy` (1e-8). None is binding: the measured errors are 200 to 4000 times
smaller. The tolerances of the two cases added afterwards (`sliding_normal_force` 1e-6,
`sliding_stop` 2%) are post hoc by construction and are labelled so. The one case outside its
tolerance (`incline_acceleration`, P10) kept its predeclared 1%.

**Corrections to the first version.**

- *Double-pendulum energy.* The first version reported one initial condition as typical ("`Euler`
  loses 75% in 200 s, `implicit` diverges at 133 s"). The motion is chaotic: a change of 1e-12 in
  one initial angle moves the `Euler` figure from 0.25 to between 0.43 and 1.16. Over 12 initial
  conditions each first-order integrator gains energy in some runs and loses it in others. The
  claim is now a count and a range (docs/NOTE.md 3.2), the test asserts counts with margin, and
  the figure shows all 12.
- *RK4 period slope of 5.60.* Explained: an `h^4` phase term and an `h^5` amplitude-decay term of
  opposite sign cancel near 5 ms (D14, with a test). It is not an order.
- *Sliding acceleration (P10).* The verdict stands (refuted for the predeclared measure). Added:
  the cause is not specific to one contact or one cone (8 new settings), the least-squares
  acceleration is within 0.6% in all 26 settings, and D8 now derives the sliding speed above which
  contact is lost (new report-only case `sliding_contact_loss`).
- *RK4 slopes of the double pendulum at 2 s (4.83, 4.62).* The first version attributed them to "a
  small leading coefficient at that time". With end times of 1.5 s and 2.5 s added the slopes are
  4.24 and 4.79, so that explanation is not established. They are now reported without a claim.

**Added in review:** fitted orders carry a 95% regression interval and the number of points;
cases and variants as listed above; `DoublePendulum.symplectic_euler_step` as a control;
`scripts/doc_pendulum_check.py`.
