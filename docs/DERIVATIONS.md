# Derivations

Every formula used as an "analytic value" in simbreak is derived here and implemented in
[`src/simbreak/analytic.py`](https://github.com/rkparikh77/simbreak/blob/main/src/simbreak/analytic.py).
Each one is checked against an independent numerical calculation in
[`tests/test_analytic.py`](https://github.com/rkparikh77/simbreak/blob/main/tests/test_analytic.py)
(the test name is given at the end of each section).

Notation: $h$ timestep, $g$ gravitational acceleration, $m$ mass, a dot for a time derivative.

Sections D1 to D6 and D9, D12 to D14 are classical mechanics and numerical analysis; they assume
nothing about the simulator except the update rule that its documentation states. Sections D7, D8,
D10 and D11 start from MuJoCo's documented soft-contact model, because a soft contact is what the
engine sets out to simulate. For those, the report also says what rigid-body physics would give.

---

## D1. Projectile under semi-implicit Euler

**Assumptions.** Point mass (or the centre of mass of a free rigid body), uniform gravity, no drag.

**Exact motion.** $\ddot z = -g$, so $z(T) = z_0 + v_0 T - \tfrac12 g T^2$, and the horizontal
position is $x(T) = x_0 + u_0 T$.

**Discrete motion.** MuJoCo's Euler integrator is semi-implicit: it updates the velocity with the
current acceleration and then the position with the *new* velocity (MuJoCo documentation,
Computation > Numerical integration):

$$v_{n+1} = v_n + h\,a_n, \qquad z_{n+1} = z_n + h\,v_{n+1}.$$

With $a_n = -g$: $v_n = v_0 - n g h$, and

$$z_N = z_0 + h\sum_{n=1}^{N} v_n = z_0 + N h v_0 - g h^2 \frac{N(N+1)}{2}.$$

Put $T = N h$: $z_N = z_0 + v_0 T - \tfrac12 g T^2 - \tfrac12 g T h$. So the height is too low by
exactly

$$\boxed{\Delta z = \tfrac12\, g\, T\, h}$$

and the horizontal position is exact, because the horizontal velocity never changes. The
`implicit` and `implicitfast` integrators differ from Euler only through derivatives of forces
with respect to velocity, which are zero here, so they give the same result.

Classical fourth-order Runge-Kutta integrates polynomials in $t$ of degree up to 4 exactly, and
the solution is a degree-2 polynomial, so RK4 has no truncation error for this problem.

*Test: `test_projectile_euler_error`.*

## D2. Free rigid body: what is conserved

**Assumptions.** One rigid body, no external force or torque. Principal inertias
$I = \mathrm{diag}(I_1, I_2, I_3)$, body-frame angular velocity $\omega$, rotation $R$ (body to
world).

**Linear momentum.** $p = m v$ and $\dot v = 0$. Any integrator that adds $h \cdot 0$ to $v$
keeps $p$ exactly.

**Angular momentum.** Euler's equations in the body frame are

$$I \dot\omega = (I\omega) \times \omega .$$

The world-frame angular momentum is $L = R\,I\omega$. Using $\dot R\,u = R(\omega \times u)$:

$$\dot L = R\left(\omega \times I\omega + I\dot\omega\right) = R\left(\omega \times I\omega + I\omega \times \omega\right) = 0 .$$

**Energy.** $E = \tfrac12\,\omega \cdot I\omega$, so
$\dot E = \omega \cdot I\dot\omega = \omega \cdot (I\omega \times \omega) = 0$.

Unlike linear momentum, these two rely on the *nonlinear* term $(I\omega)\times\omega$ being
integrated exactly, which no fixed-step method does. The error of a method of order $p$ at fixed
$T$ scales as $h^p$: $p = 1$ for the Euler family, $p = 4$ for RK4.

MuJoCo stores the angular part of a free joint's `qvel` in the body frame (checked by a smoke test
before the predictions were written), so $L$ is computed as $R(q)\,(I \omega)$ with $R$ from the
joint quaternion.

*Test: `test_free_body_invariants`.*

## D3. Intermediate-axis instability

**Assumptions.** As D2, with $I_1 < I_2 < I_3$ and the body spinning at rate $w_2$ about axis 2
plus a small perturbation: $\omega = (\epsilon_1, w_2, \epsilon_3)$, $|\epsilon| \ll w_2$.

Euler's equations by component:

$$I_1 \dot\omega_1 = (I_2 - I_3)\,\omega_2\omega_3, \quad
I_2 \dot\omega_2 = (I_3 - I_1)\,\omega_3\omega_1, \quad
I_3 \dot\omega_3 = (I_1 - I_2)\,\omega_1\omega_2 .$$

To first order in $\epsilon$, $\dot\omega_2 = 0$ and

$$\dot\epsilon_1 = \frac{I_2 - I_3}{I_1} w_2\, \epsilon_3, \qquad
\dot\epsilon_3 = \frac{I_1 - I_2}{I_3} w_2\, \epsilon_1 .$$

Differentiate the first and substitute the second:

$$\ddot\epsilon_1 = \frac{(I_2 - I_3)(I_1 - I_2)}{I_1 I_3}\, w_2^2\, \epsilon_1
= \lambda^2 \epsilon_1, \qquad
\boxed{\lambda = w_2\sqrt{\frac{(I_2 - I_1)(I_3 - I_2)}{I_1 I_3}}}$$

Both factors in the numerator are positive, so $\lambda$ is real and the perturbation grows as
$e^{\lambda t}$. For axis 1 or 3 the same steps give a negative coefficient (stable oscillation).

**Measurement.** Start with $\epsilon_1 = \epsilon_3 = 10^{-6}$ and fit the slope of
$\log|\omega_1|$ while $10^{-4} w_2 < |\omega_1| < 10^{-2} w_2$. Below that window the decaying
mode $e^{-\lambda t}$ still contributes; above it the linearisation fails (the neglected terms are
of relative size $\epsilon^2 / w_2^2 \le 10^{-4}$).

*Test: `test_intermediate_axis_rate`.*

## D4. Torque-free symmetric top

**Assumptions.** As D2 with $I_1 = I_2 \ne I_3$.

Euler's third equation gives $\dot\omega_3 = 0$. The first two become

$$\dot\omega_1 = \frac{I_1 - I_3}{I_1}\,\omega_3\,\omega_2, \qquad
\dot\omega_2 = -\frac{I_1 - I_3}{I_1}\,\omega_3\,\omega_1 ,$$

so $\ddot\omega_1 = -\Omega^2 \omega_1$ with

$$\boxed{\Omega = \left|\frac{I_3 - I_1}{I_1}\right| \omega_3}$$

The body-frame angular velocity circles the symmetry axis at rate $\Omega$.

*Test: `test_top_precession_rate`.*

## D5. Pendulum

**Assumptions.** Rigid body on a frictionless hinge; mass $m$, centre of mass at distance $l$ from
the hinge, central inertia $I_c$ about the hinge axis. Inertia about the hinge $J = m l^2 + I_c$
(parallel-axis theorem). The model uses $m = 1$, $l = 1$, $I_c = 0.01$, so $J = 1.01$: it is a
physical pendulum, not a point mass, and the formulas carry $J$.

**Equation of motion.** $J\ddot\theta = -m g l \sin\theta$. Write $\omega_0 = \sqrt{m g l / J}$.

**Energy.** $E = \tfrac12 J \dot\theta^2 - m g l\cos\theta$ is constant. Released from rest at
$\theta_0$:

$$\dot\theta^2 = 2\omega_0^2(\cos\theta - \cos\theta_0)
= 4\omega_0^2\left(k^2 - \sin^2\tfrac{\theta}{2}\right), \qquad k = \sin\tfrac{\theta_0}{2},$$

using $\cos\theta = 1 - 2\sin^2(\theta/2)$.

**Period.** A quarter period takes $\theta$ from $0$ to $\theta_0$:
$T = 4\int_0^{\theta_0} d\theta / \dot\theta$. Substitute $\sin(\theta/2) = k \sin\varphi$, so that
$\tfrac12\cos(\theta/2)\,d\theta = k\cos\varphi\,d\varphi$ and
$\sqrt{k^2 - \sin^2(\theta/2)} = k\cos\varphi$:

$$T = \frac{4}{\omega_0}\int_0^{\pi/2}\frac{d\varphi}{\sqrt{1 - k^2\sin^2\varphi}}
\quad\Rightarrow\quad
\boxed{T = 4\sqrt{\frac{J}{m g l}}\;K(k), \quad k = \sin\frac{\theta_0}{2}}$$

with $K$ the complete elliptic integral of the first kind. (SciPy's `ellipk` takes the parameter
$k^2$.) As $\theta_0 \to 0$, $K \to \pi/2$ and $T \to 2\pi/\omega_0$.

**Angle as a function of time.** The same substitution gives $\dot\varphi = -\omega_0
\sqrt{1 - k^2 \sin^2\varphi}$ with $\varphi(0) = \pi/2$, whose solution is the Jacobi amplitude:
$\sin\varphi = \mathrm{sn}(K - \omega_0 t, k) = \mathrm{cd}(\omega_0 t, k)$. So

$$\boxed{\theta(t) = 2\arcsin\!\left(k\,\frac{\mathrm{cn}(\omega_0 t, k)}{\mathrm{dn}(\omega_0 t, k)}\right)}$$

**Why the Euler period converges at order 2.** For a hinge, the acceleration depends only on the
angle, $a(\theta)$. Eliminating the velocity from the semi-implicit Euler update of D1 gives

$$\theta_{n+1} - 2\theta_n + \theta_{n-1} = h^2 a(\theta_n),$$

which is the Störmer (leapfrog) scheme, second-order accurate in the positions. The sequence
$\theta_n$ is therefore a second-order accurate trajectory, but of slightly different initial data:
leapfrog expects the velocity at the half step, $v_{1/2} \approx v_0 + \tfrac{h}{2}a_0$, and Euler
supplies $v_1 = v_0 + h a_0$. The difference is a velocity offset $\tfrac{h}{2} a_0$, which shifts
the energy by $J v_0 \tfrac{h}{2} a_0 + \tfrac12 J (\tfrac{h}{2} a_0)^2$. For a release from rest
($v_0 = 0$) the shift is $O(h^2)$, so amplitude and period are both second-order accurate. This is
the case tested. For a start with $v_0 \ne 0$ the amplitude, and with it the period of a nonlinear
pendulum, would be off at first order. The *state* at a fixed time is first-order in either case,
because the stored velocity $v_n$ is the half-step velocity relabelled.

**Why the Euler energy error stays bounded.** The scheme above is symplectic for a Hamiltonian
$p^2/2J + V(\theta)$ and conserves a modified energy $\tilde E = E + O(h)$ over exponentially long
times (Hairer, Lubich, Wanner, *Geometric Numerical Integration*, ch. IX). The true energy then
oscillates within $O(h)$ of its initial value instead of drifting. RK4 is not symplectic and
loses energy steadily; D14 shows the rate is $\propto h^5$ for a linear oscillator.

**One hinge has no velocity-dependent force.** The generalised bias force of a single body on a
fixed hinge is only gravity, so the velocity derivatives used by `implicit` and `implicitfast` are
zero and all three Euler-family integrators give the same trajectory.

*Tests: `test_pendulum_period_limits`, `test_pendulum_period_quadrature`, `test_pendulum_angle_solves_ode`.*

## D6. Double pendulum

**Assumptions.** Two rigid links in a vertical plane, frictionless hinges. Link 1: mass $m_1$,
centre of mass at distance $l_1$ from hinge 1, central inertia $I_1$; hinge 2 at distance $L_1$
from hinge 1. Link 2: mass $m_2$, centre of mass at distance $l_2$ from hinge 2, central inertia
$I_2$. $\theta_1, \theta_2$ are the absolute angles of the links from the downward vertical.
(MuJoCo's second joint coordinate is the relative angle $q_2 = \theta_2 - \theta_1$; the code
converts.)

**Kinetic energy.** Link 1 rotates about a fixed point: $T_1 = \tfrac12 (I_1 + m_1 l_1^2)
\dot\theta_1^2$. The centre of mass of link 2 is at
$(L_1 \sin\theta_1 + l_2 \sin\theta_2,\; -L_1\cos\theta_1 - l_2\cos\theta_2)$, with speed squared
$L_1^2\dot\theta_1^2 + l_2^2\dot\theta_2^2 + 2 L_1 l_2 \dot\theta_1\dot\theta_2\cos(\theta_1 - \theta_2)$,
and it spins at $\dot\theta_2$. With

$$A = I_1 + m_1 l_1^2 + m_2 L_1^2, \quad D = I_2 + m_2 l_2^2, \quad C = m_2 L_1 l_2, \quad \Delta = \theta_1 - \theta_2,$$

$$T = \tfrac12 A\dot\theta_1^2 + \tfrac12 D\dot\theta_2^2 + C\,\dot\theta_1\dot\theta_2\cos\Delta .$$

**Potential energy.** $V = -G_1\cos\theta_1 - G_2\cos\theta_2$ with
$G_1 = (m_1 l_1 + m_2 L_1) g$, $G_2 = m_2 l_2 g$.

**Lagrange's equations.** For $\theta_1$:
$\frac{d}{dt}\frac{\partial T}{\partial\dot\theta_1} = A\ddot\theta_1 + C\ddot\theta_2\cos\Delta - C\dot\theta_2\sin\Delta\,(\dot\theta_1 - \dot\theta_2)$
and $\frac{\partial T}{\partial\theta_1} = -C\dot\theta_1\dot\theta_2\sin\Delta$. The
$\dot\theta_1\dot\theta_2$ terms cancel, leaving

$$A\ddot\theta_1 + C\cos\Delta\,\ddot\theta_2 = -C\sin\Delta\,\dot\theta_2^2 - G_1\sin\theta_1 .$$

For $\theta_2$:
$\frac{d}{dt}\frac{\partial T}{\partial\dot\theta_2} = D\ddot\theta_2 + C\ddot\theta_1\cos\Delta - C\dot\theta_1\sin\Delta\,(\dot\theta_1 - \dot\theta_2)$
and $\frac{\partial T}{\partial\theta_2} = +C\dot\theta_1\dot\theta_2\sin\Delta$, so

$$C\cos\Delta\,\ddot\theta_1 + D\ddot\theta_2 = +C\sin\Delta\,\dot\theta_1^2 - G_2\sin\theta_2 .$$

This $2\times2$ linear system is solved for the accelerations (determinant
$AD - C^2\cos^2\Delta > 0$).

**Reference solution.** There is no closed form. The reference state is an adaptive
Runge-Kutta solve (DOP853, relative tolerance $10^{-13}$) of these equations, which is independent
of MuJoCo. It is a numerical reference, and the report labels it so.

**Integrators: velocity form and momentum form of semi-implicit Euler.** MuJoCo's Euler update
(documentation, Computation > Numerical integration, the "semi-implicit Euler" equation) is
semi-implicit in the generalised *velocity*:

$$v^+ = v + h\,a(q, v), \qquad q^+ = q + h\,v^+ .$$

The symplectic Euler method of geometric integration is semi-implicit in the canonical *momentum*
$p = M(q)\,v$. With $H(q, p) = \tfrac12 p^\top M(q)^{-1} p + V(q)$:

$$p^+ = p - h\,\frac{\partial H}{\partial q}(q, p^+), \qquad q^+ = q + h\,M(q)^{-1} p^+ .$$

When $M$ is constant (the single hinge of D5, a point mass, a slide joint) the two are the same
map. Here $M = \begin{pmatrix} A & C\cos\Delta\\ C\cos\Delta & D\end{pmatrix}$ depends on the
configuration, the two maps differ at $O(h^2)$ per step, and the velocity form is not symplectic,
so nothing bounds its energy error over long times. For the momentum form, using
$\partial_\Delta\left(\tfrac12 p^\top M^{-1} p\right) = -\tfrac12 v^\top(\partial_\Delta M)\,v
= C\sin\Delta\,v_1 v_2$ with $v = M^{-1}p$:

$$\frac{\partial H}{\partial\theta_1} = C\sin\Delta\,v_1 v_2 + G_1\sin\theta_1, \qquad
\frac{\partial H}{\partial\theta_2} = -C\sin\Delta\,v_1 v_2 + G_2\sin\theta_2 ,$$

and the first equation is solved for $p^+$ by fixed-point iteration
(`DoublePendulum.symplectic_euler_step`). This is not a MuJoCo integrator. It is used once, as a
control: at the same timestep it keeps the energy of this system bounded where the velocity form
does not (numbers in NOTE.md, section 3.2), which locates the long-run energy change in the
documented choice of update and not in its implementation. Semi-implicit Euler in velocities is a
standard and deliberate choice for a simulator: it is explicit, needs no momentum bookkeeping and
no iteration, and works unchanged with constraints and actuators.

*Tests: `test_double_pendulum_energy_conserved`, `test_double_pendulum_small_angle_modes`,
`test_symplectic_euler_holds_energy_where_velocity_form_drifts`.*

## D7. Coulomb friction on an incline; the pyramidal cone

**Assumptions.** A block that cannot rotate, on a plane inclined at $\theta$; Coulomb friction with
coefficient $\mu$; rigid contact. (The suite tilts gravity instead of the plane.)

Normal to the plane the block does not accelerate: $f_n = m g\cos\theta$. Along the plane the load
is $m g\sin\theta$ and friction supplies at most $\mu f_n$. The block stays put while
$\tan\theta \le \mu$, and above that slides with

$$\boxed{a = g(\sin\theta - \mu\cos\theta)}$$

**Operational threshold.** Because a soft friction model creeps (D8), "starts to slide" is defined
by acceleration: the smallest angle at which the mean acceleration over $[0.5, 1.0]$ s exceeds
$a_c = 10^{-3} g$. Setting $a = a_c$ and writing
$\sin\theta - \mu\cos\theta = \sqrt{1 + \mu^2}\,\sin(\theta - \arctan\mu)$:

$$\boxed{\theta^* = \arctan\mu + \arcsin\frac{a_c / g}{\sqrt{1 + \mu^2}}}$$

**Stopping distance.** On level ground a body launched at $v_0$ decelerates at $\mu g$ and stops
after $v_0^2 / (2\mu g)$.

**Pyramidal cone.** With `cone="pyramidal"` MuJoCo represents the contact force as a non-negative
combination of the four edges $n \pm \mu t_1$, $n \pm \mu t_2$, where $t_1, t_2$ are the tangent
axes of the contact frame (our reading of the MuJoCo documentation, Computation > Friction cones;
the direction dependence derived from it is confirmed by case `incline_threshold`). With weights
$\lambda_i^\pm \ge 0$: $f_n = \sum\lambda$, $f_{t_i} = \mu(\lambda_i^+ - \lambda_i^-)$, hence

$$|f_{t_1}| + |f_{t_2}| \le \mu f_n .$$

This square is inscribed in the Coulomb disc $\|f_t\| \le \mu f_n$. In a direction at angle
$\phi$ to $t_1$, $f_t = F(\cos\phi, \sin\phi)$ and the largest $F$ is

$$\boxed{\mu_{\text{eff}}(\phi) = \frac{\mu}{|\cos\phi| + |\sin\phi|}}$$

which equals $\mu$ along an axis and $\mu/\sqrt2$ on the diagonal. The elliptic cone has
$\mu_{\text{eff}} = \mu$ in every direction.

*Tests: `test_slip_threshold`, `test_effective_mu`.*

## D8. Soft friction: creep, and the normal force of a sliding contact

**Starting point: MuJoCo's contact model**, as we read the MuJoCo documentation (Computation >
Constraint model and Modeling > Solver parameters). The evidence that this reading is right is
that the two results derived from it below match the engine to round-off (cases `incline_creep`
and `sliding_normal_force`). For the active constraint rows the contact force $f$ solves

