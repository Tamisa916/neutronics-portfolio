"""Stage 1, Step 3: solve the diffusion equation NUMERICALLY (finite volumes + power iteration).

The analytical solution only exists for simple shapes. Real reactors need a
numerical solver. Here we build one for a sphere and test it against the
analytical answer from step 2, where we know the right result.

METHOD
1. Split the sphere into N thin shells (width h). Unknown: flux phi_i in each shell.
2. Neutron balance in shell i (per second):
      leak to shell i+1  - leak from shell i-1  +  absorbed  =  (1/k) produced
   Leakage through a surface with area A (Fick's law):   D * A * (phi_i - phi_i+1) / h
   Outer surface: flux goes to zero at the extrapolated radius R + d_ext, i.e.
   a distance h/2 + d_ext beyond the last shell centre.
   This gives a matrix equation   M phi = (1/k) F phi
      M = leakage + absorption (tridiagonal),   F = production (diagonal)
3. POWER ITERATION (the deterministic twin of OpenMC's generations):
      guess phi, k
      repeat:  solve M phi_new = (1/k) F phi       <- one "generation"
               k_new = k * (total production new) / (total production old)
      until k stops changing.

Bug found while writing this: the first comparison used step 2's analytical
"zero flux at R + d_ext" shortcut, a DIFFERENT boundary condition from the solver's.
The 2,950 pcm gap was entirely that. Always test a solver against a reference with
exactly the same assumptions.

Outputs: solver_convergence.png, solver_flux.png, solver_results.json
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.linalg import solve_banded

here = Path(__file__).parent
c = json.loads((here / "one_group_constants.json").read_text())
D, Sa, nSf = c["D"], c["Sigma_a"], c["nuSigma_f"]
D_EXT = 2.13 * D


def solve(R, N, tol=1e-10, max_iter=1000, history=False):
    """Return k, shell centres, flux, k-history for a bare sphere of radius R with N shells."""
    h = R / N
    edges = np.linspace(0.0, R, N + 1)
    centres = 0.5 * (edges[:-1] + edges[1:])
    area = 4 * np.pi * edges ** 2                     # surface areas; area[0] = 0 at the centre
    vol = 4 / 3 * np.pi * np.diff(edges ** 3)        # shell volumes

    # coupling coefficient between neighbouring shells through the inner surface j
    a = D * area[1:-1] / h                            # surfaces 1..N-1
    diag = Sa * vol.copy()
    diag[:-1] += a                                    # leakage outward to i+1
    diag[1:] += a                                     # leakage inward to i-1
    diag[-1] += D * area[-1] / (h / 2 + D_EXT)        # leakage out of the sphere
    # banded form for scipy: rows = [upper, diagonal, lower]
    M = np.zeros((3, N))
    M[0, 1:] = -a
    M[1, :] = diag
    M[2, :-1] = -a
    F = nSf * vol                                     # production per unit flux, per shell

    phi, k, ks = np.ones(N), 1.0, []
    for it in range(max_iter):
        src = F * phi / k
        phi_new = solve_banded((1, 1), M, src)
        k_new = k * (F @ phi_new) / (F @ phi)
        ks.append(k_new)
        phi = phi_new / phi_new.max()
        if abs(k_new - k) < tol:
            k = k_new
            break
        k = k_new
    return k, centres, phi, ks


def critical_radius(N=400):
    lo, hi = 5.0, 15.0                                # k(lo) < 1 < k(hi)
    for _ in range(60):                               # bisection
        mid = 0.5 * (lo + hi)
        if solve(mid, N)[0] < 1:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def k_analytical(R, bc="vacuum"):
    """Exact solution of the one-group equation, phi = sin(Br)/r, with two boundary conditions.
    bc="vacuum": phi'(R)/phi(R) = -1/d_ext  (straight-line extrapolation to zero at R + d_ext,
                 applied at the REAL surface; the standard vacuum condition)
    bc="zero_at_extrapolated": phi(R + d_ext) = 0  (the textbook shortcut used in step 2;
                 only accurate when d_ext << R)"""
    from scipy.optimize import brentq
    k_inf, L2 = nSf / Sa, D / Sa
    if bc == "zero_at_extrapolated":
        B = np.pi / (R + D_EXT)
    else:
        B = brentq(lambda B: B / np.tan(B * R) - 1 / R + 1 / D_EXT, 1e-6, np.pi / R - 1e-9)
    return k_inf / (1 + L2 * B ** 2)


if __name__ == "__main__":
    R = c["radius_cm"]
    k_inf, L2 = nSf / Sa, D / Sa
    k_an = k_analytical(R, "vacuum")                   # same boundary condition as the solver
    k_short = k_analytical(R, "zero_at_extrapolated")  # step 2's shortcut

    # 1. mesh refinement: does the numerical answer approach the exact one?
    Ns = [5, 10, 20, 40, 80, 160, 320]
    ks = [solve(R, n)[0] for n in Ns]
    print(f"analytical k (vacuum BC, same as solver) = {k_an:.6f}")
    print(f"analytical k (step-2 shortcut BC)        = {k_short:.6f}\n")
    print("  shells    k (numerical)   error vs analytical [pcm]")
    for n, k in zip(Ns, ks):
        print(f"  {n:6d}    {k:.6f}      {(k - k_an) * 1e5:+8.2f}")
    errs = np.abs(np.array(ks) - k_an)
    order = np.polyfit(np.log(Ns[2:]), np.log(errs[2:]), 1)[0]
    print(f"\n  error falls as N^{order:.2f}  (2nd-order method expected: N^-2)")

    # 2. power iteration history (like OpenMC's batch table)
    k, r, phi, hist = solve(R, 160, history=True)
    print(f"\npower iteration: converged in {len(hist)} iterations, k = {k:.6f}")
    print("  iter   k")
    for i in sorted({0, 1, 2, 4, 9, len(hist) - 1}):
        if i < len(hist):
            print(f"  {i + 1:4d}   {hist[i]:.6f}")

    # 3. critical radius
    Rc = critical_radius()
    from scipy.optimize import brentq
    Rc_an = brentq(lambda r: k_analytical(r, "vacuum") - 1, 5, 15)
    Rc_short = np.pi / np.sqrt((k_inf - 1) / L2) - D_EXT
    print(f"\ncritical radius: numerical {Rc:.4f} cm, analytical (vacuum BC) {Rc_an:.4f} cm, "
          f"step-2 shortcut {Rc_short:.4f} cm, OpenMC/experiment 8.74 cm")

    json.dump({"k_analytical_vacuum_bc": k_an, "k_analytical_shortcut": k_short, "mesh": dict(zip(map(str, Ns), ks)),
               "convergence_order": order, "iterations": len(hist),
               "R_crit_numerical": Rc, "R_crit_analytical": Rc_an, "R_crit_shortcut": Rc_short},
              open(here / "solver_results.json", "w"), indent=2)

    # ---- plots
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.3))
    a1.loglog(Ns, errs * 1e5, "o-", label="numerical error")
    a1.loglog(Ns, errs[2] * 1e5 * (Ns[2] / np.array(Ns)) ** 2, "--", label=r"$\propto 1/N^2$")
    a1.set(xlabel="number of shells N", ylabel="|k − k_analytical| [pcm]",
           title="Mesh refinement: error shrinks as 1/N²")
    a1.legend()
    a2.plot(range(1, len(hist) + 1), hist, ".-")
    a2.axhline(k_an, color="red", ls="--", label=f"analytical {k_an:.4f}")
    a2.axhline(c["openmc_k"], color="black", ls=":", label=f"OpenMC {c['openmc_k']:.4f}")
    a2.set(xlabel="power iteration", ylabel="k", title="Power iteration: k converges")
    a2.legend()
    fig.tight_layout()
    fig.savefig(here / "solver_convergence.png", dpi=150)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    from scipy.optimize import brentq
    B = brentq(lambda B: B / np.tan(B * R) - 1 / R + 1 / D_EXT, 1e-6, np.pi / R - 1e-9)
    rr = np.linspace(1e-3, R, 200)
    ax.plot(rr, np.sin(B * rr) / (B * rr), label="analytical")
    ax.plot(r[::8], phi[::8] / phi[0] * np.sin(B * r[0]) / (B * r[0]), "s", ms=4,
            label="numerical solver (160 shells)")
    sp_file = here.parent / "lessons" / "01_godiva_step_by_step" / "statepoint.120.h5"
    if sp_file.exists():
        import openmc
        with openmc.StatePoint(sp_file) as sp:
            fl = sp.get_tally(name="radial flux").get_values(scores=["flux"]).ravel()
        e = np.linspace(0, R, len(fl) + 1)
        v = 4 / 3 * np.pi * np.diff(e ** 3)
        ax.plot(0.5 * (e[1:] + e[:-1]), (fl / v) / (fl[0] / v[0]), "o", ms=4,
                label="OpenMC (Monte Carlo)")
    ax.set(xlabel="radius [cm]", ylabel="flux relative to centre", ylim=(0, 1.05))
    ax.set_title("Solver = diffusion theory; both differ from Monte Carlo near the surface",
                 fontsize=10)
    ax.legend()
    fig.tight_layout()
    fig.savefig(here / "solver_flux.png", dpi=150)
