"""Each closed form against an independent numerical calculation. No simulator is used here."""
import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq, minimize

from simbreak import analytic as an
from simbreak.case import fit_order, relative_error

G = an.G


def test_projectile_euler_error():
    g, h, n = 9.81, 1e-3, 1000
    z, v = 0.0, 4.0
    for _ in range(n):
        v -= g * h
        z += h * v
    exact = 4.0 * n * h - g * (n * h) ** 2 / 2
    assert exact - z == pytest.approx(an.projectile_euler_error(g, n * h, h), rel=1e-9)


def _euler_rhs(I):
    I = np.asarray(I, float)
    return lambda t, w: np.cross(I * w, w) / I


def test_free_body_invariants():
    I = np.array([1.0, 2.0, 3.0])
    sol = solve_ivp(_euler_rhs(I), (0, 5), [1.0, 2.0, 0.5], rtol=1e-12, atol=1e-14)
    w = sol.y
    assert np.ptp(0.5 * I @ w**2) < 1e-9  # energy
    assert np.ptp(np.linalg.norm(I[:, None] * w, axis=0)) < 1e-9  # |L| (body frame norm = world norm)


def test_intermediate_axis_rate():
    I, w2 = np.array([1.0, 2.0, 3.0]), 2.0
    lin = np.array([[0, (I[1] - I[2]) / I[0] * w2], [(I[0] - I[1]) / I[2] * w2, 0]])
    assert max(np.linalg.eigvals(lin).real) == pytest.approx(an.intermediate_axis_rate(I, w2), rel=1e-12)
    sol = solve_ivp(_euler_rhs(I), (0, 6), [1e-6, w2, 1e-6], rtol=1e-12, atol=1e-16, dense_output=True)
    t = np.linspace(3, 6, 50)  # decaying mode gone, still linear
    slope = np.polyfit(t, np.log(np.abs(sol.sol(t)[0])), 1)[0]
    assert slope == pytest.approx(an.intermediate_axis_rate(I, w2), rel=1e-3)


def test_top_precession_rate():
    sol = solve_ivp(_euler_rhs([2.0, 2.0, 1.0]), (0, 10), [0.3, 0.0, 5.0], rtol=1e-12, atol=1e-14,
                    dense_output=True)
    t = np.linspace(0, 10, 2001)
    expected = 0.3 * np.cos(an.top_precession_rate(2.0, 1.0, 5.0) * t)
    assert np.abs(sol.sol(t)[0] - expected).max() < 1e-8


def test_pendulum_period_limits():
    assert an.pendulum_period(1.01, 9.81, 1e-6) == pytest.approx(2 * np.pi * np.sqrt(1.01 / 9.81), rel=1e-10)
    assert an.pendulum_period(1.0, 9.81, 3.0) > 2 * an.pendulum_period(1.0, 9.81, 0.1)


@pytest.mark.parametrize("theta0", [0.1, 1.0, 2.0, 3.0])
def test_pendulum_period_quadrature(theta0):
    J, mgl = 1.01, 9.81
    # quarter period = integral of dtheta / thetadot, with theta = theta0 sin(u) to remove the endpoint singularity
    # cos(a) - cos(b) = 2 sin((a + b) / 2) sin((b - a) / 2), which keeps precision at small angles
    def f(u):
        a = theta0 * np.sin(u)
        return theta0 * np.cos(u) / np.sqrt(4 * mgl / J * np.sin((a + theta0) / 2) * np.sin((theta0 - a) / 2))

    assert 4 * quad(f, 0, np.pi / 2, epsabs=1e-12, epsrel=1e-12)[0] == pytest.approx(
        an.pendulum_period(J, mgl, theta0), rel=1e-8)


def test_pendulum_angle_solves_ode():
    J, mgl, th0 = 1.01, 9.81, 2.0
    sol = solve_ivp(lambda t, y: [y[1], -mgl / J * np.sin(y[0])], (0, 5), [th0, 0], rtol=1e-12,
                    atol=1e-13, dense_output=True)
    t = np.linspace(0, 5, 101)
    assert np.abs(sol.sol(t)[0] - an.pendulum_angle(t, J, mgl, th0)).max() < 1e-8