$$\min_{f \in \mathcal K}\; \tfrac12 f^\top (A + R) f + f^\top (a_0 - a_{\text{ref}}) \tag{8.1}$$

where $a_0$ is the acceleration of the contact point without the contact force, $A$ maps force to
contact-space acceleration ($a_1 = a_0 + A f$), $\mathcal K$ is the friction cone, the regulariser
is $R = \frac{1-d}{d}\hat A$ with $\hat A$ the engine's diagonal approximation of $A$ and
$d \in (0,1)$ the impedance, and the reference acceleration is
$a_{\text{ref}} = -b\,v - k\,d\,r$ for the normal row ($r$ = signed distance, negative in
penetration) and $a_{\text{ref}} = -b\,v$ for friction rows, which have no position term. With
the elliptic cone the friction rows use $R_t = R_n / \texttt{impratio}$.

**Assumptions for the closed forms.** One contact on a point mass that cannot rotate (model
`point_contact.xml`), so $A = \hat A = \frac1m \mathbb 1$; constant impedance
($\texttt{solimp}$ with $d_{\min} = d_{\max} = d$); elliptic cone; positive-format
$\texttt{solref} = (t_c, \zeta)$, for which $b = 2/(d\,t_c)$ and $k d^2 = 1/(t_c^2\zeta^2)$. Write
$\iota$ for `impratio`, and $B = d\,b = 2/t_c$.

