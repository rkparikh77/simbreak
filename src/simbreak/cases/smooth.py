"""Contact-free cases: free flight, rigid-body rotation, pendulums, mass-spring-damper.

Energies and momenta are computed here from qpos and qvel, not read from the engine, so the
check does not depend on the engine's own bookkeeping.
"""
from __future__ import annotations

from functools import lru_cache

import mujoco
import numpy as np

from .. import analytic as an
from ..case import EULER_FAMILY, INTEGRATORS, RK4_COARSE, Case, Setting, grid
from ..mj import load, record, sample_every, up_crossings

REC = Setting("RK4", 1e-3)
# Order bands. The RK4 band was predeclared as 3.5 to 4.5. After the first results it was widened
# (first to 5.7, then in review set to 5.5): order 4 is a lower bound, and energy-like quantities
# converge at order 5 (D14). The pendulum period at 2 rad is not scored for RK4: its error changes
# sign inside the swept steps (D14), so its slope is not an order. See PREDICTIONS.md.
RK4_BAND = (4, 3.5, 5.5)
RK4_PREDECLARED = (4, 3.5, 4.5)
ORD1_4 = {**{i: (1, 0.7, 1.3) for i in EULER_FAMILY}, "RK4": RK4_BAND}
ORD2 = {i: (2, 1.7, 2.3) for i in EULER_FAMILY}
G = an.G


def rotate(quat, v):
    """Rotate body-frame vector v into the world frame by unit quaternion (w, x, y, z)."""
    w, u = quat[0], quat[1:]
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


# --- projectile -------------------------------------------------------------------------------
V0, T_PROJ = np.array([3.0, 0.0, 4.0]), 1.0


@lru_cache(maxsize=None)
def _projectile(s):
    m, d = load("projectile.xml", s)
    d.qvel[:] = [*V0, 0.5, 1.0, 0.2]  # spinning as well: rotation must not leak into the path
    mujoco.mj_step(m, d, int(round(T_PROJ / s.timestep)))
    return d.qpos[:3].copy()


def _projectile_z(s):
    p = _projectile(s)
    z_exact = V0[2] * T_PROJ - G * T_PROJ**2 / 2
    return p[2], {"height_error_m": z_exact - p[2], "range_error_m": p[0] - V0[0] * T_PROJ,
                  "euler_prediction_m": an.projectile_euler_error(G, T_PROJ, s.timestep)}


# --- free rigid body, inertias (1, 2, 3) ------------------------------------------------------
I_FREE, M_FREE, T_FREE = np.array([1.0, 2.0, 3.0]), 2.0, 5.0


@lru_cache(maxsize=None)
def _free(s):
    m, d = load("projectile.xml", s)
    m.opt.gravity[:] = 0
    d.qvel[:] = [0.3, -0.2, 0.5, 1.0, 2.0, 0.5]

    def fn(d):
        w = d.qvel[3:6]  # body frame
        return [*(M_FREE * d.qvel[:3]), *rotate(d.qpos[3:7], I_FREE * w), 0.5 * I_FREE @ w**2]

    _, y = record(m, d, T_FREE, fn, sample_every(s.timestep))  # sampled every 4 ms
    drift = lambda a: float(np.max(np.linalg.norm(a - a[0], axis=-1)) / np.linalg.norm(a[0]))
    return {"p": drift(y[:, :3]), "L": drift(y[:, 3:6]), "E": drift(y[:, 6:])}


# --- intermediate-axis instability ------------------------------------------------------------
W2, EPS = 2.0, 1e-6


@lru_cache(maxsize=None)
def _intermediate(s):
    m, d = load("projectile.xml", s)
    m.opt.gravity[:] = 0
    d.qvel[3:6] = [EPS, W2, EPS]
    t, w1 = record(m, d, 14.0, lambda d: abs(d.qvel[3]))
    keep = (w1 > 1e-4 * W2) & (w1 < 1e-2 * W2) & (t < t[np.argmax(w1 > 1e-2 * W2)])
    return float(np.polyfit(t[keep], np.log(w1[keep]), 1)[0])


# --- symmetric top ----------------------------------------------------------------------------
I_TOP, W3 = (2.0, 1.0), 5.0  # I1 = I2 = 2, I3 = 1


@lru_cache(maxsize=None)
def _top(s):
    m, d = load("top.xml", s)
    d.qvel[3:6] = [0.3, 0.0, W3]
    k = (I_TOP[0] - I_TOP[1]) / I_TOP[0]  # Euler's equation: dw1/dt = k w2 w3
    t, y = record(m, d, 30.0, lambda d: (d.qvel[3], k * d.qvel[4] * d.qvel[5]))
    tc, _ = up_crossings(t, y[:, 0], y[:, 1])
    return float(2 * np.pi * (len(tc) - 1) / (tc[-1] - tc[0]))


