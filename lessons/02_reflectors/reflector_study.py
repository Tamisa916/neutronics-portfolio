"""Lesson 2: what does a reflector do? Three kinds, same conditions.

Core: the Godiva HEU sphere from Lesson 1 (r = 8.7407 cm, unchanged).
Around it: a spherical shell of reflector, thickness t, with the vacuum boundary
moved to the OUTSIDE of the reflector.

Reflectors (one of each kind):
  light   : heavy water D2O  -- light nuclei, slows neutrons down (moderates)
  heavy   : stainless steel 304 -- heavy-ish nuclei, scatters without much slowing
  fertile : U-238 metal     -- heavy, scatters AND fast-fissions above ~1 MeV

Same conditions for all: same core, same thicknesses, same settings, same data.

Outputs: results.csv, k_vs_thickness.png, spectra.png, balance.png
"""
import csv
import tempfile

import matplotlib.pyplot as plt
import numpy as np
import openmc

R_CORE = 8.7407                       # cm, Godiva radius from Lesson 1
THICKNESSES = [2.0, 5.0, 10.0, 15.0, 20.0]
T_COMPARE = 10.0                      # thickness used for spectra/balance plots


# ---------------------------------------------------------------- materials
def make_materials():
    heu = openmc.Material(name="HEU core")
    heu.add_nuclide("U234", 4.9184e-4)
    heu.add_nuclide("U235", 4.4994e-2)
    heu.add_nuclide("U238", 2.4984e-3)
    heu.set_density("sum")

    d2o = openmc.Material(name="heavy water")
    d2o.add_nuclide("H2", 2.0)        # deuterium
    d2o.add_element("O", 1.0)
    d2o.set_density("g/cm3", 1.105)
    d2o.add_s_alpha_beta("c_D_in_D2O")   # thermal scattering: D bound in D2O molecules

    steel = openmc.Material(name="stainless steel 304")
    for el, wt in [("Fe", 69.92), ("Cr", 19.0), ("Ni", 9.25), ("Mn", 1.0),
                   ("Si", 0.75), ("C", 0.08)]:
        steel.add_element(el, wt, percent_type="wo")
    steel.set_density("g/cm3", 8.0)

    u238 = openmc.Material(name="U-238 metal")
    u238.add_nuclide("U238", 1.0)
    u238.set_density("g/cm3", 19.05)
    return heu, {"light: heavy water": d2o, "heavy: steel": steel, "fertile: U-238": u238}


# ---------------------------------------------------------------- model
def build(heu, refl_mat, t):
    """Godiva core + reflector shell of thickness t (t = 0 -> bare)."""
    openmc.reset_auto_ids()   # fresh IDs for every model (avoids IDWarning clashes)
    core_s = openmc.Sphere(r=R_CORE)
    cells = []
    core = openmc.Cell(name="core", fill=heu, region=-core_s)
    cells.append(core)
    refl = None
    mats = [heu]
    if t > 0:
        outer = openmc.Sphere(r=R_CORE + t, boundary_type="vacuum")
        refl = openmc.Cell(name="reflector", fill=refl_mat, region=+core_s & -outer)
        cells.append(refl)
        mats.append(refl_mat)
    else:
        core_s.boundary_type = "vacuum"

    s = openmc.Settings()
    s.particles, s.batches, s.inactive = 10_000, 130, 30
    s.source = openmc.IndependentSource(space=openmc.stats.Point())

    e_bins = np.logspace(-2, np.log10(20e6), 201)
    tallies = openmc.Tallies()
    core_f = openmc.CellFilter([core], filter_id=1)
    t1 = openmc.Tally(name="core spectrum")
    t1.filters = [core_f, openmc.EnergyFilter(e_bins, filter_id=2)]
    t1.scores = ["flux"]
    all_f = openmc.CellFilter(cells, filter_id=3)
    t2 = openmc.Tally(name="balance")
    t2.filters = [all_f]
    t2.scores = ["fission", "nu-fission", "absorption", "(n,gamma)", "(n,2n)"]
    tallies += [t1, t2]
    model = openmc.Model(openmc.Geometry(cells), openmc.Materials(mats), s, tallies)
    return model, core, refl


def run(model):
    with tempfile.TemporaryDirectory() as d:
        sp_path = model.run(cwd=d, output=False)
        with openmc.StatePoint(sp_path) as sp:
            k = sp.keff
            spec = sp.get_tally(name="core spectrum").mean.ravel().copy()
            bal = sp.get_tally(name="balance")
            cells = bal.find_filter(openmc.CellFilter).bins
            vals = {}
            for c in cells:
                for sc in ["fission", "nu-fission", "absorption", "(n,gamma)", "(n,2n)"]:
                    vals[(int(c), sc)] = bal.get_values(filters=[openmc.CellFilter],
                                                        filter_bins=[(c,)], scores=[sc]).item()
            gt = sp.global_tallies                      # names are stored as bytes
            leak = gt["mean"][gt["name"] == b"leakage"].item()
    return k, spec, vals, leak