**Inside the cone.** If the minimiser of (8.1) is in the interior of $\mathcal K$ the problem is
unconstrained and row by row $(A + R) f = a_{\text{ref}} - a_0$, i.e.
$a_1 + R f = a_{\text{ref}}$.

*Creep.* Take a stuck block under a tangential load, $a_{0,t} = g\sin\theta$. In steady state the
tangential acceleration is zero, $a_{1,t} = 0$, so the friction force balances the load,
$f_t = -m g\sin\theta$, and the friction row reads $R_t f_t = -b v_t$:

$$v_t = \frac{R_t\, m g\sin\theta}{b}
= \frac{1-d}{d\,m\,\iota}\cdot m g \sin\theta\cdot\frac{d\,t_c}{2}
\quad\Rightarrow\quad
\boxed{v_{\text{creep}} = \frac{(1-d)\,g\sin\theta\;t_c}{2\,\iota}}$$

A stuck contact therefore slides at a constant small speed, proportional to the load and to
$t_c$, and inversely proportional to `impratio`. Rigid Coulomb friction gives $0$. This is
documented behaviour (Overview > Softness and slip; Modeling > Solver parameters > Friction;
Modeling > Preventing slip, "Slow slippage", which says that a persistent tangential load gives a
steady slip velocity in the elliptic model and that this is expected).

