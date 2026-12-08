"""Check the MuJoCo documentation's statement about its own example model (Computation >
Numerical integration > Choosing timestep and integrator): pendulum.xml "diverges quickly using
Euler or implicitfast yet conserves energy well under RK4", and under implicit "loses energy".

    curl -sO https://raw.githubusercontent.com/google-deepmind/mujoco/main/doc/_static/pendulum.xml
    python scripts/doc_pendulum_check.py pendulum.xml

The model belongs to the MuJoCo repository, whose README licenses source code under Apache-2.0
and the documents, images and videos in its doc directory under CC BY 4.0. The file is not
redistributed here.
"""
import sys

import mujoco
import numpy as np

mujoco.set_mju_user_warning(lambda msg: None)
print("mujoco", mujoco.__version__, "- total energy [J] of the documentation's pendulum.xml (starts at 0)")
for name in ("Euler", "implicitfast", "implicit", "RK4"):
    m = mujoco.MjModel.from_xml_path(sys.argv[1])
    m.opt.integrator = getattr(mujoco.mjtIntegrator, "mjINT_" + name.upper())
    m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_AUTORESET
    d = mujoco.MjData(m)
    row = []
    for _ in range(6):
        mujoco.mj_step(m, d, int(round(10 / m.opt.timestep)))
        mujoco.mj_forward(m, d)
        row.append("diverged" if not np.isfinite(d.energy.sum()) else f"{d.energy.sum():.3f}")
    print(f"{name:12s} h = {m.opt.timestep * 1e3:g} ms, t = 10 ... 60 s:", "  ".join(row))