# --- pendulum ---------------------------------------------------------------------------------
J, MGL = 1.01, 9.81
TH0 = 2.0
T_STATE = 5.0
N_PERIODS = 100


@lru_cache(maxsize=None)
def _pendulum(s, theta0, T, every=1):
    m, d = load("pendulum.xml", s)
    d.qpos[0] = theta0
    t, y = record(m, d, T, lambda d: (d.qpos[0], d.qvel[0]), every)
    return t, y[:, 0], y[:, 1]


def _period(s):
    t, q, v = _pendulum(s, s.get("theta0", TH0), 40.0)
    tc, _ = up_crossings(t, q, v)
    return float((tc[-1] - tc[0]) / (len(tc) - 1))


def _pendulum_energy(s):
    period = an.pendulum_period(J, MGL, TH0)
    t, q, v = _pendulum(s, TH0, N_PERIODS * period, sample_every(s.timestep))  # sampled every 4 ms
    e = (0.5 * J * v**2 - MGL * np.cos(q) + MGL * np.cos(TH0)) / (MGL * (1 - np.cos(TH0)))
    early, late = np.abs(e[t < 10 * period]).max(), np.abs(e[t > t[-1] - 10 * period]).max()
    return float(np.abs(e).max()), {"final": float(e[-1]), "late_over_early": float(late / early),
                                    "largest_gain_per_step": float(np.diff(e).max())}


# --- double pendulum --------------------------------------------------------------------------
DP = an.DoublePendulum(m1=1.0, l1=0.5, I1=0.02, L1=1.0, m2=0.5, l2=0.4, I2=0.01)
Y0_DP, T_DP = (1.0, 1.5, 0.0, 0.0), 2.0


def dp_state(d):
    """MuJoCo's relative joint coordinates -> absolute angles (th1, th2, w1, w2)."""
    return np.array([d.qpos[0], d.qpos[0] + d.qpos[1], d.qvel[0], d.qvel[0] + d.qvel[1]])


def dp_set(d, y):
    d.qpos[:] = [y[0], y[1] - y[0]]
    d.qvel[:] = [y[2], y[3] - y[2]]


@lru_cache(maxsize=None)
def _dp(s):
    m, d = load("double_pendulum.xml", s)
    dp_set(d, Y0_DP)
    mujoco.mj_step(m, d, int(round(s.get("T", T_DP) / s.timestep)))
    return dp_state(d)


@lru_cache(maxsize=None)
def _dp_reference(T=T_DP):
    return DP.solve(Y0_DP, T)


def _dp_energy(s):
    e0 = DP.energy(np.array(Y0_DP))
    return float((DP.energy(_dp(s)) - e0) / (e0 + DP.G1 + DP.G2))


# --- mass-spring-damper -----------------------------------------------------------------------
M_S, K_S, C_S = 1.0, 100.0, 2.0


@lru_cache(maxsize=None)
def _spring(s):
    m, d = load("spring.xml", s)
    m.dof_damping[0] = s.get("c", C_S)
    d.qpos[0] = 1.0
    t, y = record(m, d, 10.0, lambda d: (d.qpos[0], d.qvel[0]))
    tc, vc = up_crossings(t, y[:, 0], y[:, 1])
    span = tc[-1] - tc[0]
    return {"frequency": float(2 * np.pi * (len(tc) - 1) / span),
            "decay": float(np.log(vc[0] / vc[-1]) / span)}


def _unstable(s, h):
    m, d = load("spring.xml", s, timestep=h)
    m.dof_damping[0] = s.get("c")
    d.qpos[0] = 1.0
    for _ in range(5000):
        mujoco.mj_step(m, d)
        if not abs(d.qpos[0]) <= 10:  # also true for NaN
            return True
    return False


@lru_cache(maxsize=None)
def _stability(s):
    lo, hi = 1e-3, 2.0  # stable, unstable
    for _ in range(20):
        mid = np.sqrt(lo * hi)
        lo, hi = (lo, mid) if _unstable(s, mid) else (mid, hi)
    return float(np.sqrt(lo * hi))


def _stability_settings():
    out = []
    for c in (0.0, 2.0, 10.0):
        for i in INTEGRATORS:
            out.append(Setting(i, None, f"c={c:g}", (("c", c),)))
        out.append(Setting("Euler", None, f"c={c:g}, eulerdamp off", (("c", c), ("eulerdamp", False))))
    return out