**On the cone.** When the block slides, the minimiser lies on the cone surface. On level ground
with sliding velocity $v_t > 0$ along a tangent axis, symmetry puts the force on the ray
$f = \lambda\,(1, -\mu)$ (normal, tangential), $\lambda = f_n \ge 0$. Substituting into (8.1):

$$\tfrac12\lambda^2\left[\left(\tfrac1m + R_n\right) + \mu^2\left(\tfrac1m + R_t\right)\right]
+ \lambda\left[(a_{0,n} - a_{\text{ref},n}) - \mu\,(a_{0,t} - a_{\text{ref},t})\right].$$

Here $\tfrac1m + R_n = \tfrac{1}{d m}$ and
$\tfrac1m + R_t = \tfrac1m\left(1 + \tfrac{1-d}{d\,\iota}\right)$. Minimising over $\lambda$:

$$f_n = d\,m\;\frac{(a_{\text{ref},n} - a_{0,n}) + \mu\,(a_{0,t} - a_{\text{ref},t})}
{1 + \mu^2\left(d + \frac{1-d}{\iota}\right)} .$$

Take the block at its resting depth $r_0$ (D10) with no normal velocity. Then
$a_{0,n} = -g$ and $a_{\text{ref},n} = -k d\,r_0 = (1-d)g/d$, so
$a_{\text{ref},n} - a_{0,n} = g/d$. On level ground $a_{0,t} = 0$ and
$a_{\text{ref},t} = -b v_t = -B v_t / d$. Therefore

