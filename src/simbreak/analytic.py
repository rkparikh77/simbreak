"""Closed-form predictions. Pure numpy/scipy: nothing here imports a simulator.

Every function is derived in docs/DERIVATIONS.md (section given in each docstring) and checked
against an independent calculation in tests/test_analytic.py.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.special import ellipj, ellipk

G = 9.81


# --- free flight (D1, D2) ---------------------------------------------------------------------
def projectile_euler_error(g, T, h):
    """D1. Height deficit of the semi-implicit Euler update after time T."""
    return g * T * h / 2


def intermediate_axis_rate(I, w2):
    """D3. Growth rate of a perturbation of a spin w2 about the middle principal axis."""
    I1, I2, I3 = I
    return w2 * np.sqrt((I2 - I1) * (I3 - I2) / (I1 * I3))


def top_precession_rate(I1, I3, w3):
    """D4. Rate at which the body-frame angular velocity circles the symmetry axis."""
    return abs(w3 * (I3 - I1) / I1)


# --- pendulum (D5) ----------------------------------------------------------------------------
def pendulum_period(J, mgl, theta0):
    """D5. Period of J theta'' = -mgl sin(theta) at amplitude theta0."""
    return 4 * np.sqrt(J / mgl) * ellipk(np.sin(theta0 / 2) ** 2)


def pendulum_angle(t, J, mgl, theta0):
    """D5. Angle at time t after release from rest at theta0."""
    k = np.sin(theta0 / 2)
    sn, cn, dn, _ = ellipj(np.sqrt(mgl / J) * t, k * k)
    return 2 * np.arcsin(k * cn / dn)


# --- double pendulum (D6) ---------------------------------------------------------------------
class DoublePendulum:
    """D6. Planar compound double pendulum in absolute angles (th1, th2) from the vertical."""

    def __init__(self, m1, l1, I1, L1, m2, l2, I2, g=G):
        self.A = I1 + m1 * l1**2 + m2 * L1**2
        self.D = I2 + m2 * l2**2
        self.C = m2 * L1 * l2
        self.G1 = (m1 * l1 + m2 * L1) * g
        self.G2 = m2 * l2 * g

    def rhs(self, t, y):
        """y = (th1, th2, w1, w2), any trailing batch shape."""
        th1, th2, w1, w2 = y
        s, c = np.sin(th1 - th2), np.cos(th1 - th2)
        f1 = -self.C * s * w2**2 - self.G1 * np.sin(th1)
        f2 = self.C * s * w1**2 - self.G2 * np.sin(th2)
        det = self.A * self.D - (self.C * c) ** 2
        return np.array([w1, w2, (self.D * f1 - self.C * c * f2) / det,
                         (self.A * f2 - self.C * c * f1) / det])

    def energy(self, y):
        th1, th2, w1, w2 = y
        kin = 0.5 * self.A * w1**2 + 0.5 * self.D * w2**2 + self.C * w1 * w2 * np.cos(th1 - th2)
        return kin - self.G1 * np.cos(th1) - self.G2 * np.cos(th2)

    def solve(self, y0, T):
        """Reference state at time T (tight-tolerance adaptive Runge-Kutta, not a closed form)."""
        sol = solve_ivp(self.rhs, (0, T), y0, method="DOP853", rtol=1e-13, atol=1e-14)
        return sol.y[:, -1]

    def first_order_step(self, y, h, implicit=False):
        """One step of the first-order updates as MuJoCo documents them (Computation > Numerical
        integration, the implicit-in-velocity update): v+ = v + h (M + h D)^-1 M a, q+ = q + h v+, with D = 0 for
        semi-implicit Euler and D = d(Coriolis force)/dv for implicit-in-velocity."""
        th1, th2, w1, w2 = y
        s, c = np.sin(th1 - th2), np.cos(th1 - th2)
        M = np.array([[self.A, self.C * c], [self.C * c, self.D]])
        D = np.array([[0, 2 * self.C * s * w2], [-2 * self.C * s * w1, 0]]) if implicit else 0.0
        v = np.array([w1, w2]) + h * np.linalg.solve(M + h * D, M @ self.rhs(0, y)[2:])
        return np.array([th1 + h * v[0], th2 + h * v[1], v[0], v[1]])

    def symplectic_euler_step(self, y, h):
        """One step of symplectic Euler in canonical momenta p = M(q) v (D6):
        p+ = p - h dH/dq(q, p+), q+ = q + h M(q)^-1 p+. It differs from the velocity-form update
        above whenever M depends on q. y = (th1, th2, w1, w2), any trailing batch shape."""
        th1, th2, w1, w2 = y
        s, c = np.sin(th1 - th2), np.cos(th1 - th2)
        det = self.A * self.D - (self.C * c) ** 2
        vel = lambda p1, p2: ((self.D * p1 - self.C * c * p2) / det, (self.A * p2 - self.C * c * p1) / det)
        p1, p2 = self.A * w1 + self.C * c * w2, self.C * c * w1 + self.D * w2
        n1, n2 = p1, p2
        for _ in range(50):  # fixed point for p+; dH/dth1 = C s v1 v2 + G1 sin th1, v = M^-1 p+
            v1, v2 = vel(n1, n2)
            n1, n2 = p1 - h * (self.C * s * v1 * v2 + self.G1 * np.sin(th1)), \
                p2 - h * (-self.C * s * v1 * v2 + self.G2 * np.sin(th2))
        v1, v2 = vel(n1, n2)
        th1, th2 = th1 + h * v1, th2 + h * v2
        c = np.cos(th1 - th2)
        det = self.A * self.D - (self.C * c) ** 2
        return np.array([th1, th2, (self.D * n1 - self.C * c * n2) / det,
                         (self.A * n2 - self.C * c * n1) / det])

    def rk4_step(self, y, h):
        k1 = self.rhs(0, y)
        k2 = self.rhs(0, y + h / 2 * k1)
        k3 = self.rhs(0, y + h / 2 * k2)
        k4 = self.rhs(0, y + h * k3)
        return y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


# --- friction (D7, D8) ------------------------------------------------------------------------
def effective_mu(mu, cone="elliptic", direction_deg=0.0):
    """D7. Largest |tangential| / normal force in a direction at direction_deg to a contact axis.
    The pyramidal cone is the set |f1| + |f2| <= mu fn."""
    if cone == "elliptic":
        return mu
    phi = np.radians(direction_deg)
    return mu / (abs(np.cos(phi)) + abs(np.sin(phi)))


def slip_threshold_angle(mu, a_c_over_g=1e-3):
    """D7. Incline angle at which g (sin th - mu cos th) equals a_c."""
    return np.arctan(mu) + np.arcsin(a_c_over_g / np.sqrt(1 + mu * mu))


def sliding_acceleration(theta, mu, g=G):
    """D7. Acceleration of a block sliding down an incline; 0 below the threshold."""
    return max(0.0, g * (np.sin(theta) - mu * np.cos(theta)))


def creep_velocity(theta, d, timeconst, impratio=1.0, g=G):
    """D8. Steady creep of a stuck point contact, elliptic cone, solref = (timeconst, 1)."""
    return (1 - d) * g * np.sin(theta) * timeconst / (2 * impratio)


def sliding_normal_force(m, mu, d, B, v_t, impratio=1.0, g=G):
    """D8. Normal force on a point contact sliding at speed v_t on a level plane at its resting
    depth, elliptic cone, constant impedance d, friction damping B = 2 / timeconst."""
    return m * (g + mu * B * v_t) / (1 + mu * mu * (d + (1 - d) / impratio))


def sliding_liftoff_speeds(mu, d, timeconst, impratio=1.0, g=G):
    """D8. Sliding speeds of a point contact on a level plane (elliptic cone, constant impedance):
    below the first the force is inside the cone (friction proportional to speed, normal force
    equal to the weight); above it the force is on the cone and the normal force at the resting
    depth exceeds the weight; above the second no depth gives a steady contact, so the body leaves
    the surface."""
    c = d + (1 - d) / impratio
    return mu * g * c * timeconst / 2, g * (1 - d + mu * mu * c) * timeconst / (2 * mu)


def rolling_acceleration(theta, beta, g=G):
    """D9. Rolling without slipping, beta = I / (m r^2)."""
    return g * np.sin(theta) / (1 + beta)


# --- soft contact (D10, D11) ------------------------------------------------------------------
def solref_to_KB(solref, d, timestep=None, refsafe=True):
    """D10. Effective stiffness K and damping B (per unit mass) of a constant-impedance contact."""
    a, b = solref
    if a > 0 and timestep is not None and refsafe:
        a = max(a, 2 * timestep)
    K = 1 / (a * a * b * b) if a > 0 else -a
    B = 2 / a if a > 0 else -b
    return K, B


def impedance(r, solimp):
    """MuJoCo's impedance d(r) (Modeling > Solver parameters > Impedance)."""
    dmin, dmax, width, mid, power = solimp
    x = abs(r) / width
    if x >= 1:
        return dmax
    y = x**power / mid ** (power - 1) if x < mid else 1 - (1 - x) ** power / (1 - mid) ** (power - 1)
    return dmin + y * (dmax - dmin)


