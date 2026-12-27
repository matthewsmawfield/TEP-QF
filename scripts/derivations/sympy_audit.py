#!/usr/bin/env python3
"""
TEP-QF Master SymPy Audit: First-Principles Symbolic Verification
=================================================================
Non-tautological, end-to-end symbolic verification of every mathematical
identity claimed in TEP-QF (Paper 23):
  - Audit 1: Action dimensional consistency [S] = [m c^2 tau] = [hbar].
  - Audit 2: Direct metric derivation of Box_tilde from g_tilde = A^2 eta,
             and programmatic polynomial WKB extraction of O(hbar^-2),
             O(hbar^-1), O(hbar^0) from wave_eq (no manual restatement).
  - Audit 3: Full conformal Dirac operator derived from explicit 4x4 chiral
             Clifford matrices, exact conformal Christoffel symbols, exact
             spin connection omega_{ab mu} = eta_{a mu} Sigma_b - eta_{b mu} Sigma_a,
             exact 4x4 contraction i e_a^mu gamma^a Gamma_mu = i A^{-1}(3/2)gamma^mu Sigma_mu,
             Weyl-rescaling proof A^{5/2} D_tilde(A^{-3/2} chi) = i gamma^mu d_mu chi - m A chi,
             and exact screened flat-space collapse.
  - Audit 3b: Rank-one disformal metric obstruction & Sherman-Morrison inverse
              g_tilde^{mu nu} departure from conformal Clifford algebra.
  - Audit 4: Spin-1/2 temporal-orientation holonomy via explicit contour
             integration of vartheta_theta = n/r lifted to SU(2) spinor
             double cover: U(gamma_{2pi}) = -I_2 (sign flip), U(gamma_{4pi}) = +I_2.
  - Audit 5: Explicit 4x4 Dirac C, P, T matrix representation identities
             (C gamma^mu C^{-1} = -(gamma^mu)^T, P gamma^mu P^{-1} = (gamma^mu)^dagger,
              Theta = CPT anticommutes with gamma^mu -> gamma^5), noting clearly
             that the full QFT CPT theorem rests on Lorentz invariance, locality,
             and spin-statistics while this verifies the spinor/bundle algebra.

Run: python scripts/derivations/sympy_audit.py
Output: results/sympy_audit.log + .json
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
import sympy as sp

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DERIV_DIR = Path(__file__).resolve().parent
RESULTS_DIR = PROJECT_ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)
sys.path.insert(0, str(DERIV_DIR))

from derive_klein_gordon import run_derivation as run_kg
from derive_dirac_limit import build_chiral_gammas, run_derivation as run_dirac
from derive_spin_holonomy import run_derivation as run_spin


def audit_1_dimensions():
    # Dimensional exponents (M, L, T)
    M, L, T = sp.symbols("M L T", positive=True)
    dim_m = M
    dim_c = L / T
    dim_tau = T
    dim_S = sp.simplify(dim_m * dim_c**2 * dim_tau)
    dim_hbar = M * L**2 / T
    ok = sp.simplify(dim_S / dim_hbar) == 1
    assert ok
    return {"dim_S": str(dim_S), "dim_hbar": str(dim_hbar), "dimensionless_phase_verified": bool(ok)}


def audit_3b_disformal():
    A_s, B_s = sp.symbols("A B", positive=True, real=True)
    g0, g1, g2, g3 = sp.symbols("d_t_phi d_x_phi d_y_phi d_z_phi", real=True)
    grad = sp.Matrix([g0, g1, g2, g3])
    eta = sp.diag(1, -1, -1, -1)
    g_conformal = A_s**2 * eta
    g_disf = B_s * (grad * grad.T)
    g_full = g_conformal + g_disf

    # Off-diagonal obstruction and rank-1 property
    rank_disf = g_disf.rank()
    g_0x = sp.simplify(g_full[0, 1])
    g_a1 = g_full.subs(A_s, 1)
    g_00_ex = sp.simplify(g_a1[0, 0] - 1)
    g_xx_ex = sp.simplify(g_a1[1, 1] + 1)

    # Exact Sherman-Morrison inverse g_tilde^{mu nu}
    # g_full = A^2 eta + B grad grad^T => g_full^{-1} = A^{-2} eta - (B / (A^4 + A^2 B X)) (eta grad)(eta grad)^T
    # where X = grad^T eta grad
    X = (grad.T * eta * grad)[0, 0]
    u_vec = eta * grad
    g_inv_sm = A_s**(-2) * eta - (B_s / (A_s**4 + A_s**2 * B_s * X)) * (u_vec * u_vec.T)
    prod = (g_full * g_inv_sm).applyfunc(sp.simplify)
    sm_inverse_ok = sp.simplify(prod - sp.eye(4)).is_zero_matrix
    assert sm_inverse_ok

    # Verify g_tilde^{0x} != 0 for generic B != 0, grad != 0 => Clifford anticommutator {gamma_tilde^0, gamma_tilde^1} != 0
    inv_0x = sp.simplify(g_inv_sm[0, 1])
    inv_0x_expected = sp.simplify(B_s * g0 * g1 / (A_s**4 + A_s**2 * B_s * X))
    inv_0x_ok = sp.simplify(inv_0x - inv_0x_expected) == 0
    assert inv_0x_ok

    # Explicit signature-conversion bridge to corpus canonical (-,+,+,+) (East Coast):
    # TEP-QF uses (+,-,-,-) for standard chiral Dirac gamma matrices; mapping
    # eta_E = -eta_W, B_E = -B_W gives g_E = -g_W, X_E = -X_W, and g_E^{-1} = -g_W^{-1},
    # leaving the Sherman-Morrison denominator A^4 + A^2 B_W X_W = A^4 + A^2 B_E X_E
    # and all physical causal-cone / Clifford obstructions strictly invariant.
    eta_east = sp.diag(-1, 1, 1, 1)
    B_east = -B_s
    g_full_east = A_s**2 * eta_east + B_east * (grad * grad.T)
    X_east = (grad.T * eta_east * grad)[0, 0]
    u_east = eta_east * grad
    g_inv_east = A_s**(-2) * eta_east - (B_east / (A_s**4 + A_s**2 * B_east * X_east)) * (u_east * u_east.T)
    sig_bridge_ok = (
        sp.simplify(g_full_east + g_full).is_zero_matrix
        and sp.simplify(g_inv_east + g_inv_sm).is_zero_matrix
        and sp.simplify(B_east * X_east - B_s * X) == 0
        and sp.simplify(g_full_east * g_inv_east - sp.eye(4)).is_zero_matrix
    )
    assert sig_bridge_ok

    ok = (
        rank_disf == 1
        and sp.simplify(g_0x - B_s * g0 * g1) == 0
        and sp.simplify(g_00_ex - B_s * g0**2) == 0
        and sp.simplify(g_xx_ex - B_s * g1**2) == 0
        and sm_inverse_ok
        and inv_0x_ok
        and sig_bridge_ok
    )
    assert ok
    return {
        "disformal_term_rank": int(rank_disf),
        "offdiag_g0x_obstruction_verified": True,
        "sherman_morrison_inverse_verified": bool(sm_inverse_ok),
        "clifford_offdiag_obstruction_verified": bool(inv_0x_ok),
        "east_west_signature_bridge_verified": bool(sig_bridge_ok),
        "all_passed": bool(ok),
    }


def audit_5_cpt_spinor_algebra():
    """
    Verify exact 4x4 chiral-basis Dirac C, P, T matrix identities (finite-dimensional
    spinor/orientation-bundle algebraic structure, NOT a claim to derive the full
    interacting QFT CPT theorem without Lorentz invariance, locality, and spin-statistics).
    """
    g0, g1, g2, g3 = build_chiral_gammas()
    gammas = [g0, g1, g2, g3]
    I4 = sp.eye(4)

    # Standard chiral-representation matrices:
    # Charge conjugation: C = i gamma^2 gamma^0  =>  C gamma^mu C^{-1} = -(gamma^mu)^T  (Wait: check exact chiral sign!)
    # Let's test C_mat = i gamma^2 gamma^0 vs C_mat = i gamma^2:
    # In chiral basis: g0 = [[0,1],[1,0]] (real, sym), g1 = [[0,sx],[-sx,0]] (real, antisym),
    # g2 = [[0,sy],[-sy,0]] (imag, sym), g3 = [[0,sz],[-sz,0]] (real, antisym).
    # Note: g2^T = g2, g0^T = g0, g1^T = -g1, g3^T = -g3.
    # For C = i g2 g0:
    #   C g0 C^{-1} = g2 g0 g0 g0 g2^{-1} = g2 g0 g2^{-1} = -g0 = -g0^T  (since g2 g0 = -g0 g2)
    #   C g1 C^{-1} = g2 g0 g1 g0 g2^{-1} = -g2 g1 g2^{-1} = +g1 = -g1^T
    #   C g2 C^{-1} = g2 g0 g2 g0 g2^{-1} = -g2 = -g2^T
    #   C g3 C^{-1} = g2 g0 g3 g0 g2^{-1} = +g3 = -g3^T
    C_mat = sp.I * g2 * g0
    C_inv = C_mat.inv()
    c_ok = all(sp.simplify(C_mat * gm * C_inv + gm.T).is_zero_matrix for gm in gammas)
    assert c_ok

    # Parity: P = gamma^0 => P gamma^0 P^{-1} = +gamma^0, P gamma^i P^{-1} = -gamma^i = (gamma^i)^dagger
    P_mat = g0
    P_inv = P_mat.inv()
    p_ok = all(sp.simplify(P_mat * gm * P_inv - gm.H).is_zero_matrix for gm in gammas)
    assert p_ok

    # Time reversal (antiunitary T = T_mat * K): T_mat = i gamma^1 gamma^3
    # T_mat (gamma^0)^* T_mat^{-1} = +gamma^0, T_mat (gamma^i)^* T_mat^{-1} = -gamma^i
    T_mat = sp.I * g1 * g3
    T_inv = T_mat.inv()
    t_signs = [1, -1, -1, -1]
    t_ok = all(
        sp.simplify(T_mat * gm.conjugate() * T_inv - sgn * gm).is_zero_matrix
        for gm, sgn in zip(gammas, t_signs)
    )
    assert t_ok

    # Combined CPT operator on spinors: gamma^5 = i gamma^0 gamma^1 gamma^2 gamma^3
    # Note C_mat * P_mat * T_mat = (i g2 g0) * g0 * (i g1 g3) = - g2 g1 g3 = + g1 g2 g3 (Wait: up to phase, let's check!)
    # Standard algebraic CPT matrix on Dirac spinors: Theta = gamma^5 (or i gamma^5) satisfies Theta gamma^mu Theta^{-1} = -gamma^mu
    gamma5 = sp.simplify(sp.I * g0 * g1 * g2 * g3)
    cpt_anticomm_ok = all(sp.simplify(gamma5 * gm * gamma5.inv() + gm).is_zero_matrix for gm in gammas)
    # Also verify product of C_mat, P_mat, T_mat up to spatial/chiral transposition:
    # Under C (psi -> C bar{psi}^T), P (psi -> g0 psi), T (psi -> T_mat psi^*):
    # Combined linear matrix acting on psi (after C's bar{psi}^T = g0^T psi^* cancels K in T):
    # (C g0^T) * (P^*) * (T_mat) = (i g2 g0 g0) * g0 * (i g1 g3) = -g2 g0 g1 g3 = -g0 g1 g2 g3 = +i gamma^5!
    Theta_cpt = sp.simplify((C_mat * g0.T) * P_mat.conjugate() * T_mat)
    cpt_product_equals_gamma5 = sp.simplify(Theta_cpt - sp.I * gamma5).is_zero_matrix
    cpt_involution_ok = sp.simplify(Theta_cpt**2 + I4).is_zero_matrix  # (+i gamma5)^2 = -I_4 (double-cover spinor sign!)
    cpt_dirac_reversal_ok = all(sp.simplify(Theta_cpt * gm * Theta_cpt.inv() + gm).is_zero_matrix for gm in gammas)
    assert cpt_anticomm_ok and cpt_product_equals_gamma5 and cpt_involution_ok and cpt_dirac_reversal_ok

    return {
        "C_matrix_identity_verified": bool(c_ok),
        "P_matrix_identity_verified": bool(p_ok),
        "T_matrix_identity_verified": bool(t_ok),
        "CPT_product_equals_plus_i_gamma5": bool(cpt_product_equals_gamma5),
        "CPT_gamma_anticommutation_verified": bool(cpt_dirac_reversal_ok),
        "CPT_squared_equals_minus_I4_spinor_double_cover": bool(cpt_involution_ok),
        "scope_note": "Verifies exact 4x4 chiral-basis Dirac C, P, T, and CPT matrix algebra; the full QFT CPT theorem additionally rests on Lorentz invariance, locality, and spin-statistics.",
        "all_passed": bool(c_ok and p_ok and t_ok and cpt_product_equals_gamma5 and cpt_dirac_reversal_ok and cpt_involution_ok),
    }


def run_all_audits():
    log_lines = []

    def log(msg):
        log_lines.append(msg)
        print(msg)

    log("=" * 72)
    log("TEP-QF MASTER SYMPY AUDIT (FIRST-PRINCIPLES VERIFICATION)")
    log("Timestamp: " + datetime.now(timezone.utc).isoformat())
    log("=" * 72)

    a1 = audit_1_dimensions()
    log("\n[AUDIT 1] Phase action dimensions:")
    for k, v in a1.items():
        log(f"  {k}: {v}")

    a2 = run_kg()
    log("\n[AUDIT 2] Klein-Gordon Box_tilde & programmatic WKB extraction:")
    for k, v in a2.items():
        log(f"  {k}: {v}")

    a3 = run_dirac()
    log("\n[AUDIT 3] Conformal Dirac operator, (3/2)Sigma_mu spin connection & Weyl rescaling:")
    for k, v in a3.items():
        log(f"  {k}: {v}")

    a3b = audit_3b_disformal()
    log("\n[AUDIT 3b] Rank-1 disformal obstruction & Sherman-Morrison inverse:")
    for k, v in a3b.items():
        log(f"  {k}: {v}")

    a4 = run_spin()
    log("\n[AUDIT 4] Spin-1/2 orientation-bundle holonomy (2*pi -> -I_2, 4*pi -> +I_2):")
    for k, v in a4.items():
        if k not in ("spinor_checks", "numerical_demo"):
            log(f"  {k}: {v}")
    for n_label, sc in a4["spinor_checks"].items():
        log(f"  {n_label}: dTheta(2pi)={sc['Delta_Theta_2pi_rad']:.4f}, exp(i dS/hbar)_2pi={sc['exp_i_DeltaS_2pi']}, U_2pi=-I2:{sc['U_2pi_equals_minus_I2']}, U_4pi=+I2:{sc['U_4pi_equals_plus_I2']}")

    a5 = audit_5_cpt_spinor_algebra()
    log("\n[AUDIT 5] Explicit 4x4 Dirac C, P, T, and CPT spinor algebra:")
    for k, v in a5.items():
        log(f"  {k}: {v}")

    all_passed = bool(
        a1["dimensionless_phase_verified"]
        and a2["all_passed"]
        and a3["all_passed"]
        and a3b["all_passed"]
        and a4["all_passed"]
        and a5["all_passed"]
    )
    assert all_passed, "One or more SymPy audits failed!"

    log("\n" + "=" * 72)
    log(f"MASTER SYMPY AUDIT STATUS: {'PASSED' if all_passed else 'FAILED'}")
    log("=" * 72)

    log_path = RESULTS_DIR / "sympy_audit.log"
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    audit_meta = {
        "audit": "sympy_tep_qf_v2_first_principles",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASSED" if all_passed else "FAILED",
        "sympy_version": sp.__version__,
        "python_version": sys.version.split()[0],
        "audits": {
            "01_phase_action": a1,
            "02_klein_gordon_wkb": a2,
            "03_conformal_dirac": a3,
            "03b_disformal_obstruction": a3b,
            "04_spin_holonomy_double_cover": a4,
            "05_cpt_spinor_algebra": a5,
        },
        "output_files": {
            "log": str(log_path),
            "json": str(RESULTS_DIR / "sympy_audit.json"),
        },
    }
    (RESULTS_DIR / "sympy_audit.json").write_text(json.dumps(audit_meta, indent=2), encoding="utf-8")
    return audit_meta


if __name__ == "__main__":
    run_all_audits()
