# Possible issues

Observations that looked, at first sight, like more than a documented design choice, and what
became of each when it was isolated. Nothing here has been reported upstream, and nothing here
needs to be. **After isolation, none of them is a defect in MuJoCo 4.1.0**: one is a property of a
documented method that the documentation itself describes, one was changed in 4.0.0 and is in the
changelog, and the rest are documented behaviour. They are kept because each cost time to explain
and each has a short reproduction that needs only `mujoco` and `numpy`.

MuJoCo 4.1.0 and 3.17.0 (pip), macOS on Apple Silicon, CPU. Simulation only.

## 1. First-order integrators do not conserve the energy of an undamped double pendulum, and the sign of the change is not fixed

**Status: a property of the documented methods, described by the documentation for its own
example. Not an implementation issue.**

**What was run.** A planar double pendulum with frictionless hinges, no actuators, no contacts,
no joint limits, no joint damping, armature or friction loss, released from rest. Total mechanical
energy as reported by MuJoCo itself (`mjData.energy`), relative to the hanging rest state.

**Reproduce.**

```
python scripts/repro_implicit_energy.py
```

**Output on this machine** (energy as a multiple of its initial value; "reset" means MuJoCo
detected an invalid acceleration and reset the state):

```
initial joint angles (1.0, 0.5) rad, at rest (moderate swing)
integrator    h [ms]   t=20 s   40      60      80      100     120     140     160     180     200
Euler          1.00    0.953   0.783   0.591   0.436   0.341   0.291   0.267   0.256   0.251    0.25
Euler          0.25     1.02    1.03    1.05    1.01   0.978   0.939   0.925   0.897   0.841   0.771
implicitfast   1.00    0.953   0.783   0.591   0.436   0.341   0.291   0.267   0.256   0.251    0.25
implicitfast   0.25     1.02    1.03    1.05    1.01   0.978   0.939   0.925   0.897   0.841   0.771
implicit       1.00     0.94   0.895    1.14    1.33    1.59     2.3   reset
implicit       0.25    0.985    1.03    1.04    1.02    1.04     1.1    1.19    1.22    1.31    1.41
RK4            1.00        1       1       1       1       1       1       1       1       1       1
RK4            0.25        1       1       1       1       1       1       1       1       1       1

initial joint angles (2.637, -0.367) rad, at rest (high energy (chaotic))
integrator    h [ms]   t=20 s   40      60      80      100     120     140     160     180     200
Euler          1.00    0.852   0.704   0.422   0.342   0.265   0.275    0.29    0.31   0.296   0.202
Euler          0.25     0.95   0.938    0.88   0.845   0.838   0.806   0.766   0.719   0.694   0.636
implicitfast   1.00    0.852   0.704   0.422   0.342   0.265   0.275    0.29    0.31   0.296   0.202
implicitfast   0.25     0.95   0.938    0.88   0.845   0.838   0.806   0.766   0.719   0.694   0.636
implicit       1.00     1.02    1.13   reset
implicit       0.25    0.999    1.01    1.08    1.11    1.19    1.24    1.28    1.41     1.4    1.45
RK4            1.00        1       1       1       1       1       1       1       1       1       1
RK4            0.25        1       1       1       1       1       1       1       1       1       1
```

**What these two runs show, and what they do not.** In both, `implicit` at `h = 1 ms` gains
energy until the simulation becomes invalid, and `Euler` and `implicitfast` (identical for this
model) lose it. `RK4` keeps the energy to the three digits printed. But these are two
trajectories of a chaotic system, and neither the sign nor the size is a property of the
integrators. `python scripts/fig_energy_drift.py` runs 12 initial conditions:

```
h = 1 ms, Euler        t = 200 s: range 0.32 to 2.34, median 0.88, up 5, down 7, beyond 10%: 11, diverged 0 (of 12)
h = 1 ms, implicit     t = 200 s: range 0.66 to 0.862, median inf, up 8, down 4, beyond 10%: 12, diverged 8 (of 12)
h = 1 ms, RK4: largest |E/E0 - 1| over 200 s = 4.2e-08
round-off sensitivity, h = 1 ms, initial joint angles (1 + eps, 0.5), E/E0 at 200 s
   Euler     eps = 0, 1e-12, -1e-12, 2e-12, 3e-12, -3e-12: 0.25 1.12 0.467 1.16 0.432 0.429
   implicit  eps = 0, 1e-12, -1e-12, 2e-12, 3e-12, -3e-12: inf inf inf inf 5.89 inf
without the simulator, h = 1 ms, E/E0 at 200 s for the same 12 initial conditions
   velocity-form semi-implicit Euler (the documented update): range 0.32 to 2.34, median 0.88, up 6, down 6, beyond 10%: 11, diverged 0 (of 12)
   symplectic Euler in canonical momenta:                    largest |E/E0 - 1| at 200 s = 0.002
```

("inf" marks a run whose energy passed 1000 times its initial value or became non-finite.) So
each first-order integrator gains energy from some starting points and loses it from others,
and the first run in the table above (0.25 after 200 s) moves to anything between 0.43 and 1.16
when one initial angle is changed by 1e-12.

**Isolation.** The documentation gives the update rules (Computation > Numerical integration):
semi-implicit Euler, `v+ = v + h a`, `q+ = q + h v+`, and the implicit-in-velocity update
`v+ = v + h (M + h D)^-1 M a`, with `D` the velocity derivative of the forces, here of the Coriolis
and centrifugal terms. Both were implemented independently on the equations of motion derived in
`docs/DERIVATIONS.md` D6 (`DoublePendulum.first_order_step`). MuJoCo's trajectory matches them to
1e-10 over 5000 steps (test `test_mujoco_matches_documented_first_order_updates`), and the
independent implementation shows the same range of energies. So MuJoCo computes exactly what it
documents. The cause is that semi-implicit Euler in *velocities* is not the symplectic Euler of
geometric integration, which is semi-implicit in *momenta*; the two agree only when the mass
matrix is constant. The momentum form keeps the energy of the same 12 runs within 0.2% (last line
above; derivation in D6). It is not offered as something MuJoCo should do: the velocity form is
explicit and works with constraints, and the documentation directs users who need energy
conservation to RK4.

**What the documentation says.** Computation > Numerical integration, "Choosing timestep and
integrator", recommends RK4 for systems that conserve energy or nearly do, and says of its example
model `pendulum.xml` that it diverges quickly under `Euler` or `implicitfast`, conserves energy
well under `RK4`, and under `implicit` "doesn't diverge but rather loses energy". We reran that
example
(`python scripts/doc_pendulum_check.py pendulum.xml`, after downloading the file from the MuJoCo
repository):

```
mujoco 4.1.0 - total energy [J] of the documentation's pendulum.xml (starts at 0)
Euler        h = 2 ms, t = 10 ... 60 s: diverged  diverged  diverged  diverged  diverged  diverged
implicitfast h = 2 ms, t = 10 ... 60 s: diverged  diverged  diverged  diverged  diverged  diverged
implicit     h = 2 ms, t = 10 ... 60 s: -0.953  -1.098  -1.120  -1.109  -1.108  -1.148
RK4          h = 2 ms, t = 10 ... 60 s: -0.000  -0.000  -0.000  -0.000  -0.000  -0.000
```

The documentation is right about its example. The only thing this suite adds is that the
directions are not general: on the double pendulum here `Euler` loses energy in about half the
runs, and `implicit` gains it in 8 of 12. A user should not rely on any first-order integrator to
be the dissipative one on an undamped linkage.

**What was not checked.** Other linkages; models with joint damping (most robot models), where
the question may not arise; the `discrete` integrator. The same behaviour appears under MuJoCo
3.17.0.

## 2. Under MuJoCo 3.17.0, RK4 is second-order for the rotation of a free body

**What was run.** A free rigid body with principal inertias (1, 2, 3), no gravity, spinning with
body-frame angular velocity (1, 2, 0.5) rad/s. Drift of the world-frame angular momentum over 5 s
under RK4.

**Reproduce**, under each MuJoCo version:

