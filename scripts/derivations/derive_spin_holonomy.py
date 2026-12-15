#!/usr/bin/env python3
"""
TEP-QF Derivation 03: Spin-1/2 as Temporal-Orientation Holonomy
=================================================================
Consistent SU(2) -> SO(3) double-cover holonomy derivation without
4*pi double-counting (#81):
  - Conformal sector: Sigma_mu = d_mu ln A(phi) is exact => zero holonomy.
  - Orientation sector: unit-winding connection one-form vartheta_theta = n / r
    (vartheta_r = 0) yields single-circuit (2*pi spatial loop gamma_{2pi})
    orientation holonomy:
        Delta Theta(gamma_{2pi}) = oint_{gamma_{2pi}} vartheta_mu dx^mu = 2*pi*n.
  - Half-integer spinor coupling (generator J_3 = sigma_3 / 2, action weight hbar/2,
    dS superset (hbar/2) vartheta_mu dx^mu):
      * Under one 2*pi rotation (gamma_{2pi}, n = +/-1):
          Delta S / hbar = +/- pi  =>  exp(i Delta S / hbar) = -1,
          U(gamma_{2pi}) = exp(-i J_3 Delta Theta) = -I_2  (exact spinor sign flip!).
      * Under a 4*pi rotation (gamma_{4pi} = 2 gamma_{2pi}, n = +/-1):
          Delta Theta(gamma_{4pi}) = 4*pi*n,
          Delta S / hbar = +/- 2*pi => exp(i Delta S / hbar) = +1,
          U(gamma_{4pi}) = exp(-i J_3 Delta Theta) = +I_2  (4*pi periodicity!).

Output: results/derivation_03_spin_holonomy.tex + .json
"""

import json
import sys
from pathlib import Path
import numpy as np
import sympy as sp

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))