$$\boxed{f_n = m\,\frac{g + \mu B\,v_t}{1 + \mu^2\left(d + \frac{1-d}{\iota}\right)}, \qquad B = \frac{2}{t_c}}$$

and $f_t = \mu f_n$. The friction row's reference acceleration asks for the sliding to be stopped
within a time of order $t_c$; the only way to get more friction on the cone is more normal force,
so the optimiser raises the normal force with the sliding speed. For $\mu = 0.5$, $t_c = 0.02$ s,
$d = 0.9$ and $v_t = 1$ m/s this is $47.8$ N on a body that weighs $9.81$ N. The surplus pushes
the body out of the surface, after which it is in free flight until it lands again, so sustained
sliding of a point contact proceeds as a series of small hops. The time-averaged normal force must
still equal the weight (the body does not leave on average), and $f_t = \mu f_n$ holds at every
instant, so the time-averaged friction is still $\mu m g$: stopping distances and long-window
accelerations follow Coulomb's law, but short-window ones do not.

**Where the cone is reached, and where contact is lost.** Write $c = d + \frac{1-d}{\iota}$.
Inside the cone the tangential row is unconstrained. At the resting depth on level ground
($a_{0,t} = 0$) it reads $\left(\tfrac1m + R_t\right) f_t = -b\,v_t$, so

$$|f_t| = \frac{m B\,v_t}{c}, \qquad f_n = m g :$$

friction proportional to speed, not to load. It reaches the cone, $|f_t| = \mu m g$, at

$$\boxed{v_1 = \frac{\mu g\,c}{B} = \tfrac12\,\mu g\,c\,t_c}$$

At $v_1$ the on-cone formula above also gives $f_n = m g$, so the two regimes join continuously
(the on-cone formula is not valid below $v_1$, which is why its $v_t \to 0$ limit is below the
weight). Above $v_1$ the normal force at the resting depth exceeds the weight and the body rises.
It can settle at a shallower depth $|r|$ if the on-cone force there equals the weight. With
$a_{\text{ref},n} - a_{0,n} = K|r|/d + g$ in the general expression for $f_n$:

$$m\,\frac{K|r| + d\,g + \mu B\,v_t}{1 + \mu^2 c} = m g
\quad\Rightarrow\quad K|r| = g\,(1 - d + \mu^2 c) - \mu B\,v_t ,$$

which has a solution $|r| \ge 0$ only for

$$\boxed{v_t \le v_2 = \frac{g\,(1 - d + \mu^2 c)}{\mu B} = \frac{g\,(1 - d + \mu^2 c)\,t_c}{2\mu}}$$

Above $v_2$ no steady sliding contact exists for this model: the body leaves the surface, falls
back and is pushed out again. For $\mu = 0.5$, $d = 0.9$, $t_c = 0.02$ s, $\iota = 1$:
$v_1 = 0.049$ m/s and $v_2 = 0.069$ m/s. Both scale with $t_c$, so a softer contact (larger
$t_c$) slides smoothly up to a higher speed. Case `sliding_contact_loss` drags the body at a fixed
speed and finds no loss of contact at $0.5\,v_2$ and $0.9\,v_2$ and loss of contact at
$1.5\,v_2$ and above. The derivation is for one contact with the elliptic cone and constant
impedance; that the same behaviour appears for a box on four contacts, the pyramidal cone, the
default `solimp` and with `noslip` iterations is measured, not derived (case
`incline_acceleration`, variants).

The convex contact model's coupling of sliding to normal motion is documented in general terms
(MuJoCo documentation, Computation > Soft contact model > Physical realism and soft contacts,
which notes that complementarity can be violated and that starting to slip requires some normal
motion). The formula above quantifies it for one contact.

*Tests: `test_creep_matches_contact_qp`, `test_sliding_normal_force_matches_contact_qp`,
`test_sliding_liftoff_speeds_match_contact_qp` (all solve (8.1) numerically for a point mass and
compare).*

## D9. Rolling without slipping

**Assumptions.** A round body of radius $r$, mass $m$, central inertia $I = \beta m r^2$, rolling
down an incline of angle $\theta$ without slipping; no rolling resistance.

Along the incline: $m a = m g\sin\theta - F$. About the centre: $I\alpha = F r$. No slip:
$a = \alpha r$. So $F = \beta m a$ and

$$\boxed{a = \frac{g\sin\theta}{1 + \beta}}$$

$\beta = 2/5$ for a solid sphere ($a = \tfrac57 g\sin\theta$), $2/3$ for a thin spherical shell
($a = \tfrac35 g\sin\theta$). The friction needed is $F = \frac{\beta}{1+\beta} m g\sin\theta$,
which must not exceed $\mu m g\cos\theta$: rolling without slipping requires

