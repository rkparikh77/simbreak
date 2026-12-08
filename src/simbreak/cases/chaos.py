"""Chaotic case: the double pendulum at high energy. There is no closed form here. The point is
to show what "agreement" can mean when nearby trajectories separate exponentially."""
from __future__ import annotations

from functools import lru_cache

import mujoco
import numpy as np

from ..case import INTEGRATORS, Case, Setting
from ..mj import load
from .smooth import DP, dp_set, dp_state

N_IC, T_LYAP, TAU, D0 = 8, 100.0, 0.1, 1e-8
REC = Setting("RK4", 1e-3)


def initial_conditions():
    """8 released-from-rest states with both links well above horizontal (seed 0)."""
    th = np.random.default_rng(0).uniform(2.0, 3.0, size=(N_IC, 2))
    return np.column_stack([th, np.zeros((N_IC, 2))])


def _benettin(advance, y0):
    """Largest Lyapunov exponent by the two-trajectory method: advance both by TAU, record the
    log growth of their separation, pull the second back to distance D0, repeat.
    y0 has shape (n, 4); returns one exponent per row."""
    a, b = y0.copy(), y0 + np.array([D0, 0, 0, 0])
    total = np.zeros(len(y0))
    for _ in range(int(round(T_LYAP / TAU))):
        a, b = advance(a), advance(b)
        delta = b - a
        dist = np.linalg.norm(delta, axis=1)
        total += np.log(dist / D0)
        b = a + delta * (D0 / dist)[:, None]
    return total / T_LYAP


@lru_cache(maxsize=None)
def lyapunov_mujoco(s):
    m, d = load("double_pendulum.xml", s)
    n = int(round(TAU / s.timestep))

    def advance(ys):
        out = np.empty_like(ys)
        for i, y in enumerate(ys):
            dp_set(d, y)
            mujoco.mj_step(m, d, n)
            out[i] = dp_state(d)
        return out

    return _benettin(advance, initial_conditions())


@lru_cache(maxsize=None)
def lyapunov_reference():
    """Same estimator on the equations of motion derived in D6, integrated by our own RK4
    (h = 1e-3). Independent of MuJoCo."""
    def advance(ys):
        y = ys.T
        for _ in range(int(round(TAU / 1e-3))):
            y = DP.rk4_step(y, 1e-3)
        return y.T

    return _benettin(advance, initial_conditions())


def _interval(x):
    """Mean and 95% t-interval half-width over initial conditions (t_{0.975, 7} = 2.365)."""
    from scipy.stats import t
    return float(np.mean(x)), float(t.ppf(0.975, len(x) - 1) * np.std(x, ddof=1) / np.sqrt(len(x)))


def _lyapunov(s):
    lam, ref = lyapunov_mujoco(s), lyapunov_reference()
    mean, half = _interval(lam)
    ratio, ratio_half = _interval(lam / ref)
    return mean, {"ci95_halfwidth": half, "per_ic": lam.tolist(), "reference_per_ic": ref.tolist(),
                  "paired_ratio_mean": ratio, "paired_ratio_ci95_halfwidth": ratio_half}


# --- agreement horizon ------------------------------------------------------------------------
T_HORIZON, SAMPLE, THRESH = 40.0, 4e-3, 0.1
H_HORIZON = (4e-3, 2e-3, 1e-3, 5e-4, 2.5e-4, 1.25e-4)


@lru_cache(maxsize=None)
def _trajectory(integrator, h):
    m, d = load("double_pendulum.xml", Setting(integrator, h))
    dp_set(d, initial_conditions()[0])
    n = int(round(SAMPLE / h))
    out = []
    for _ in range(int(round(T_HORIZON / SAMPLE))):
        mujoco.mj_step(m, d, n)
        out.append(d.qpos[0])
    return np.array(out)


def _horizon(s):
    """First time the runs at h and h/2 differ by more than 0.1 rad in the angle of link 1."""
    diff = np.abs(_trajectory(s.integrator, s.timestep) - _trajectory(s.integrator, s.timestep / 2))
    return float((np.argmax(diff > THRESH) + 1) * SAMPLE) if (diff > THRESH).any() else float("inf")


MJ = "mujoco"
CASES = [
    Case("chaos_lyapunov", "Chaotic double pendulum: largest Lyapunov exponent",
         "mean exponent over 8 initial conditions [1/s]; reference is the same estimator on the "
         "derived equations of motion, not a closed form", "double_pendulum.xml", "D15", REC,
         [Setting(i, 1e-3) for i in INTEGRATORS],
         lambda s: float(np.mean(lyapunov_reference())), {MJ: _lyapunov}, 0.25),
    Case("chaos_horizon", "Chaotic double pendulum: agreement horizon (report only)",
         "first time the runs at h and h/2 differ by 0.1 rad [s]", "double_pendulum.xml", "D15",
         REC, [Setting(i, h) for i in ("Euler", "RK4") for h in H_HORIZON],
         lambda s: None, {MJ: _horizon}, None),
]
