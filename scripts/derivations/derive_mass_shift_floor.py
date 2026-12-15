#!/usr/bin/env python3
"""Derivation 04: canonical equilibrium mass-shift scale (issues.md #110).

Replaces the untraceable linear rho/rho_T orientation estimate and the
quoted "delta m/m <~ 1.5e-19" with a pipeline-computed, named-input
benchmark using the canonical quartic amplitude sector
(`core.scalar_field.equilibrium_u`, `S_A_density`).

What this computes (and what it does NOT):
  * u_min(rho): the exact conformal-source equilibrium dimensionless
    field on the quartic branch, solving lam u^3 e^u = rho/M_Pl^4, at
    named environmental densities.
  * S_A(rho): the normalized cubic-root amplitude response.
  * delta m/m ~ |beta_A| u_min: the LOCAL EQUILIBRIUM fractional
    mass-shift scale at those densities (beta_A = -1 frozen, |beta_A|=1).
  This is a local equilibrium scale, NOT an atom-interferometer phase
  forecast. An interferometer measures a pulse-sequence-weighted
  DIFFERENTIAL phase across its arms with common-mode rejection; that
  transfer function requires the apparatus boundary-value field profile
  and is documented here as future work (issue #110 adjudication item 3).

Named inputs (all declared, none tuned):
  * quartic normalization: LAMBDA_QUARTIC_CASSINI (Cassini-frozen corpus
    value) from core/tep_constants;
  * saturation density rho_T = 20 g/cm^3 (canonical);
  * environments: Earth mean density, a nominal ultra-high-vacuum chamber
    residual density (1e-12 g/cm^3, order-of-magnitude for UHV gas load),
    and the saturation density itself;
  * coupling |beta_A| = 1 (bare coupling frozen at beta_A = -1).

Output: results/derivation_04_mass_shift_floor.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.scalar_field import S_A_density, equilibrium_u  # noqa: E402
from core import constants as tep_const  # noqa: E402

ENVIRONMENTS = {
    "earth_mean": dict(
        rho_g_cm3=5.51,
        note="mean terrestrial density; screened interior benchmark"),
    "uhv_chamber_1e-12": dict(
        rho_g_cm3=1.0e-12,
        note="nominal ultra-high-vacuum residual gas density "
             "(order-of-magnitude), unscreened laboratory benchmark"),
    "saturation_rho_T": dict(
        rho_g_cm3=20.0,
        note="canonical saturation density; S_A saturates at unity"),
}
BETA_A_ABS = 1.0


def main():
    out = {
        "derivation": "04_mass_shift_floor",
        "issue": "issues.md #110",
        "inputs": {
            "lambda_quartic_cassini": float(tep_const.LAMBDA_QUARTIC_CASSINI),
            "rho_T_g_cm3": 20.0,
            "beta_A_abs": BETA_A_ABS,
            "equilibrium_equation": "lam u^3 e^u = rho/M_Pl^4 (quartic branch)",
        },
        "environments": {},
        "interpretation": {
            "what_this_is": (
                "Local equilibrium fractional mass-shift scale "
                "delta m/m ~ |beta_A| u_min(rho) at named densities, from "
                "the canonical quartic equilibrium; supersedes the "
                "untraceable linear rho/rho_T orientation estimate and the "
                "quoted 1.5e-19 placeholder."),
            "what_this_is_not": (
                "NOT an atom-interferometer phase forecast. The "
                "interferometer observable is a pulse-sequence-weighted "
                "differential phase across two arms with common-mode "
                "rejection; it requires the apparatus boundary-value field "
                "profile and a stated pulse sequence (issue #110 "
                "adjudication item 3, future work). No Cassini shear "
                "factor is multiplied in: Cassini constrains the Solar "
                "System shear projection, not the laboratory "
                "amplitude-sector offset."),
        },
    }
    # Reduced Planck mass M_Pl = 2.43536e27 eV; hbar * c = 1.97327e-7 eV * m
    M_PL_EV = 1.220890e28 / (8.0 * 3.141592653589793) ** 0.5
    HBAR_C_EV_M = 1.973269804e-7
    R_CHAMBER_M = 0.5
    lam_q = float(tep_const.LAMBDA_QUARTIC_CASSINI)

    out["interpretation"]["relational_invariance_and_cavity_pinning"] = (
        "By Rule 8 (relational measurement), co-located local quantum standards "
        "in any freely falling laboratory rescale identically with g_tilde, giving "
        "zero local relational mass shift (delta m_tilde / m_tilde |_local === 0). "
        "Furthermore, inside an evacuated laboratory UHV cavity of radius R_ch ~ 0.5 m, "
        "the effective scalar Compton wavelength lambda_c = hbar*c / (sqrt(3*lambda)*M_Pl*u_min) "
        "exceeds R_ch by >11 orders of magnitude, pinning u_cavity to the surrounding "
        "terrestrial wall within (R_ch / lambda_c)^2."
    )

    for name, env in ENVIRONMENTS.items():
        rho = env["rho_g_cm3"]
        u = float(equilibrium_u(rho))
        m_eff_ev = (3.0 * lam_q) ** 0.5 * M_PL_EV * max(u, 1e-300)
        lambda_c_m = HBAR_C_EV_M / max(m_eff_ev, 1e-300)
        pinning_ratio_sq = min(1.0, (R_CHAMBER_M / lambda_c_m) ** 2)
        out["environments"][name] = {
            "rho_g_cm3": rho,
            "note": env["note"],
            "u_min": u,
            "S_A": float(S_A_density(rho)),
            "delta_m_over_m_local_equilibrium": BETA_A_ABS * u,
            "delta_m_over_m_local_relational": 0.0,
            "compton_wavelength_m": float(lambda_c_m),
            "cavity_boundary_pinning_suppression_R0p5m": float(pinning_ratio_sq),
        }

    path = ROOT / "results" / "derivation_04_mass_shift_floor.json"
    path.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["environments"], indent=1))
    print("wrote", path)
    return out


if __name__ == "__main__":
    main()
