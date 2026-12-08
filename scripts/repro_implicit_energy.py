"""Minimal reproduction for docs/POSSIBLE_ISSUES.md, item 1. Needs only mujoco and numpy.

An undamped, unactuated double pendulum (no contacts, no joint limits) is released from rest and
the total mechanical energy reported by MuJoCo itself is printed every 20 s of simulated time.

    python scripts/repro_implicit_energy.py
"""
import mujoco
import numpy as np

XML = """
<mujoco>
  <option timestep="0.001"><flag energy="enable" contact="disable"/></option>
  <worldbody>
    <body>
      <joint type="hinge" axis="0 1 0"/>
      <inertial pos="0 0 -0.5" mass="1" diaginertia="0.02 0.02 0.02"/>
      <body pos="0 0 -1">
        <joint type="hinge" axis="0 1 0"/>
        <inertial pos="0 0 -0.4" mass="0.5" diaginertia="0.01 0.01 0.01"/>
      </body>
    </body>
  </worldbody>
</mujoco>
"""

print("mujoco", mujoco.__version__)
print("energy relative to the hanging rest state, as a multiple of its initial value")
for q0, label in (((1.0, 0.5), "moderate swing"), ((2.637, -0.367), "high energy (chaotic)")):
    print(f"\ninitial joint angles {q0} rad, at rest ({label})")
    print("integrator    h [ms]   t=20 s   40      60      80      100     120     140     160     180     200")
    for name in ("Euler", "implicitfast", "implicit", "RK4"):
        for h in (1e-3, 2.5e-4):
            m = mujoco.MjModel.from_xml_string(XML)
            m.opt.integrator = getattr(mujoco.mjtIntegrator, "mjINT_" + name.upper())
            m.opt.timestep = h
            d = mujoco.MjData(m)
            mujoco.mj_forward(m, d)
            rest = d.energy.sum()  # qpos = 0 is the hanging rest state
            d.qpos[:] = q0
            mujoco.mj_forward(m, d)
            e0 = d.energy.sum() - rest
            row = []
            for _ in range(10):
                mujoco.mj_step(m, d, int(round(20 / h)))
                mujoco.mj_forward(m, d)
                e = (d.energy.sum() - rest) / e0
                blown = d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number > 0
                # after an invalid acceleration MuJoCo resets the state (autoreset), so stop there
                row.append("  reset" if blown or not np.isfinite(e) else f"{e:7.3g}")
                if blown:
                    break
            print(f"{name:12s}  {h * 1e3:5.2f}  " + " ".join(row))