def rest_penetration(solref, solimp, timestep=None, g=G):
    """D10. Depth at which a single point contact carries the weight."""
    dmax = solimp[1]
    K, _ = solref_to_KB(solref, dmax, timestep)  # K is defined with d = dmax
    if solimp[0] == solimp[1]:
        return (1 - dmax) * g / K
    f = lambda r: r - (1 - impedance(r, solimp)) * g * dmax**2 / (K * impedance(r, solimp) ** 2)
    return brentq(f, 0, 1.0, xtol=1e-16)


def restitution(K, B, d, v_in, g=G):
    """D11. Rebound speed / impact speed (both at the surface) for the contact model
    r'' + B r' + K r = -(1 - d) g while the contact force is positive, then free flight."""
    c = (1 - d) * g
    lp = (-B + np.sqrt(complex(B * B - 4 * K))) / 2
    lm = (-B - np.sqrt(complex(B * B - 4 * K))) / 2
    if abs(lp - lm) < 1e-9 * np.sqrt(K):  # critical damping: split the double root slightly
        lp, lm = lp * (1 + 1e-6), lm * (1 - 1e-6)
    y0, v0 = c / K, -v_in
    a = (v0 - lm * y0) / (lp - lm)
    b = y0 - a
    r = lambda t: (a * np.exp(lp * t) + b * np.exp(lm * t)).real - c / K
    v = lambda t: (a * lp * np.exp(lp * t) + b * lm * np.exp(lm * t)).real
    force = lambda t: d * g - B * v(t) - K * r(t)  # contact force / (d m); contact ends at 0
    ts = np.linspace(0, 40 / np.sqrt(K) * max(1.0, B / np.sqrt(K)), 200001)[1:]
    ended = (force(ts) <= 0) | (r(ts) >= 0)
    if not ended.any():
        return 0.0
    i = int(np.argmax(ended))
    lo = ts[i - 1] if i else 0.0
    ev = force if force(ts[i]) <= 0 else (lambda t: -r(t))
    tc = brentq(ev, lo, ts[i]) if ev(lo) > 0 else ts[i]
    v2 = v(tc) ** 2 + 2 * g * min(r(tc), 0.0)  # free flight from depth r(tc) up to the surface
    return float(np.sqrt(v2) / v_in) if v2 > 0 and v(tc) > 0 else 0.0


