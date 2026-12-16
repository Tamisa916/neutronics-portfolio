"""Lesson 1, Step 1: MATERIALS -- what is the sphere made of?

OpenMC needs, for every material:
  - which nuclides (isotopes) are in it, and how much of each
  - the overall density
It then looks up each nuclide's cross sections in the library pointed to by
OPENMC_CROSS_SECTIONS (our ENDF/B-VIII.1 files).
"""
import openmc

heu = openmc.Material(material_id=1, name="HEU metal (Godiva)")

# Amounts given as ATOM DENSITIES, unit = atoms per (barn * cm).
#   1 barn = 1e-24 cm^2, so atoms/(b*cm) = 1e24 atoms/cm^3.
#   Benchmark reports (ICSBEP) usually give compositions this way.
heu.add_nuclide("U234", 4.9184e-4)
heu.add_nuclide("U235", 4.4994e-2)   # ~93.7 at% of the uranium
heu.add_nuclide("U238", 2.4984e-3)

# "sum": total density = the sum of the atom densities above.
# (Alternative you will also see: heu.set_density("g/cm3", 18.74) with
#  fractions instead of densities.)
heu.set_density("sum")

materials = openmc.Materials([heu])

if __name__ == "__main__":
    materials.export_to_xml()          # writes materials.xml (OpenMC's real input)
    print(heu)                         # OpenMC's summary of the material
    print(f"mass density = {heu.get_mass_density():.3f} g/cm3")