# ---------------------------------------------------------------- main
def main():
    heu, reflectors = make_materials()
    rows, spectra, balances = [], {}, {}

    model, core, _ = build(heu, None, 0.0)
    k, spec, vals, leak = run(model)
    print(f"bare                       k = {k.nominal_value:.5f} +/- {k.std_dev:.5f}")
    rows.append(("bare", 0.0, k.nominal_value, k.std_dev, leak))
    spectra["bare"] = spec
    balances["bare"] = (vals, core.id, None, leak)

    for name, mat in reflectors.items():
        for t in THICKNESSES:
            model, core, refl = build(heu, mat, t)
            k, spec, vals, leak = run(model)
            print(f"{name:20s} t={t:4.1f} cm  k = {k.nominal_value:.5f} +/- {k.std_dev:.5f}"
                  f"   leakage = {leak:.3f}")
            rows.append((name, t, k.nominal_value, k.std_dev, leak))
            if t == T_COMPARE:
                spectra[name] = spec
                balances[name] = (vals, core.id, refl.id, leak)

    with open("results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["reflector", "thickness_cm", "k", "k_sd", "leakage"])
        w.writerows(rows)

    colors = {"light: heavy water": "tab:blue", "heavy: steel": "tab:gray",
              "fertile: U-238": "tab:green", "bare": "black"}

    # ---- plot 1: k vs thickness
    fig, ax = plt.subplots(figsize=(8, 5))
    k_bare = rows[0][2]
    for name in reflectors:
        r = [(0.0, k_bare, rows[0][3])] + [(t, k, sd) for n, t, k, sd, _ in rows if n == name]
        t, k, sd = map(np.array, zip(*r))
        ax.errorbar(t, k, yerr=sd, fmt="o-", color=colors[name], label=name)
    ax.axhline(1.0, color="black", ls=":", lw=1)
    ax.set(xlabel="reflector thickness [cm]", ylabel="k-eff",
           title="Same Godiva core, three reflectors")
    ax.legend()
    fig.tight_layout()
    fig.savefig("k_vs_thickness.png", dpi=150)

    # ---- plot 2: core spectra at T_COMPARE
    e = np.logspace(-2, np.log10(20e6), 201)
    leth = np.log(e[1:] / e[:-1])
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, spec in spectra.items():
        ax.step(e[:-1], spec / leth, where="post", color=colors[name],
                label=name if name == "bare" else f"{name} ({T_COMPARE:.0f} cm)")
    ax.set(xscale="log", yscale="log", ylim=(1e-4, None), xlabel="neutron energy [eV]",
           ylabel="flux per unit lethargy in the CORE\n(per source neutron)",
           title="What the reflector sends back changes the core's spectrum")
    ax.legend()
    fig.tight_layout()
    fig.savefig("spectra.png", dpi=150)

    # ---- plot 3: neutron balance at T_COMPARE
    cats = ["fission in core", "fission in reflector", "capture in core",
            "capture in reflector", "leaks out"]
    ccol = ["#2e86ab", "#7fc8f8", "#e07b39", "#f6b48f", "#9aa5b1"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    names = list(balances)
    for i, name in enumerate(names):
        vals, cid, rid, leak = balances[name]
        g = lambda c, s: vals.get((c, s), 0.0) if c is not None else 0.0
        parts = [g(cid, "fission"), g(rid, "fission"),
                 g(cid, "absorption") - g(cid, "fission"),
                 g(rid, "absorption") - g(rid, "fission"), leak]
        left = 0.0
        for v, col, lab in zip(parts, ccol, cats):
            ax.barh(i, v, left=left, color=col, label=lab if i == 0 else None)
            if v > 0.06:
                ax.text(left + v / 2, i, f"{v:.2f}", ha="center", va="center", fontsize=8)
            left += v
    ax.set_yticks(range(len(names)),
                  [n if n == "bare" else f"{n} ({T_COMPARE:.0f} cm)" for n in names])
    ax.set(xlabel="fate of one source neutron", title="Where the neutrons go")
    ax.legend(ncol=5, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    fig.tight_layout()
    fig.savefig("balance.png", dpi=150)

    print("\nbalance at 10 cm (per source neutron):")
    for name in names:
        vals, cid, rid, leak = balances[name]
        g = lambda c, s: vals.get((c, s), 0.0) if c is not None else 0.0
        print(f"  {name:20s} fission core {g(cid,'fission'):.3f}  fission refl {g(rid,'fission'):.3f}"
              f"  capture core {g(cid,'absorption')-g(cid,'fission'):.3f}"
              f"  capture refl {g(rid,'absorption')-g(rid,'fission'):.3f}  leak {leak:.3f}"
              f"  nu-fission refl {g(rid,'nu-fission'):.3f}")
    thermal = lambda s: s[e[:-1] < 0.625].sum() / s.sum()
    print("\nfraction of core flux below 0.625 eV (thermal):")
    for name, spec in spectra.items():
        print(f"  {name:20s} {thermal(spec):.4f}")


if __name__ == "__main__":
    main()
