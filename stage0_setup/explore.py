"""Stage 0 learning-log experiments (questions 3 and 5).

Q3: how does the statistical uncertainty of k-eff scale with the number of particles?
Q5: how does k-eff depend on the sphere radius, and what radius is exactly critical?

Run:  python explore.py      (writes explore_results.png next to this file)
"""
from pathlib import Path
import tempfile

import matplotlib.pyplot as plt
import numpy as np
import openmc


def build_model(radius_cm=8.7407, particles=10_000, batches=120, inactive=20):
    heu = openmc.Material(name="HEU metal")
    heu.add_nuclide("U234", 4.9184e-4)
    heu.add_nuclide("U235", 4.4994e-2)
    heu.add_nuclide("U238", 2.4984e-3)
    heu.set_density("sum")
    sphere = openmc.Sphere(r=radius_cm, boundary_type="vacuum")
    geometry = openmc.Geometry([openmc.Cell(fill=heu, region=-sphere)])
    s = openmc.Settings()
    s.run_mode = "eigenvalue"
    s.particles, s.batches, s.inactive = particles, batches, inactive
    s.source = openmc.IndependentSource(space=openmc.stats.Point())
    return openmc.Model(geometry, openmc.Materials([heu]), s)


def keff(model):
    with tempfile.TemporaryDirectory() as d:
        sp_path = model.run(cwd=d, output=False)
        with openmc.StatePoint(sp_path) as sp:
            return sp.keff.nominal_value, sp.keff.std_dev


def main():
    # Q3: uncertainty vs particles per batch
    n_list = [2_500, 10_000, 40_000]
    q3 = [keff(build_model(particles=n)) for n in n_list]
    print("Q3  particles/batch   k-eff      sigma (pcm)")
    for n, (k, s) in zip(n_list, q3):
        print(f"    {n:>8}        {k:.5f}   {s * 1e5:6.1f}")

    # Q5: k-eff vs radius
    radii = np.array([7.5, 8.0, 8.5, 8.7407, 9.0, 9.5, 10.0])
    q5 = np.array([keff(build_model(radius_cm=r)) for r in radii])
    print("\nQ5  radius (cm)   k-eff      sigma (pcm)")
    for r, (k, s) in zip(radii, q5):
        print(f"    {r:8.4f}     {k:.5f}   {s * 1e5:6.1f}")
    # critical radius: linear fit of k vs r near k=1
    a, b = np.polyfit(radii[2:5], q5[2:5, 0], 1)
    r_crit = (1 - b) / a
    print(f"\n    critical radius (k=1) ~ {r_crit:.2f} cm")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.errorbar(n_list, [s * 1e5 for _, s in q3], fmt="o-", label="OpenMC")
    ref = q3[0][1] * 1e5 * np.sqrt(n_list[0] / np.array(n_list))
    ax1.plot(n_list, ref, "--", label=r"$\propto 1/\sqrt{N}$")
    ax1.set(xscale="log", yscale="log", xlabel="particles per batch",
            ylabel="σ(k-eff) [pcm]", title="Q3: statistical uncertainty")
    ax1.set_xticks(n_list, [f"{n:,}" for n in n_list], minor=False)
    ax1.xaxis.set_minor_formatter(plt.NullFormatter())
    ax1.legend()
    ax2.errorbar(radii, q5[:, 0], yerr=q5[:, 1], fmt="o-")
    ax2.axhline(1.0, color="gray", ls=":")
    ax2.axvline(r_crit, color="gray", ls=":")
    ax2.set(xlabel="sphere radius [cm]", ylabel="k-eff",
            title=f"Q5: k-eff vs radius (critical ≈ {r_crit:.2f} cm)")
    fig.tight_layout()
    out = Path(__file__).with_name("explore_results.png")
    fig.savefig(out, dpi=150)
    print(f"\nplot: {out}")


if __name__ == "__main__":
    main()