def run_derivation():
    # 1. Exact conformal Stokes null: oint d(ln A) = 0 on smooth periodic loop
    theta = sp.Symbol("theta", real=True)
    r = sp.Symbol("r", positive=True, real=True)
    n_int = sp.Symbol("n", integer=True)
    beta, M_Pl, phi0, eps = sp.symbols("beta M_Pl phi0 eps", real=True)

    # Smooth single-valued conformal profile along loop phi(theta) = phi0 + eps*cos(theta)
    phi_loop = phi0 + eps * sp.cos(theta)
    A_loop = sp.exp(beta * phi_loop / M_Pl)
    Sigma_theta = sp.diff(sp.log(A_loop), theta)
    conformal_holonomy = sp.simplify(sp.integrate(Sigma_theta, (theta, 0, 2 * sp.pi)))
    conformal_zero_ok = conformal_holonomy == 0
    assert conformal_zero_ok

    # 2. SU(2) Lie algebra and Casimir verification
    sx = sp.Matrix([[0, 1], [1, 0]])
    sy = sp.Matrix([[0, -sp.I], [sp.I, 0]])
    sz = sp.Matrix([[1, 0], [0, -1]])
    Jx, Jy, Jz = sx / 2, sy / 2, sz / 2
    I2 = sp.eye(2)

    su2_ok = (
        sp.simplify(Jx * Jy - Jy * Jx - sp.I * Jz).is_zero_matrix
        and sp.simplify(Jy * Jz - Jz * Jy - sp.I * Jx).is_zero_matrix
        and sp.simplify(Jz * Jx - Jx * Jz - sp.I * Jy).is_zero_matrix
        and sp.simplify(Jx**2 + Jy**2 + Jz**2 - sp.Rational(3, 4) * I2).is_zero_matrix
    )
    assert su2_ok

    # 3. Orientation connection one-form vartheta_theta = n / r, vartheta_r = 0
    #    Line integral over a single 2*pi circuit (gamma_{2pi}) and double 4*pi circuit (gamma_{4pi})
    vartheta_theta = n_int / r
    Delta_Theta_2pi = sp.simplify(sp.integrate(vartheta_theta * r, (theta, 0, 2 * sp.pi)))
    Delta_Theta_4pi = sp.simplify(sp.integrate(vartheta_theta * r, (theta, 0, 4 * sp.pi)))
    assert sp.simplify(Delta_Theta_2pi - 2 * sp.pi * n_int) == 0
    assert sp.simplify(Delta_Theta_4pi - 4 * sp.pi * n_int) == 0

    # 4. Half-integer spinor coupling: dS superset (hbar/2) vartheta_mu dx^mu
    #    Scalar phase factor exp(i Delta S / hbar) and SU(2) holonomy U(gamma) = exp(-i J_z Delta Theta)
    spinor_checks = {}
    all_spinor_ok = True
    for n_val in (+1, -1):
        dTheta_2pi = Delta_Theta_2pi.subs(n_int, n_val)
        dTheta_4pi = Delta_Theta_4pi.subs(n_int, n_val)

        dS_over_hbar_2pi = sp.simplify(sp.Rational(1, 2) * dTheta_2pi)
        dS_over_hbar_4pi = sp.simplify(sp.Rational(1, 2) * dTheta_4pi)

        phase_2pi = sp.simplify(sp.exp(sp.I * dS_over_hbar_2pi))
        phase_4pi = sp.simplify(sp.exp(sp.I * dS_over_hbar_4pi))

        U_2pi = sp.simplify(sp.exp(-sp.I * Jz * dTheta_2pi))
        U_4pi = sp.simplify(sp.exp(-sp.I * Jz * dTheta_4pi))

        ok_2pi = (phase_2pi == -1) and sp.simplify(U_2pi + I2).is_zero_matrix
        ok_4pi = (phase_4pi == 1) and sp.simplify(U_4pi - I2).is_zero_matrix
        all_spinor_ok = all_spinor_ok and ok_2pi and ok_4pi
        spinor_checks[f"n={n_val:+d}"] = {
            "Delta_Theta_2pi_rad": float(dTheta_2pi.evalf()),
            "Delta_S_over_hbar_2pi_rad": float(dS_over_hbar_2pi.evalf()),
            "exp_i_DeltaS_2pi": int(phase_2pi),
            "U_2pi_equals_minus_I2": bool(sp.simplify(U_2pi + I2).is_zero_matrix),
            "Delta_Theta_4pi_rad": float(dTheta_4pi.evalf()),
            "Delta_S_over_hbar_4pi_rad": float(dS_over_hbar_4pi.evalf()),
            "exp_i_DeltaS_4pi": int(phase_4pi),
            "U_4pi_equals_plus_I2": bool(sp.simplify(U_4pi - I2).is_zero_matrix),
        }
    assert all_spinor_ok

    # Numerical contour quadrature verification on unit circle r = 1.0
    r_num = 1.0
    th_2pi = np.linspace(0.0, 2.0 * np.pi, 4096)
    th_4pi = np.linspace(0.0, 4.0 * np.pi, 8192)
    num_dTheta_2pi = float(np.trapezoid(np.full_like(th_2pi, 1.0 / r_num) * r_num, th_2pi))
    num_dTheta_4pi = float(np.trapezoid(np.full_like(th_4pi, 1.0 / r_num) * r_num, th_4pi))
    num_phase_2pi = complex(np.exp(1j * 0.5 * num_dTheta_2pi))
    num_phase_4pi = complex(np.exp(1j * 0.5 * num_dTheta_4pi))
    numerical_ok = (
        abs(num_dTheta_2pi - 2.0 * np.pi) < 1e-12
        and abs(num_dTheta_4pi - 4.0 * np.pi) < 1e-12
        and abs(num_phase_2pi - (-1.0 + 0j)) < 1e-12
        and abs(num_phase_4pi - (1.0 + 0j)) < 1e-12
    )
    assert numerical_ok

    return {
        "conformal_stokes_null_verified": bool(conformal_zero_ok),
        "su2_algebra_and_casimir_verified": bool(su2_ok),
        "single_circuit_2pi_sign_flip_verified": bool(all_spinor_ok),
        "double_circuit_4pi_return_verified": bool(all_spinor_ok),
        "numerical_contour_quadrature_verified": bool(numerical_ok),
        "spinor_checks": spinor_checks,
        "numerical_demo": {
            "loop_radius": r_num,
            "winding_number": 1,
            "vartheta_theta_formula": "n / r",
            "Delta_Theta_2pi_rad": num_dTheta_2pi,
            "Delta_S_over_hbar_2pi_rad": 0.5 * num_dTheta_2pi,
            "exp_i_DeltaS_2pi_real": float(num_phase_2pi.real),
            "Delta_Theta_4pi_rad": num_dTheta_4pi,
            "Delta_S_over_hbar_4pi_rad": 0.5 * num_dTheta_4pi,
            "exp_i_DeltaS_4pi_real": float(num_phase_4pi.real),
        },
        "all_passed": bool(conformal_zero_ok and su2_ok and all_spinor_ok and numerical_ok),
    }


