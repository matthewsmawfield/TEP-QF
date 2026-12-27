"""End-to-end pytest suite verifying TEP-QF first-principles SymPy proofs (#81, #82)."""
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DERIV_DIR = REPO_ROOT / "scripts" / "derivations"
sys.path.insert(0, str(DERIV_DIR))

from derive_klein_gordon import run_derivation as run_kg
from derive_dirac_limit import run_derivation as run_dirac
from derive_spin_holonomy import run_derivation as run_spin
from sympy_audit import run_all_audits


def test_klein_gordon_wkb_extracted_from_wave_eq():
    res = run_kg()
    assert res["box_tilde_derived_from_metric"] is True
    assert res["wkb_hbar_m2_hj_extracted"] is True
    assert res["wkb_hbar_m1_transport_extracted"] is True
    assert res["wkb_covariant_current_conservation"] is True
    assert res["wkb_hbar_0_quantum_potential_extracted"] is True
    assert res["screened_limit_verified"] is True


def test_conformal_dirac_three_halves_sigma_and_weyl_rescaling():
    res = run_dirac()
    assert res["flat_clifford_algebra_verified"] is True
    assert res["curved_clifford_algebra_verified"] is True
    assert res["spin_connection_conformal_formula_verified"] is True
    assert res["conformal_dirac_three_halves_sigma_verified"] is True
    assert res["weyl_rescaling_A52_Dtilde_Am32_chi_verified"] is True
    assert res["screened_limit_omega_zero_and_flat_dirac_verified"] is True
    assert res["static_diagonal_spin_connection_formula_verified"] is True
    assert res["reciprocal_sigma1_dirac_minus_half_sigma_verified"] is True


def test_spin_half_double_cover_has_no_4pi_double_counting():
    res = run_spin()
    assert res["conformal_stokes_null_verified"] is True
    assert res["su2_algebra_and_casimir_verified"] is True
    assert res["single_circuit_2pi_sign_flip_verified"] is True
    assert res["double_circuit_4pi_return_verified"] is True
    for key in ("n=+1", "n=-1"):
        sc = res["spinor_checks"][key]
        assert sc["exp_i_DeltaS_2pi"] == -1
        assert sc["U_2pi_equals_minus_I2"] is True
        assert sc["exp_i_DeltaS_4pi"] == 1
        assert sc["U_4pi_equals_plus_I2"] is True


def test_master_sympy_audit_runs_and_writes_verified_artifacts():
    meta = run_all_audits()
    assert meta["status"] == "PASSED"
    assert meta["audits"]["03b_disformal_obstruction"]["sherman_morrison_inverse_verified"] is True
    assert meta["audits"]["05_cpt_spinor_algebra"]["CPT_product_equals_plus_i_gamma5"] is True
    assert (REPO_ROOT / "results" / "sympy_audit.json").exists()
    saved = json.loads((REPO_ROOT / "results" / "sympy_audit.json").read_text(encoding="utf-8"))
    assert saved["status"] == "PASSED"
