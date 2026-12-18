"""Lesson 1, Step 3: SETTINGS -- how should the simulation run?

An eigenvalue (k-eff) calculation runs in GENERATIONS ("batches"):
  1. start N neutrons at some guessed source positions
  2. track each one until it is absorbed or leaks; record where fissions happen
  3. those fission sites become the starting points of the next generation
  4. k for that generation = (neutrons produced by fission) / (neutrons started)
Repeat. The guessed starting source is wrong at first, so the first batches
are discarded ("inactive") until the fission source has settled into its true
shape. Only the "active" batches are averaged into the final k-eff.
"""
import openmc

settings = openmc.Settings()

settings.run_mode = "eigenvalue"   # find k-eff (other mode: "fixed source")

settings.particles = 10_000        # neutrons per generation
settings.batches = 120             # total generations
settings.inactive = 20             # first 20 discarded -> 100 active

# Initial GUESS of where neutrons start: a single point at the centre.
# Deliberately crude, so you can watch OpenMC "forget" it during inactive batches.
settings.source = openmc.IndependentSource(space=openmc.stats.Point((0, 0, 0)))

# Shannon entropy: a single number describing how spread out the fission
# source is, computed on this mesh every batch. When it stops changing, the
# source has converged and it's safe to start averaging (= end of inactive).
entropy_mesh = openmc.RegularMesh(mesh_id=1)   # explicit ID: see step 4 note
entropy_mesh.lower_left = (-9.0, -9.0, -9.0)
entropy_mesh.upper_right = (9.0, 9.0, 9.0)
entropy_mesh.dimension = (8, 8, 8)
settings.entropy_mesh = entropy_mesh

if __name__ == "__main__":
    settings.export_to_xml()   # writes settings.xml
    active = settings.batches - settings.inactive
    print(f"active batches        : {active}")
    print(f"neutron histories used: {active * settings.particles:,} (active only)")
    print(f"histories simulated   : {settings.batches * settings.particles:,} (total)")
