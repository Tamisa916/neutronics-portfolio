"""Stage 1, Step 2: solve the one-group diffusion equation for a bare sphere ON PAPER.

The equation (steady state, one energy group):

      -D ∇²φ      +   Σa φ      =   (1/k) νΣf φ
      ^^^^^^^^        ^^^^^         ^^^^^^^^^^^^
      LEAKAGE         ABSORPTION    PRODUCTION (divided by k so it balances)

Bare sphere, flux zero at the "extrapolated" radius R~ = R + 2.13 D:
      φ(r) = sin(B r) / r,     B = π / R~     (B² = "geometric buckling")

Putting φ into the equation gives:
      k = νΣf / (Σa + D B²) = k_inf / (1 + L² B²)
  where k_inf = νΣf / Σa   (k of an INFINITE sphere: no leakage)
        L²    = D / Σa     (diffusion length², how far neutrons wander)
        1/(1 + L²B²) = P_NL, the probability a neutron does NOT leak

Outputs: printed comparison + analytical_vs_openmc.png
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

here = Path(__file__).parent
c = json.loads((here / "one_group_constants.json").read_text())
D, Sa, nSf, R = c["D"], c["Sigma_a"], c["nuSigma_f"], c["radius_cm"]

k_inf = nSf / Sa
L2 = D / Sa
d_ext = 2.13 * D                       # extrapolation distance (≈ 0.71 transport mean free paths)


def k_of_radius(R, extrapolate=True):
    Rt = R + d_ext if extrapolate else R
    B2 = (np.pi / Rt) ** 2
    return k_inf / (1 + L2 * B2), 1 / (1 + L2 * B2)


k_diff, p_nl = k_of_radius(R)
k_noext, _ = k_of_radius(R, extrapolate=False)
B2_crit = (k_inf - 1) / L2                 # buckling that makes k = 1
R_crit = np.pi / np.sqrt(B2_crit) - d_ext

print(f"k_inf  = nuSigma_f / Sigma_a       = {k_inf:.4f}   (no leakage at all)")
print(f"L      = sqrt(D / Sigma_a)         = {np.sqrt(L2):.2f} cm")
print(f"d_ext  = 2.13 D                    = {d_ext:.2f} cm")
print()
print(f"{'':32s}{'diffusion':>12s}{'OpenMC':>12s}")
print(f"{'k at R = 8.7407 cm':32s}{k_diff:12.4f}{c['openmc_k']:12.4f}")
print(f"{'leakage fraction (1 - P_NL)':32s}{1 - p_nl:12.4f}{c['openmc_leakage']:12.4f}")
print(f"{'critical radius [cm]':32s}{R_crit:12.2f}{8.74:12.2f}")
print(f"\n(without the extrapolation distance: k = {k_noext:.4f})")
print(f"diffusion error in k: {(k_diff - c['openmc_k']) * 1e5:+.0f} pcm")

# ---- compare flux SHAPE with OpenMC's radial tally from Lesson 1 (if available)
fig, ax = plt.subplots(figsize=(7, 4.5))
r = np.linspace(1e-3, R, 200)
B = np.pi / (R + d_ext)
phi = np.sin(B * r) / (B * r)              # normalised to 1 at the centre
ax.plot(r, phi, label="diffusion theory: sin(Br)/(Br)")
sp_file = here.parent / "lessons" / "01_godiva_step_by_step" / "statepoint.120.h5"
if sp_file.exists():
    import openmc
    with openmc.StatePoint(sp_file) as sp:
        fl = sp.get_tally(name="radial flux").get_values(scores=["flux"]).ravel()
    edges = np.linspace(0, R, len(fl) + 1)
    vol = 4 / 3 * np.pi * np.diff(edges ** 3)
    mid = 0.5 * (edges[1:] + edges[:-1])
    ax.plot(mid, (fl / vol) / (fl[0] / vol[0]), "o", ms=4, label="OpenMC (Lesson 1 tally)")
ax.axvline(R, color="black")
ax.set(xlabel="radius [cm]", ylabel="flux relative to centre", ylim=(0, 1.05),
       title="Flux shape: diffusion theory vs Monte Carlo")
ax.legend()
fig.tight_layout()
fig.savefig(here / "analytical_vs_openmc.png", dpi=150)
