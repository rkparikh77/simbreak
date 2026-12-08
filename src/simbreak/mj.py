"""MuJoCo-specific helpers shared by the cases. This is the only engine implemented."""
from __future__ import annotations

from pathlib import Path

import mujoco
import numpy as np

MODELS = Path(__file__).parent / "models"
_INT = {"Euler": mujoco.mjtIntegrator.mjINT_EULER, "implicit": mujoco.mjtIntegrator.mjINT_IMPLICIT,
        "implicitfast": mujoco.mjtIntegrator.mjINT_IMPLICITFAST, "RK4": mujoco.mjtIntegrator.mjINT_RK4}
_CONE = {"pyramidal": mujoco.mjtCone.mjCONE_PYRAMIDAL, "elliptic": mujoco.mjtCone.mjCONE_ELLIPTIC}
_SOLVER = {"Newton": mujoco.mjtSolver.mjSOL_NEWTON, "PGS": mujoco.mjtSolver.mjSOL_PGS,
           "CG": mujoco.mjtSolver.mjSOL_CG}


def load(model: str, s, timestep=None):
    """Compile a model file and apply a Setting. Recognised params: cone, impratio, solver,
    iterations, noslip, eulerdamp, solref, solimp, mu. Contact params are written to every geom, so
    MuJoCo's per-pair mixing rules cannot change them."""
    m = mujoco.MjModel.from_xml_path(str(MODELS / model))
    m.opt.integrator = _INT[s.integrator]
    m.opt.timestep = timestep if timestep is not None else s.timestep
    m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_AUTORESET  # never hide a blow-up
    if s.get("cone"):
        m.opt.cone = _CONE[s.get("cone")]
    if s.get("impratio"):
        m.opt.impratio = s.get("impratio")
    if s.get("solver"):
        m.opt.solver = _SOLVER[s.get("solver")]
    if s.get("iterations"):
        m.opt.iterations = s.get("iterations")
    if s.get("noslip"):
        m.opt.noslip_iterations = s.get("noslip")
    if s.get("eulerdamp") is False:
        m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_EULERDAMP
    if s.get("solref"):
        m.geom_solref[:] = s.get("solref")
    if s.get("solimp"):
        m.geom_solimp[:] = s.get("solimp")
    if s.get("mu") is not None:
        m.geom_friction[:, 0] = s.get("mu")
    return m, mujoco.MjData(m)


def tilt_gravity(m, theta, direction_deg=0.0, g=9.81):
    """Incline of angle theta: keep the plane flat and tilt gravity instead."""
    phi = np.radians(direction_deg)
    m.opt.gravity[:] = g * np.array([np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi),
                                     -np.cos(theta)])


def record(m, d, T, fn, every=1):
    """Step to time T, returning times and fn(d) at the start and after every `every` steps."""
    n = int(round(T / m.opt.timestep / every))
    mujoco.mj_forward(m, d)
    out = [fn(d)]
    for _ in range(n):
        mujoco.mj_step(m, d, every)
        out.append(fn(d))
    return np.arange(n + 1) * m.opt.timestep * every, np.array(out)


def sample_every(h, dt=4e-3):
    """Number of steps between samples so that every timestep is sampled about every dt."""
    return max(1, int(round(dt / h)))


def steps(m, d, T):
    mujoco.mj_step(m, d, int(round(T / m.opt.timestep)))


def up_crossings(t, q, v):
    """Times at which q crosses zero going up, and dq/dt there, from the cubic Hermite
    interpolant through (q, v) at the two neighbouring samples (error O(h^4))."""
    idx = np.nonzero((q[:-1] < 0) & (q[1:] >= 0))[0]
    times, vels = [], []
    for i in idx:
        h = t[i + 1] - t[i]
        s = -q[i] / (q[i + 1] - q[i])  # linear guess, then Newton on the cubic
        for _ in range(20):
            h00, h10 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s
            h01, h11 = -2 * s**3 + 3 * s**2, s**3 - s**2
            p = h00 * q[i] + h10 * h * v[i] + h01 * q[i + 1] + h11 * h * v[i + 1]
            dp = ((6 * s**2 - 6 * s) * (q[i] - q[i + 1]) + (3 * s**2 - 4 * s + 1) * h * v[i]
                  + (3 * s**2 - 2 * s) * h * v[i + 1])
            s -= p / dp
        times.append(t[i] + s * h)
        vels.append(dp / h)
    return np.array(times), np.array(vels)
