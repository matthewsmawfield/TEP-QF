#!/usr/bin/env python3
"""
TEP-QF Derivation 01: Klein-Gordon as the Linear Phase-Field Equation
=====================================================================
Exact symbolic derivation of the causal d'Alembertian Box_tilde from
g_tilde_{mu nu} = A^2(t,x,y,z) * eta_{mu nu} [signature (+,-,-,-)],
followed by programmatic WKB order extraction from wave_eq =
(Box_tilde + m^2 c^2 / hbar^2) Psi = 0 with Psi = R exp(i S / hbar).

Every order O(hbar^-2), O(hbar^-1), and O(hbar^0) is extracted directly
from the expanded wave_eq and verified identically against the expected
g_tilde-Hamilton-Jacobi, covariant current-conservation, and conformal
quantum-potential identities.

Output: results/derivation_01_klein_gordon.tex + .json
"""

import json
import sys
from pathlib import Path
import sympy as sp

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))


def run_derivation():
    t, x, y, z = sp.symbols("t x y z", real=True)
    coords = [t, x, y, z]
    m, c, hbar = sp.symbols("m c hbar", positive=True, real=True)

    R = sp.Function("R")(t, x, y, z)
    S = sp.Function("S")(t, x, y, z)
    A = sp.Function("A")(t, x, y, z)

    # Signature-conversion bridge to corpus canonical (-,+,+,+) (East Coast):
    # Klein-Gordon WKB derivation uses West-Coast eta_W = diag(+1,-1,-1,-1) matching
    # derive_dirac_limit.py; under eta_E = -eta_W, Box_tilde_E = -Box_tilde_W so
    # (Box_tilde_W + m^2 c^2 / hbar^2) Psi = 0 <=> (-Box_tilde_E + m^2 c^2 / hbar^2) Psi = 0.
    eta = sp.diag(1, -1, -1, -1)
    assert sp.simplify(eta + sp.diag(-1, 1, 1, 1)).is_zero_matrix
    g_tilde = A**2 * eta
    g_tilde_inv = sp.simplify(g_tilde.inv())
    sqrt_neg_g = sp.simplify(sp.sqrt(-g_tilde.det()))  # A^4 for A > 0
    A_pos = sp.Symbol("A_pos", positive=True)
    sqrt_neg_g_pos = A**4

    E = sp.exp(sp.I * S / hbar)
    Psi = R * E

    # Derive Box_tilde Psi directly from (1/sqrt(-g_tilde)) d_mu(sqrt(-g_tilde) g_tilde^{mu nu} d_nu Psi)
    Box_tilde_from_metric = sp.Integer(0)
    for mu_i in range(4):
        for nu_i in range(4):
            if g_tilde_inv[mu_i, nu_i] != 0:
                Box_tilde_from_metric += (
                    sp.diff(sqrt_neg_g_pos * g_tilde_inv[mu_i, nu_i] * sp.diff(Psi, coords[nu_i]), coords[mu_i])
                    / sqrt_neg_g_pos
                )
    Box_tilde_from_metric = sp.expand(Box_tilde_from_metric)

    # Compare against explicit conformal formula A^{-2} Box_M Psi + 2 A^{-3} eta(dA, dPsi)
    Box_M_Psi = sum(eta[i, i] * sp.diff(Psi, coords[i], 2) for i in range(4))
    shear_term = 2 * A**(-3) * sum(eta[i, i] * sp.diff(A, coords[i]) * sp.diff(Psi, coords[i]) for i in range(4))
    Box_tilde_formula = sp.expand(A**(-2) * Box_M_Psi + shear_term)
    box_identity_ok = sp.simplify(Box_tilde_from_metric - Box_tilde_formula) == 0
    assert box_identity_ok, "Derived Box_tilde disagrees with conformal formula"

    # Construct wave equation directly from derived Box_tilde_from_metric
    wave_eq = Box_tilde_from_metric + (m**2 * c**2 / hbar**2) * Psi

    # Divide by E = exp(i S / hbar), substitute u = 1/hbar, extract coefficients programmatically
    u = sp.Symbol("u", real=True)
    reduced = sp.expand(sp.simplify(wave_eq / E)).subs(1 / hbar, u)
    # Also ensure hbar^{-2} -> u^2
    reduced = sp.expand(reduced.subs(hbar, 1 / u))

    poly = sp.Poly(reduced, u)
    assert poly.degree() == 2, f"Expected degree 2 in 1/hbar, got {poly.degree()}"

    c_m2 = sp.expand(poly.nth(2))
    c_m1 = sp.expand(poly.nth(1))
    c_0 = sp.expand(poly.nth(0))

    # Verify reconstruction: c_m2 * u^2 + c_m1 * u + c_0 == reduced
    assert sp.simplify(c_m2 * u**2 + c_m1 * u + c_0 - reduced) == 0

    # Expected O(hbar^{-2}): R * (-g_tilde^{mu nu} d_mu S d_nu S + m^2 c^2)
    grad_S_sq = sum(eta[i, i] * sp.diff(S, coords[i])**2 for i in range(4))
    expected_m2 = sp.expand(-A**(-2) * R * grad_S_sq + m**2 * c**2 * R)
    hj_ok = sp.simplify(c_m2 - expected_m2) == 0
    assert hj_ok, "Extracted O(hbar^-2) does not match g_tilde-HJ"

    # Expected O(hbar^{-1}): i * [2 A^{-2} eta(dR, dS) + A^{-2} R Box_M S + 2 A^{-3} R eta(dA, dS)]
    Box_M_S = sum(eta[i, i] * sp.diff(S, coords[i], 2) for i in range(4))
    eta_dR_dS = sum(eta[i, i] * sp.diff(R, coords[i]) * sp.diff(S, coords[i]) for i in range(4))
    eta_dA_dS = sum(eta[i, i] * sp.diff(A, coords[i]) * sp.diff(S, coords[i]) for i in range(4))
    expected_m1 = sp.expand(sp.I * (2 * A**(-2) * eta_dR_dS + A**(-2) * R * Box_M_S + 2 * A**(-3) * R * eta_dA_dS))
    transport_ok = sp.simplify(c_m1 - expected_m1) == 0
    assert transport_ok, "Extracted O(hbar^-1) does not match transport equation"

    # Also verify exact covariant current conservation: (c_m1 / i) * R == (1/sqrt(-g_tilde)) d_mu(sqrt(-g_tilde) R^2 g_tilde^{mu nu} d_nu S)
    cov_div_J = sp.Integer(0)
    for mu_i in range(4):
        cov_div_J += sp.diff(sqrt_neg_g_pos * R**2 * g_tilde_inv[mu_i, mu_i] * sp.diff(S, coords[mu_i]), coords[mu_i]) / sqrt_neg_g_pos
    current_conservation_ok = sp.simplify((c_m1 / sp.I) * R - cov_div_J) == 0
    assert current_conservation_ok, "Covariant current conservation identity failed"

    # Expected O(hbar^0): A^{-2} Box_M R + 2 A^{-3} eta(dA, dR)
    Box_M_R = sum(eta[i, i] * sp.diff(R, coords[i], 2) for i in range(4))
    eta_dA_dR = sum(eta[i, i] * sp.diff(A, coords[i]) * sp.diff(R, coords[i]) for i in range(4))
    expected_0 = sp.expand(A**(-2) * Box_M_R + 2 * A**(-3) * eta_dA_dR)
    quantum_ok = sp.simplify(c_0 - expected_0) == 0
    assert quantum_ok, "Extracted O(hbar^0) does not match conformal quantum potential"

    # Verify screened limit A -> 1, d_mu A -> 0 directly on extracted coefficients
    subs_screened = [(sp.diff(A, c_i), 0) for c_i in coords] + [(A, 1)]
    c_m2_scr = sp.simplify(c_m2.subs(subs_screened))
    c_m1_scr = sp.simplify((c_m1 / sp.I).subs(subs_screened))
    c_0_scr = sp.simplify(c_0.subs(subs_screened))

    std_div_J = sum(eta[i, i] * sp.diff(R**2 * sp.diff(S, coords[i]), coords[i]) for i in range(4))
    screened_ok = (
        sp.simplify(c_m2_scr - (-R * grad_S_sq + m**2 * c**2 * R)) == 0
        and sp.simplify(R * c_m1_scr - std_div_J) == 0
        and sp.simplify(c_0_scr - Box_M_R) == 0
    )
    assert screened_ok, "Screened limit verification failed"

    return {
        "box_tilde_derived_from_metric": bool(box_identity_ok),
        "wkb_hbar_m2_hj_extracted": bool(hj_ok),
        "wkb_hbar_m1_transport_extracted": bool(transport_ok),
        "wkb_covariant_current_conservation": bool(current_conservation_ok),
        "wkb_hbar_0_quantum_potential_extracted": bool(quantum_ok),
        "screened_limit_verified": bool(screened_ok),
        "all_passed": bool(
            box_identity_ok and hj_ok and transport_ok and current_conservation_ok and quantum_ok and screened_ok
        ),
    }


