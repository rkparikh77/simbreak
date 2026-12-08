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
