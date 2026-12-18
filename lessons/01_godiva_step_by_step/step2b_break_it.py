"""Lesson 1, Step 2b: break the geometry on purpose (check questions 1 and 3).

Case A: region = +sphere (outside) instead of -sphere (inside)
Case B: no vacuum boundary on the sphere (default boundary = "transmission")

Each case runs a tiny simulation in its own folder and prints OpenMC's real
error/warning lines, so you can see how OpenMC reacts.
"""
import subprocess
from pathlib import Path

import openmc
from step1_materials import heu, materials


def run_case(name, region_sign, boundary):
    d = Path("break_" + name)
    d.mkdir(exist_ok=True)
    sphere = openmc.Sphere(r=8.7407, boundary_type=boundary)
    region = -sphere if region_sign == "-" else +sphere
    geometry = openmc.Geometry([openmc.Cell(fill=heu, region=region)])
    s = openmc.Settings()
    s.particles, s.batches, s.inactive = 1000, 5, 2
    s.source = openmc.IndependentSource(space=openmc.stats.Point())
    openmc.Model(geometry, materials, s).export_to_model_xml(d / "model.xml")
    r = subprocess.run(["openmc", "model.xml"], cwd=d, capture_output=True, text=True)
    out = (r.stdout + r.stderr).splitlines()
    keep = [l for l in out if any(w in l for w in
            ("ERROR", "WARNING", "lost", "Lost", "Combined k", "Could not"))]
    print(f"\n=== Case {name}: region {region_sign}sphere, boundary={boundary} "
          f"(exit code {r.returncode}) ===")
    print("\n".join(keep[:8]) or "(no errors)")


if __name__ == "__main__":
    run_case("A_outside", "+", "vacuum")
    run_case("B_no_vacuum", "-", "transmission")