$$\mu \ge \frac{\beta}{1+\beta}\tan\theta \quad(= \tfrac27\tan\theta \text{ for a solid sphere}).$$

Below that the sphere slides and its centre accelerates at $g(\sin\theta - \mu\cos\theta)$ (D7).
The soft-friction creep of D8 adds a constant slip velocity at the contact, which does not change
the acceleration.

*Test: `test_rolling_acceleration`.*

## D10. Soft contact in the normal direction; resting penetration

**Assumptions.** As D8: one frictionless-in-effect contact on a point mass, so the normal row is a
scalar with $A = \hat A = 1/m$ and $R = \frac{1-d}{d}\frac1m$.

While the contact force is positive the normal row of (8.1) is unconstrained:
$(A + R) f = a_{\text{ref}} - a_0$, so $f = d\,m\,(a_{\text{ref}} - a_0)$ and

$$a_1 = a_0 + \frac{f}{m} = (1 - d)\,a_0 + d\,a_{\text{ref}} . \tag{10.1}$$

This is equation (1) of Modeling > Solver parameters. With $a_0 = -g$ and
$a_{\text{ref}} = -b\dot r - k\,d\,r$:

$$\ddot r + B\,\dot r + K\,r = -(1-d)\,g, \qquad B = d\,b, \quad K = k\,d^2 . \tag{10.2}$$

So the contact is a spring-damper acting on the *acceleration*, independent of the mass, and it
only feels the fraction $(1-d)$ of gravity.

**Parameters.** From Modeling > Solver parameters, with constant impedance $d$:

| `solref` format | $K$ | $B$ |
|---|---|---|
| positive, $(t_c, \zeta)$ | $1/(t_c^2\zeta^2)$ | $2/t_c$ |
| direct, $(-\kappa, -\beta)$ | $\kappa$ | $\beta$ |

For the positive format the damping ratio is $B/(2\sqrt K) = \zeta$. Unless `refsafe` is disabled,
MuJoCo replaces $t_c$ by $\max(t_c, 2h)$, so the simulated stiffness depends on the timestep
whenever $t_c < 2h$.

**Resting depth.** Set $\ddot r = \dot r = 0$ in (10.2):

$$\boxed{|r_0| = \frac{(1-d)\,g}{K}} \;=\; (1-d)\,g\,t_c^2\zeta^2 \text{ (positive format)}.$$

A rigid contact gives $0$. Because this is a fixed point of the dynamics, it does not depend on the
integrator or the timestep (other than through `refsafe`).

**Variable impedance.** With the default `solimp` the impedance $d(r)$ rises from $d_{\min}$ to
$d_{\max}$ over a penetration `width`. MuJoCo defines $k$ from $d_{\max}$,
$k = 1/(d_{\max}^2 t_c^2\zeta^2)$, and (10.1) holds with $d = d(r)$, so the resting depth solves

$$|r_0| = \frac{(1 - d(r_0))\,g\,d_{\max}^2\,t_c^2\zeta^2}{d(r_0)^2},$$

a scalar equation solved by bracketing.

**Several contacts (box).** A box at rest on $n$ symmetric contacts carries $f_i = m g/n$ on each.
Each row has its own regulariser $R_i = \frac{1-d}{d}\hat A_{ii}$, and at rest ($a_1 = 0$) the row
reads $R_i f_i = a_{\text{ref}} = -k d\,r$, so

$$|r_0| = \frac{R_i\,m g}{n\,k\,d} .$$

If $\hat A_{ii} = 1/m$ (the translational part only), this gives
$|r_0| = (1-d)\,g\,t_c^2\zeta^2 / n$: a box on four contacts would sink a quarter as far as a
sphere of the same mass on one. The value of $\hat A_{ii}$ is an engine detail that is not derived
here, so this case is report-only; the measured ratio is in the report.

*Tests: `test_rest_penetration`, `test_solref_to_KB`.*

## D11. Restitution implied by `solref`

**Assumptions.** As D10. The ball reaches the surface ($r = 0$) with speed $v_{\text{in}}$ at
$t = 0$.

**Contact phase.** (10.2) with $r(0) = 0$, $\dot r(0) = -v_{\text{in}}$. Put $c = (1-d)g$ and
$y = r + c/K$, so $\ddot y + B\dot y + K y = 0$ with $y(0) = c/K$, $\dot y(0) = -v_{\text{in}}$.
With the roots $\lambda_\pm = \tfrac12\left(-B \pm \sqrt{B^2 - 4K}\right)$ (complex when
under-damped):

$$y(t) = \alpha e^{\lambda_+ t} + \beta e^{\lambda_- t}, \qquad
\alpha = \frac{\dot y(0) - \lambda_- y(0)}{\lambda_+ - \lambda_-}, \quad \beta = y(0) - \alpha .$$

**When the contact ends.** A contact can only push. From D10, $f = d\,m\,(a_{\text{ref}} - a_0)
= m\,(d\,g - B\dot r - K r)$, so the contact phase ends at the first time $t_c$ at which either

$$B\,\dot r + K\,r = d\,g \quad\text{(the force reaches zero)}, \qquad\text{or}\qquad r = 0 .$$

With damping, the first happens while the ball is still inside the surface ($r(t_c) < 0$): the
damper would have to pull, and cannot. $t_c$ is the one quantity found numerically (a scalar root
of the closed-form expression).

**Free-flight phase.** From depth $|r(t_c)|$ the ball rises under gravity alone, reaching the
surface with $v_{\text{out}}^2 = \dot r(t_c)^2 + 2 g\,r(t_c)$ (note $r(t_c) \le 0$). Then

$$\boxed{e = \frac{v_{\text{out}}}{v_{\text{in}}} = \frac{\sqrt{\dot r(t_c)^2 + 2 g\,r(t_c)}}{v_{\text{in}}}}$$

and the fraction of kinetic energy lost in the bounce is $1 - e^2$.

