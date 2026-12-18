"""Lesson 1, Step 3b: watch where the neutrons start, generation by generation.

Saves the neutron starting positions (the "source bank") at chosen batches and
plots them, together with k and Shannon entropy for every batch.
This is a preview of the real run in step 5.

Outputs: source_evolution.png, k_and_entropy.png
"""
import glob
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np
import openmc
from step1_materials import materials
from step2_geometry import geometry, sphere
from step3_settings import settings

SNAP = [1, 2, 3, 5, 10, 50]
RUN_DIR = Path("run_3b")
RUN_DIR.mkdir(exist_ok=True)

# write the source bank at these batches into separate files
settings.sourcepoint = {"batches": SNAP, "separate": True, "write": True}
model = openmc.Model(geometry, materials, settings)
sp_path = model.run(cwd=RUN_DIR, output=False)

# ---- figure 1: where neutrons start, at several generations ---------------
R = sphere.r
fig, axes = plt.subplots(2, 3, figsize=(12, 8.2))
for ax, b in zip(axes.flat, SNAP):
    f = sorted(glob.glob(str(RUN_DIR / f"source.{b:0{len(str(settings.batches))}d}.h5")))
    with h5py.File(f[0]) as h:
        r = h["source_bank"]["r"]
        xyz = np.column_stack([r["x"], r["y"], r["z"]])
    ax.add_patch(plt.Circle((0, 0), R, color="goldenrod", alpha=0.25))
    ax.add_patch(plt.Circle((0, 0), R, fill=False, color="black"))
    ax.scatter(xyz[:3000, 0], xyz[:3000, 1], s=1, color="navy")
    rr = np.linalg.norm(xyz, axis=1)
    ax.set_title(f"neutrons starting batch {b + 1}\n(born in batch {b}), "
                 f"mean distance from centre {rr.mean():.1f} cm", fontsize=9)
    ax.set(xlim=(-10, 10), ylim=(-10, 10), aspect="equal")
fig.suptitle("Batch 1 starts from a single point at the centre (our guess).\n"
             "Each later batch starts where the previous batch's fissions happened.")
fig.tight_layout()
fig.savefig("source_evolution.png", dpi=150)

# ---- figure 2: k and entropy per batch -------------------------------------
with openmc.StatePoint(sp_path) as sp:
    kgen = np.array(sp.k_generation)
    ent = np.array(sp.entropy)
    k = sp.keff
batches = np.arange(1, len(kgen) + 1)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True)
a1.plot(batches, ent, ".-")
a1.set_ylabel("Shannon entropy")
a2.plot(batches, kgen, ".-", lw=0.7)
a2.axhline(k.nominal_value, color="red", label=f"final k-eff = {k.nominal_value:.5f}")
a2.set(ylabel="k of this batch", xlabel="batch")
a2.legend()
for a in (a1, a2):
    a.axvspan(0.5, settings.inactive + 0.5, color="gray", alpha=0.15)
a1.text(settings.inactive / 2, ent.min(), "inactive\n(discarded)", ha="center")
fig.tight_layout()
fig.savefig("k_and_entropy.png", dpi=150)

print("batch   k(batch)   entropy")
for b in [1, 2, 3, 4, 5, 10, 20, 50, 100]:
    print(f"{b:5d}   {kgen[b-1]:.5f}   {ent[b-1]:.3f}")
print(f"mean k of batches 1-5   : {kgen[:5].mean():.5f}")
print(f"final k (batches 21-120): {k.nominal_value:.5f} +/- {k.std_dev:.5f}")
print(f"k if inactive were 0    : {kgen.mean():.5f}")
