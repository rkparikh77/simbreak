# Possible issues

Observations that looked, at first sight, like more than a documented design choice. Nothing here
has been reported upstream, and nothing here is claimed to be a bug. Each item has a minimal
reproduction that needs only `mujoco` and `numpy`.

MuJoCo 4.1.0 (pip), macOS on Apple Silicon, CPU. Simulation only.

## 1. The `implicit` integrator adds energy to an undamped double pendulum until it diverges

**What was run.** A planar double pendulum with frictionless hinges, no actuators, no contacts,
no joint limits, released from rest. Total mechanical energy as reported by MuJoCo itself
(`mjData.energy`), relative to the hanging rest state.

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

**What it shows.**

- With `implicit` at `h = 1 ms` the energy rises and the simulation becomes invalid after about
  130 s (moderate swing) or 50 s (high energy). At `h = 0.25 ms` the energy is up 41% to 45% after
  200 s and still rising.
- With `Euler` and `implicitfast`, which give identical numbers for this model, the energy falls:
  to a quarter of its initial value after 200 s at `h = 1 ms`.
- `RK4` keeps the energy to the three digits printed.

**Why it might be expected.** All three first-order integrators have an energy error of order
`h` per unit time on a system with velocity-dependent (Coriolis and centrifugal) forces, and
nothing fixes its sign. The suite measures first-order convergence of the energy error for all
three (case `double_pendulum_energy`), so the method is behaving as a first-order method. A
first-order scheme that linearises the velocity dependence is not guaranteed to be dissipative.

**Why it is listed anyway.**

- The direction matters in practice. A drift down looks like mild numerical damping; a drift up
  ends in divergence, on a passive system with no stiff forces, at a timestep that is otherwise
  comfortable (the fastest small-oscillation period of this model is about 0.74 s, 740 steps).
- It is the opposite of what the documentation describes for its own example. The section
  Computation > Choosing timestep and integrator says that a multi-link pendulum example diverges
  quickly under `Euler` or `implicitfast` and that `implicit` loses energy on it. On the model
  here the signs are the other way round. The documentation's statement is about a different
  model, which was not run here, so this is a contrast, not a contradiction.
- The same section recommends `implicit` over `implicitfast` precisely for multi-link pendula.

**What was not checked.** Whether the sign depends on the mass distribution or the joint layout;
other versions of MuJoCo on this model; the documentation's own example model; the `discrete`
integrator.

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

**Reading.** The behaviour in 4.1.0 is the expected one, so if this was a defect it is no longer
present in the current release. It is recorded because anyone comparing results across the two
versions, or pinned to Python 3.10, will see a difference of six orders of magnitude in this
quantity.

**What was not checked.** Versions between 3.17.0 and 4.1.0, the changelog, and ball joints.

## Looked at and judged not to be issues

- **A sliding contact lifts off and hops.** Cause derived in `docs/DERIVATIONS.md` D8 and matched
  by the engine to round-off. It follows from the convex contact model, whose violation of
  complementarity is described in the documentation (Computation > Soft contact model > Physical
  realism and soft contacts). The documentation calls the effect numerically small; for a single
  point contact with `solref = (0.02, 1)` the normal force at 1 m/s of sliding is 4.9 times the
  weight. Reproduce: `simbreak run sliding_normal_force incline_acceleration`.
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