```
python scripts/repro_rk4_free_body.py
```

**Output on this machine.**

```
mujoco 3.17.0                                              mujoco 4.1.0
h =  40.0 ms   max relative drift ...: 3.291e-04           h =  40.0 ms   ...: 5.778e-07
h =  20.0 ms   max relative drift ...: 8.227e-05           h =  20.0 ms   ...: 3.610e-08
h =  10.0 ms   max relative drift ...: 2.057e-05           h =  10.0 ms   ...: 2.256e-09
h =   5.0 ms   max relative drift ...: 5.142e-06           h =   5.0 ms   ...: 1.410e-10
h =   2.5 ms   max relative drift ...: 1.285e-06           h =   2.5 ms   ...: 8.812e-12
fitted order: 2.00                                         fitted order: 4.00
```

**What it shows.** With MuJoCo 3.17.0 (the release pip installs on Python 3.10, which MuJoCo 4
does not support) the error falls by 4 per halving of `h`; with 4.1.0 it falls by 16, as a
fourth-order method should. At `h = 1 ms` the drift is 2.1e-7 against 2.2e-13. Every other test
in the suite gives the same verdict under both versions, including RK4 on hinge joints, where
3.17.0 is fourth-order.

**Status: changed upstream in 4.0.0 and recorded in the changelog.** The entry, under "Version
4.0.0 (November 6, 2026)", item 5
([doc/changelog.rst](https://github.com/google-deepmind/mujoco/blob/main/doc/changelog.rst), read
on 2026-12-07), says that the `RK4` integrator "is now fourth-order accurate for the orientations
of ball and free joints". It goes on to explain that the angular velocities of the Runge-Kutta
stages were previously combined without the Runge-Kutta-Munthe-Kaas correction, so that
orientations converged at second order, and that the change alters the simulation of models with
ball or free joints under `RK4`.
The suite found the difference without knowing about that entry, which is some evidence that the
order tests do their job. It is recorded because anyone pinned to Python 3.10, or comparing
results across the two versions, will see a difference of six orders of magnitude in this
quantity.

**What was not checked.** Ball joints; versions other than 3.17.0 and 4.1.0.

## 3. Smaller items, all documented behaviour

- **A sliding contact chatters.** Cause derived in `docs/DERIVATIONS.md` D8 for one contact and
  matched by the engine to round-off: above a sliding speed of `g (1 - d + mu^2) tc / (2 mu)`
  (0.069 m/s for the default `solref`, `mu = 0.5` and constant impedance `d = 0.9`) no steady
  contact exists, and the body hops.
  Measured to be the same for a box on four contacts, either cone, the default `solimp`, and with
  `noslip` iterations (docs/NOTE.md, 3.4). The mean friction force is right to 0.6% or better.
  It follows from the convex contact model, whose violation of complementarity is described in
  the documentation (Computation > Soft contact model > Physical realism and soft contacts, which
  says that normal force and normal velocity can both be positive). The documentation calls these
  effects "numerically small"; for a single point contact with `solref = (0.02, 1)`
  the normal force at 1 m/s of sliding is 4.9 times the weight for the step in which the contact
  is active, and averages to the weight. Reproduce:
  `simbreak run sliding_normal_force sliding_contact_loss incline_acceleration`.
- **A very stiff direct-format `solref` returns the ball faster than it arrived.** With
  `solref = (-1e6, -200)` the contact lasts 1 or 2 steps at `h = 4` or `2 ms` and the rebound speed
  is 4.0 or 1.9 times the impact speed. This is the explicit stability limit of a spring
  (`h * sqrt(K) > 2`). The `refsafe` protection exists for this reason and applies to the
  positive format only, as the documentation says (Modeling > Solver parameters). Reproduce:
  `simbreak run bounce`.
- **Changing `body_inertia` after compilation had no effect** until `mj_setConst` was called.
  This is documented (Programming > Simulation > mjModel changes lists it as safe with
  `mj_setConst`). It cost one wrong result during development (the thin-shell rolling case), so it
  is recorded here for anyone who randomises inertias.