def main():
    print("=" * 60)
    print("TEP-QF Derivation 01: KG as Linear Phase-Field Equation")
    print("Metric signature: (+, -, -, -)")
    print("=" * 60)
    res = run_derivation()
    for k, v in res.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}: {v}")

    results_dir = PROJECT_ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    tex_content = r"""\documentclass{article}
\usepackage{amsmath,amssymb}
\begin{document}
\section*{Derivation 1: Klein-Gordon as the Linear Phase-Field Equation}
\textbf{Metric signature:} $(+, -, -, -)$ throughout.

From $\tilde{g}_{\mu\nu} = A^2(\phi)\,\eta_{\mu\nu}$ ($\sqrt{-\tilde{g}} = A^4$), the covariant d'Alembertian is derived directly as
\[
\tilde{\Box}\Psi = \frac{1}{\sqrt{-\tilde{g}}}\partial_\mu\!\left(\sqrt{-\tilde{g}}\,\tilde{g}^{\mu\nu}\partial_\nu\Psi\right)
= A^{-2}\Box_M\Psi + 2A^{-3}\eta^{\mu\nu}(\partial_\mu A)(\partial_\nu\Psi).
\]
Inserting the WKB ansatz $\Psi = R\,e^{iS/\hbar}$ into $(\tilde{\Box} + m^2 c^2/\hbar^2)\Psi = 0$, dividing by $e^{iS/\hbar}$, and extracting polynomial powers of $\hbar^{-1}$ programmatically in SymPy verifies:
\begin{itemize}
\item $\mathcal{O}(\hbar^{-2})$: $\tilde{g}^{\mu\nu}(\partial_\mu S)(\partial_\nu S) = m^2 c^2$ ($\tilde{g}$-Hamilton--Jacobi equation).
\item $\mathcal{O}(\hbar^{-1})$: $\tilde{\nabla}_\mu\!\left(R^2 \tilde{g}^{\mu\nu}\partial_\nu S\right) = 0$ (exact covariant probability-current conservation with temporal shear).
\item $\mathcal{O}(\hbar^{0})$: $A^{-2}\Box_M R + 2A^{-3}\eta^{\mu\nu}(\partial_\mu A)(\partial_\nu R) = \tilde{\Box}R$ (conformal quantum potential).
\end{itemize}
In the screened limit $A \to 1$, $\partial_\mu A \to 0$, all three orders reduce identically to the flat-space Klein--Gordon WKB hierarchy.
\end{document}
"""
    (results_dir / "derivation_01_klein_gordon.tex").write_text(tex_content, encoding="utf-8")

    meta = {
        "derivation": "01_klein_gordon",
        "title": "Klein-Gordon as the Linear Phase-Field Equation",
        "metric_signature": "(+,-,-,-)",
        "method": "Direct metric derivation of Box_tilde and programmatic polynomial WKB extraction from wave_eq",
        "checks": res,
        "status": "PASSED" if res["all_passed"] else "FAILED",
        "output_files": {
            "latex": str(results_dir / "derivation_01_klein_gordon.tex"),
            "json": str(results_dir / "derivation_01_klein_gordon.json"),
        },
    }
    (results_dir / "derivation_01_klein_gordon.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Output written to {results_dir}/derivation_01_klein_gordon.*")


if __name__ == "__main__":
    main()