**Check: no gravity.** With $g = 0$ and $\zeta = B/(2\sqrt K) < 1/\sqrt2$, the force vanishes
where $\ddot r = 0$, which gives the classical result for a linear spring-dashpot that cannot pull
(Schwager and Pöschel, *Granular Matter* 9, 2007):

$$e = \exp\!\left[-\frac{\zeta}{\sqrt{1-\zeta^2}}\left(\pi - \arctan\frac{2\zeta\sqrt{1-\zeta^2}}{1 - 2\zeta^2}\right)\right].$$

**Check: no damping.** With $B = 0$ the contact phase conserves
$\tfrac12\dot r^2 + \tfrac12 K r^2 + c\,r$, which returns to its initial value at $r = 0$, so
$e = 1$.

**Assumption not derived.** The contact is assumed not to re-engage during the free-flight phase.

*Tests: `test_restitution_limits`, `test_restitution_matches_event_integration`.*

## D12. Two-body elastic collision

**Assumptions.** Two spheres on a line, masses $m_1, m_2$, velocities $v_1$ and $0$; no gravity;
the contact has no damping ($B = 0$).

**Momentum.** The contact applies $+f$ to one body and $-f$ to the other. Every integrator in the
suite updates velocities by a linear combination of forces divided by mass, so the change in
$m_1 v_1 + m_2 v_2$ over a step is a linear combination of $(f - f) = 0$: total momentum is
conserved to round-off whatever the timestep.

**Contact dynamics.** For the gap $r$ between the spheres, $A = \frac1{m_1} + \frac1{m_2}$ and
$R = \frac{1-d}{d}A$, so (10.1) holds again with $a_0 = 0$: $\ddot r = -K r$. The collision lasts
half a period, $\pi/\sqrt K$, whatever the masses, and is conservative, so kinetic energy is
restored when the spheres part.

**Outcome.** Conservation of momentum and of kinetic energy give

$$v_1' = \frac{m_1 - m_2}{m_1 + m_2}\,v_1, \qquad \boxed{v_2' = \frac{2 m_1}{m_1 + m_2}\,v_1}$$

*Test: `test_elastic_collision`.*

## D13. Mass-spring-damper

**Assumptions.** $m\ddot x + c\dot x + k x = 0$, under-damped ($c^2 < 4km$).

Try $x = e^{st}$: $m s^2 + c s + k = 0$, $s = -\gamma \pm i\omega_d$ with

$$\boxed{\gamma = \frac{c}{2m}, \qquad \omega_d = \sqrt{\frac{k}{m} - \left(\frac{c}{2m}\right)^2}}$$

**Measurement.** $\omega_d = 2\pi/$(mean spacing of upward zero crossings). The velocity at
successive upward crossings falls by $e^{-\gamma\,\Delta t}$, so
$\gamma = \ln(v_i/v_j)/(t_j - t_i)$. Crossing times come from the cubic Hermite interpolant through
position and velocity at the two neighbouring samples, with interpolation error $O(h^4)$.

*Test: `test_damped_oscillator`, `test_up_crossings`.*

## D14. Stability boundary of the integrators on a mass-spring-damper

**Assumptions.** The linear system of D13; exact arithmetic. "Stable" means all eigenvalues of the
one-step map have modulus at most 1. For a real $2\times2$ map with trace $\tau$ and determinant
$\delta$ the roots of $\rho^2 - \tau\rho + \delta = 0$ lie in the unit disc if and only if
$|\delta| \le 1$ and $|\tau| \le 1 + \delta$ (Jury conditions).

**Euler with implicit damping (MuJoCo's default), `implicit` and `implicitfast`.** By default
MuJoCo's Euler integrator treats joint damping implicitly (documentation, Computation > Numerical
integration; flag `eulerdamp`): $(m + h c)(v^+ - v) = h(-c v - k x)$, then $x^+ = x + h v^+$.
The implicit integrators solve $(M - h\,\partial f/\partial v)(v^+ - v) = h f$ with
$\partial f/\partial v = -c$, which is the same equation for this system; the spring force is
position-dependent and stays explicit in all of them. With
$\alpha = \frac{h^2 k}{m + hc}$ and $\beta = \frac{hc}{m + hc}$:

$$v^+ = (1-\beta)v - \frac{\alpha}{h}x, \qquad x^+ = (1-\alpha)x + h(1-\beta)v ,$$

$\tau = 2 - \alpha - \beta$, $\delta = (1-\alpha)(1-\beta) + \alpha(1-\beta) = 1 - \beta \in (0, 1]$.
The binding condition is $\tau \ge -(1+\delta)$: $\alpha \le 4 - 2\beta$, i.e.
$h^2 k \le 4m + 2hc$:

$$\boxed{h_{\max} = \frac{c + \sqrt{c^2 + 4km}}{k}}$$

**Euler with explicit damping (`eulerdamp` disabled).** $v^+ = v + \frac hm(-cv - kx)$. Now
$\alpha' = h^2k/m$, $\beta' = hc/m$, $\tau = 2 - \alpha' - \beta'$, $\delta = 1 - \beta'$, and
$\alpha' \le 4 - 2\beta'$ gives $h^2 k + 2hc \le 4m$:

$$\boxed{h_{\max} = \frac{-c + \sqrt{c^2 + 4km}}{k}}$$

(the condition $|\delta| \le 1$, $h \le 2m/c$, is weaker). With $c = 0$ both reduce to
$h_{\max} = 2/\omega$, $\omega = \sqrt{k/m}$. Damping *raises* the limit when it is implicit and
*lowers* it when it is explicit.

