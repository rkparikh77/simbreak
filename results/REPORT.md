# simbreak conformance report

Engine: mujoco 4.1.0. simbreak 0.1.0, Python 3.12.0, 2026-12-07. Simulation only.

Relative error is `|measured - analytic| / |analytic|`; when the analytic value is 0 the measured value is already a normalised drift. "Analytic" for a contact case is the prediction of MuJoCo's documented soft-contact model, and the quantity column says what rigid-body physics would give. "Result" says whether the error is within the case's tolerance; outside does not mean MuJoCo departs from its documentation.

## Summary at the recommended setting

| Case | Quantity | Setting | Measured | Analytic | Error | Tolerance | Result |
|---|---|---|---|---|---|---|---|
| [projectile](#projectile) | height z(T) of a thrown, spinning body [m] | RK4, h = 1 ms | -0.905 | -0.905 | 2.441e-14 | 1e-10 | within |
| [free_linear_momentum](#free_linear_momentum) | max drift of |p| over 5 s, relative | RK4, h = 1 ms | 0 | 0 | 0.000e+00 | 1e-12 | within |
| [free_angular_momentum](#free_angular_momentum) | max drift of L (world frame) over 5 s, relative | RK4, h = 1 ms | 2.24221374e-13 | 0 | 2.242e-13 | 1e-09 | within |
| [free_kinetic_energy](#free_kinetic_energy) | max drift of rotational kinetic energy over 5 s, relative | RK4, h = 1 ms | 9.83828403e-15 | 0 | 9.838e-15 | 1e-09 | within |
| [intermediate_axis](#intermediate_axis) | exponential growth rate of the perturbation [1/s] | RK4, h = 1 ms | 1.15469894 | 1.15470054 | 1.385e-06 | 0.01 | within |
| [symmetric_top](#symmetric_top) | body-frame precession rate [rad/s] | RK4, h = 1 ms | 2.5 | 2.5 | 3.249e-13 | 1e-06 | within |
| [pendulum_period](#pendulum_period) | period [s] | RK4, h = 1 ms | 2.67916714 | 2.67916714 | 2.732e-13 | 1e-08 | within |
| [pendulum_state](#pendulum_state) | angle at T = 5 s [rad] | RK4, h = 1 ms | 1.4146423 | 1.4146423 | 4.185e-12 | 1e-08 | within |
| [pendulum_energy](#pendulum_energy) | max |E - E0| over 100 periods, relative to the swing energy | RK4, h = 1 ms | 2.25196479e-12 | 0 | 2.252e-12 | 1e-08 | within |
| [double_pendulum_state](#double_pendulum_state) | angle of link 1 at T = 2 s [rad]; reference is a tight-tolerance ODE solve | RK4, h = 1 ms | 0.704751836 | 0.704751836 | 1.673e-11 | 1e-08 | within |
| [double_pendulum_energy](#double_pendulum_energy) | (E(T) - E0) at T = 2 s, relative to the energy above the rest state | RK4, h = 1 ms | -4.40902182e-11 | 0 | 4.409e-11 | 1e-08 | within |
| [spring_frequency](#spring_frequency) | damped frequency [rad/s] | RK4, h = 1 ms | 9.94987437 | 9.94987437 | 7.378e-11 | 1e-06 | within |
| [spring_decay](#spring_decay) | decay rate [1/s] | RK4, h = 1 ms | 1 | 1 | 3.064e-10 | 1e-06 | within |
| [spring_stability](#spring_stability) | largest timestep without 10x growth in 5000 steps [s] | RK4, c=0 | 0.282861974 | 0.282842712 | 6.810e-05 | 0.01 | within |
| [incline_threshold](#incline_threshold) | tan of the angle at which the block starts to accelerate (expected mu = 0.5) | implicitfast, h = 1 ms, elliptic | 0.501118551 | 0.501118535 | 3.214e-08 | 0.005 | within |
| [incline_acceleration](#incline_acceleration) | acceleration at 35 degrees [m/s^2] | implicitfast, h = 1 ms, elliptic | 1.682971 | 1.60884406 | 4.607e-02 | 0.01 | outside |
| [incline_creep](#incline_creep) | steady creep speed at 10 degrees [m/s]; rigid Coulomb friction would give 0 | implicitfast, h = 1 ms, elliptic | 0.00170348836 | 0.00170348862 | 1.521e-07 | 0.05 | within |
| [sliding_normal_force](#sliding_normal_force) | normal force on a 1 kg block sliding on a level plane at its resting depth [N]; rigid Coulomb friction would give the weight, 9.81 N | implicitfast, h = 1 ms, 1 m/s | 47.848 | 47.848 | 1.188e-15 | 1e-06 | within |
| [sliding_contact_loss](#sliding_contact_loss) | fraction of steps without contact when dragged over a level plane at a fixed speed; D8 predicts 0 below 0.069 m/s and more than 0 above | implicitfast, h = 1 ms, 1 m/s | 0.798 | n/a | n/a | n/a | report only |
| [sliding_stop](#sliding_stop) | distance a box launched at 2 m/s slides before stopping, mu = 0.5 [m] | implicitfast, h = 1 ms, elliptic | 0.40696309 | 0.407747197 | 1.923e-03 | 0.02 | within |
| [rolling](#rolling) | acceleration at 10 degrees [m/s^2] | implicitfast, h = 1 ms, elliptic | 1.21551317 | 1.21677759 | 1.039e-03 | 0.01 | within |
| [bounce](#bounce) | rebound speed / impact speed | implicitfast, h = 1 ms, K=1e4, zeta=0.1 | 0.736180264 | 0.728032704 | 1.119e-02 | 0.02 | within |
| [rest_penetration](#rest_penetration) | depth of a resting sphere [m]; a rigid contact would give 0 | implicitfast, h = 1 ms, solref=(0.02, 1) | 0.000392400011 | 0.0003924 | 2.700e-08 | 1e-06 | within |
| [rest_box](#rest_box) | depth of a resting box [m] | implicitfast, h = 1 ms, elliptic | 9.80999973e-05 | n/a | n/a | n/a | report only |
| [collision_velocity](#collision_velocity) | velocity of the struck body [m/s] | implicitfast, h = 1 ms, elliptic | 0.500301259 | 0.5 | 6.025e-04 | 0.01 | within |
| [collision_momentum](#collision_momentum) | max drift of total momentum, relative | implicitfast, h = 1 ms, elliptic | 2.22044605e-16 | 0 | 2.220e-16 | 1e-12 | within |
| [stack](#stack) | max sideways drift of the top box [m] (inf = collapsed); a static stack gives 0 | implicitfast, h = 2 ms, Newton | 0.000237124178 | 0 | 2.371e-04 | 0.001 | within |
| [chaos_lyapunov](#chaos_lyapunov) | mean exponent over 8 initial conditions [1/s]; reference is the same estimator on the derived equations of motion, not a closed form | RK4, h = 1 ms | 1.40191464 | 1.45105705 | 3.387e-02 | 0.25 | within |
| [chaos_horizon](#chaos_horizon) | first time the runs at h and h/2 differ by 0.1 rad [s] | RK4, h = 1 ms | 13.984 | n/a | n/a | n/a | report only |

Across every swept setting: 346 of 609 scored rows are within tolerance, 263 are outside. The sweep includes coarse timesteps, first-order integrators and starved solvers on purpose: a row outside tolerance shows where a setting stops meeting a tolerance that was chosen for the recommended setting. It is not a defect report.

## Measured convergence orders

Slope of log(error) against log(timestep), from points above the round-off floor 1e-11. The +/- is the 95% t-interval of the regression slope over the points used: the runs are deterministic, so it measures how straight the line is, not sampling noise. A wide interval means the slope is not a clean asymptotic order over the swept steps.

| Case | Variant | Integrator | Measured order | +/- | Points | Theory | Band | In band |
|---|---|---|---|---|---|---|---|---|
| projectile |  | Euler | 1.00 | 0.00 | 5 |  |  |  |
| projectile |  | implicit | 1.00 | 0.00 | 5 |  |  |  |
| projectile |  | implicitfast | 1.00 | 0.00 | 5 |  |  |  |
| projectile |  | RK4 | n/a | n/a | 0 |  |  |  |
| free_linear_momentum |  | Euler | n/a | n/a | 0 |  |  |  |
| free_linear_momentum |  | implicit | n/a | n/a | 0 |  |  |  |
| free_linear_momentum |  | implicitfast | n/a | n/a | 0 |  |  |  |
| free_linear_momentum |  | RK4 | n/a | n/a | 0 |  |  |  |
| free_angular_momentum |  | Euler | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| free_angular_momentum |  | implicit | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| free_angular_momentum |  | implicitfast | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| free_angular_momentum |  | RK4 | 4.00 | 0.00 | 5 | 4 | 3.5 to 5.5 | yes |
| free_kinetic_energy |  | Euler | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| free_kinetic_energy |  | implicit | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| free_kinetic_energy |  | implicitfast | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| free_kinetic_energy |  | RK4 | 4.18 | 1.20 | 3 | 4 | 3.5 to 5.5 | yes |
| intermediate_axis |  | Euler | 1.00 | 0.00 | 3 |  |  |  |
| intermediate_axis |  | implicit | 1.00 | 0.00 | 3 |  |  |  |
| intermediate_axis |  | implicitfast | 1.00 | 0.00 | 3 |  |  |  |
| intermediate_axis |  | RK4 | -0.01 | 0.03 | 3 |  |  |  |
| symmetric_top |  | Euler | 2.00 | 0.00 | 5 |  |  |  |
| symmetric_top |  | implicit | 2.00 | 0.00 | 5 |  |  |  |
| symmetric_top |  | implicitfast | 2.00 | 0.00 | 5 |  |  |  |
| symmetric_top |  | RK4 | 4.00 | 0.00 | 6 |  |  |  |
| pendulum_period |  | Euler | 2.00 | 0.00 | 5 | 2 | 1.7 to 2.3 | yes |
| pendulum_period |  | implicit | 2.00 | 0.00 | 5 | 2 | 1.7 to 2.3 | yes |
| pendulum_period |  | implicitfast | 2.00 | 0.00 | 5 | 2 | 1.7 to 2.3 | yes |
| pendulum_period |  | RK4 | 5.60 | 0.50 | 4 |  |  |  |
| pendulum_period | theta0=0.1 | RK4 | 4.00 | 0.00 | 5 |  |  |  |
| pendulum_state |  | Euler | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| pendulum_state |  | implicit | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| pendulum_state |  | implicitfast | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| pendulum_state |  | RK4 | 3.71 | 0.18 | 7 | 4 | 3.5 to 5.5 | yes |
| pendulum_energy |  | Euler | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| pendulum_energy |  | implicit | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| pendulum_energy |  | implicitfast | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| pendulum_energy |  | RK4 | 4.96 | 0.01 | 7 | 4 | 3.5 to 5.5 | yes |
| double_pendulum_state |  | Euler | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| double_pendulum_state |  | implicit | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| double_pendulum_state |  | implicitfast | 1.00 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| double_pendulum_state |  | RK4 | 4.83 | 0.20 | 8 | 4 | 3.5 to 5.5 | yes |
| double_pendulum_state | T = 1 s | Euler | 1.00 | 0.00 | 5 |  |  |  |
| double_pendulum_state | T = 1 s | implicit | 0.99 | 0.00 | 5 |  |  |  |
| double_pendulum_state | T = 1 s | implicitfast | 1.00 | 0.00 | 5 |  |  |  |
| double_pendulum_state | T = 1 s | RK4 | 3.82 | 0.11 | 8 |  |  |  |
| double_pendulum_state | T = 1.5 s | RK4 | 4.24 | 0.14 | 5 |  |  |  |
| double_pendulum_state | T = 2.5 s | RK4 | 4.79 | 0.08 | 5 |  |  |  |
| double_pendulum_energy |  | Euler | 1.01 | 0.01 | 5 | 1 | 0.7 to 1.3 | yes |
| double_pendulum_energy |  | implicit | 0.99 | 0.00 | 5 | 1 | 0.7 to 1.3 | yes |
| double_pendulum_energy |  | implicitfast | 1.01 | 0.01 | 5 | 1 | 0.7 to 1.3 | yes |
| double_pendulum_energy |  | RK4 | 4.62 | 0.21 | 8 | 4 | 3.5 to 5.5 | yes |
| spring_frequency |  | Euler | 0.99 | 0.01 | 5 | 1 | 0.7 to 1.3 | yes |
| spring_frequency |  | implicit | 0.99 | 0.01 | 5 | 1 | 0.7 to 1.3 | yes |
| spring_frequency |  | implicitfast | 0.99 | 0.01 | 5 | 1 | 0.7 to 1.3 | yes |
| spring_frequency |  | RK4 | 4.04 | 0.01 | 8 | 4 | 3.5 to 5.5 | yes |
| spring_frequency | c=0 (undamped) | Euler | 2.00 | 0.00 | 5 |  |  |  |
| spring_frequency | c=0 (undamped) | implicit | 2.00 | 0.00 | 5 |  |  |  |
| spring_frequency | c=0 (undamped) | implicitfast | 2.00 | 0.00 | 5 |  |  |  |
| spring_frequency | c=0 (undamped) | RK4 | 3.99 | 0.01 | 8 |  |  |  |
| spring_decay |  | Euler | 1.00 | 0.09 | 5 | 1 | 0.7 to 1.3 | yes |
| spring_decay |  | implicit | 1.00 | 0.09 | 5 | 1 | 0.7 to 1.3 | yes |
| spring_decay |  | implicitfast | 1.00 | 0.09 | 5 | 1 | 0.7 to 1.3 | yes |
| spring_decay |  | RK4 | 3.71 | 0.27 | 9 | 4 | 3.5 to 5.5 | yes |
| incline_threshold | elliptic | Euler | -0.00 | 0.00 | 3 |  |  |  |
| incline_threshold | elliptic | implicit | -0.00 | 0.00 | 3 |  |  |  |
| incline_threshold | elliptic | implicitfast | -0.00 | 0.00 | 3 |  |  |  |
| incline_threshold | elliptic | RK4 | -0.00 | 0.00 | 3 |  |  |  |
| incline_acceleration | elliptic | Euler | -0.47 | 6.03 | 3 |  |  |  |
| incline_acceleration | elliptic | implicit | -0.47 | 6.03 | 3 |  |  |  |
| incline_acceleration | elliptic | implicitfast | -0.47 | 6.03 | 3 |  |  |  |
| incline_acceleration | elliptic | RK4 | 0.29 | 5.87 | 3 |  |  |  |
| incline_creep | elliptic | Euler | 0.65 | 15.15 | 3 |  |  |  |
| incline_creep | elliptic | implicit | -0.55 | 4.61 | 3 |  |  |  |
| incline_creep | elliptic | implicitfast | -0.55 | 4.61 | 3 |  |  |  |
| incline_creep | elliptic | RK4 | -0.21 | 9.72 | 3 |  |  |  |
| sliding_stop | elliptic | Euler | 1.30 | 0.91 | 3 |  |  |  |
| sliding_stop | elliptic | implicit | 1.30 | 0.91 | 3 |  |  |  |
| sliding_stop | elliptic | implicitfast | 1.30 | 0.91 | 3 |  |  |  |
| sliding_stop | elliptic | RK4 | 0.01 | 0.14 | 3 |  |  |  |
| rolling | elliptic | Euler | 0.00 | 0.00 | 3 |  |  |  |
| rolling | elliptic | implicit | 0.00 | 0.00 | 3 |  |  |  |
| rolling | elliptic | implicitfast | 0.00 | 0.00 | 3 |  |  |  |
| rolling | elliptic | RK4 | 0.00 | 0.00 | 3 |  |  |  |
| bounce | K=1e4, zeta=0.1 | Euler | 0.32 | 0.86 | 5 |  |  |  |
| bounce | K=1e4, zeta=0.1 | implicit | 0.32 | 0.86 | 5 |  |  |  |
| bounce | K=1e4, zeta=0.1 | implicitfast | 0.32 | 0.86 | 5 |  |  |  |
| bounce | K=1e4, zeta=0.1 | RK4 | 1.57 | 1.17 | 5 |  |  |  |
| bounce | K=1e6, zeta=0.1 | implicitfast | 3.01 | 0.95 | 5 |  |  |  |
| rest_penetration | solref=(0.02, 1) | Euler | -0.14 | 1.25 | 5 |  |  |  |
| rest_penetration | solref=(0.02, 1) | implicit | -0.94 | 2.13 | 5 |  |  |  |
| rest_penetration | solref=(0.02, 1) | implicitfast | -0.94 | 2.13 | 5 |  |  |  |
| rest_penetration | solref=(0.02, 1) | RK4 | 0.11 | 1.12 | 5 |  |  |  |
| collision_velocity | elliptic | Euler | 1.97 | 0.37 | 5 |  |  |  |
| collision_velocity | elliptic | implicit | 1.97 | 0.37 | 5 |  |  |  |
| collision_velocity | elliptic | implicitfast | 1.97 | 0.37 | 5 |  |  |  |
| collision_velocity | elliptic | RK4 | 2.73 | 1.99 | 5 |  |  |  |
| collision_momentum | elliptic | Euler | n/a | n/a | 0 |  |  |  |
| collision_momentum | elliptic | implicit | n/a | n/a | 0 |  |  |  |
| collision_momentum | elliptic | implicitfast | n/a | n/a | 0 |  |  |  |
| collision_momentum | elliptic | RK4 | n/a | n/a | 0 |  |  |  |
| stack | Newton | implicitfast | 0.11 | 0.66 | 5 |  |  |  |
| stack | Newton | Euler | 0.29 | 0.83 | 5 |  |  |  |

## projectile

**Projectile height after 1 s.** Quantity: height z(T) of a thrown, spinning body [m]. Model: [`projectile.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/projectile.xml). Derivation: [D1](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-10.

![projectile](plots/projectile.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | -0.92462 | -0.905 | 2.168e-02 | outside | height_error_m=0.01962; range_error_m=2.22e-15; euler_prediction_m=0.01962 |
|  | Euler | 2 | -0.91481 | -0.905 | 1.084e-02 | outside | height_error_m=0.00981; range_error_m=-3.464e-14; euler_prediction_m=0.00981 |
|  | Euler | 1 | -0.909905 | -0.905 | 5.420e-03 | outside | height_error_m=0.004905; range_error_m=2.665e-15; euler_prediction_m=0.004905 |
|  | Euler | 0.5 | -0.9074525 | -0.905 | 2.710e-03 | outside | height_error_m=0.002452; range_error_m=5.818e-14; euler_prediction_m=0.002453 |
|  | Euler | 0.25 | -0.90622625 | -0.905 | 1.355e-03 | outside | height_error_m=0.001226; range_error_m=8.571e-14; euler_prediction_m=0.001226 |
|  | implicit | 4 | -0.92462 | -0.905 | 2.168e-02 | outside | height_error_m=0.01962; range_error_m=2.22e-15; euler_prediction_m=0.01962 |
|  | implicit | 2 | -0.91481 | -0.905 | 1.084e-02 | outside | height_error_m=0.00981; range_error_m=-3.464e-14; euler_prediction_m=0.00981 |
|  | implicit | 1 | -0.909905 | -0.905 | 5.420e-03 | outside | height_error_m=0.004905; range_error_m=2.665e-15; euler_prediction_m=0.004905 |
|  | implicit | 0.5 | -0.9074525 | -0.905 | 2.710e-03 | outside | height_error_m=0.002452; range_error_m=5.818e-14; euler_prediction_m=0.002453 |
|  | implicit | 0.25 | -0.90622625 | -0.905 | 1.355e-03 | outside | height_error_m=0.001226; range_error_m=8.571e-14; euler_prediction_m=0.001226 |
|  | implicitfast | 4 | -0.92462 | -0.905 | 2.168e-02 | outside | height_error_m=0.01962; range_error_m=2.22e-15; euler_prediction_m=0.01962 |
|  | implicitfast | 2 | -0.91481 | -0.905 | 1.084e-02 | outside | height_error_m=0.00981; range_error_m=-3.464e-14; euler_prediction_m=0.00981 |
|  | implicitfast | 1 | -0.909905 | -0.905 | 5.420e-03 | outside | height_error_m=0.004905; range_error_m=2.665e-15; euler_prediction_m=0.004905 |
|  | implicitfast | 0.5 | -0.9074525 | -0.905 | 2.710e-03 | outside | height_error_m=0.002452; range_error_m=5.818e-14; euler_prediction_m=0.002453 |
|  | implicitfast | 0.25 | -0.90622625 | -0.905 | 1.355e-03 | outside | height_error_m=0.001226; range_error_m=8.571e-14; euler_prediction_m=0.001226 |
|  | RK4 | 40 | -0.905 | -0.905 | 4.907e-16 | within | height_error_m=-4.441e-16; range_error_m=1.776e-15; euler_prediction_m=0.1962 |
|  | RK4 | 20 | -0.905 | -0.905 | 1.104e-15 | within | height_error_m=9.992e-16; range_error_m=2.22e-15; euler_prediction_m=0.0981 |
|  | RK4 | 10 | -0.905 | -0.905 | 1.472e-15 | within | height_error_m=1.332e-15; range_error_m=-4.885e-15; euler_prediction_m=0.04905 |
|  | RK4 | 5 | -0.905 | -0.905 | 7.851e-15 | within | height_error_m=-7.105e-15; range_error_m=2.665e-15; euler_prediction_m=0.02453 |
|  | RK4 | 2.5 | -0.905 | -0.905 | 6.747e-15 | within | height_error_m=6.106e-15; range_error_m=-1.599e-14; euler_prediction_m=0.01226 |
|  | RK4 | 4 | -0.905 | -0.905 | 3.312e-15 | within | height_error_m=-2.998e-15; range_error_m=2.22e-15; euler_prediction_m=0.01962 |
|  | RK4 | 2 | -0.905 | -0.905 | 1.926e-14 | within | height_error_m=1.743e-14; range_error_m=-3.464e-14; euler_prediction_m=0.00981 |
|  | RK4 | 1 | -0.905 | -0.905 | 2.441e-14 | within | height_error_m=-2.209e-14; range_error_m=2.665e-15; euler_prediction_m=0.004905 |
|  | RK4 | 0.5 | -0.905 | -0.905 | 4.748e-14 | within | height_error_m=-4.297e-14; range_error_m=5.818e-14; euler_prediction_m=0.002453 |
|  | RK4 | 0.25 | -0.905 | -0.905 | 2.454e-14 | within | height_error_m=-2.22e-14; range_error_m=8.571e-14; euler_prediction_m=0.001226 |

## free_linear_momentum

**Linear momentum of a free body.** Quantity: max drift of |p| over 5 s, relative. Model: [`projectile.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/projectile.xml). Derivation: [D2](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-12.

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 0 | 0 | 0.000e+00 | within |  |
|  | Euler | 2 | 0 | 0 | 0.000e+00 | within |  |
|  | Euler | 1 | 0 | 0 | 0.000e+00 | within |  |
|  | Euler | 0.5 | 0 | 0 | 0.000e+00 | within |  |
|  | Euler | 0.25 | 0 | 0 | 0.000e+00 | within |  |
|  | implicit | 4 | 0 | 0 | 0.000e+00 | within |  |
|  | implicit | 2 | 0 | 0 | 0.000e+00 | within |  |
|  | implicit | 1 | 0 | 0 | 0.000e+00 | within |  |
|  | implicit | 0.5 | 0 | 0 | 0.000e+00 | within |  |
|  | implicit | 0.25 | 0 | 0 | 0.000e+00 | within |  |
|  | implicitfast | 4 | 0 | 0 | 0.000e+00 | within |  |
|  | implicitfast | 2 | 0 | 0 | 0.000e+00 | within |  |
|  | implicitfast | 1 | 0 | 0 | 0.000e+00 | within |  |
|  | implicitfast | 0.5 | 0 | 0 | 0.000e+00 | within |  |
|  | implicitfast | 0.25 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 40 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 20 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 10 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 5 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 2.5 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 4 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 2 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 1 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 0.5 | 0 | 0 | 0.000e+00 | within |  |
|  | RK4 | 0.25 | 0 | 0 | 0.000e+00 | within |  |

## free_angular_momentum

**Angular momentum of a free asymmetric body.** Quantity: max drift of L (world frame) over 5 s, relative. Model: [`projectile.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/projectile.xml). Derivation: [D2](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-09.

![free_angular_momentum](plots/free_angular_momentum.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 0.00642239465 | 0 | 6.422e-03 | outside |  |
|  | Euler | 2 | 0.00320584561 | 0 | 3.206e-03 | outside |  |
|  | Euler | 1 | 0.00160158628 | 0 | 1.602e-03 | outside |  |
|  | Euler | 0.5 | 0.000800459006 | 0 | 8.005e-04 | outside |  |
|  | Euler | 0.25 | 0.00040014597 | 0 | 4.001e-04 | outside |  |
|  | implicit | 4 | 0.00631180574 | 0 | 6.312e-03 | outside |  |
|  | implicit | 2 | 0.00316673903 | 0 | 3.167e-03 | outside |  |
|  | implicit | 1 | 0.00158608771 | 0 | 1.586e-03 | outside |  |
|  | implicit | 0.5 | 0.00079372455 | 0 | 7.937e-04 | outside |  |
|  | implicit | 0.25 | 0.000397032592 | 0 | 3.970e-04 | outside |  |
|  | implicitfast | 4 | 0.00631180574 | 0 | 6.312e-03 | outside |  |
|  | implicitfast | 2 | 0.00316673903 | 0 | 3.167e-03 | outside |  |
|  | implicitfast | 1 | 0.00158608771 | 0 | 1.586e-03 | outside |  |
|  | implicitfast | 0.5 | 0.00079372455 | 0 | 7.937e-04 | outside |  |
|  | implicitfast | 0.25 | 0.000397032592 | 0 | 3.970e-04 | outside |  |
|  | RK4 | 40 | 5.77834355e-07 | 0 | 5.778e-07 | outside |  |
|  | RK4 | 20 | 3.61045326e-08 | 0 | 3.610e-08 | outside |  |
|  | RK4 | 10 | 2.25596531e-09 | 0 | 2.256e-09 | outside |  |
|  | RK4 | 5 | 1.4097249e-10 | 0 | 1.410e-10 | within |  |
|  | RK4 | 2.5 | 8.81180628e-12 | 0 | 8.812e-12 | within |  |
|  | RK4 | 4 | 5.77419033e-11 | 0 | 5.774e-11 | within |  |
|  | RK4 | 2 | 3.60434212e-12 | 0 | 3.604e-12 | within |  |
|  | RK4 | 1 | 2.24221374e-13 | 0 | 2.242e-13 | within |  |
|  | RK4 | 0.5 | 1.16748162e-14 | 0 | 1.167e-14 | within |  |
|  | RK4 | 0.25 | 1.49353014e-14 | 0 | 1.494e-14 | within |  |

## free_kinetic_energy

**Rotational energy of a free asymmetric body.** Quantity: max drift of rotational kinetic energy over 5 s, relative. Model: [`projectile.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/projectile.xml). Derivation: [D2](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-09.

![free_kinetic_energy](plots/free_kinetic_energy.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 0.0106100235 | 0 | 1.061e-02 | outside |  |
|  | Euler | 2 | 0.00528331393 | 0 | 5.283e-03 | outside |  |
|  | Euler | 1 | 0.00263626002 | 0 | 2.636e-03 | outside |  |
|  | Euler | 0.5 | 0.00131678419 | 0 | 1.317e-03 | outside |  |
|  | Euler | 0.25 | 0.000658056069 | 0 | 6.581e-04 | outside |  |
|  | implicit | 4 | 0.0104412977 | 0 | 1.044e-02 | outside |  |
|  | implicit | 2 | 0.00524114221 | 0 | 5.241e-03 | outside |  |
|  | implicit | 1 | 0.00262571823 | 0 | 2.626e-03 | outside |  |
|  | implicit | 0.5 | 0.00131414889 | 0 | 1.314e-03 | outside |  |
|  | implicit | 0.25 | 0.00065739726 | 0 | 6.574e-04 | outside |  |
|  | implicitfast | 4 | 0.0104412977 | 0 | 1.044e-02 | outside |  |
|  | implicitfast | 2 | 0.00524114221 | 0 | 5.241e-03 | outside |  |
|  | implicitfast | 1 | 0.00262571823 | 0 | 2.626e-03 | outside |  |
|  | implicitfast | 0.5 | 0.00131414889 | 0 | 1.314e-03 | outside |  |
|  | implicitfast | 0.25 | 0.00065739726 | 0 | 6.574e-04 | outside |  |
|  | RK4 | 40 | 2.50053979e-08 | 0 | 2.501e-08 | outside |  |
|  | RK4 | 20 | 1.23193444e-09 | 0 | 1.232e-09 | outside |  |
|  | RK4 | 10 | 7.61499581e-11 | 0 | 7.615e-11 | within |  |
|  | RK4 | 5 | 4.92096392e-12 | 0 | 4.921e-12 | within |  |
|  | RK4 | 2.5 | 3.12638804e-13 | 0 | 3.126e-13 | within |  |
|  | RK4 | 4 | 2.02796184e-12 | 0 | 2.028e-12 | within |  |
|  | RK4 | 2 | 1.24253884e-13 | 0 | 1.243e-13 | within |  |
|  | RK4 | 1 | 9.83828403e-15 | 0 | 9.838e-15 | within |  |
|  | RK4 | 0.5 | 5.10133246e-15 | 0 | 5.101e-15 | within |  |
|  | RK4 | 0.25 | 1.76724732e-14 | 0 | 1.767e-14 | within |  |

## intermediate_axis

**Intermediate-axis (Dzhanibekov) instability.** Quantity: exponential growth rate of the perturbation [1/s]. Model: [`projectile.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/projectile.xml). Derivation: [D3](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.01.

![intermediate_axis](plots/intermediate_axis.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 1.15204044 | 1.15470054 | 2.304e-03 | within |  |
|  | Euler | 2 | 1.15336766 | 1.15470054 | 1.154e-03 | within |  |
|  | Euler | 1 | 1.15403278 | 1.15470054 | 5.783e-04 | within |  |
|  | implicit | 4 | 1.15737386 | 1.15470054 | 2.315e-03 | within |  |
|  | implicit | 2 | 1.15603433 | 1.15470054 | 1.155e-03 | within |  |
|  | implicit | 1 | 1.15536613 | 1.15470054 | 5.764e-04 | within |  |
|  | implicitfast | 4 | 1.15737386 | 1.15470054 | 2.315e-03 | within |  |
|  | implicitfast | 2 | 1.15603433 | 1.15470054 | 1.155e-03 | within |  |
|  | implicitfast | 1 | 1.15536613 | 1.15470054 | 5.764e-04 | within |  |
|  | RK4 | 4 | 1.15469895 | 1.15470054 | 1.375e-06 | within |  |
|  | RK4 | 2 | 1.15469894 | 1.15470054 | 1.384e-06 | within |  |
|  | RK4 | 1 | 1.15469894 | 1.15470054 | 1.385e-06 | within |  |

## symmetric_top

**Torque-free precession of a symmetric top.** Quantity: body-frame precession rate [rad/s]. Model: [`top.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/top.xml). Derivation: [D4](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-06.

![symmetric_top](plots/symmetric_top.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 2.49991667 | 2.5 | 3.333e-05 | outside |  |
|  | Euler | 2 | 2.49997917 | 2.5 | 8.333e-06 | outside |  |
|  | Euler | 1 | 2.49999479 | 2.5 | 2.083e-06 | outside |  |
|  | Euler | 0.5 | 2.4999987 | 2.5 | 5.208e-07 | within |  |
|  | Euler | 0.25 | 2.49999967 | 2.5 | 1.302e-07 | within |  |
|  | implicit | 4 | 2.49991667 | 2.5 | 3.333e-05 | outside |  |
|  | implicit | 2 | 2.49997917 | 2.5 | 8.333e-06 | outside |  |
|  | implicit | 1 | 2.49999479 | 2.5 | 2.083e-06 | outside |  |
|  | implicit | 0.5 | 2.4999987 | 2.5 | 5.208e-07 | within |  |
|  | implicit | 0.25 | 2.49999967 | 2.5 | 1.302e-07 | within |  |
|  | implicitfast | 4 | 2.49991667 | 2.5 | 3.333e-05 | outside |  |
|  | implicitfast | 2 | 2.49997917 | 2.5 | 8.333e-06 | outside |  |
|  | implicitfast | 1 | 2.49999479 | 2.5 | 2.083e-06 | outside |  |
|  | implicitfast | 0.5 | 2.4999987 | 2.5 | 5.208e-07 | within |  |
|  | implicitfast | 0.25 | 2.49999967 | 2.5 | 1.302e-07 | within |  |
|  | RK4 | 40 | 2.49999792 | 2.5 | 8.304e-07 | within |  |
|  | RK4 | 20 | 2.49999987 | 2.5 | 5.204e-08 | within |  |
|  | RK4 | 10 | 2.49999999 | 2.5 | 3.254e-09 | within |  |
|  | RK4 | 5 | 2.5 | 2.5 | 2.034e-10 | within |  |
|  | RK4 | 2.5 | 2.5 | 2.5 | 1.271e-11 | within |  |
|  | RK4 | 4 | 2.5 | 2.5 | 8.334e-11 | within |  |
|  | RK4 | 2 | 2.5 | 2.5 | 5.204e-12 | within |  |
|  | RK4 | 1 | 2.5 | 2.5 | 3.249e-13 | within |  |
|  | RK4 | 0.5 | 2.5 | 2.5 | 2.505e-14 | within |  |
|  | RK4 | 0.25 | 2.5 | 2.5 | 5.684e-15 | within |  |

## pendulum_period

**Pendulum period at finite amplitude.** Quantity: period [s]. Model: [`pendulum.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/pendulum.xml). Derivation: [D5](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-08.

![pendulum_period](plots/pendulum_period.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 2.67917436 | 2.67916714 | 2.695e-06 | outside |  |
|  | Euler | 2 | 2.67916894 | 2.67916714 | 6.737e-07 | outside |  |
|  | Euler | 1 | 2.67916759 | 2.67916714 | 1.684e-07 | outside |  |
|  | Euler | 0.5 | 2.67916725 | 2.67916714 | 4.210e-08 | outside |  |
|  | Euler | 0.25 | 2.67916717 | 2.67916714 | 1.053e-08 | outside |  |
|  | implicit | 4 | 2.67917436 | 2.67916714 | 2.695e-06 | outside |  |
|  | implicit | 2 | 2.67916894 | 2.67916714 | 6.737e-07 | outside |  |
|  | implicit | 1 | 2.67916759 | 2.67916714 | 1.684e-07 | outside |  |
|  | implicit | 0.5 | 2.67916725 | 2.67916714 | 4.210e-08 | outside |  |
|  | implicit | 0.25 | 2.67916717 | 2.67916714 | 1.053e-08 | outside |  |
|  | implicitfast | 4 | 2.67917436 | 2.67916714 | 2.695e-06 | outside |  |
|  | implicitfast | 2 | 2.67916894 | 2.67916714 | 6.737e-07 | outside |  |
|  | implicitfast | 1 | 2.67916759 | 2.67916714 | 1.684e-07 | outside |  |
|  | implicitfast | 0.5 | 2.67916725 | 2.67916714 | 4.210e-08 | outside |  |
|  | implicitfast | 0.25 | 2.67916717 | 2.67916714 | 1.053e-08 | outside |  |
|  | RK4 | 40 | 2.67915013 | 2.67916714 | 6.350e-06 | outside |  |
|  | RK4 | 20 | 2.67916668 | 2.67916714 | 1.717e-07 | outside |  |
|  | RK4 | 10 | 2.67916713 | 2.67916714 | 3.636e-09 | within |  |
|  | RK4 | 5 | 2.67916714 | 2.67916714 | 5.063e-12 | within |  |
|  | RK4 | 2.5 | 2.67916714 | 2.67916714 | 6.620e-12 | within |  |
|  | RK4 | 4 | 2.67916714 | 2.67916714 | 1.613e-11 | within |  |
|  | RK4 | 2 | 2.67916714 | 2.67916714 | 3.282e-12 | within |  |
|  | RK4 | 1 | 2.67916714 | 2.67916714 | 2.732e-13 | within |  |
|  | RK4 | 0.5 | 2.67916714 | 2.67916714 | 1.641e-14 | within |  |
|  | RK4 | 0.25 | 2.67916714 | 2.67916714 | 4.807e-15 | within |  |
| theta0=0.1 | RK4 | 1 | 2.01733283 | 2.01733283 | 7.828e-13 | within |  |
| theta0=1 | RK4 | 1 | 2.14980668 | 2.14980668 | 5.255e-13 | within |  |
| theta0=3 | RK4 | 1 | 5.18379293 | 5.18379293 | 1.201e-12 | within |  |
| theta0=0.1 | RK4 | 40 | 2.01733682 | 2.01733283 | 1.976e-06 | outside |  |
| theta0=0.1 | RK4 | 20 | 2.01733308 | 2.01733283 | 1.246e-07 | outside |  |
| theta0=0.1 | RK4 | 10 | 2.01733285 | 2.01733283 | 7.811e-09 | within |  |
| theta0=0.1 | RK4 | 5 | 2.01733283 | 2.01733283 | 4.888e-10 | within |  |
| theta0=0.1 | RK4 | 2.5 | 2.01733283 | 2.01733283 | 3.057e-11 | within |  |

## pendulum_state

**Pendulum angle at a fixed time.** Quantity: angle at T = 5 s [rad]. Model: [`pendulum.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/pendulum.xml). Derivation: [D5](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-08.

![pendulum_state](plots/pendulum_state.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 1.4212625 | 1.4146423 | 4.680e-03 | outside |  |
|  | Euler | 2 | 1.41796353 | 1.4146423 | 2.348e-03 | outside |  |
|  | Euler | 1 | 1.41630571 | 1.4146423 | 1.176e-03 | outside |  |
|  | Euler | 0.5 | 1.41547471 | 1.4146423 | 5.884e-04 | outside |  |
|  | Euler | 0.25 | 1.41505868 | 1.4146423 | 2.943e-04 | outside |  |
|  | implicit | 4 | 1.4212625 | 1.4146423 | 4.680e-03 | outside |  |
|  | implicit | 2 | 1.41796353 | 1.4146423 | 2.348e-03 | outside |  |
|  | implicit | 1 | 1.41630571 | 1.4146423 | 1.176e-03 | outside |  |
|  | implicit | 0.5 | 1.41547471 | 1.4146423 | 5.884e-04 | outside |  |
|  | implicit | 0.25 | 1.41505868 | 1.4146423 | 2.943e-04 | outside |  |
|  | implicitfast | 4 | 1.4212625 | 1.4146423 | 4.680e-03 | outside |  |
|  | implicitfast | 2 | 1.41796353 | 1.4146423 | 2.348e-03 | outside |  |
|  | implicitfast | 1 | 1.41630571 | 1.4146423 | 1.176e-03 | outside |  |
|  | implicitfast | 0.5 | 1.41547471 | 1.4146423 | 5.884e-04 | outside |  |
|  | implicitfast | 0.25 | 1.41505868 | 1.4146423 | 2.943e-04 | outside |  |
|  | RK4 | 40 | 1.41463689 | 1.4146423 | 3.822e-06 | outside |  |
|  | RK4 | 20 | 1.41464165 | 1.4146423 | 4.601e-07 | outside |  |
|  | RK4 | 10 | 1.41464225 | 1.4146423 | 3.567e-08 | outside |  |
|  | RK4 | 5 | 1.4146423 | 1.4146423 | 2.444e-09 | within |  |
|  | RK4 | 2.5 | 1.4146423 | 1.4146423 | 1.595e-10 | within |  |
|  | RK4 | 4 | 1.4146423 | 1.4146423 | 1.019e-09 | within |  |
|  | RK4 | 2 | 1.4146423 | 1.4146423 | 6.589e-11 | within |  |
|  | RK4 | 1 | 1.4146423 | 1.4146423 | 4.185e-12 | within |  |
|  | RK4 | 0.5 | 1.4146423 | 1.4146423 | 2.307e-13 | within |  |
|  | RK4 | 0.25 | 1.4146423 | 1.4146423 | 8.005e-15 | within |  |

## pendulum_energy

**Pendulum energy over 100 periods.** Quantity: max |E - E0| over 100 periods, relative to the swing energy. Model: [`pendulum.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/pendulum.xml). Derivation: [D5](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-08.

![pendulum_energy](plots/pendulum_energy.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 0.00518840959 | 0 | 5.188e-03 | outside | final=1.629e-05; late_over_early=1; largest_gain_per_step=0.0001554 |
|  | Euler | 2 | 0.00259047192 | 0 | 2.590e-03 | outside | final=5.072e-06; late_over_early=1; largest_gain_per_step=7.77e-05 |
|  | Euler | 1 | 0.00129430648 | 0 | 1.294e-03 | outside | final=2.152e-06; late_over_early=1; largest_gain_per_step=3.885e-05 |
|  | Euler | 0.5 | 0.000646921334 | 0 | 6.469e-04 | outside | final=1.028e-06; late_over_early=1; largest_gain_per_step=1.942e-05 |
|  | Euler | 0.25 | 0.000323402748 | 0 | 3.234e-04 | outside | final=5.081e-07; late_over_early=1; largest_gain_per_step=9.712e-06 |
|  | implicit | 4 | 0.00518840959 | 0 | 5.188e-03 | outside | final=1.629e-05; late_over_early=1; largest_gain_per_step=0.0001554 |
|  | implicit | 2 | 0.00259047192 | 0 | 2.590e-03 | outside | final=5.072e-06; late_over_early=1; largest_gain_per_step=7.77e-05 |
|  | implicit | 1 | 0.00129430648 | 0 | 1.294e-03 | outside | final=2.152e-06; late_over_early=1; largest_gain_per_step=3.885e-05 |
|  | implicit | 0.5 | 0.000646921334 | 0 | 6.469e-04 | outside | final=1.028e-06; late_over_early=1; largest_gain_per_step=1.942e-05 |
|  | implicit | 0.25 | 0.000323402748 | 0 | 3.234e-04 | outside | final=5.081e-07; late_over_early=1; largest_gain_per_step=9.712e-06 |
|  | implicitfast | 4 | 0.00518840959 | 0 | 5.188e-03 | outside | final=1.629e-05; late_over_early=1; largest_gain_per_step=0.0001554 |
|  | implicitfast | 2 | 0.00259047192 | 0 | 2.590e-03 | outside | final=5.072e-06; late_over_early=1; largest_gain_per_step=7.77e-05 |
|  | implicitfast | 1 | 0.00129430648 | 0 | 1.294e-03 | outside | final=2.152e-06; late_over_early=1; largest_gain_per_step=3.885e-05 |
|  | implicitfast | 0.5 | 0.000646921334 | 0 | 6.469e-04 | outside | final=1.028e-06; late_over_early=1; largest_gain_per_step=1.942e-05 |
|  | implicitfast | 0.25 | 0.000323402748 | 0 | 3.234e-04 | outside | final=5.081e-07; late_over_early=1; largest_gain_per_step=9.712e-06 |
|  | RK4 | 40 | 0.000182332605 | 0 | 1.823e-04 | outside | final=-0.0001813; late_over_early=9.496; largest_gain_per_step=4.425e-07 |
|  | RK4 | 20 | 5.76300967e-06 | 0 | 5.763e-06 | outside | final=-5.694e-06; late_over_early=9.026; largest_gain_per_step=1.507e-08 |
|  | RK4 | 10 | 1.82523765e-07 | 0 | 1.825e-07 | outside | final=-1.782e-07; late_over_early=8.23; largest_gain_per_step=4.901e-10 |
|  | RK4 | 5 | 5.8432038e-09 | 0 | 5.843e-09 | within | final=-5.569e-09; late_over_early=7.033; largest_gain_per_step=1.561e-11 |
|  | RK4 | 2.5 | 1.91237484e-10 | 0 | 1.912e-10 | within | final=-1.741e-10; late_over_early=5.529; largest_gain_per_step=9.849e-13 |
|  | RK4 | 4 | 1.93734407e-09 | 0 | 1.937e-09 | within | final=-1.825e-09; late_over_early=6.571; largest_gain_per_step=5.134e-12 |
|  | RK4 | 2 | 6.40901481e-11 | 0 | 6.409e-11 | within | final=-5.706e-11; late_over_early=5.032; largest_gain_per_step=3.236e-13 |
|  | RK4 | 1 | 2.25196479e-12 | 0 | 2.252e-12 | within | final=-1.814e-12; late_over_early=3.58; largest_gain_per_step=2.084e-14 |
|  | RK4 | 0.5 | 7.17324691e-14 | 0 | 7.173e-14 | within | final=-1.899e-14; late_over_early=1.242; largest_gain_per_step=2.429e-15 |
|  | RK4 | 0.25 | 7.17324691e-14 | 0 | 7.173e-14 | within | final=3.075e-14; late_over_early=1.892; largest_gain_per_step=1.662e-15 |

## double_pendulum_state

**Double pendulum angle at a fixed time.** Quantity: angle of link 1 at T = 2 s [rad]; reference is a tight-tolerance ODE solve. Model: [`double_pendulum.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/double_pendulum.xml). Derivation: [D6](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-08.

![double_pendulum_state](plots/double_pendulum_state.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 0.740400765 | 0.704751836 | 5.058e-02 | outside |  |
|  | Euler | 2 | 0.722481301 | 0.704751836 | 2.516e-02 | outside |  |
|  | Euler | 1 | 0.713593658 | 0.704751836 | 1.255e-02 | outside |  |
|  | Euler | 0.5 | 0.709167125 | 0.704751836 | 6.265e-03 | outside |  |
|  | Euler | 0.25 | 0.706958088 | 0.704751836 | 3.131e-03 | outside |  |
|  | implicit | 4 | 0.680659595 | 0.704751836 | 3.419e-02 | outside |  |
|  | implicit | 2 | 0.692745961 | 0.704751836 | 1.704e-02 | outside |  |
|  | implicit | 1 | 0.698759366 | 0.704751836 | 8.503e-03 | outside |  |
|  | implicit | 0.5 | 0.701758257 | 0.704751836 | 4.248e-03 | outside |  |
|  | implicit | 0.25 | 0.703255714 | 0.704751836 | 2.123e-03 | outside |  |
|  | implicitfast | 4 | 0.740400765 | 0.704751836 | 5.058e-02 | outside |  |
|  | implicitfast | 2 | 0.722481301 | 0.704751836 | 2.516e-02 | outside |  |
|  | implicitfast | 1 | 0.713593658 | 0.704751836 | 1.255e-02 | outside |  |
|  | implicitfast | 0.5 | 0.709167125 | 0.704751836 | 6.265e-03 | outside |  |
|  | implicitfast | 0.25 | 0.706958088 | 0.704751836 | 3.131e-03 | outside |  |
|  | RK4 | 40 | 0.705239077 | 0.704751836 | 6.914e-04 | outside |  |
|  | RK4 | 20 | 0.7047894 | 0.704751836 | 5.330e-05 | outside |  |
|  | RK4 | 10 | 0.70475305 | 0.704751836 | 1.723e-06 | outside |  |
|  | RK4 | 5 | 0.704751874 | 0.704751836 | 5.329e-08 | outside |  |
|  | RK4 | 2.5 | 0.704751837 | 0.704751836 | 1.650e-09 | within |  |
|  | RK4 | 4 | 0.704751848 | 0.704751836 | 1.740e-08 | outside |  |
|  | RK4 | 2 | 0.704751836 | 0.704751836 | 5.393e-10 | within |  |
|  | RK4 | 1 | 0.704751836 | 0.704751836 | 1.673e-11 | within |  |
|  | RK4 | 0.5 | 0.704751836 | 0.704751836 | 5.181e-13 | within |  |
|  | RK4 | 0.25 | 0.704751836 | 0.704751836 | 1.040e-14 | within |  |
| T = 1 s | Euler | 4 | -0.989731741 | -0.985439063 | 4.356e-03 | outside |  |
| T = 1 s | Euler | 2 | -0.987592481 | -0.985439063 | 2.185e-03 | outside |  |
| T = 1 s | Euler | 1 | -0.986517559 | -0.985439063 | 1.094e-03 | outside |  |
| T = 1 s | Euler | 0.5 | -0.98597876 | -0.985439063 | 5.477e-04 | outside |  |
| T = 1 s | Euler | 0.25 | -0.985709024 | -0.985439063 | 2.740e-04 | outside |  |
| T = 1 s | implicit | 4 | -0.980864968 | -0.985439063 | 4.642e-03 | outside |  |
| T = 1 s | implicit | 2 | -0.983128137 | -0.985439063 | 2.345e-03 | outside |  |
| T = 1 s | implicit | 1 | -0.984277528 | -0.985439063 | 1.179e-03 | outside |  |
| T = 1 s | implicit | 0.5 | -0.984856765 | -0.985439063 | 5.909e-04 | outside |  |
| T = 1 s | implicit | 0.25 | -0.98514753 | -0.985439063 | 2.958e-04 | outside |  |
| T = 1 s | implicitfast | 4 | -0.989731741 | -0.985439063 | 4.356e-03 | outside |  |
| T = 1 s | implicitfast | 2 | -0.987592481 | -0.985439063 | 2.185e-03 | outside |  |
| T = 1 s | implicitfast | 1 | -0.986517559 | -0.985439063 | 1.094e-03 | outside |  |
| T = 1 s | implicitfast | 0.5 | -0.98597876 | -0.985439063 | 5.477e-04 | outside |  |
| T = 1 s | implicitfast | 0.25 | -0.985709024 | -0.985439063 | 2.740e-04 | outside |  |
| T = 1 s | RK4 | 40 | -0.985529845 | -0.985439063 | 9.212e-05 | outside |  |
| T = 1 s | RK4 | 20 | -0.985448215 | -0.985439063 | 9.287e-06 | outside |  |
| T = 1 s | RK4 | 10 | -0.98543974 | -0.985439063 | 6.870e-07 | outside |  |
| T = 1 s | RK4 | 5 | -0.985439109 | -0.985439063 | 4.612e-08 | outside |  |
| T = 1 s | RK4 | 2.5 | -0.985439066 | -0.985439063 | 2.980e-09 | within |  |
| T = 1 s | RK4 | 4 | -0.985439082 | -0.985439063 | 1.915e-08 | outside |  |
| T = 1 s | RK4 | 2 | -0.985439064 | -0.985439063 | 1.228e-09 | within |  |
| T = 1 s | RK4 | 1 | -0.985439063 | -0.985439063 | 7.773e-11 | within |  |
| T = 1 s | RK4 | 0.5 | -0.985439063 | -0.985439063 | 4.875e-12 | within |  |
| T = 1 s | RK4 | 0.25 | -0.985439063 | -0.985439063 | 2.918e-13 | within |  |
| T = 1.5 s | RK4 | 20 | -0.194116083 | -0.194106926 | 4.717e-05 | outside |  |
| T = 1.5 s | RK4 | 10 | -0.194107344 | -0.194106926 | 2.152e-06 | outside |  |
| T = 1.5 s | RK4 | 5 | -0.194106948 | -0.194106926 | 1.088e-07 | outside |  |
| T = 1.5 s | RK4 | 2.5 | -0.194106928 | -0.194106926 | 5.987e-09 | within |  |
| T = 1.5 s | RK4 | 1 | -0.194106927 | -0.194106926 | 1.408e-10 | within |  |
| T = 2.5 s | RK4 | 20 | 0.629257856 | 0.629375542 | 1.870e-04 | outside |  |
| T = 2.5 s | RK4 | 10 | 0.629371424 | 0.629375542 | 6.544e-06 | outside |  |
| T = 2.5 s | RK4 | 5 | 0.629375402 | 0.629375542 | 2.229e-07 | outside |  |
| T = 2.5 s | RK4 | 2.5 | 0.629375537 | 0.629375542 | 7.947e-09 | within |  |
| T = 2.5 s | RK4 | 1 | 0.629375542 | 0.629375542 | 1.110e-10 | within |  |

## double_pendulum_energy

**Double pendulum energy at a fixed time.** Quantity: (E(T) - E0) at T = 2 s, relative to the energy above the rest state. Model: [`double_pendulum.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/double_pendulum.xml). Derivation: [D6](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-08.

![double_pendulum_energy](plots/double_pendulum_energy.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 0.0331715674 | 0 | 3.317e-02 | outside |  |
|  | Euler | 2 | 0.0163302223 | 0 | 1.633e-02 | outside |  |
|  | Euler | 1 | 0.00810354878 | 0 | 8.104e-03 | outside |  |
|  | Euler | 0.5 | 0.00403665598 | 0 | 4.037e-03 | outside |  |
|  | Euler | 0.25 | 0.00201458127 | 0 | 2.015e-03 | outside |  |
|  | implicit | 4 | -0.0292661341 | 0 | 2.927e-02 | outside |  |
|  | implicit | 2 | -0.0147622789 | 0 | 1.476e-02 | outside |  |
|  | implicit | 1 | -0.00741352328 | 0 | 7.414e-03 | outside |  |
|  | implicit | 0.5 | -0.00371488584 | 0 | 3.715e-03 | outside |  |
|  | implicit | 0.25 | -0.00185947869 | 0 | 1.859e-03 | outside |  |
|  | implicitfast | 4 | 0.0331715674 | 0 | 3.317e-02 | outside |  |
|  | implicitfast | 2 | 0.0163302223 | 0 | 1.633e-02 | outside |  |
|  | implicitfast | 1 | 0.00810354878 | 0 | 8.104e-03 | outside |  |
|  | implicitfast | 0.5 | 0.00403665598 | 0 | 4.037e-03 | outside |  |
|  | implicitfast | 0.25 | 0.00201458127 | 0 | 2.015e-03 | outside |  |
|  | RK4 | 40 | 0.000769124236 | 0 | 7.691e-04 | outside |  |
|  | RK4 | 20 | -7.43878174e-05 | 0 | 7.439e-05 | outside |  |
|  | RK4 | 10 | -2.64618478e-06 | 0 | 2.646e-06 | outside |  |
|  | RK4 | 5 | -9.05009341e-08 | 0 | 9.050e-08 | outside |  |
|  | RK4 | 2.5 | -3.20864617e-09 | 0 | 3.209e-09 | within |  |
|  | RK4 | 4 | -3.06913142e-08 | 0 | 3.069e-08 | outside |  |
|  | RK4 | 2 | -1.11173155e-09 | 0 | 1.112e-09 | within |  |
|  | RK4 | 1 | -4.40902182e-11 | 0 | 4.409e-11 | within |  |
|  | RK4 | 0.5 | -1.95886401e-12 | 0 | 1.959e-12 | within |  |
|  | RK4 | 0.25 | -1.01400349e-13 | 0 | 1.014e-13 | within |  |

## spring_frequency

**Mass-spring-damper frequency.** Quantity: damped frequency [rad/s]. Model: [`spring.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/spring.xml). Derivation: [D13](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-06.

![spring_frequency](plots/spring_frequency.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 9.93092874 | 9.94987437 | 1.904e-03 | outside |  |
|  | Euler | 2 | 9.94021363 | 9.94987437 | 9.709e-04 | outside |  |
|  | Euler | 1 | 9.94499683 | 9.94987437 | 4.902e-04 | outside |  |
|  | Euler | 0.5 | 9.94742382 | 9.94987437 | 2.463e-04 | outside |  |
|  | Euler | 0.25 | 9.94864615 | 9.94987437 | 1.234e-04 | outside |  |
|  | implicit | 4 | 9.93092874 | 9.94987437 | 1.904e-03 | outside |  |
|  | implicit | 2 | 9.94021363 | 9.94987437 | 9.709e-04 | outside |  |
|  | implicit | 1 | 9.94499683 | 9.94987437 | 4.902e-04 | outside |  |
|  | implicit | 0.5 | 9.94742382 | 9.94987437 | 2.463e-04 | outside |  |
|  | implicit | 0.25 | 9.94864615 | 9.94987437 | 1.234e-04 | outside |  |
|  | implicitfast | 4 | 9.93092874 | 9.94987437 | 1.904e-03 | outside |  |
|  | implicitfast | 2 | 9.94021363 | 9.94987437 | 9.709e-04 | outside |  |
|  | implicitfast | 1 | 9.94499683 | 9.94987437 | 4.902e-04 | outside |  |
|  | implicitfast | 0.5 | 9.94742382 | 9.94987437 | 2.463e-04 | outside |  |
|  | implicitfast | 0.25 | 9.94864615 | 9.94987437 | 1.234e-04 | outside |  |
|  | RK4 | 40 | 9.9477028 | 9.94987437 | 2.183e-04 | outside |  |
|  | RK4 | 20 | 9.94974634 | 9.94987437 | 1.287e-05 | outside |  |
|  | RK4 | 10 | 9.94986669 | 9.94987437 | 7.719e-07 | within |  |
|  | RK4 | 5 | 9.9498739 | 9.94987437 | 4.710e-08 | within |  |
|  | RK4 | 2.5 | 9.94987434 | 9.94987437 | 2.907e-09 | within |  |
|  | RK4 | 4 | 9.94987418 | 9.94987437 | 1.920e-08 | within |  |
|  | RK4 | 2 | 9.94987436 | 9.94987437 | 1.187e-09 | within |  |
|  | RK4 | 1 | 9.94987437 | 9.94987437 | 7.378e-11 | within |  |
|  | RK4 | 0.5 | 9.94987437 | 9.94987437 | 4.600e-12 | within |  |
|  | RK4 | 0.25 | 9.94987437 | 9.94987437 | 2.873e-13 | within |  |
| c=0 (undamped) | Euler | 4 | 10.0006668 | 10 | 6.668e-05 | outside |  |
| c=0 (undamped) | Euler | 2 | 10.0001666 | 10 | 1.666e-05 | outside |  |
| c=0 (undamped) | Euler | 1 | 10.0000417 | 10 | 4.166e-06 | outside |  |
| c=0 (undamped) | Euler | 0.5 | 10.0000104 | 10 | 1.042e-06 | outside |  |
| c=0 (undamped) | Euler | 0.25 | 10.0000026 | 10 | 2.604e-07 | within |  |
| c=0 (undamped) | implicit | 4 | 10.0006668 | 10 | 6.668e-05 | outside |  |
| c=0 (undamped) | implicit | 2 | 10.0001666 | 10 | 1.666e-05 | outside |  |
| c=0 (undamped) | implicit | 1 | 10.0000417 | 10 | 4.166e-06 | outside |  |
| c=0 (undamped) | implicit | 0.5 | 10.0000104 | 10 | 1.042e-06 | outside |  |
| c=0 (undamped) | implicit | 0.25 | 10.0000026 | 10 | 2.604e-07 | within |  |
| c=0 (undamped) | implicitfast | 4 | 10.0006668 | 10 | 6.668e-05 | outside |  |
| c=0 (undamped) | implicitfast | 2 | 10.0001666 | 10 | 1.666e-05 | outside |  |
| c=0 (undamped) | implicitfast | 1 | 10.0000417 | 10 | 4.166e-06 | outside |  |
| c=0 (undamped) | implicitfast | 0.5 | 10.0000104 | 10 | 1.042e-06 | outside |  |
| c=0 (undamped) | implicitfast | 0.25 | 10.0000026 | 10 | 2.604e-07 | within |  |
| c=0 (undamped) | RK4 | 40 | 9.99798782 | 10 | 2.012e-04 | outside |  |
| c=0 (undamped) | RK4 | 20 | 9.99986855 | 10 | 1.314e-05 | outside |  |
| c=0 (undamped) | RK4 | 10 | 9.9999917 | 10 | 8.304e-07 | within |  |
| c=0 (undamped) | RK4 | 5 | 9.99999948 | 10 | 5.204e-08 | within |  |
| c=0 (undamped) | RK4 | 2.5 | 9.99999997 | 10 | 3.254e-09 | within |  |
| c=0 (undamped) | RK4 | 4 | 9.99999979 | 10 | 2.132e-08 | within |  |
| c=0 (undamped) | RK4 | 2 | 9.99999999 | 10 | 1.333e-09 | within |  |
| c=0 (undamped) | RK4 | 1 | 10 | 10 | 8.333e-11 | within |  |
| c=0 (undamped) | RK4 | 0.5 | 10 | 10 | 5.208e-12 | within |  |
| c=0 (undamped) | RK4 | 0.25 | 10 | 10 | 3.258e-13 | within |  |

## spring_decay

**Mass-spring-damper decay rate.** Quantity: decay rate [1/s]. Model: [`spring.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/spring.xml). Derivation: [D13](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-06.

![spring_decay](plots/spring_decay.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 0.995935582 | 1 | 4.064e-03 | outside |  |
|  | Euler | 2 | 0.997970445 | 1 | 2.030e-03 | outside |  |
|  | Euler | 1 | 0.998985633 | 1 | 1.014e-03 | outside |  |
|  | Euler | 0.5 | 0.999536683 | 1 | 4.633e-04 | outside |  |
|  | Euler | 0.25 | 0.99973277 | 1 | 2.672e-04 | outside |  |
|  | implicit | 4 | 0.995935582 | 1 | 4.064e-03 | outside |  |
|  | implicit | 2 | 0.997970445 | 1 | 2.030e-03 | outside |  |
|  | implicit | 1 | 0.998985633 | 1 | 1.014e-03 | outside |  |
|  | implicit | 0.5 | 0.999536683 | 1 | 4.633e-04 | outside |  |
|  | implicit | 0.25 | 0.99973277 | 1 | 2.672e-04 | outside |  |
|  | implicitfast | 4 | 0.995935582 | 1 | 4.064e-03 | outside |  |
|  | implicitfast | 2 | 0.997970445 | 1 | 2.030e-03 | outside |  |
|  | implicitfast | 1 | 0.998985633 | 1 | 1.014e-03 | outside |  |
|  | implicitfast | 0.5 | 0.999536683 | 1 | 4.633e-04 | outside |  |
|  | implicitfast | 0.25 | 0.99973277 | 1 | 2.672e-04 | outside |  |
|  | RK4 | 40 | 0.999599713 | 1 | 4.003e-04 | outside |  |
|  | RK4 | 20 | 0.999950338 | 1 | 4.966e-05 | outside |  |
|  | RK4 | 10 | 0.999996225 | 1 | 3.775e-06 | outside |  |
|  | RK4 | 5 | 0.999999848 | 1 | 1.524e-07 | within |  |
|  | RK4 | 2.5 | 0.999999987 | 1 | 1.268e-08 | within |  |
|  | RK4 | 4 | 0.999999913 | 1 | 8.712e-08 | within |  |
|  | RK4 | 2 | 0.999999995 | 1 | 4.569e-09 | within |  |
|  | RK4 | 1 | 1 | 1 | 3.064e-10 | within |  |
|  | RK4 | 0.5 | 1 | 1 | 8.816e-11 | within |  |
|  | RK4 | 0.25 | 1 | 1 | 2.137e-12 | within |  |

## spring_stability

**Largest stable timestep of a mass-spring-damper.** Quantity: largest timestep without 10x growth in 5000 steps [s]. Model: [`spring.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/spring.xml). Derivation: [D14](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.01.

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| c=0 | Euler | n/a | 0.198997344 | 0.2 | 5.013e-03 | within |  |
| c=0 | implicit | n/a | 0.198997344 | 0.2 | 5.013e-03 | within |  |
| c=0 | implicitfast | n/a | 0.198997344 | 0.2 | 5.013e-03 | within |  |
| c=0 | RK4 | n/a | 0.282861974 | 0.282842712 | 6.810e-05 | within |  |
| c=0, eulerdamp off | Euler | n/a | 0.198997344 | 0.2 | 5.013e-03 | within |  |
| c=2 | Euler | n/a | 0.220999327 | 0.220997512 | 8.211e-06 | within |  |
| c=2 | implicit | n/a | 0.220999327 | 0.220997512 | 8.211e-06 | within |  |
| c=2 | implicitfast | n/a | 0.220999327 | 0.220997512 | 8.211e-06 | within |  |
| c=2 | RK4 | n/a | 0.295099831 | 0.295085296 | 4.926e-05 | within |  |
| c=2, eulerdamp off | Euler | n/a | 0.180999064 | 0.180997512 | 8.574e-06 | within |  |
| c=10 | Euler | n/a | 0.323633756 | 0.323606798 | 8.331e-05 | within |  |
| c=10 | implicit | n/a | 0.323633756 | 0.323606798 | 8.331e-05 | within |  |
| c=10 | implicitfast | n/a | 0.323633756 | 0.323606798 | 8.331e-05 | within |  |
| c=10 | RK4 | n/a | 0.262291297 | 0.262254249 | 1.413e-04 | within |  |
| c=10, eulerdamp off | Euler | n/a | 0.123621873 | 0.123606798 | 1.220e-04 | within |  |

## incline_threshold

**Block on an incline: slip threshold.** Quantity: tan of the angle at which the block starts to accelerate (expected mu = 0.5). Model: [`point_contact.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/point_contact.xml). Derivation: [D7](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.005.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Friction cones; XML reference > option/cone, option/impratio.

![incline_threshold](plots/incline_threshold.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | Euler | 2 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | Euler | 1 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | Euler | 0.5 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | implicit | 2 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | implicit | 1 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | implicit | 0.5 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | implicitfast | 2 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | implicitfast | 1 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | implicitfast | 0.5 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | RK4 | 2 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | RK4 | 1 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic | RK4 | 0.5 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic, 45 deg | implicitfast | 1 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| pyramidal | implicitfast | 1 | 0.500978979 | 0.501118535 | 2.785e-04 | within |  |
| pyramidal, 45 deg | implicitfast | 1 | 0.354782563 | 0.354614405 | 4.742e-04 | within |  |
| elliptic, impratio=10, 45 deg | implicitfast | 1 | 0.501118551 | 0.501118535 | 3.214e-08 | within |  |
| elliptic, solref=(0.005, 1) | implicitfast | 1 | 0.501503041 | 0.501118535 | 7.673e-04 | within |  |
| elliptic, default solimp | implicitfast | 1 | 0.50111995 | 0.501118535 | 2.824e-06 | within |  |

## incline_acceleration

**Block on an incline: sliding acceleration.** Quantity: acceleration at 35 degrees [m/s^2]. Model: [`point_contact.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/point_contact.xml). Derivation: [D7](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.01.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Friction cones; XML reference > option/cone, option/impratio.

![incline_acceleration](plots/incline_acceleration.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | Euler | 2 | 1.57867429 | 1.60884406 | 1.875e-02 | outside | max_height_above_surface_m=0.002269; least_squares_acceleration=1.616; least_squares_error=0.004578; fraction_of_steps_without_contact=0.868 |
| elliptic | Euler | 1 | 1.682971 | 1.60884406 | 4.607e-02 | outside | max_height_above_surface_m=0.001084; least_squares_acceleration=1.607; least_squares_error=0.001018; fraction_of_steps_without_contact=0.86 |
| elliptic | Euler | 0.5 | 1.55061362 | 1.60884406 | 3.619e-02 | outside | max_height_above_surface_m=0.0006144; least_squares_acceleration=1.606; least_squares_error=0.001908; fraction_of_steps_without_contact=0.853 |
| elliptic | implicit | 2 | 1.57867429 | 1.60884406 | 1.875e-02 | outside | max_height_above_surface_m=0.002269; least_squares_acceleration=1.616; least_squares_error=0.004578; fraction_of_steps_without_contact=0.868 |
| elliptic | implicit | 1 | 1.682971 | 1.60884406 | 4.607e-02 | outside | max_height_above_surface_m=0.001084; least_squares_acceleration=1.607; least_squares_error=0.001018; fraction_of_steps_without_contact=0.86 |
| elliptic | implicit | 0.5 | 1.55061362 | 1.60884406 | 3.619e-02 | outside | max_height_above_surface_m=0.0006144; least_squares_acceleration=1.606; least_squares_error=0.001908; fraction_of_steps_without_contact=0.853 |
| elliptic | implicitfast | 2 | 1.57867429 | 1.60884406 | 1.875e-02 | outside | max_height_above_surface_m=0.002269; least_squares_acceleration=1.616; least_squares_error=0.004578; fraction_of_steps_without_contact=0.868 |
| elliptic | implicitfast | 1 | 1.682971 | 1.60884406 | 4.607e-02 | outside | max_height_above_surface_m=0.001084; least_squares_acceleration=1.607; least_squares_error=0.001018; fraction_of_steps_without_contact=0.86 |
| elliptic | implicitfast | 0.5 | 1.55061362 | 1.60884406 | 3.619e-02 | outside | max_height_above_surface_m=0.0006144; least_squares_acceleration=1.606; least_squares_error=0.001908; fraction_of_steps_without_contact=0.853 |
| elliptic | RK4 | 2 | 1.57286769 | 1.60884406 | 2.236e-02 | outside | max_height_above_surface_m=0.0002764; least_squares_acceleration=1.609; least_squares_error=0.0002985; fraction_of_steps_without_contact=0.868 |
| elliptic | RK4 | 1 | 1.62579056 | 1.60884406 | 1.053e-02 | outside | max_height_above_surface_m=0.0004737; least_squares_acceleration=1.607; least_squares_error=0.0008654; fraction_of_steps_without_contact=0.874 |
| elliptic | RK4 | 0.5 | 1.58462121 | 1.60884406 | 1.506e-02 | outside | max_height_above_surface_m=5.083e-05; least_squares_acceleration=1.608; least_squares_error=0.0002955; fraction_of_steps_without_contact=0.877 |
| elliptic, 45 deg | implicitfast | 1 | 1.682971 | 1.60884406 | 4.607e-02 | outside | max_height_above_surface_m=0.001084; least_squares_acceleration=1.607; least_squares_error=0.001018; fraction_of_steps_without_contact=0.86 |
| pyramidal | implicitfast | 1 | 1.73442538 | 1.60884406 | 7.806e-02 | outside | max_height_above_surface_m=0.001427; least_squares_acceleration=1.613; least_squares_error=0.002641; fraction_of_steps_without_contact=0.868 |
| pyramidal, 45 deg | implicitfast | 1 | 2.79111996 | 2.78567167 | 1.956e-03 | within | max_height_above_surface_m=0.0015; least_squares_acceleration=2.791; least_squares_error=0.001754; fraction_of_steps_without_contact=0.902 |
| elliptic, impratio=10, 45 deg | implicitfast | 1 | 1.46606125 | 1.60884406 | 8.875e-02 | outside | max_height_above_surface_m=0.000496; least_squares_acceleration=1.606; least_squares_error=0.001943; fraction_of_steps_without_contact=0.856 |
| elliptic, solref=(0.005, 1) | implicitfast | 1 | 1.53245556 | 1.60884406 | 4.748e-02 | outside | max_height_above_surface_m=0.001643; least_squares_acceleration=1.6; least_squares_error=0.0057; fraction_of_steps_without_contact=0.966 |
| elliptic, default solimp | implicitfast | 1 | 1.73021371 | 1.60884406 | 7.544e-02 | outside | max_height_above_surface_m=0.001168; least_squares_acceleration=1.611; least_squares_error=0.001473; fraction_of_steps_without_contact=0.854 |
| elliptic, noslip=10 | implicitfast | 1 | 1.682971 | 1.60884406 | 4.607e-02 | outside | max_height_above_surface_m=0.001084; least_squares_acceleration=1.607; least_squares_error=0.001018; fraction_of_steps_without_contact=0.86 |
| elliptic, solref=(0.1, 1) | implicitfast | 1 | 1.60275929 | 1.60884406 | 3.782e-03 | within | max_height_above_surface_m=8.71e-05; least_squares_acceleration=1.608; least_squares_error=0.0002162; fraction_of_steps_without_contact=0.538 |
| pyramidal, default solimp | implicitfast | 1 | 1.58360784 | 1.60884406 | 1.569e-02 | outside | max_height_above_surface_m=0.001504; least_squares_acceleration=1.612; least_squares_error=0.002231; fraction_of_steps_without_contact=0.858 |
| box, elliptic | implicitfast | 1 | 1.56306749 | 1.60884406 | 2.845e-02 | outside | max_height_above_surface_m=0.0007118; least_squares_acceleration=1.611; least_squares_error=0.001078; fraction_of_steps_without_contact=0.65 |
| box, pyramidal | implicitfast | 1 | 1.68569964 | 1.60884406 | 4.777e-02 | outside | max_height_above_surface_m=0.0007274; least_squares_acceleration=1.61; least_squares_error=0.001; fraction_of_steps_without_contact=0.67 |
| box, pyramidal, default solimp | implicitfast | 1 | 1.54250972 | 1.60884406 | 4.123e-02 | outside | max_height_above_surface_m=0.0007473; least_squares_acceleration=1.607; least_squares_error=0.001346; fraction_of_steps_without_contact=0.662 |
| box, pyramidal, noslip=10 | implicitfast | 1 | 1.68569964 | 1.60884406 | 4.777e-02 | outside | max_height_above_surface_m=0.0007274; least_squares_acceleration=1.61; least_squares_error=0.001; fraction_of_steps_without_contact=0.67 |
| box, elliptic, solref=(0.1, 1) | implicitfast | 1 | 1.59800847 | 1.60884406 | 6.735e-03 | within | max_height_above_surface_m=0.0002423; least_squares_acceleration=1.609; least_squares_error=0.0001567; fraction_of_steps_without_contact=0.292 |

## incline_creep

**Block on an incline: creep below the threshold.** Quantity: steady creep speed at 10 degrees [m/s]; rigid Coulomb friction would give 0. Model: [`point_contact.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/point_contact.xml). Derivation: [D8](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.05.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model; Modeling > Solver parameters.

![incline_creep](plots/incline_creep.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | Euler | 2 | 0.00170348861 | 0.00170348862 | 5.825e-09 | within | speed_at_0.5s=0.001703 |
| elliptic | Euler | 1 | 0.00170348862 | 0.00170348862 | 8.848e-10 | within | speed_at_0.5s=0.001703 |
| elliptic | Euler | 0.5 | 0.00170348863 | 0.00170348862 | 2.352e-09 | within | speed_at_0.5s=0.001703 |
| elliptic | implicit | 2 | 0.00170348851 | 0.00170348862 | 6.740e-08 | within | speed_at_0.5s=0.001703 |
| elliptic | implicit | 1 | 0.00170348836 | 0.00170348862 | 1.521e-07 | within | speed_at_0.5s=0.001703 |
| elliptic | implicit | 0.5 | 0.00170348838 | 0.00170348862 | 1.435e-07 | within | speed_at_0.5s=0.001703 |
| elliptic | implicitfast | 2 | 0.00170348851 | 0.00170348862 | 6.740e-08 | within | speed_at_0.5s=0.001703 |
| elliptic | implicitfast | 1 | 0.00170348836 | 0.00170348862 | 1.521e-07 | within | speed_at_0.5s=0.001703 |
| elliptic | implicitfast | 0.5 | 0.00170348838 | 0.00170348862 | 1.435e-07 | within | speed_at_0.5s=0.001703 |
| elliptic | RK4 | 2 | 0.00170348863 | 0.00170348862 | 5.697e-09 | within | speed_at_0.5s=0.001703 |
| elliptic | RK4 | 1 | 0.00170348863 | 0.00170348862 | 2.625e-09 | within | speed_at_0.5s=0.001703 |
| elliptic | RK4 | 0.5 | 0.00170348861 | 0.00170348862 | 7.593e-09 | within | speed_at_0.5s=0.001703 |
| elliptic, impratio=10 | implicitfast | 1 | 0.000170348826 | 0.000170348862 | 2.121e-07 | within | speed_at_0.5s=0.0001703 |
| elliptic, impratio=100 | implicitfast | 1 | 1.7034879e-05 | 1.70348862e-05 | 4.259e-07 | within | speed_at_0.5s=1.703e-05 |
| elliptic, solref=(0.005, 1) | implicitfast | 1 | 0.000425872156 | 0.000425872156 | 3.819e-16 | within | speed_at_0.5s=0.0004259 |
| pyramidal | implicitfast | 1 | 0.00212936078 | n/a | n/a | report only | speed_at_0.5s=0.002129 |
| pyramidal, impratio=10 | implicitfast | 1 | 0.000212936078 | n/a | n/a | report only | speed_at_0.5s=0.0002129 |
| pyramidal, impratio=100 | implicitfast | 1 | 2.12936078e-05 | n/a | n/a | report only | speed_at_0.5s=2.129e-05 |

## sliding_normal_force

**Sliding block: normal force depends on sliding speed.** Quantity: normal force on a 1 kg block sliding on a level plane at its resting depth [N]; rigid Coulomb friction would give the weight, 9.81 N. Model: [`point_contact.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/point_contact.xml). Derivation: [D8](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-06.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model > Physical realism and soft contacts.

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| 0.1 m/s | Euler | 1 | 11.848 | 11.848 | 7.496e-16 | within | weight_N=9.81; friction_over_normal=0.5 |
| 0.1 m/s | implicit | 1 | 11.848 | 11.848 | 7.496e-16 | within | weight_N=9.81; friction_over_normal=0.5 |
| 0.1 m/s | implicitfast | 1 | 11.848 | 11.848 | 7.496e-16 | within | weight_N=9.81; friction_over_normal=0.5 |
| 0.1 m/s | RK4 | 1 | 11.848 | 11.848 | 7.496e-16 | within | weight_N=9.81; friction_over_normal=0.5 |
| 1 m/s | Euler | 1 | 47.848 | 47.848 | 1.188e-15 | within | weight_N=9.81; friction_over_normal=0.5 |
| 1 m/s | implicit | 1 | 47.848 | 47.848 | 1.188e-15 | within | weight_N=9.81; friction_over_normal=0.5 |
| 1 m/s | implicitfast | 1 | 47.848 | 47.848 | 1.188e-15 | within | weight_N=9.81; friction_over_normal=0.5 |
| 1 m/s | RK4 | 1 | 47.848 | 47.848 | 1.188e-15 | within | weight_N=9.81; friction_over_normal=0.5 |
| 1 m/s, impratio=10 | implicitfast | 1 | 48.7250509 | 48.7250509 | 1.312e-15 | within | weight_N=9.81; friction_over_normal=0.5 |

## sliding_contact_loss

**Sliding block: speed above which contact is lost (report only).** Quantity: fraction of steps without contact when dragged over a level plane at a fixed speed; D8 predicts 0 below 0.069 m/s and more than 0 above. Model: [`point_contact.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/point_contact.xml). Derivation: [D8](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: n/a.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model > Physical realism and soft contacts.

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| 0.5 x contact-loss speed | implicitfast | 1 | 0 | n/a | n/a | report only | speed_over_contact_loss_speed=0.5 |
| 0.9 x contact-loss speed | implicitfast | 1 | 0 | n/a | n/a | report only | speed_over_contact_loss_speed=0.9 |
| 1.5 x contact-loss speed | implicitfast | 1 | 0.127 | n/a | n/a | report only | speed_over_contact_loss_speed=1.5 |
| 3 x contact-loss speed | implicitfast | 1 | 0.366 | n/a | n/a | report only | speed_over_contact_loss_speed=3 |
| 1 m/s | implicitfast | 1 | 0.798 | n/a | n/a | report only | speed_over_contact_loss_speed=14.56 |

## sliding_stop

**Sliding box: stopping distance.** Quantity: distance a box launched at 2 m/s slides before stopping, mu = 0.5 [m]. Model: [`box.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/box.xml). Derivation: [D7](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.02.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model; Modeling > Solver parameters.

![sliding_stop](plots/sliding_stop.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | Euler | 2 | 0.405970963 | 0.407747197 | 4.356e-03 | within | max_lift_m=0.001579; final_speed=-1.964e-12 |
| elliptic | Euler | 1 | 0.40696309 | 0.407747197 | 1.923e-03 | within | max_lift_m=0.0006074; final_speed=1.394e-13 |
| elliptic | Euler | 0.5 | 0.407455587 | 0.407747197 | 7.152e-04 | within | max_lift_m=0.000372; final_speed=2.484e-13 |
| elliptic | implicit | 2 | 0.405970965 | 0.407747197 | 4.356e-03 | within | max_lift_m=0.001579; final_speed=8.216e-11 |
| elliptic | implicit | 1 | 0.40696309 | 0.407747197 | 1.923e-03 | within | max_lift_m=0.0006074; final_speed=9.608e-11 |
| elliptic | implicit | 0.5 | 0.407455585 | 0.407747197 | 7.152e-04 | within | max_lift_m=0.000372; final_speed=1.508e-10 |
| elliptic | implicitfast | 2 | 0.405970965 | 0.407747197 | 4.356e-03 | within | max_lift_m=0.001579; final_speed=8.216e-11 |
| elliptic | implicitfast | 1 | 0.40696309 | 0.407747197 | 1.923e-03 | within | max_lift_m=0.0006074; final_speed=9.608e-11 |
| elliptic | implicitfast | 0.5 | 0.407455585 | 0.407747197 | 7.152e-04 | within | max_lift_m=0.000372; final_speed=1.507e-10 |
| elliptic | RK4 | 2 | 0.40797304 | 0.407747197 | 5.539e-04 | within | max_lift_m=0.0002956; final_speed=-6.985e-14 |
| elliptic | RK4 | 1 | 0.407967965 | 0.407747197 | 5.414e-04 | within | max_lift_m=0.0001855; final_speed=6.118e-15 |
| elliptic | RK4 | 0.5 | 0.407968712 | 0.407747197 | 5.433e-04 | within | max_lift_m=6.836e-05; final_speed=-2.384e-12 |
| pyramidal | implicitfast | 1 | 0.406978726 | 0.407747197 | 1.885e-03 | within | max_lift_m=0.0009255; final_speed=1.337e-10 |
| elliptic, impratio=10 | implicitfast | 1 | 0.406927704 | 0.407747197 | 2.010e-03 | within | max_lift_m=0.0006444; final_speed=4.039e-11 |

## rolling

**Sphere rolling down an incline.** Quantity: acceleration at 10 degrees [m/s^2]. Model: [`rolling.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/rolling.xml). Derivation: [D9](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.01.

![rolling](plots/rolling.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | Euler | 2 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | Euler | 1 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | Euler | 0.5 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | implicit | 2 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | implicit | 1 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | implicit | 0.5 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | implicitfast | 2 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | implicitfast | 1 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | implicitfast | 0.5 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | RK4 | 2 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | RK4 | 1 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| elliptic | RK4 | 0.5 | 1.21551317 | 1.21677759 | 1.039e-03 | within |  |
| thin shell | implicitfast | 1 | 1.02060684 | 1.02209317 | 1.454e-03 | within |  |
| mu=0.02 (slides) | implicitfast | 1 | 1.51014413 | 1.51026934 | 8.291e-05 | within |  |

## bounce

**Bouncing ball: restitution implied by solref.** Quantity: rebound speed / impact speed. Model: [`point_contact.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/point_contact.xml). Derivation: [D11](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.02.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model; Modeling > Solver parameters.

![bounce](plots/bounce.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| K=1e4, zeta=0.1 | Euler | 4 | 0.73816699 | 0.728032704 | 1.392e-02 | within | contact_steps=8; energy_lost_fraction=0.4551 |
| K=1e4, zeta=0.1 | Euler | 2 | 0.725329218 | 0.728032704 | 3.713e-03 | within | contact_steps=16; energy_lost_fraction=0.4739 |
| K=1e4, zeta=0.1 | Euler | 1 | 0.736180264 | 0.728032704 | 1.119e-02 | within | contact_steps=32; energy_lost_fraction=0.458 |
| K=1e4, zeta=0.1 | Euler | 0.5 | 0.732526364 | 0.728032704 | 6.172e-03 | within | contact_steps=63; energy_lost_fraction=0.4634 |
| K=1e4, zeta=0.1 | Euler | 0.25 | 0.730666518 | 0.728032704 | 3.618e-03 | within | contact_steps=127; energy_lost_fraction=0.4661 |
| K=1e4, zeta=0.1 | implicit | 4 | 0.73816699 | 0.728032704 | 1.392e-02 | within | contact_steps=8; energy_lost_fraction=0.4551 |
| K=1e4, zeta=0.1 | implicit | 2 | 0.725329218 | 0.728032704 | 3.713e-03 | within | contact_steps=16; energy_lost_fraction=0.4739 |
| K=1e4, zeta=0.1 | implicit | 1 | 0.736180264 | 0.728032704 | 1.119e-02 | within | contact_steps=32; energy_lost_fraction=0.458 |
| K=1e4, zeta=0.1 | implicit | 0.5 | 0.732526364 | 0.728032704 | 6.172e-03 | within | contact_steps=63; energy_lost_fraction=0.4634 |
| K=1e4, zeta=0.1 | implicit | 0.25 | 0.730666518 | 0.728032704 | 3.618e-03 | within | contact_steps=127; energy_lost_fraction=0.4661 |
| K=1e4, zeta=0.1 | implicitfast | 4 | 0.73816699 | 0.728032704 | 1.392e-02 | within | contact_steps=8; energy_lost_fraction=0.4551 |
| K=1e4, zeta=0.1 | implicitfast | 2 | 0.725329218 | 0.728032704 | 3.713e-03 | within | contact_steps=16; energy_lost_fraction=0.4739 |
| K=1e4, zeta=0.1 | implicitfast | 1 | 0.736180264 | 0.728032704 | 1.119e-02 | within | contact_steps=32; energy_lost_fraction=0.458 |
| K=1e4, zeta=0.1 | implicitfast | 0.5 | 0.732526364 | 0.728032704 | 6.172e-03 | within | contact_steps=63; energy_lost_fraction=0.4634 |
| K=1e4, zeta=0.1 | implicitfast | 0.25 | 0.730666518 | 0.728032704 | 3.618e-03 | within | contact_steps=127; energy_lost_fraction=0.4661 |
| K=1e4, zeta=0.1 | RK4 | 4 | 0.720362802 | 0.728032704 | 1.054e-02 | within | contact_steps=8; energy_lost_fraction=0.4811 |
| K=1e4, zeta=0.1 | RK4 | 2 | 0.715683954 | 0.728032704 | 1.696e-02 | within | contact_steps=16; energy_lost_fraction=0.4878 |
| K=1e4, zeta=0.1 | RK4 | 1 | 0.725223142 | 0.728032704 | 3.859e-03 | within | contact_steps=32; energy_lost_fraction=0.4741 |
| K=1e4, zeta=0.1 | RK4 | 0.5 | 0.72701896 | 0.728032704 | 1.392e-03 | within | contact_steps=64; energy_lost_fraction=0.4714 |
| K=1e4, zeta=0.1 | RK4 | 0.25 | 0.727915053 | 0.728032704 | 1.616e-04 | within | contact_steps=128; energy_lost_fraction=0.4701 |
| K=1e4, zeta=0 | implicitfast | 1 | 1.01315226 | 1 | 1.315e-02 | within | contact_steps=32; energy_lost_fraction=-0.02648 |
| K=1e4, zeta=0.3 | implicitfast | 1 | 0.397710974 | 0.394994865 | 6.876e-03 | within | contact_steps=33; energy_lost_fraction=0.8418 |
| K=1e4, zeta=1 | implicitfast | 1 | 0 | 0 | 0.000e+00 | within | contact_steps=None |
| K=1e6, zeta=0.1 | implicitfast | 4 | 3.9978213 | 0.742001759 | 4.388e+00 | outside | contact_steps=1; energy_lost_fraction=-14.98 |
| K=1e6, zeta=0.1 | implicitfast | 2 | 1.90742779 | 0.742001759 | 1.571e+00 | outside | contact_steps=2; energy_lost_fraction=-2.638 |
| K=1e6, zeta=0.1 | implicitfast | 1 | 0.692793972 | 0.742001759 | 6.632e-02 | outside | contact_steps=3; energy_lost_fraction=0.52 |
| K=1e6, zeta=0.1 | implicitfast | 0.5 | 0.737367498 | 0.742001759 | 6.246e-03 | within | contact_steps=6; energy_lost_fraction=0.4563 |
| K=1e6, zeta=0.1 | implicitfast | 0.25 | 0.743544589 | 0.742001759 | 2.079e-03 | within | contact_steps=12; energy_lost_fraction=0.4471 |
| solref=(0.01, 0.3) | implicitfast | 1 | 0.425646013 | 0.432808038 | 1.655e-02 | within | contact_steps=9; energy_lost_fraction=0.8188 |

## rest_penetration

**Resting contact: penetration depth.** Quantity: depth of a resting sphere [m]; a rigid contact would give 0. Model: [`point_contact.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/point_contact.xml). Derivation: [D10](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-06.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model; Modeling > Solver parameters.

![rest_penetration](plots/rest_penetration.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| solref=(0.02, 1) | Euler | 4 | 0.0003924 | 0.0003924 | 5.080e-10 | within |  |
| solref=(0.02, 1) | Euler | 2 | 0.0003924 | 0.0003924 | 9.702e-11 | within |  |
| solref=(0.02, 1) | Euler | 1 | 0.0003924 | 0.0003924 | 1.383e-10 | within |  |
| solref=(0.02, 1) | Euler | 0.5 | 0.0003924 | 0.0003924 | 4.744e-10 | within |  |
| solref=(0.02, 1) | Euler | 0.25 | 0.0003924 | 0.0003924 | 3.727e-10 | within |  |
| solref=(0.02, 1) | implicit | 4 | 0.000392399997 | 0.0003924 | 6.650e-09 | within |  |
| solref=(0.02, 1) | implicit | 2 | 0.0003924 | 0.0003924 | 6.165e-10 | within |  |
| solref=(0.02, 1) | implicit | 1 | 0.000392400011 | 0.0003924 | 2.700e-08 | within |  |
| solref=(0.02, 1) | implicit | 0.5 | 0.00039240001 | 0.0003924 | 2.489e-08 | within |  |
| solref=(0.02, 1) | implicit | 0.25 | 0.000392400011 | 0.0003924 | 2.752e-08 | within |  |
| solref=(0.02, 1) | implicitfast | 4 | 0.000392399997 | 0.0003924 | 6.650e-09 | within |  |
| solref=(0.02, 1) | implicitfast | 2 | 0.0003924 | 0.0003924 | 6.165e-10 | within |  |
| solref=(0.02, 1) | implicitfast | 1 | 0.000392400011 | 0.0003924 | 2.700e-08 | within |  |
| solref=(0.02, 1) | implicitfast | 0.5 | 0.00039240001 | 0.0003924 | 2.489e-08 | within |  |
| solref=(0.02, 1) | implicitfast | 0.25 | 0.000392400011 | 0.0003924 | 2.752e-08 | within |  |
| solref=(0.02, 1) | RK4 | 4 | 0.0003924 | 0.0003924 | 2.533e-10 | within |  |
| solref=(0.02, 1) | RK4 | 2 | 0.0003924 | 0.0003924 | 3.549e-10 | within |  |
| solref=(0.02, 1) | RK4 | 1 | 0.0003924 | 0.0003924 | 7.754e-11 | within |  |
| solref=(0.02, 1) | RK4 | 0.5 | 0.0003924 | 0.0003924 | 1.081e-10 | within |  |
| solref=(0.02, 1) | RK4 | 0.25 | 0.0003924 | 0.0003924 | 3.139e-10 | within |  |
| direct K=1e4, B=200 | implicitfast | 1 | 9.81e-05 | 9.81e-05 | 2.181e-10 | within |  |
| default solimp | implicitfast | 1 | 0.000367181849 | 0.000367181842 | 1.743e-08 | within |  |
| solref=(0.002, 1), refsafe raises it to 2h | implicitfast | 2 | 1.5696e-05 | 1.5696e-05 | 6.406e-10 | within |  |

## rest_box

**Resting contact: box on four contacts (report only).** Quantity: depth of a resting box [m]. Model: [`box.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/box.xml). Derivation: [D10](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: n/a.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model; Modeling > Solver parameters.

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | implicitfast | 1 | 9.80999973e-05 | n/a | n/a | report only | contacts=4; single_contact_formula=0.0003924; ratio_to_single_contact=0.25 |
| pyramidal | implicitfast | 1 | 9.81000134e-05 | n/a | n/a | report only | contacts=4; single_contact_formula=0.0003924; ratio_to_single_contact=0.25 |

## collision_velocity

**Two-body elastic collision: velocity exchange.** Quantity: velocity of the struck body [m/s]. Model: [`collision.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/collision.xml). Derivation: [D12](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.01.

![collision_velocity](plots/collision_velocity.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | Euler | 4 | 0.503282696 | 0.5 | 6.565e-03 | within |  |
| elliptic | Euler | 2 | 0.501092994 | 0.5 | 2.186e-03 | within |  |
| elliptic | Euler | 1 | 0.500301259 | 0.5 | 6.025e-04 | within |  |
| elliptic | Euler | 0.5 | 0.500045075 | 0.5 | 9.015e-05 | within |  |
| elliptic | Euler | 0.25 | 0.500017522 | 0.5 | 3.504e-05 | within |  |
| elliptic | implicit | 4 | 0.503282696 | 0.5 | 6.565e-03 | within |  |
| elliptic | implicit | 2 | 0.501092994 | 0.5 | 2.186e-03 | within |  |
| elliptic | implicit | 1 | 0.500301259 | 0.5 | 6.025e-04 | within |  |
| elliptic | implicit | 0.5 | 0.500045075 | 0.5 | 9.015e-05 | within |  |
| elliptic | implicit | 0.25 | 0.500017522 | 0.5 | 3.504e-05 | within |  |
| elliptic | implicitfast | 4 | 0.503282696 | 0.5 | 6.565e-03 | within |  |
| elliptic | implicitfast | 2 | 0.501092994 | 0.5 | 2.186e-03 | within |  |
| elliptic | implicitfast | 1 | 0.500301259 | 0.5 | 6.025e-04 | within |  |
| elliptic | implicitfast | 0.5 | 0.500045075 | 0.5 | 9.015e-05 | within |  |
| elliptic | implicitfast | 0.25 | 0.500017522 | 0.5 | 3.504e-05 | within |  |
| elliptic | RK4 | 4 | 0.500411603 | 0.5 | 8.232e-04 | within |  |
| elliptic | RK4 | 2 | 0.500053218 | 0.5 | 1.064e-04 | within |  |
| elliptic | RK4 | 1 | 0.499956971 | 0.5 | 8.606e-05 | within |  |
| elliptic | RK4 | 0.5 | 0.500008656 | 0.5 | 1.731e-05 | within |  |
| elliptic | RK4 | 0.25 | 0.499999921 | 0.5 | 1.585e-07 | within |  |

## collision_momentum

**Two-body collision: total momentum.** Quantity: max drift of total momentum, relative. Model: [`collision.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/collision.xml). Derivation: [D12](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 1e-12.

![collision_momentum](plots/collision_momentum.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| elliptic | Euler | 4 | 4.4408921e-16 | 0 | 4.441e-16 | within |  |
| elliptic | Euler | 2 | 2.22044605e-16 | 0 | 2.220e-16 | within |  |
| elliptic | Euler | 1 | 4.4408921e-16 | 0 | 4.441e-16 | within |  |
| elliptic | Euler | 0.5 | 4.4408921e-16 | 0 | 4.441e-16 | within |  |
| elliptic | Euler | 0.25 | 1.22124533e-15 | 0 | 1.221e-15 | within |  |
| elliptic | implicit | 4 | 0 | 0 | 0.000e+00 | within |  |
| elliptic | implicit | 2 | 2.22044605e-16 | 0 | 2.220e-16 | within |  |
| elliptic | implicit | 1 | 2.22044605e-16 | 0 | 2.220e-16 | within |  |
| elliptic | implicit | 0.5 | 7.77156117e-16 | 0 | 7.772e-16 | within |  |
| elliptic | implicit | 0.25 | 1.11022302e-15 | 0 | 1.110e-15 | within |  |
| elliptic | implicitfast | 4 | 0 | 0 | 0.000e+00 | within |  |
| elliptic | implicitfast | 2 | 2.22044605e-16 | 0 | 2.220e-16 | within |  |
| elliptic | implicitfast | 1 | 2.22044605e-16 | 0 | 2.220e-16 | within |  |
| elliptic | implicitfast | 0.5 | 7.77156117e-16 | 0 | 7.772e-16 | within |  |
| elliptic | implicitfast | 0.25 | 1.11022302e-15 | 0 | 1.110e-15 | within |  |
| elliptic | RK4 | 4 | 0 | 0 | 0.000e+00 | within |  |
| elliptic | RK4 | 2 | 2.22044605e-16 | 0 | 2.220e-16 | within |  |
| elliptic | RK4 | 1 | 4.4408921e-16 | 0 | 4.441e-16 | within |  |
| elliptic | RK4 | 0.5 | 5.55111512e-16 | 0 | 5.551e-16 | within |  |
| elliptic | RK4 | 0.25 | 4.4408921e-16 | 0 | 4.441e-16 | within |  |

## stack

**Stack of five boxes: drift over 10 s.** Quantity: max sideways drift of the top box [m] (inf = collapsed); a static stack gives 0. Model: [`stack5.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/stack5.xml). Derivation: [D10](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.001.
Departures from rigid-body physics here are a design choice of MuJoCo: see the MuJoCo documentation, Computation > Soft contact model; Modeling > Solver parameters.

![stack](plots/stack.png)

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
| Newton | implicitfast | 1 | 0.000143312505 | 0 | 1.433e-04 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton | implicitfast | 2 | 0.000237124178 | 0 | 2.371e-04 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton | implicitfast | 5 | 9.06537163e-05 | 0 | 9.065e-05 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton | implicitfast | 10 | 0.00027605735 | 0 | 2.761e-04 | within | collapse_time_s=None; sag_m=0.001934 |
| Newton | implicitfast | 20 | 0.000210723701 | 0 | 2.107e-04 | within | collapse_time_s=None; sag_m=0.00513 |
| Newton | Euler | 1 | 8.3517895e-05 | 0 | 8.352e-05 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton | Euler | 2 | 8.0971305e-05 | 0 | 8.097e-05 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton | Euler | 5 | 7.06351159e-05 | 0 | 7.064e-05 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton | Euler | 10 | 6.19981804e-05 | 0 | 6.200e-05 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton | Euler | 20 | 0.000307245178 | 0 | 3.072e-04 | within | collapse_time_s=None; sag_m=0.00513 |
| Newton, 1 iterations | implicitfast | 2 | n/a | 0 | n/a | diverged | collapse_time_s=2.9; sag_m=0.3544 |
| Newton, 3 iterations | implicitfast | 2 | 0.000226136584 | 0 | 2.261e-04 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton, 10 iterations | implicitfast | 2 | 0.000237124178 | 0 | 2.371e-04 | within | collapse_time_s=None; sag_m=0.002047 |
| Newton, 100 iterations | implicitfast | 2 | 0.000237124178 | 0 | 2.371e-04 | within | collapse_time_s=None; sag_m=0.002047 |
| PGS, 1 iterations | implicitfast | 2 | n/a | 0 | n/a | diverged | collapse_time_s=0.9; sag_m=0.1286 |
| PGS, 3 iterations | implicitfast | 2 | n/a | 0 | n/a | diverged | collapse_time_s=4.8; sag_m=0.1081 |
| PGS, 10 iterations | implicitfast | 2 | 0.0231205281 | 0 | 2.312e-02 | outside | collapse_time_s=None; sag_m=0.001815 |
| PGS, 100 iterations | implicitfast | 2 | 0.000327380263 | 0 | 3.274e-04 | within | collapse_time_s=None; sag_m=0.002047 |
| CG, 1 iterations | implicitfast | 2 | n/a | 0 | n/a | diverged | collapse_time_s=3.3; sag_m=0.2776 |
| CG, 3 iterations | implicitfast | 2 | n/a | 0 | n/a | diverged | collapse_time_s=0.7; sag_m=0.09678 |
| CG, 10 iterations | implicitfast | 2 | 0.00308975738 | 0 | 3.090e-03 | outside | collapse_time_s=None; sag_m=0.001805 |
| CG, 100 iterations | implicitfast | 2 | 0.000708010614 | 0 | 7.080e-04 | within | collapse_time_s=None; sag_m=0.001897 |

## chaos_lyapunov

**Chaotic double pendulum: largest Lyapunov exponent.** Quantity: mean exponent over 8 initial conditions [1/s]; reference is the same estimator on the derived equations of motion, not a closed form. Model: [`double_pendulum.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/double_pendulum.xml). Derivation: [D15](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: 0.25.

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 1 | 1.17101968 | 1.45105705 | 1.930e-01 | within | ci95_halfwidth=0.1438; paired_ratio_mean=0.815; paired_ratio_ci95_halfwidth=0.1316 |
|  | implicit | 1 | 77.1837819 | 1.45105705 | 5.219e+01 | outside | ci95_halfwidth=27.03; paired_ratio_mean=52.88; paired_ratio_ci95_halfwidth=18.69 |
|  | implicitfast | 1 | 1.17101968 | 1.45105705 | 1.930e-01 | within | ci95_halfwidth=0.1438; paired_ratio_mean=0.815; paired_ratio_ci95_halfwidth=0.1316 |
|  | RK4 | 1 | 1.40191464 | 1.45105705 | 3.387e-02 | within | ci95_halfwidth=0.1057; paired_ratio_mean=0.9697; paired_ratio_ci95_halfwidth=0.07635 |

## chaos_horizon

**Chaotic double pendulum: agreement horizon (report only).** Quantity: first time the runs at h and h/2 differ by 0.1 rad [s]. Model: [`double_pendulum.xml`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/models/double_pendulum.xml). Derivation: [D15](https://github.com/rkparikh77/simbreak/blob/main/docs/DERIVATIONS.md). Tolerance: n/a.

| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |
|---|---|---|---|---|---|---|---|
|  | Euler | 4 | 1.884 | n/a | n/a | report only |  |
|  | Euler | 2 | 2.1 | n/a | n/a | report only |  |
|  | Euler | 1 | 2.312 | n/a | n/a | report only |  |
|  | Euler | 0.5 | 2.484 | n/a | n/a | report only |  |
|  | Euler | 0.25 | 2.632 | n/a | n/a | report only |  |
|  | Euler | 0.125 | 3.276 | n/a | n/a | report only |  |
|  | RK4 | 4 | 10.696 | n/a | n/a | report only |  |
|  | RK4 | 2 | 12.544 | n/a | n/a | report only |  |
|  | RK4 | 1 | 13.984 | n/a | n/a | report only |  |
|  | RK4 | 0.5 | 15.712 | n/a | n/a | report only |  |
|  | RK4 | 0.25 | 16.808 | n/a | n/a | report only |  |
|  | RK4 | 0.125 | 18.328 | n/a | n/a | report only |  |
