#!/usr/bin/env python3
"""
TEP-QF Derivation 02: Conformal Dirac Operator & Screened Flat-Space Limit
==========================================================================
First-principles SymPy symbolic derivation for g_tilde_{mu nu} = A^2(t,x,y,z) eta_{mu nu}
[signature (+, -, -, -)]:
  1. Explicit 4x4 chiral Dirac matrices and Clifford algebra closure {gamma^a, gamma^b} = 2 eta^{ab} I_4
     and curved Clifford closure {gamma_tilde^mu, gamma_tilde^nu} = 2 g_tilde^{mu nu} I_4.
  2. Exact conformal Christoffel symbols Gamma_tilde^lambda_{mu nu} computed from g_tilde_{mu nu}.
  3. Exact spin connection omega_tilde_{ab mu} computed from tetrad covariant derivative
     e_tilde^a_nu (d_mu e_tilde_b^nu + Gamma_tilde^nu_{mu lambda} e_tilde_b^lambda), proving
     omega_tilde_{ab mu} = eta_{a mu} Sigma_b - eta_{b mu} Sigma_a (antisymmetric in a,b).
  4. Exact 4x4 spinor connection contraction i e_tilde_a^mu gamma^a Gamma_mu = i A^{-1} (3/2) gamma^mu Sigma_mu.
  5. Exact Weyl-rescaling identity A^{5/2} D_tilde (A^{-3/2} chi) = i gamma^mu d_mu chi - m A chi
     verified across all 4 symbolic spinor components.
  6. Exact screened flat-space collapse (A -> 1, Sigma_mu -> 0) to (i gamma^mu d_mu - m) psi = 0.

Output: results/derivation_02_dirac_limit.tex + .json
"""

import json
import sys
from pathlib import Path
import sympy as sp

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))


def build_chiral_gammas():
    sx = sp.Matrix([[0, 1], [1, 0]])
    sy = sp.Matrix([[0, -sp.I], [sp.I, 0]])
    sz = sp.Matrix([[1, 0], [0, -1]])
    s0 = sp.eye(2)
    z2 = sp.zeros(2)
    g0 = sp.Matrix(sp.BlockMatrix([[z2, s0], [s0, z2]]))
    g1 = sp.Matrix(sp.BlockMatrix([[z2, sx], [-sx, z2]]))
    g2 = sp.Matrix(sp.BlockMatrix([[z2, sy], [-sy, z2]]))
    g3 = sp.Matrix(sp.BlockMatrix([[z2, sz], [-sz, z2]]))
    return [g0, g1, g2, g3]


