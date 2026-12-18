"""Lesson 1, Step 4: TALLIES -- what do we want to measure?

k-eff is computed automatically. Everything else must be requested as a TALLY.
A tally = FILTERS (where / which energies / which cell...) x SCORES (what quantity).
OpenMC adds up the contribution of every simulated neutron to each tally.

Normalization: in eigenvalue mode results are PER SOURCE NEUTRON
(per neutron started in a generation).
"""
import numpy as np
import openmc
from step1_materials import heu
from step2_geometry import core

tallies = openmc.Tallies()

# One cell filter, reused by several tallies (creating two identical ones
# triggers an IDWarning).
cell_filter = openmc.CellFilter(core)

# --- Tally 1: neutron energy spectrum ---------------------------------------
# 200 energy bins, equally spaced in log(E), from 0.01 eV to 20 MeV.
# Answers: is this a fast or a thermal system?
energy_bins = np.logspace(np.log10(1e-2), np.log10(20e6), 201)   # eV
t_spec = openmc.Tally(tally_id=1, name="spectrum")
t_spec.filters = [cell_filter, openmc.EnergyFilter(energy_bins)]
t_spec.scores = ["flux"]
tallies.append(t_spec)

# --- Tally 2: reaction rates, split by nuclide ------------------------------
# Answers: where do neutrons go? (fission vs capture vs leakage)
#   nu-fission : neutrons PRODUCED by fission
#   absorption : neutrons LOST to absorption (fission + capture)
#   (n,2n)     : a fast neutron knocks out 2 neutrons -> +1 extra neutron
# Neutron balance (per source neutron):
#   1 + (n,2n) = absorption + leakage
#   leakage    = 1 + (n,2n) - absorption
t_rx = openmc.Tally(tally_id=2, name="reactions")
t_rx.filters = [cell_filter]
t_rx.nuclides = ["U234", "U235", "U238", "total"]
t_rx.scores = ["fission", "nu-fission", "absorption", "(n,gamma)", "(n,2n)"]
tallies.append(t_rx)

# --- Tally 3: flux vs radius ---------------------------------------------------
# A spherical mesh: 20 shells from r = 0 to the surface.
# Answers: how does the flux fall off towards the surface (leakage)?
# mesh_id=2 is REQUIRED: the entropy mesh in step 3 is mesh 1. Without an
# explicit ID both scripts auto-number their mesh "1", tallies.xml says "mesh 1",
# and OpenMC silently uses the 8x8x8 entropy mesh instead -> wrong tally, no error.
shells = openmc.SphericalMesh(r_grid=np.linspace(0.0, 8.7407, 21), mesh_id=2)
t_rad = openmc.Tally(tally_id=3, name="radial flux")
t_rad.filters = [openmc.MeshFilter(shells)]
t_rad.scores = ["flux", "fission"]
tallies.append(t_rad)

if __name__ == "__main__":
    tallies.export_to_xml()   # writes tallies.xml
    for t in tallies:
        n_bins = int(np.prod([f.num_bins for f in t.filters]))
        print(f"tally {t.id} '{t.name}': {n_bins} filter bins x "
              f"{len(t.nuclides) or 1} nuclide(s) x {len(t.scores)} score(s)")