def main():
    print("=" * 60)
    print("TEP-QF Derivation 03: Spin-1/2 as Temporal-Orientation Holonomy")
    print("=" * 60)
    res = run_derivation()
    for k, v in res.items():
        if k not in ("spinor_checks", "numerical_demo"):
            print(f"  [{'PASS' if v else 'FAIL'}] {k}: {v}")

    results_dir = PROJECT_ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    tex = r"""\documentclass{article}
\usepackage{amsmath,amssymb}
\begin{document}
\section*{Derivation 3: Spin-1/2 as Temporal-Orientation Holonomy}
The conformal sector carries zero holonomy: for smooth single-valued $A(\phi)$, $\oint_C \Sigma_\mu\,dx^\mu = \oint_C d(\ln A) = 0$.

In the postulated orientation bundle (structure group $SO(3)$ with spin cover $SU(2)$), a minimal topological defect carries the connection one-form $\vartheta_\theta = n/r$, $\vartheta_r = 0$ ($n \in \mathbb{Z}$). Integrating over one single $2\pi$ circuit $\gamma_{2\pi}$ ($\theta \in [0,2\pi]$) gives the orientation-bundle holonomy
\[
\Delta\Theta(\gamma_{2\pi}) = \oint_{\gamma_{2\pi}} \vartheta_\mu\,dx^\mu = 2\pi n.
\]
The spinor matter-clock phase couples in the fundamental (half-integer) representation of the double cover $SU(2) \to SO(3)$, with generator $J_3 = \sigma_3/2$ and phase contribution $dS \supset (\hbar/2)\vartheta_\mu\,dx^\mu$. For minimal winding $n = \pm 1$:
\begin{align*}
\gamma_{2\pi}\text{ ($2\pi$ rotation):} \quad & \frac{\Delta S(\gamma_{2\pi})}{\hbar} = \pm\pi \;\Longrightarrow\; e^{i\Delta S/\hbar} = -1, \quad U(\gamma_{2\pi}) = e^{-i J_3 \Delta\Theta} = -I_2, \\
\gamma_{4\pi} = 2\gamma_{2\pi}\text{ ($4\pi$ rotation):} \quad & \frac{\Delta S(\gamma_{4\pi})}{\hbar} = \pm 2\pi \;\Longrightarrow\; e^{i\Delta S/\hbar} = +1, \quad U(\gamma_{4\pi}) = +I_2.
\end{align*}
Thus $4\pi$ periodicity follows directly from the half-integer spinor weight acting on a unit $2\pi$ orientation-bundle winding without double-counting the factor of two. The non-abelian $SU(2)$ completion is developed in TEP-SPIN (Paper 24).
\end{document}
"""
    (results_dir / "derivation_03_spin_holonomy.tex").write_text(tex, encoding="utf-8")

    meta = {
        "derivation": "03_spin_holonomy",
        "title": "Spin-1/2 as Temporal-Orientation Holonomy",
        "method": "Exact line integral of unit-winding orientation connection vartheta_theta = n/r lifted to SU(2) spinor double cover (weight hbar/2)",
        "key_result": "Single 2*pi loop gives Delta Theta = +/-2*pi and spinor phase Delta S/hbar = +/-pi (U = -I_2, sign flip); 4*pi double loop restores U = +I_2",
        "epistemic_status": "Proposed geometric structure beyond the scalar sector; exact U(1)/SU(2) double-cover holonomy verified here, non-abelian multi-defect completion in TEP-SPIN (Paper 24)",
        "checks": {k: v for k, v in res.items() if k not in ("spinor_checks", "numerical_demo")},
        "spinor_checks": res["spinor_checks"],
        "numerical_demo": res["numerical_demo"],
        "status": "PASSED" if res["all_passed"] else "FAILED",
        "output_files": {
            "latex": str(results_dir / "derivation_03_spin_holonomy.tex"),
            "json": str(results_dir / "derivation_03_spin_holonomy.json"),
        },
    }
    (results_dir / "derivation_03_spin_holonomy.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Output written to {results_dir}/derivation_03_spin_holonomy.*")


if __name__ == "__main__":
    main()