DP = an.DoublePendulum(1.0, 0.5, 0.02, 1.0, 0.5, 0.4, 0.01)


def test_double_pendulum_energy_conserved():
    y0 = np.array([1.0, 1.5, 0.0, 0.0])
    assert DP.energy(DP.solve(y0, 2.0)) == pytest.approx(DP.energy(y0), abs=1e-10)


def test_double_pendulum_small_angle_modes():
    # linearised: M th'' = -K th; frequencies from the generalised eigenproblem
    M = np.array([[DP.A, DP.C], [DP.C, DP.D]])
    w = np.sqrt(np.linalg.eigvals(np.linalg.solve(M, np.diag([DP.G1, DP.G2]))).real)
    vec = np.linalg.eig(np.linalg.solve(M, np.diag([DP.G1, DP.G2])))[1][:, 0].real
    y0 = np.concatenate([1e-5 * vec, [0, 0]])
    yT = DP.solve(y0, 2 * np.pi / w[0])  # one period of that mode returns to the start
    assert np.abs(yT - y0).max() < 1e-9


def test_double_pendulum_reduces_to_single():
    one = an.DoublePendulum(1.0, 1.0, 0.01, 1.0, 0.0, 0.4, 1.0)  # massless second link
    th = one.solve([2.0, 0.0, 0.0, 0.0], 5.0)[0]
    assert th == pytest.approx(an.pendulum_angle(5.0, 1.01, 9.81, 2.0), abs=1e-9)


def test_symplectic_euler_holds_energy_where_velocity_form_drifts():
    """D6: the canonical (momentum-form) symplectic Euler keeps the energy of the double pendulum
    bounded; the velocity-form update that MuJoCo documents does not. No simulator involved."""
    y0 = np.array([[1.0, 1.5, 0.0, 0.0], [0.3, -0.4, 0.0, 0.0], [1.4, -0.9, 0.0, 0.0]]).T
    # the two updates agree to O(h^2) in one step
    assert np.abs(DP.symplectic_euler_step(y0, 1e-3) - DP.first_order_step(y0[:, 0], 1e-3)[:, None])[:, 0].max() < 1e-5
    rel = lambda y: (DP.energy(y) + DP.G1 + DP.G2) / (DP.energy(y0) + DP.G1 + DP.G2)
    y, worst = y0.copy(), 0.0
    for k in range(60000):
        y = DP.symplectic_euler_step(y, 1e-3)
        if k % 100 == 0:
            worst = max(worst, np.abs(rel(y) - 1).max())
    assert worst < 0.03  # measured 0.009; the excursion is O(h), not round-off
    v = y0[:, 0].copy()
    for _ in range(60000):
        v = DP.first_order_step(v, 1e-3)
    assert abs(rel(v[:, None])[0] - 1) > 0.1  # measured 0.36 lost; chaotic, so only the size is asserted


def test_slip_threshold():
    mu = 0.5
    th = an.slip_threshold_angle(mu, 1e-3)
    assert np.sin(th) - mu * np.cos(th) == pytest.approx(1e-3, rel=1e-10)
    assert an.sliding_acceleration(np.radians(20), mu) == 0.0
    assert an.sliding_acceleration(np.radians(90), mu) == pytest.approx(G)


def test_effective_mu():
    assert an.effective_mu(0.5, "elliptic", 45) == 0.5
    assert an.effective_mu(0.5, "pyramidal", 0) == pytest.approx(0.5)
    assert an.effective_mu(0.5, "pyramidal", 45) == pytest.approx(0.5 / np.sqrt(2))
    # brute force: largest F with |F cos| + |F sin| <= mu
    phi = np.radians(30)
    F = np.linspace(0, 1, 200001)
    ok = np.abs(F * np.cos(phi)) + np.abs(F * np.sin(phi)) <= 0.5
    assert F[ok].max() == pytest.approx(an.effective_mu(0.5, "pyramidal", 30), abs=1e-5)


