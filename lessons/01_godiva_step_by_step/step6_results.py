"""Lesson 1, Step 6: RESULTS -- read the statepoint file and make plots.

OpenMC writes everything into statepoint.<batches>.h5 (an HDF5 file).
openmc.StatePoint opens it; tallies are fetched by name or id.

Outputs: results_spectrum.png, results_radial.png, results_balance.png
"""
import matplotlib.pyplot as plt
import numpy as np
import openmc

sp = openmc.StatePoint("statepoint.120.h5")

# ---- 1. k-eff and leakage --------------------------------------------------
k = sp.keff                              # a value with uncertainty (ufloat)
print(f"k-eff            = {k.nominal_value:.5f} +/- {k.std_dev:.5f}")

# ---- 2. neutron balance from the reaction tally ------------------------------
rx = sp.get_tally(name="reactions")
def total(score):
    return rx.get_values(scores=[score], nuclides=["total"]).item()
prod, fis, absn, cap, n2n = (total(s) for s in
                             ["nu-fission", "fission", "absorption", "(n,gamma)", "(n,2n)"])
# Balance: neutrons in (1 source + extra from (n,2n)) = neutrons out (absorbed + leaked)
leak = 1.0 + n2n - absn
print(f"nu-fission       = {prod:.4f}  (neutrons produced per source neutron ~ k)")
print(f"fission          = {fis:.4f}")
print(f"nu (per fission) = {prod / fis:.3f}")
print(f"capture (n,g)    = {cap:.4f}")
print(f"absorption       = {absn:.4f}")
print(f"(n,2n)           = {n2n:.4f}")
print(f"leakage = 1 + (n,2n) - absorption = {leak:.4f}")
print(f"(naive 1 - absorption           = {1 - absn:.4f}  <- misses (n,2n))")
print("\nreaction tally as a table:")
print(rx.get_pandas_dataframe()[["nuclide", "score", "mean", "std. dev."]].to_string(index=False))

fig, ax = plt.subplots(figsize=(7, 3.2))
parts = {"leaks out": leak, "captured (n,γ)": cap, "causes fission": fis}
left = 0
for (label, v), c in zip(parts.items(), ["#9aa5b1", "#e07b39", "#2e86ab"]):
    ax.barh(0, v, left=left, color=c)
    if v > 0.1:   # wide enough for a label inside the bar
        ax.text(left + v / 2, 0, f"{label}\n{v:.3f}", ha="center", va="center", color="white")
    else:         # narrow segment: label above the bar
        ax.annotate(f"{label} {v:.3f}", xy=(left + v / 2, 0.4), xytext=(left + v / 2, 0.55),
                    ha="center", arrowprops=dict(arrowstyle="-"))
    left += v
ax.set(xlim=(0, left), ylim=(-0.5, 0.7), yticks=[], xlabel="fate of one source neutron (total = 1 + (n,2n) extra neutrons)",
       title=f"Neutron balance: {fis:.3f} fissions × ν={prod / fis:.2f} = {prod:.3f} new neutrons ≈ k")
fig.tight_layout()
fig.savefig("results_balance.png", dpi=150)

# ---- 3. energy spectrum ----------------------------------------------------
t = sp.get_tally(name="spectrum")
flux = t.mean.ravel()
err = t.std_dev.ravel()
e = t.find_filter(openmc.EnergyFilter).bins          # (200, 2) low/high edges, eV
# Divide by the bin width in ln(E) = "flux per unit lethargy": the standard way
# to plot reactor spectra on a log energy axis (area under curve = flux).
per_lethargy = flux / np.log(e[:, 1] / e[:, 0])
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.step(e[:, 0], per_lethargy, where="post", label="Godiva (this run)")
ax.axvspan(1e-2, 1.0, color="tab:blue", alpha=0.08)
ax.text(0.1, per_lethargy.max() * 0.5, "thermal region\n(where a water-cooled\nreactor peaks, ~0.025 eV)\n"
        "Godiva: zero flux here", ha="center", fontsize=9)
ax.axvline(2e6, color="red", ls="--", lw=1)
ax.text(2.2e6, per_lethargy.max() * 0.9, "mean fission\nbirth energy\n2 MeV", color="red", fontsize=8)
ax.set(xscale="log", xlabel="neutron energy [eV]", ylabel="flux per unit lethargy\n(per source neutron)",
       title="Godiva neutron spectrum: a FAST system")
fig.tight_layout()
fig.savefig("results_spectrum.png", dpi=150)
print(f"\nspectrum peak at {e[per_lethargy.argmax()].mean() / 1e6:.2f} MeV")

# ---- 4. radial flux and fission rate ----------------------------------------
rt = sp.get_tally(name="radial flux")
edges = np.linspace(0.0, 8.7407, 21)
vol = 4 / 3 * np.pi * np.diff(edges ** 3)            # shell volumes, cm^3
mid = 0.5 * (edges[:-1] + edges[1:])
phi = rt.get_values(scores=["flux"]).ravel() / vol    # per cm^3
fis_r = rt.get_values(scores=["fission"]).ravel() / vol
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.plot(mid, phi / phi[0], "o-", label="flux")
ax.plot(mid, fis_r / fis_r[0], "s--", label="fission rate")
ax.axvline(8.7407, color="black")
ax.text(8.6, 0.6, "vacuum\nboundary", ha="right")
ax.set(xlabel="radius [cm]", ylabel="relative to centre", ylim=(0, 1.05),
       title="Flux falls toward the surface: neutrons leak out there")
ax.legend()
fig.tight_layout()
fig.savefig("results_radial.png", dpi=150)
print(f"flux at surface / centre = {phi[-1] / phi[0]:.2f}")
