"""Stage 1, Step 1: get ONE-GROUP cross sections for Godiva from OpenMC.

The diffusion equation needs a few numbers per material (macroscopic cross
sections, unit 1/cm = probability of a reaction per cm travelled):
  Sigma_t      total
  Sigma_a      absorption (fission + capture)
  nuSigma_f    neutrons produced by fission per cm
  Sigma_tr     transport cross section = Sigma_t - mu_bar * Sigma_s
               (corrects for neutrons scattering mostly FORWARD)
  D = 1 / (3 Sigma_tr)   diffusion coefficient [cm]

Real cross sections vary hugely with energy. "One group" means: average each
one over Godiva's actual neutron spectrum, weighting by flux:
  Sigma_x = (reaction rate x) / (flux)
We get both from OpenMC tallies over the whole sphere.

Output: one_group_constants.json
"""
import json
import sys
import tempfile
from pathlib import Path

import openmc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lessons" / "01_godiva_step_by_step"))
from step1_materials import heu, materials          # noqa: E402  (reuse Lesson 1)
from step2_geometry import geometry, core           # noqa: E402

settings = openmc.Settings()
settings.particles, settings.batches, settings.inactive = 20_000, 120, 20
settings.source = openmc.IndependentSource(space=openmc.stats.Point())

cell_f = openmc.CellFilter([core], filter_id=10)
t = openmc.Tally(tally_id=10, name="one-group")
t.filters = [cell_f]
t.scores = ["flux", "total", "absorption", "nu-fission", "fission", "scatter"]
# scatter with a Legendre order-1 filter gives Sigma_s1 = mu_bar * Sigma_s
t_p1 = openmc.Tally(tally_id=11, name="scatter P1")
t_p1.filters = [cell_f, openmc.LegendreFilter(order=1, filter_id=11)]
t_p1.scores = ["scatter"]
model = openmc.Model(geometry, materials, settings, openmc.Tallies([t, t_p1]))

with tempfile.TemporaryDirectory() as d:
    sp_path = model.run(cwd=d, output=False)
    with openmc.StatePoint(sp_path) as sp:
        k = sp.keff
        g = lambda s: sp.get_tally(name="one-group").get_values(scores=[s]).item()
        flux = g("flux")
        rr = {s: g(s) for s in ["total", "absorption", "nu-fission", "fission", "scatter"]}
        p1 = sp.get_tally(name="scatter P1").get_values().ravel()   # [P0, P1]
        leak = sp.global_tallies["mean"][sp.global_tallies["name"] == b"leakage"].item()

sig = {s: rr[s] / flux for s in rr}           # flux-weighted one-group cross sections
sig_s1 = p1[1] / flux                         # mu_bar * Sigma_s
mu_bar = sig_s1 / sig["scatter"]
sig_tr = sig["total"] - sig_s1
D = 1.0 / (3.0 * sig_tr)

out = {
    "Sigma_t": sig["total"], "Sigma_a": sig["absorption"], "nuSigma_f": sig["nu-fission"],
    "Sigma_f": sig["fission"], "Sigma_s": sig["scatter"], "mu_bar": mu_bar,
    "Sigma_tr": sig_tr, "D": D, "nu": sig["nu-fission"] / sig["fission"],
    "openmc_k": k.nominal_value, "openmc_k_sd": k.std_dev, "openmc_leakage": leak,
    "radius_cm": 8.7407,
}
Path(__file__).with_name("one_group_constants.json").write_text(json.dumps(out, indent=2))

print("One-group constants for Godiva (flux-weighted over its own spectrum):")
for key in ["Sigma_t", "Sigma_s", "Sigma_a", "Sigma_f", "nuSigma_f", "nu", "mu_bar", "Sigma_tr", "D"]:
    unit = "" if key in ("nu", "mu_bar") else (" cm" if key == "D" else " 1/cm")
    print(f"  {key:10s} = {out[key]:.5f}{unit}")
print(f"\n  mean free path 1/Sigma_t = {1 / sig['total']:.2f} cm   (sphere radius 8.74 cm)")
print(f"  OpenMC reference: k = {k.nominal_value:.5f} +/- {k.std_dev:.5f}, leakage = {leak:.4f}")