def _contact_force(m, mu, d, tc, impratio, a0, v_t, depth):
    """Solve MuJoCo's contact problem (D8, eq. 8.1) for a point mass numerically:
    f = (normal, tangential), elliptic cone, solref = (tc, 1)."""
    Rn = (1 - d) / d / m
    AR = np.diag([1 / m + Rn, 1 / m + Rn / impratio])
    b, kd = 2 / (d * tc), 1 / (d * tc * tc)  # k d = 1 / (d tc^2)
    aref = np.array([kd * depth, -b * v_t])
    cost = lambda f: 0.5 * f @ AR @ f + f @ (np.asarray(a0) - aref)
    cons = [{"type": "ineq", "fun": lambda f: mu * f[0] - f[1]},
            {"type": "ineq", "fun": lambda f: mu * f[0] + f[1]}]
    return minimize(cost, [m * G, 0.0], constraints=cons, method="SLSQP",
                    options={"ftol": 1e-15, "maxiter": 500}).x


def test_creep_matches_contact_qp():
    m, mu, d, tc, th = 1.0, 0.5, 0.9, 0.02, np.radians(10)
    for impratio in (1.0, 10.0):
        depth = (1 - d) * G * np.cos(th) * tc * tc
        a0 = [-G * np.cos(th), G * np.sin(th)]
        net = lambda v: a0[1] + _contact_force(m, mu, d, tc, impratio, a0, v, depth)[1] / m
        v = brentq(net, 0, 0.1, xtol=1e-14)
        assert v == pytest.approx(an.creep_velocity(th, d, tc, impratio), rel=1e-5)


@pytest.mark.parametrize("v_t,impratio", [(0.1, 1.0), (1.0, 1.0), (1.0, 10.0)])
def test_sliding_normal_force_matches_contact_qp(v_t, impratio):
    m, mu, d, tc = 1.0, 0.5, 0.9, 0.02
    f = _contact_force(m, mu, d, tc, impratio, [-G, 0.0], v_t, (1 - d) * G * tc * tc)
    assert f[0] == pytest.approx(an.sliding_normal_force(m, mu, d, 2 / tc, v_t, impratio), rel=1e-6)
    assert abs(f[1]) == pytest.approx(mu * f[0], rel=1e-6)


def test_sliding_liftoff_speeds_match_contact_qp():
    m, mu, d, tc = 1.0, 0.5, 0.9, 0.02
    for impratio in (1.0, 10.0):
        v_weight, v_loss = an.sliding_liftoff_speeds(mu, d, tc, impratio)
        rest = (1 - d) * G * tc * tc
        f = lambda v, depth: _contact_force(m, mu, d, tc, impratio, [-G, 0.0], v, depth)
        fn = lambda v, depth: f(v, depth)[0]
        # first speed: below it the force is inside the cone (friction proportional to speed,
        # normal force equal to the weight); above it the force is on the cone and exceeds the weight
        below, above = f(0.98 * v_weight, rest), f(1.02 * v_weight, rest)
        assert below[0] == pytest.approx(m * G, rel=1e-6)
        assert abs(below[1]) == pytest.approx(0.98 * mu * m * G, rel=1e-5)
        assert above[0] > m * G * 1.001 and abs(above[1]) == pytest.approx(mu * above[0], rel=1e-5)
        # second speed: the depth at which the force equals the weight shrinks to zero
        assert brentq(lambda v: fn(v, 0.0) - m * G, 0.2 * v_loss, 5 * v_loss) == pytest.approx(v_loss, rel=1e-5)
        assert fn(1.2 * v_loss, 0.0) > m * G  # above it, even a grazing contact pushes the body out


