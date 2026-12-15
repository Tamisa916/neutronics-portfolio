"""Stage 0 sanity check: does OpenMC + our nuclear data give a sensible k-eff?

Model: bare sphere of highly enriched uranium metal (the Godiva configuration,
ICSBEP HEU-MET-FAST-001). Measured system was critical, so k-eff ~ 1.000.

The dimensions/densities here are the commonly used simplified-model values.
In Stage 2 you will rebuild this yourself from the ICSBEP handbook and check
every number -- do NOT treat this file as the benchmark model.

Run:  OPENMC_CROSS_SECTIONS=/path/cross_sections.xml python sanity_godiva.py
"""
import openmc

# --- Material: atom densities in atoms/(barn*cm) -------------------------
heu = openmc.Material(name="HEU metal")
heu.add_nuclide("U234", 4.9184e-4)
heu.add_nuclide("U235", 4.4994e-2)
heu.add_nuclide("U238", 2.4984e-3)
heu.set_density("sum")  # total density = sum of the atom densities above

# --- Geometry: one sphere, vacuum outside (neutrons that leave are lost) --
sphere = openmc.Sphere(r=8.7407, boundary_type="vacuum")  # cm
core = openmc.Cell(fill=heu, region=-sphere)
geometry = openmc.Geometry([core])

# --- Settings: k-eigenvalue (criticality) calculation ---------------------
settings = openmc.Settings()
settings.run_mode = "eigenvalue"
settings.particles = 10_000   # neutrons per generation (batch)
settings.batches = 120        # total generations
settings.inactive = 20        # discarded while the fission source converges
settings.source = openmc.IndependentSource(space=openmc.stats.Point())

model = openmc.Model(geometry=geometry, materials=openmc.Materials([heu]),
                     settings=settings)

if __name__ == "__main__":
    sp_path = model.run(output=False)
    with openmc.StatePoint(sp_path) as sp:
        k = sp.keff
    print(f"k-eff = {k.nominal_value:.5f} +/- {k.std_dev:.5f}")
    print(f"deviation from 1: {(k.nominal_value - 1) * 1e5:+.0f} pcm")
