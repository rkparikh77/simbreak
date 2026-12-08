"""Energy of an undamped double pendulum over 200 s, per integrator, for 12 initial conditions.

    python scripts/fig_energy_drift.py        # writes docs/fig_energy_drift.png and prints the tables

The motion is chaotic, so a single run is one draw: the script prints every initial condition, a
round-off sensitivity check, and two references that do not use the simulator (the velocity-form
update MuJoCo documents, and symplectic Euler in canonical momenta).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

from simbreak.case import Setting
from simbreak.cases.smooth import DP, dp_state
from simbreak.mj import load

T, DT = 200.0, 1.0
ICS = np.random.default_rng(1).uniform(-1.5, 1.5, size=(12, 2))  # joint angles [rad], at rest
mujoco.set_mju_user_warning(lambda msg: None)
above_rest = lambda y: DP.energy(y) + DP.G1 + DP.G2


def mujoco_energy(integrator, h, q0):
    """E/E0 every DT seconds; inf after a divergence (load() disables MuJoCo's autoreset)."""
    m, d = load("double_pendulum.xml", Setting(integrator, h))
    d.qpos[:] = q0
    e0, out = above_rest(dp_state(d)), [1.0]
    for _ in range(int(T / DT)):
        mujoco.mj_step(m, d, int(round(DT / h)))
        e = above_rest(dp_state(d)) / e0
        if not np.isfinite(e) or e > 1e3:  # diverged: what follows is not a trajectory
            return np.array(out + [np.inf] * (int(T / DT) + 1 - len(out)))
        out.append(e)
    return np.array(out)


def reference_energy(step, h):
    """E/E0 at T for all initial conditions at once, with one of our own update rules."""
    y = np.array([ICS[:, 0], ICS[:, 0] + ICS[:, 1], 0 * ICS[:, 0], 0 * ICS[:, 0]])
    e0 = above_rest(y)
    for _ in range(int(round(T / h))):
        y = step(y, h)
    return above_rest(y) / e0


def summary(e):
    fin = e[np.isfinite(e)]
    return (f"range {fin.min():.2f} to {fin.max():.3g}, median {np.median(e):.2f}, up {int((e > 1).sum())}, "
            f"down {int((e < 1).sum())}, beyond 10%: {int((np.abs(e - 1) > 0.1).sum())}, "
            f"diverged {int(np.isinf(e).sum())} (of {len(e)})")


print(f"mujoco {mujoco.__version__}; E/E0 of an undamped double pendulum, 12 initial conditions (seed 1)")
curves = {}
for h in (1e-3, 2.5e-4):
    for integ in ("Euler", "implicitfast", "implicit", "RK4"):
        e = curves[integ, h] = np.array([mujoco_energy(integ, h, q) for q in ICS])
        if integ == "RK4":
            print(f"h = {h * 1e3:g} ms, RK4: largest |E/E0 - 1| over 200 s = {np.abs(e - 1).max():.1e}")
            continue
        for t in (80, 200):
            print(f"h = {h * 1e3:g} ms, {integ:12s} t = {t:3d} s: {summary(e[:, t])}")
        if h == 1e-3:
            print("   per initial condition at 200 s:", " ".join(f"{x:.3g}" for x in e[:, 200]))
print("Euler and implicitfast identical at every sample:",
      bool(np.array_equal(curves["Euler", 1e-3], curves["implicitfast", 1e-3])))

print("\nround-off sensitivity, h = 1 ms, initial joint angles (1 + eps, 0.5), E/E0 at 200 s")
for integ in ("Euler", "implicit"):
    vals = [mujoco_energy(integ, 1e-3, (1.0 + eps, 0.5))[200] for eps in (0, 1e-12, -1e-12, 2e-12, 3e-12, -3e-12)]
    print(f"   {integ:9s} eps = 0, 1e-12, -1e-12, 2e-12, 3e-12, -3e-12:", " ".join(f"{x:.3g}" for x in vals))

print("\nwithout the simulator, h = 1 ms, E/E0 at 200 s for the same 12 initial conditions")
first_order = lambda y, h: np.array([DP.first_order_step(y[:, i], h) for i in range(y.shape[1])]).T
print("   velocity-form semi-implicit Euler (the documented update):", summary(reference_energy(first_order, 1e-3)))
print("   symplectic Euler in canonical momenta:                   ",
      "largest |E/E0 - 1| at 200 s = %.3f" % np.abs(reference_energy(DP.symplectic_euler_step, 1e-3) - 1).max())

fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
t = np.arange(int(T / DT) + 1) * DT
for ax, integ in zip(axes, ("Euler", "implicit")):
    for e in curves[integ, 1e-3]:
        ax.semilogy(t, np.where(np.isfinite(e), e, np.nan), linewidth=0.8)
    ax.semilogy(t, curves["RK4", 1e-3][0], "k--", linewidth=1.2, label="RK4 (all 12 coincide)")
    ax.set_title(f"{integ}{' and implicitfast (identical)' if integ == 'Euler' else ''}, h = 1 ms", fontsize=10)
    ax.set_xlabel("simulated time [s]")
    ax.grid(True, which="both", linewidth=0.3)
axes[0].set_ylabel("energy / initial energy")
axes[0].set_ylim(0.1, 100)
axes[0].legend(fontsize=8)
fig.suptitle(f"Undamped double pendulum, 12 initial conditions: energy by integrator (MuJoCo {mujoco.__version__})",
             fontsize=10)
fig.tight_layout()
fig.savefig("docs/fig_energy_drift.png", dpi=130)