def test_rolling_acceleration():
    th = np.radians(10)
    a = an.rolling_acceleration(th, 0.4)
    assert a == pytest.approx(5 / 7 * G * np.sin(th))
    # Newton + Euler with friction F: m a = m g sin - F, I alpha = F r, a = alpha r
    F = 0.4 * a  # per unit mass
    assert a == pytest.approx(G * np.sin(th) - F)


def test_solref_to_KB():
    assert an.solref_to_KB((0.02, 1.0), 0.9) == pytest.approx((2500.0, 100.0))
    assert an.solref_to_KB((-1e4, -20.0), 0.9) == (1e4, 20.0)
    assert an.solref_to_KB((0.002, 1.0), 0.9, timestep=2e-3)[0] == pytest.approx(1 / 0.004**2)
    assert an.solref_to_KB((0.002, 1.0), 0.9, timestep=2e-3, refsafe=False)[0] == pytest.approx(1 / 0.002**2)


def test_rest_penetration():
    const = (0.9, 0.9, 0.001, 0.5, 2.0)
    assert an.rest_penetration((0.02, 1.0), const) == pytest.approx(0.1 * G * 4e-4)
    assert an.rest_penetration((-1e4, -200.0), const) == pytest.approx(0.1 * G / 1e4)
    default = (0.9, 0.95, 0.001, 0.5, 2.0)
    r = an.rest_penetration((0.02, 1.0), default)
    d = an.impedance(r, default)
    assert 0.9 < d < 0.95
    assert r == pytest.approx((1 - d) * G * 0.95**2 * 4e-4 / d**2, rel=1e-10)
    assert an.impedance(0.0, default) == 0.9 and an.impedance(0.002, default) == 0.95
    assert an.impedance(0.0005, default) == pytest.approx(0.925)


def test_restitution_limits():
    assert an.restitution(1e4, 0.0, 0.9, 1.0) == pytest.approx(1.0, abs=1e-9)  # no damping
    assert an.restitution(1e4, 200.0, 0.9, 1.0) == 0.0  # critically damped: no rebound
    z = 0.1  # no gravity: Schwager and Poeschel (2007)
    sp = np.exp(-z / np.sqrt(1 - z * z) * (np.pi - np.arctan(2 * z * np.sqrt(1 - z * z) / (1 - 2 * z * z))))
    assert an.restitution(1e4, 2 * z * 100, 0.9, 1.0, g=0.0) == pytest.approx(sp, rel=1e-8)


@pytest.mark.parametrize("K,zeta,v", [(1e4, 0.1, 0.99), (1e4, 0.3, 0.99), (1e6, 0.1, 0.5), (1e3, 0.05, 2.0)])
def test_restitution_matches_event_integration(K, zeta, v):
    d, B = 0.9, 2 * zeta * np.sqrt(K)
    rhs = lambda t, y: [y[1], -(1 - d) * G - B * y[1] - K * y[0]]
    off = lambda t, y: d * G - B * y[1] - K * y[0]
    off.terminal, off.direction = True, -1
    out = lambda t, y: y[0]
    out.terminal, out.direction = True, 1
    sol = solve_ivp(rhs, (0, 1), [0, -v], events=[off, out], rtol=1e-12, atol=1e-14, max_step=1e-4)
    r, rd = sol.y[:, -1]
    e = np.sqrt(rd * rd + 2 * G * min(r, 0)) / v
    assert an.restitution(K, B, d, v) == pytest.approx(e, rel=1e-6)


def test_elastic_collision():
    m1, m2, v1 = 1.0, 3.0, 1.0
    a, b = an.elastic_collision(m1, m2, v1)
    assert m1 * a + m2 * b == pytest.approx(m1 * v1)
    assert m1 * a * a + m2 * b * b == pytest.approx(m1 * v1 * v1)


def test_damped_oscillator():
    m, k, c = 1.0, 100.0, 2.0
    s = np.roots([m, c, k])[0]
    assert abs(s.imag) == pytest.approx(an.damped_frequency(m, k, c))
    assert -s.real == pytest.approx(an.decay_rate(m, c))