**RK4.** For a linear system RK4 multiplies each eigen-component by
$R(z) = 1 + z + \tfrac{z^2}{2} + \tfrac{z^3}{6} + \tfrac{z^4}{24}$ with $z = h s$,
$s = -\gamma \pm i\omega_d$. The limit is the smallest $h > 0$ with $|R(hs)| = 1$, a scalar root.
For $c = 0$, $z = iy$ and $|R(iy)|^2 = 1 - \tfrac{y^6}{72} + \tfrac{y^8}{576}$, which is at most 1
exactly when $y^2 \le 8$:

$$\boxed{h_{\max} = \frac{2\sqrt2}{\omega} \quad (c = 0)}$$

**What Euler does below the limit.** The eigenvalues $\rho$ of the one-step map above give the
frequency and decay rate the integrator actually produces: $\tilde\omega = |\arg\rho| / h$,
$\tilde\gamma = -\ln|\rho| / h$ (`euler_discrete_oscillator`). From
$|\rho|^2 = \delta = 1 - \beta$ and $\cos(\tilde\omega h) = \tau / (2\sqrt\delta)$:
with $c = 0$, $\cos(\tilde\omega h) = 1 - \tfrac12 h^2\omega^2$, so
$\tilde\omega = \omega\,(1 + h^2\omega^2/24 + \dots)$, a second-order frequency error (the
leapfrog property of D5). With $c \ne 0$ the terms in $\beta = hc/(m + hc)$ enter at first order,
so both frequency and decay rate are first-order accurate. (The prediction file said order 2 for
the damped frequency; that was wrong.)

**Energy drift of RK4.** For $c = 0$, $|R(iy)|^2 = 1 - y^6/72 + \dots$ means the amplitude shrinks
by a factor $1 - (h\omega)^6/144$ per step, i.e. the energy decays at a rate $\propto h^5$ per unit
time. The phase is $\arg R(iy) = y - y^5/120 + \dots$, a relative frequency error of
$(h\omega)^4/120$: fourth order. So for a linear oscillator the energy converges at order 5 and
the frequency at order 4. This is derived for the linear case only. The measured pendulum energy
order (4.96) and small-amplitude period order (4.00 at 0.1 rad, with the error at $h = 40$ ms
within 2% of $(h\omega_0)^4/120$) agree with it.

**The RK4 period slope at 2 rad is not an order.** A fit over the swept steps gives 5.6 there.
The signed error explains it. A nonlinear pendulum's period grows with amplitude, so the two
effects above pull the measured mean period in opposite directions: the phase error makes each
swing too slow, a relative error $+a\,h^4$ that does not depend on the record length, and the
amplitude decay ($\propto h^5$ per unit time) makes later swings smaller and therefore faster, a
relative error $-b\,h^5$ that grows with the record length. At 0.1 rad the period barely depends
on amplitude and only the first term is visible. At 2 rad, over the 40 s record, the measured
signed errors are $-6.4\times10^{-6}$, $-1.7\times10^{-7}$, $-3.6\times10^{-9}$,
$-5.1\times10^{-12}$ and $+6.6\times10^{-12}$ at $h = 40, 20, 10, 5, 2.5$ ms: they fit
$a h^4 - b h^5$ with $a = 0.35\ \mathrm{s^{-4}}$, $b = 71\ \mathrm{s^{-5}}$ at all five steps,
and change sign near $h = a/b \approx 5$ ms. The first swing alone is too slow and the last
swing too fast at every step from 20 ms down. So the slope of $\log|\text{error}|$ between 40 and
5 ms is the $h^5$ term running into a cancellation, the asymptotic order as $h \to 0$ is 4, and
the number 5.6 should not be quoted as an order. For this reason the RK4 period at 2 rad is
reported but not scored against an order band; the 0.1 rad variant is scored against the
predeclared band (3.5 to 4.5). The coefficients $a$ and $b$ are fitted, not derived.
(`test_rk4_pendulum_period_small_amplitude_order_and_large_amplitude_sign_change`.)

**Bias of the measurement.** The suite calls a run unstable when $|x|$ exceeds 10 times its
initial value within 5000 steps. For undamped symplectic Euler the map conserves
$\omega^2x^2 + v^2 - h\omega^2 x v$, so the largest $|x|$ on the invariant ellipse through
$(x_0, 0)$ is $x_0/\sqrt{1 - (h\omega/2)^2}$, which exceeds $10 x_0$ once $h\omega/2 > 0.995$. The
measured boundary for that one case is therefore expected to be $0.5\%$ below the true one, inside
the $1\%$ tolerance.

*Tests: `test_stability_limit_matches_spectral_radius`, `test_rk4_undamped_limit`,
`test_euler_discrete_oscillator`.*

## D15. Chaos: Lyapunov exponent and agreement horizon

There is no closed form for the double pendulum's largest Lyapunov exponent $\lambda$.

**Estimator** (Benettin et al., *Meccanica* 15, 1980). Evolve a trajectory and a neighbour at
distance $d_0 = 10^{-8}$. Every $\tau = 0.1$ s record $\ln(d/d_0)$ and move the neighbour back to
distance $d_0$ along the current separation. Then $\lambda \approx \frac{1}{T}\sum\ln(d_i/d_0)$.
The same code runs with two "advance by $\tau$" functions: MuJoCo, and our own RK4 on the equations
of D6. The comparison is paired over 8 initial conditions (seed 0), and the interval is a 95%
$t$-interval over initial conditions.

**Agreement horizon.** If a run with timestep $h$ and order $p$ has made an error
$\epsilon_0 = C h^p$ early on and the error then grows as $\epsilon_0 e^{\lambda t}$, two runs
differ by $\Delta$ at

$$t^* = \frac{1}{\lambda}\ln\frac{\Delta}{C h^p} .$$

Halving $h$ extends the horizon by $\frac{p\ln 2}{\lambda}$: each extra second of agreement costs
a constant *factor* in step count. This assumes the two runs stay on the same energy surface; if
the integrator drifts in energy the assumption fails.

*Test: `test_benettin_on_known_system`.*