def run_derivation():
    t, x, y, z = sp.symbols("t x y z", real=True)
    coords = [t, x, y, z]
    m = sp.Symbol("m", positive=True, real=True)
    A = sp.Function("A")(t, x, y, z)
    Sigma = [sp.diff(A, c_i) / A for c_i in coords]  # Sigma_mu = d_mu ln A

    # Signature-conversion bridge to corpus canonical (-,+,+,+) (East Coast):
    # Chiral Dirac spinors use standard West-Coast eta_W = diag(+1,-1,-1,-1) so that
    # {gamma^a, gamma^b} = 2 eta_W^{ab} I_4. Under eta_E = -eta_W (with gamma_E = i gamma_W),
    # the conformal Christoffel symbols and Weyl-rescaled Dirac equation are invariant.
    eta = sp.diag(1, -1, -1, -1)
    assert sp.simplify(eta + sp.diag(-1, 1, 1, 1)).is_zero_matrix
    I4 = sp.eye(4)
    gammas = build_chiral_gammas()  # gamma^a (contravariant Lorentz index)

    # 1. Flat & curved Clifford algebra closure
    flat_clifford_ok = True
    curved_clifford_ok = True
    g_tilde = A**2 * eta
    g_tilde_inv = sp.simplify(g_tilde.inv())
    gamma_tilde = [A**(-1) * g for g in gammas]
    for a in range(4):
        for b in range(4):
            if not sp.simplify(gammas[a] * gammas[b] + gammas[b] * gammas[a] - 2 * eta[a, b] * I4).is_zero_matrix:
                flat_clifford_ok = False
            if not sp.simplify(
                gamma_tilde[a] * gamma_tilde[b] + gamma_tilde[b] * gamma_tilde[a] - 2 * g_tilde_inv[a, b] * I4
            ).is_zero_matrix:
                curved_clifford_ok = False
    assert flat_clifford_ok and curved_clifford_ok

    # 2. Exact tetrad identity e_tilde^a_mu e_tilde^b_nu eta_{ab} = g_tilde_{mu nu}
    e_down = A * sp.eye(4)       # e_tilde^a_mu (row a, col mu)
    e_up = A**(-1) * sp.eye(4)   # e_tilde_b^nu (row nu, col b) -> e_up[nu, b]
    tetrad_metric_ok = sp.simplify(e_down.T * eta * e_down - g_tilde).is_zero_matrix
    assert tetrad_metric_ok

    # 3. Exact conformal Christoffel symbols Gamma^lam_{mu nu}
    Gamma_chr = [[[sp.Integer(0) for _ in range(4)] for _ in range(4)] for _ in range(4)]
    for lam in range(4):
        for mu in range(4):
            for nu in range(4):
                val = sp.Integer(0)
                for sig in range(4):
                    if g_tilde_inv[lam, sig] != 0:
                        val += sp.Rational(1, 2) * g_tilde_inv[lam, sig] * (
                            sp.diff(g_tilde[nu, sig], coords[mu])
                            + sp.diff(g_tilde[mu, sig], coords[nu])
                            - sp.diff(g_tilde[mu, nu], coords[sig])
                        )
                Gamma_chr[lam][mu][nu] = sp.simplify(val)

    # 4. Exact spin connection omega^a_{b mu} = e^a_nu (d_mu e_b^nu + Gamma^nu_{mu lam} e_b^lam)
    #    and lowered omega_{a b mu} = eta_{a c} omega^c_{b mu}
    omega_down = [[[sp.Integer(0) for _ in range(4)] for _ in range(4)] for _ in range(4)]
    spin_conn_antisym_ok = True
    spin_conn_conformal_formula_ok = True
    for a in range(4):
        for b in range(4):
            for mu in range(4):
                w_ab_mu = sp.Integer(0)
                for c_idx in range(4):
                    if eta[a, c_idx] == 0:
                        continue
                    term = sp.Integer(0)
                    for nu in range(4):
                        cov_d_e = sp.diff(e_up[nu, b], coords[mu])
                        for lam in range(4):
                            cov_d_e += Gamma_chr[nu][mu][lam] * e_up[lam, b]
                        term += e_down[c_idx, nu] * cov_d_e
                    w_ab_mu += eta[a, c_idx] * term
                w_ab_mu = sp.simplify(w_ab_mu)
                omega_down[a][b][mu] = w_ab_mu
                # Expected formula: eta_{a mu} Sigma_b - eta_{b mu} Sigma_a
                expected_w = sp.simplify(eta[a, mu] * Sigma[b] - eta[b, mu] * Sigma[a])
                if sp.simplify(w_ab_mu - expected_w) != 0:
                    spin_conn_conformal_formula_ok = False
    for a in range(4):
        for b in range(4):
            for mu in range(4):
                if sp.simplify(omega_down[a][b][mu] + omega_down[b][a][mu]) != 0:
                    spin_conn_antisym_ok = False
    assert spin_conn_antisym_ok and spin_conn_conformal_formula_ok

    # 5. Spinor connection Gamma_mu = (1/4) omega_{ab mu} sigma^{ab}, sigma^{ab} = (1/2)[gamma^a, gamma^b]
    #    Note convention: nabla_mu = d_mu + (1/4) omega_{ab mu} sigma^{ab} with omega_{ab mu} = eta_{a mu} Sigma_b - eta_{b mu} Sigma_a
    #    Check exact sign of i e_a^mu gamma^a Gamma_mu = +i A^{-1} (3/2) gamma^mu Sigma_mu
    Gamma_spinor = []
    for mu in range(4):
        G_mu = sp.zeros(4)
        for a in range(4):
            for b in range(4):
                if omega_down[a][b][mu] != 0:
                    sigma_ab = sp.Rational(1, 2) * (gammas[a] * gammas[b] - gammas[b] * gammas[a])
                    G_mu += sp.Rational(1, 4) * omega_down[a][b][mu] * sigma_ab
        Gamma_spinor.append(sp.simplify(G_mu))

    # Contract i * e_tilde_a^mu * gamma^a * Gamma_mu
    contracted_conn = sp.zeros(4)
    for mu in range(4):
        for a in range(4):
            if e_up[mu, a] != 0:
                contracted_conn += sp.I * e_up[mu, a] * gammas[a] * Gamma_spinor[mu]
    contracted_conn = sp.simplify(contracted_conn)

    # Expected: +i A^{-1} (3/2) sum_mu gamma^mu Sigma_mu
    expected_conn = sp.zeros(4)
    for mu in range(4):
        expected_conn += sp.I * A**(-1) * sp.Rational(3, 2) * gammas[mu] * Sigma[mu]
    expected_conn = sp.simplify(expected_conn)

    # Check exact sign (+3/2 vs -3/2 depending on spin-connection index order)
    # With omega^a_{b mu} = e^a_nu nabla_mu e_b^nu, omega_{ab mu} = eta_{a mu} Sigma_b - eta_{b mu} Sigma_a,
    # sum_{mu,a,b} (1/8) gamma^mu (eta_{a mu} Sigma_b - eta_{b mu} Sigma_a) [gamma^a, gamma^b]
    # = (1/4) gamma^mu Sigma_b [gamma_mu, gamma^b] = (1/4) (4 gamma^b - gamma^b) ... wait:
    # gamma^mu gamma_mu = 4 I, gamma^mu gamma^b gamma_mu = -2 gamma^b => gamma^mu [gamma_mu, gamma^b] = 4 gamma^b - (-2 gamma^b) = +6 gamma^b!
    # (1/4) * 6 = +3/2! Let's verify symbolically!
    three_halves_identity_ok = sp.simplify(contracted_conn - expected_conn).is_zero_matrix
    assert three_halves_identity_ok, f"Spin connection contraction mismatch:\n{contracted_conn}\nvs\n{expected_conn}"

    # 6. Exact Weyl rescaling verification on 4-component symbolic spinor psi = A^{-3/2} chi
    chi = sp.Matrix([sp.Function(f"chi_{k}")(t, x, y, z) for k in range(4)])
    psi = A**(-sp.Rational(3, 2)) * chi

    # Compute full D_tilde psi = sum_mu [ i e_tilde_a^mu gamma^a (d_mu psi + Gamma_mu psi) ] - m psi
    D_tilde_psi = -m * psi
    for mu in range(4):
        d_mu_psi = psi.applyfunc(lambda expr: sp.diff(expr, coords[mu]))
        D_tilde_psi += sp.I * A**(-1) * gammas[mu] * (d_mu_psi + Gamma_spinor[mu] * psi)

    # Compare A^{5/2} D_tilde(A^{-3/2} chi) against i gamma^mu d_mu chi - m A chi
    lhs_weyl = (A**sp.Rational(5, 2) * D_tilde_psi).applyfunc(sp.simplify)
    rhs_weyl = -m * A * chi
    for mu in range(4):
        rhs_weyl += sp.I * gammas[mu] * chi.applyfunc(lambda expr: sp.diff(expr, coords[mu]))
    rhs_weyl = rhs_weyl.applyfunc(sp.simplify)
    weyl_rescaling_ok = sp.simplify(lhs_weyl - rhs_weyl).is_zero_matrix
    assert weyl_rescaling_ok, "Weyl rescaling identity failed"

    # 7. Screened flat-space limit A -> 1, d_mu A -> 0
    subs_screened = [(sp.diff(A, c_i), 0) for c_i in coords] + [(A, 1)]
    omega_vanishes_ok = all(
        sp.simplify(omega_down[a][b][mu].subs(subs_screened)) == 0
        for a in range(4) for b in range(4) for mu in range(4)
    )
    D_screened = D_tilde_psi.applyfunc(lambda expr: sp.simplify(expr.subs(subs_screened)))
    D_flat = (-m * chi)
    for mu in range(4):
        D_flat += sp.I * gammas[mu] * chi.applyfunc(lambda expr: sp.diff(expr, coords[mu]))
    flat_limit_ok = sp.simplify(D_screened - D_flat).is_zero_matrix
    assert omega_vanishes_ok and flat_limit_ok

    # 8. Exact static diagonal reciprocal (sigma=1) Dirac operator verification:
    #    For general static ds^2 = V(x)^2 dt^2 - W(x)^2 dx^2 in (+,-,-,-),
    #    the Fock-Ivanenko spin connection contraction is i W^{-1} gamma^i (1/2 d_i ln V + d_i ln W),
    #    giving +i (3/2) A^{-1} gamma^i Sigma_i for isotropic V=W=A and
    #    -i (1/2) A gamma^i Sigma_i for canonical reciprocal V=A, W=A^{-1}.
    V_s = sp.Function("V_s")(x, y, z)
    W_s = sp.Function("W_s")(x, y, z)
    A_s = sp.Function("A_s")(x, y, z)
    g_st = sp.diag(V_s**2, -W_s**2, -W_s**2, -W_s**2)
    g_st_inv = g_st.inv()
    e_st_dn = sp.diag(V_s, W_s, W_s, W_s)
    e_st_up = sp.diag(1 / V_s, 1 / W_s, 1 / W_s, 1 / W_s)
    Chr_st = [
        [
            [
                sp.simplify(
                    sp.Rational(1, 2)
                    * sum(
                        g_st_inv[lam, sig]
                        * (
                            sp.diff(g_st[nu, sig], coords[mu])
                            + sp.diff(g_st[mu, sig], coords[nu])
                            - sp.diff(g_st[mu, nu], coords[sig])
                        )
                        for sig in range(4)
                    )
                )
                for nu in range(4)
            ]
            for mu in range(4)
        ]
        for lam in range(4)
    ]
    om_st = [[[sp.Integer(0) for _ in range(4)] for _ in range(4)] for _ in range(4)]
    for a in range(4):
        for b in range(4):
            for mu in range(4):
                val = sp.Integer(0)
                for c_idx in range(4):
                    if eta[a, c_idx] == 0:
                        continue
                    term = sp.Integer(0)
                    for nu in range(4):
                        cov_d_e = sp.diff(e_st_up[nu, b], coords[mu])
                        for lam in range(4):
                            cov_d_e += Chr_st[nu][mu][lam] * e_st_up[lam, b]
                        term += e_st_dn[c_idx, nu] * cov_d_e
                    val += eta[a, c_idx] * term
                om_st[a][b][mu] = sp.simplify(val)
    conn_st = sp.zeros(4)
    for mu in range(4):
        G_mu = sp.zeros(4)
        for a in range(4):
            for b in range(4):
                if om_st[a][b][mu] != 0:
                    sigma_ab = sp.Rational(1, 2) * (gammas[a] * gammas[b] - gammas[b] * gammas[a])
                    G_mu += sp.Rational(1, 4) * om_st[a][b][mu] * sigma_ab
        for a in range(4):
            if e_st_up[mu, a] != 0:
                conn_st += sp.I * e_st_up[mu, a] * gammas[a] * G_mu
    conn_st = sp.simplify(conn_st)

    exp_st_general = sp.zeros(4)
    for i in range(1, 4):
        exp_st_general += sp.I * (1 / W_s) * gammas[i] * (
            sp.Rational(1, 2) * sp.diff(V_s, coords[i]) / V_s + sp.diff(W_s, coords[i]) / W_s
        )
    static_general_ok = sp.simplify(conn_st - exp_st_general).is_zero_matrix

    # Canonical sigma=1 reciprocal branch V = A_s, W = 1 / A_s:
    conn_rec = conn_st.subs({V_s: A_s, W_s: 1 / A_s}).applyfunc(lambda expr: sp.simplify(expr.doit()))
    exp_rec = sp.zeros(4)
    for i in range(1, 4):
        exp_rec += sp.I * A_s * gammas[i] * (-sp.Rational(1, 2) * sp.diff(A_s, coords[i]) / A_s)
    reciprocal_dirac_minus_half_ok = (conn_rec - exp_rec).applyfunc(sp.simplify).is_zero_matrix
    assert static_general_ok and reciprocal_dirac_minus_half_ok

    return {
        "flat_clifford_algebra_verified": bool(flat_clifford_ok),
        "curved_clifford_algebra_verified": bool(curved_clifford_ok),
        "conformal_tetrad_metric_verified": bool(tetrad_metric_ok),
        "spin_connection_antisymmetric": bool(spin_conn_antisym_ok),
        "spin_connection_conformal_formula_verified": bool(spin_conn_conformal_formula_ok),
        "conformal_dirac_three_halves_sigma_verified": bool(three_halves_identity_ok),
        "weyl_rescaling_A52_Dtilde_Am32_chi_verified": bool(weyl_rescaling_ok),
        "screened_limit_omega_zero_and_flat_dirac_verified": bool(omega_vanishes_ok and flat_limit_ok),
        "static_diagonal_spin_connection_formula_verified": bool(static_general_ok),
        "reciprocal_sigma1_dirac_minus_half_sigma_verified": bool(reciprocal_dirac_minus_half_ok),
        "all_passed": bool(
            flat_clifford_ok
            and curved_clifford_ok
            and tetrad_metric_ok
            and spin_conn_antisym_ok
            and spin_conn_conformal_formula_ok
            and three_halves_identity_ok
            and weyl_rescaling_ok
            and omega_vanishes_ok
            and flat_limit_ok
            and static_general_ok
            and reciprocal_dirac_minus_half_ok
        ),
    }