def _step_matrix(m, k, c, h, integrator, eulerdamp=True):
    if integrator == "RK4":
        A = np.array([[0, 1], [-k / m, -c / m]])
        return sum(np.linalg.matrix_power(h * A, n) / f for n, f in enumerate([1, 1, 2, 6, 24]))
    mm = m + h * c if eulerdamp else m
    V = np.array([-h * k / mm, 1 - h * c / mm])  # v+ as a row acting on (x, v)
    return np.array([[1 + h * V[0], h * V[1]], V])


@pytest.mark.parametrize("c", [0.0, 2.0, 10.0])
@pytest.mark.parametrize("integrator,eulerdamp", [("Euler", True), ("Euler", False), ("implicit", True), ("RK4", True)])
def test_stability_limit_matches_spectral_radius(c, integrator, eulerdamp):
    m, k = 1.0, 100.0
    h = an.stability_limit(m, k, c, integrator, eulerdamp)
    rho = lambda x: np.abs(np.linalg.eigvals(_step_matrix(m, k, c, x, integrator, eulerdamp))).max()
    assert rho(0.999 * h) <= 1 + 1e-9
    assert rho(1.001 * h) > 1 + 1e-6


def test_rk4_undamped_limit():
    assert an.stability_limit(1.0, 100.0, 0.0, "RK4") == pytest.approx(2 * np.sqrt(2) / 10, rel=1e-9)
    assert an.stability_limit(1.0, 100.0, 0.0, "Euler") == pytest.approx(0.2)


def test_euler_discrete_oscillator():
    w, g = an.euler_discrete_oscillator(1.0, 100.0, 2.0, 1e-6)  # h -> 0 recovers the continuous values
    assert w == pytest.approx(an.damped_frequency(1.0, 100.0, 2.0), rel=1e-5)
    assert g == pytest.approx(1.0, rel=1e-5)
    w0, g0 = an.euler_discrete_oscillator(1.0, 100.0, 0.0, 4e-3)  # undamped: second-order frequency
    assert g0 == pytest.approx(0.0, abs=1e-9)
    assert w0 / 10 - 1 == pytest.approx((10 * 4e-3) ** 2 / 24, rel=1e-2)


def test_benettin_on_known_system():
    from simbreak.cases import chaos
    lam = 0.7  # linear system y' = lam y about the origin: separations grow as exp(lam t)
    out = chaos._benettin(lambda y: y * np.exp(lam * chaos.TAU), np.zeros((2, 4)))
    assert out == pytest.approx([lam, lam], rel=1e-6)


def test_fit_order_interval():
    h = np.array([4e-2, 2e-2, 1e-2, 5e-3])
    slope, half, n = fit_order(h, 3 * h**4, interval=True)
    assert slope == pytest.approx(4.0) and half < 1e-9 and n == 4
    # two terms of opposite sign that cancel inside the range: a wide interval flags a slope that is not an order
    slope, half, n = fit_order(h, np.abs(0.35 * h**4 - 70 * h**5), interval=True)
    assert half > 0.3


def test_fit_order_and_relative_error():
    h = np.array([4e-3, 2e-3, 1e-3])
    assert fit_order(h, 3 * h**2) == pytest.approx(2.0)
    assert fit_order(h, [1e-13, 1e-14, 1e-15]) is None  # all below the round-off floor
    assert relative_error(1.1, 1.0) == pytest.approx(0.1)
    assert relative_error(1e-3, 0.0) == 1e-3
    assert relative_error(1.0, None) is None
    assert relative_error(float("nan"), 1.0) == float("inf")


def test_up_crossings():
    from simbreak.mj import up_crossings
    t = np.arange(0, 3, 0.01)
    w = 2 * np.pi
    tc, vc = up_crossings(t, np.sin(w * (t - 0.123)), w * np.cos(w * (t - 0.123)))
    assert tc == pytest.approx([0.123, 1.123, 2.123], abs=1e-7)
    assert vc == pytest.approx([w, w, w], rel=1e-4)