def elastic_collision(m1, m2, v1):
    """D12. Velocities after a head-on elastic collision with body 2 initially at rest."""
    return (m1 - m2) * v1 / (m1 + m2), 2 * m1 * v1 / (m1 + m2)


# --- mass-spring-damper (D13, D14) ------------------------------------------------------------
def damped_frequency(m, k, c):
    return np.sqrt(k / m - (c / (2 * m)) ** 2)


def decay_rate(m, c):
    return c / (2 * m)


def euler_discrete_oscillator(m, k, c, h):
    """D14. Frequency and decay rate that MuJoCo's Euler update (implicit damping) actually
    produces for m x'' + c x' + k x = 0: from the eigenvalues of its one-step map."""
    alpha, beta = h * h * k / (m + h * c), h * c / (m + h * c)
    rho = np.linalg.eigvals(np.array([[1 - alpha, h * (1 - beta)], [-alpha / h, 1 - beta]]))[0]
    return abs(np.angle(rho)) / h, -np.log(abs(rho)) / h


def stability_limit(m, k, c, integrator, eulerdamp=True):
    """D14. Largest stable timestep for m x'' + c x' + k x = 0."""
    if integrator == "RK4":
        lam = (-c + np.sqrt(complex(c * c - 4 * k * m))) / (2 * m)
        amp = lambda h: abs(sum((h * lam) ** n / math.factorial(n) for n in range(5))) - 1
        hs = np.linspace(0, 10 / abs(lam), 20001)[1:]
        vals = np.array([amp(h) for h in hs])
        i = int(np.argmax(vals > 0))
        return brentq(amp, hs[i - 1], hs[i])
    implicit_damping = integrator in ("implicit", "implicitfast") or eulerdamp
    sign = 1 if implicit_damping else -1
    return (sign * c + np.sqrt(c * c + 4 * k * m)) / k