MJ = "mujoco"
CASES = [
    Case("projectile", "Projectile height after 1 s", "height z(T) of a thrown, spinning body [m]",
         "projectile.xml", "D1", REC, grid(),
         lambda s: V0[2] * T_PROJ - G * T_PROJ**2 / 2, {MJ: _projectile_z}, 1e-10),
    Case("free_linear_momentum", "Linear momentum of a free body",
         "max drift of |p| over 5 s, relative", "projectile.xml", "D2", REC, grid(),
         lambda s: 0.0, {MJ: lambda s: _free(s)["p"]}, 1e-12),
    Case("free_angular_momentum", "Angular momentum of a free asymmetric body",
         "max drift of L (world frame) over 5 s, relative", "projectile.xml", "D2", REC, grid(),
         lambda s: 0.0, {MJ: lambda s: _free(s)["L"]}, 1e-9, ORD1_4),
    Case("free_kinetic_energy", "Rotational energy of a free asymmetric body",
         "max drift of rotational kinetic energy over 5 s, relative", "projectile.xml", "D2", REC,
         grid(), lambda s: 0.0, {MJ: lambda s: _free(s)["E"]}, 1e-9, ORD1_4),
    Case("intermediate_axis", "Intermediate-axis (Dzhanibekov) instability",
         "exponential growth rate of the perturbation [1/s]", "projectile.xml", "D3", REC,
         grid(timesteps=(4e-3, 2e-3, 1e-3)),
         lambda s: an.intermediate_axis_rate(I_FREE, W2), {MJ: _intermediate}, 1e-2),
    Case("symmetric_top", "Torque-free precession of a symmetric top",
         "body-frame precession rate [rad/s]", "top.xml", "D4", REC, grid(),
         lambda s: an.top_precession_rate(I_TOP[0], I_TOP[1], W3), {MJ: _top}, 1e-6),
    Case("pendulum_period", "Pendulum period at finite amplitude", "period [s]", "pendulum.xml",
         "D5", REC,
         grid() + [Setting("RK4", 1e-3, f"theta0={a:g}", (("theta0", a),)) for a in (0.1, 1.0, 3.0)]
         + grid(("RK4",), RK4_COARSE, "theta0=0.1", theta0=0.1),
         lambda s: an.pendulum_period(J, MGL, s.get("theta0", TH0)), {MJ: _period}, 1e-8,
         ORD2),
    Case("pendulum_state", "Pendulum angle at a fixed time", "angle at T = 5 s [rad]",
         "pendulum.xml", "D5", REC, grid(),
         lambda s: an.pendulum_angle(T_STATE, J, MGL, TH0),
         {MJ: lambda s: float(_pendulum(s, TH0, T_STATE)[1][-1])}, 1e-8, ORD1_4),
    Case("pendulum_energy", "Pendulum energy over 100 periods",
         "max |E - E0| over 100 periods, relative to the swing energy", "pendulum.xml", "D5", REC,
         grid(), lambda s: 0.0, {MJ: _pendulum_energy}, 1e-8, ORD1_4),
    Case("double_pendulum_state", "Double pendulum angle at a fixed time",
         "angle of link 1 at T = 2 s [rad]; reference is a tight-tolerance ODE solve",
         "double_pendulum.xml", "D6", REC, grid() + grid(variant="T = 1 s", T=1.0)
         + [Setting("RK4", h, f"T = {T:g} s", (("T", T),)) for T in (1.5, 2.5)
            for h in (2e-2, 1e-2, 5e-3, 2.5e-3, 1e-3)],
         lambda s: float(_dp_reference(s.get("T", T_DP))[0]), {MJ: lambda s: float(_dp(s)[0])},
         1e-8, ORD1_4),
    Case("double_pendulum_energy", "Double pendulum energy at a fixed time",
         "(E(T) - E0) at T = 2 s, relative to the energy above the rest state",
         "double_pendulum.xml", "D6", REC, grid(), lambda s: 0.0, {MJ: _dp_energy}, 1e-8, ORD1_4),
    Case("spring_frequency", "Mass-spring-damper frequency", "damped frequency [rad/s]",
         "spring.xml", "D13", REC, grid() + grid(variant="c=0 (undamped)", c=0.0),
         lambda s: an.damped_frequency(M_S, K_S, s.get("c", C_S)),
         {MJ: lambda s: _spring(s)["frequency"]}, 1e-6,
         # Euler family: predicted 2, measured 1 with damping (2 only when c = 0); 1 is what the
         # one-step map gives (D14). Band changed after the first results.
         ORD1_4),
    Case("spring_decay", "Mass-spring-damper decay rate", "decay rate [1/s]", "spring.xml", "D13",
         REC, grid(), lambda s: an.decay_rate(M_S, C_S), {MJ: lambda s: _spring(s)["decay"]}, 1e-6,
         ORD1_4),
    Case("spring_stability", "Largest stable timestep of a mass-spring-damper",
         "largest timestep without 10x growth in 5000 steps [s]", "spring.xml", "D14",
         Setting("RK4", None, "c=0", (("c", 0.0),)), _stability_settings(),
         lambda s: an.stability_limit(M_S, K_S, s.get("c"), s.integrator, s.get("eulerdamp", True)),
         {MJ: _stability}, 1e-2),
]
