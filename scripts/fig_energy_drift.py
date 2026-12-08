"""Figure for docs/NOTE.md: energy of an undamped double pendulum over 200 s, per integrator.

    python scripts/fig_energy_drift.py        # writes docs/fig_energy_drift.png and prints the table
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

from simbreak.case import Setting
from simbreak.cases.smooth import DP, Y0_DP, dp_set, dp_state
from simbreak.mj import load

T, DT = 200.0, 1.0
STYLE = {"Euler": "-", "implicitfast": ":", "implicit": "--", "RK4": "-."}
mujoco.set_mju_user_warning(lambda msg: None)
e0 = DP.energy(np.array(Y0_DP)) + DP.G1 + DP.G2  # energy above the hanging rest state
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, h in zip(axes, (1e-3, 2.5e-4)):
    for integ, ls in STYLE.items():
        m, d = load("double_pendulum.xml", Setting(integ, h))  # load() disables autoreset
        dp_set(d, Y0_DP)
        t, e = [0.0], [1.0]
        while t[-1] < T - 1e-9:
            mujoco.mj_step(m, d, int(round(DT / h)))
            ratio = (DP.energy(dp_state(d)) + DP.G1 + DP.G2) / e0
            if not np.isfinite(ratio) or ratio > 1e3:
                print(f"h = {h * 1e3:g} ms, {integ}: diverged between t = {t[-1]:g} and {t[-1] + DT:g} s")
                break
            t.append(t[-1] + DT)
            e.append(ratio)
        at = lambda x: f"{e[int(x)]:.3g}" if len(e) > x else "diverged"
        print(f"h = {h * 1e3:g} ms, {integ:12s} E/E0 at t = 50, 100, 200 s: {at(50)}, {at(100)}, {at(200)}")
        ax.semilogy(t, e, ls, label=integ)
    ax.set_title(f"h = {h * 1e3:g} ms", fontsize=10)
    ax.set_xlabel("simulated time [s]")
    ax.grid(True, which="both", linewidth=0.3)
axes[0].set_ylabel("energy / initial energy")
axes[0].set_ylim(0.1, 100)
axes[0].legend(fontsize=8)
fig.suptitle("Undamped double pendulum released from (1.0, 1.5) rad: energy by integrator (MuJoCo 4.1.0)", fontsize=10)
fig.tight_layout()
fig.savefig("docs/fig_energy_drift.png", dpi=130)
