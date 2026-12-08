"""Minimal reproduction for docs/POSSIBLE_ISSUES.md, item 2. Needs only mujoco and numpy.

A free rigid body with principal inertias (1, 2, 3) spins with no gravity. The drift of its
world-frame angular momentum over 5 s is printed for RK4 at several timesteps, with the fitted
convergence order. Run it under different MuJoCo versions to compare.

    python scripts/repro_rk4_free_body.py
"""
import mujoco
import numpy as np

XML = """
<mujoco>
  <option gravity="0 0 0" integrator="RK4"/>
  <worldbody>
    <body><freejoint/><inertial pos="0 0 0" mass="2" diaginertia="1 2 3"/></body>
  </worldbody>
</mujoco>
"""
I = np.array([1.0, 2.0, 3.0])


def angular_momentum(d):
    w, u = d.qpos[3], d.qpos[4:7]
    v = I * d.qvel[3:6]  # body frame
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)  # rotated to the world frame


print("mujoco", mujoco.__version__)
hs, errs = [0.04, 0.02, 0.01, 0.005, 0.0025], []
for h in hs:
    m = mujoco.MjModel.from_xml_string(XML)
    m.opt.timestep = h
    d = mujoco.MjData(m)
    d.qvel[3:6] = [1.0, 2.0, 0.5]
    L0, worst = angular_momentum(d), 0.0
    for _ in range(int(round(5 / h))):
        mujoco.mj_step(m, d)
        worst = max(worst, np.linalg.norm(angular_momentum(d) - L0) / np.linalg.norm(L0))
    errs.append(worst)
    print(f"h = {h * 1e3:5.1f} ms   max relative drift of angular momentum over 5 s: {worst:.3e}")
print(f"fitted order: {np.polyfit(np.log(hs), np.log(errs), 1)[0]:.2f}")