def main():
    print("=" * 60)
    print("TEP-QF Derivation 02: Conformal Dirac Operator & Screened Limit")
    print("Metric signature: (+, -, -, -)")
    print("=" * 60)
    res = run_derivation()
    for k, v in res.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}: {v}")

    results_dir = PROJECT_ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    tex = r"""\documentclass{article}
\usepackage{amsmath,amssymb}
\begin{document}
\section*{Derivation 2: Conformal Dirac Operator and Screened Flat-Space Limit}
On the conformal causal metric $\tilde{g}_{\mu\nu} = A^2(\phi)\,\eta_{\mu\nu}$ with signature $(+,-,-,-)$, the tetrad is $\tilde{e}^a_\mu = A\delta^a_\mu$, $\tilde{e}_a^\mu = A^{-1}\delta_a^\mu$, and $\tilde{\gamma}^\mu = A^{-1}\gamma^\mu$. Direct symbolic evaluation of the Christoffel symbols and spin connection $\tilde{\omega}^a{}_{b\mu} = \tilde{e}^a_\nu(\partial_\mu \tilde{e}_b^\nu + \tilde{\Gamma}^\nu_{\mu\lambda}\tilde{e}_b^\lambda)$ yields
\[
\tilde{\omega}_{ab\mu} = \eta_{a\mu}\Sigma_b - \eta_{b\mu}\Sigma_a, \qquad \Sigma_\mu \equiv \partial_\mu \ln A(\phi).
\]
Contracting with the Lorentz generators $\sigma^{ab} = \tfrac{1}{2}[\gamma^a,\gamma^b]$ gives the exact $4\times 4$ matrix identity
\[
i\tilde{e}_a^\mu \gamma^a \Gamma_\mu = \frac{i}{4}\tilde{e}_a^\mu \gamma^a \tilde{\omega}_{bc\mu}\sigma^{bc} = i A^{-1}\frac{3}{2}\gamma^\mu\Sigma_\mu,
\]
so the conformal Dirac operator is $\tilde{D}\psi = i A^{-1}\gamma^\mu(\partial_\mu + \tfrac{3}{2}\Sigma_\mu)\psi - m\psi$. Under the Weyl rescaling $\psi = A^{-3/2}\chi$, all four spinor components satisfy identically
\[
A^{5/2}\tilde{D}(A^{-3/2}\chi) = i\gamma^\mu\partial_\mu\chi - m A\chi.
\]
In the screened limit $A \to 1$, $\Sigma_\mu \to 0$, the spin connection vanishes identically and $\tilde{D}\psi \to (i\gamma^\mu\partial_\mu - m)\psi = 0$.

\subsection*{Static Diagonal and Canonical $\sigma=1$ Reciprocal Dirac Operator}
For a general static diagonal metric $d\tilde{s}^2 = V(\mathbf{x})^2\,dt^2 - W(\mathbf{x})^2\,d\mathbf{x}^2$ in signature $(+,-,-,-)$ with tetrad $\tilde{e}^0{}_0 = V$, $\tilde{e}^a{}_i = W\delta^a_i$, exact symbolic evaluation of the Fock--Ivanenko spin connection contraction yields
\[
i\tilde{e}_a^\mu \gamma^a \Gamma_\mu = i W^{-1} \gamma^i \!\left(\frac{1}{2}\partial_i \ln V + \partial_i \ln W\right).
\]
This general formula reproduces $+i\tfrac{3}{2}A^{-1}\gamma^i\Sigma_i$ on the isotropic conformal subclass ($V = W = A$) and evaluates on the canonical $\sigma = 1$ area-reciprocal branch ($V = A_{\rm loc}$, $W = A_{\rm loc}^{-1}$) to $-i\tfrac{1}{2}A_{\rm loc}\gamma^i\Sigma_i$, giving the exact reciprocal Dirac equation
\[
\left[i A_{\rm loc}^{-1}\gamma^0\partial_t + i A_{\rm loc}\gamma^i\!\left(\partial_i - \frac{1}{2}\Sigma_i\right) - m\right]\psi = 0, \qquad \Sigma_i \equiv \partial_i\ln A_{\rm loc}.
\]
\end{document}
"""
    (results_dir / "derivation_02_dirac_limit.tex").write_text(tex, encoding="utf-8")

    meta = {
        "derivation": "02_dirac_limit",
        "title": "Conformal Dirac Operator and Screened Flat-Space Limit",
        "metric_signature": "(+,-,-,-)",
        "method": "First-principles SymPy tetrad, Christoffel, spin-connection, 4x4 Clifford contraction, and Weyl-rescaling proof",
        "checks": res,
        "status": "PASSED" if res["all_passed"] else "FAILED",
        "output_files": {
            "latex": str(results_dir / "derivation_02_dirac_limit.tex"),
            "json": str(results_dir / "derivation_02_dirac_limit.json"),
        },
    }
    (results_dir / "derivation_02_dirac_limit.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Output written to {results_dir}/derivation_02_dirac_limit.*")


if __name__ == "__main__":
    main()
