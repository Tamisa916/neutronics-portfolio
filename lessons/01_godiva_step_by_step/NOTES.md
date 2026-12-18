# Lesson 1: Godiva from scratch

Every OpenMC simulation is 4 input pieces, then a run, then post-processing:

| Step | File | Python object | Writes | Question it answers |
|---|---|---|---|---|
| 1 | step1_materials.py | `openmc.Material` | materials.xml | What is it made of? |
| 2 | step2_geometry.py | `Sphere` → region → `Cell` → `Geometry` | geometry.xml | Where is it? |
| 3 | step3_settings.py | `openmc.Settings` | settings.xml | How should the simulation run? |
| 4 | step4_tallies.py | `openmc.Tally` | tallies.xml | What do I want to measure? |
| 5 | step5_run.sh | `openmc` executable | statepoint.*.h5 | (runs the transport) |
| 6 | step6_results.py | `openmc.StatePoint` | plots | What did it find? |

Key point: the Python API only *writes XML files*. The `openmc` executable reads the XML files and runs the transport.

Run any step:
```bash
export OPENMC_CROSS_SECTIONS=$HOME/nuclear_data/endfb81/cross_sections.xml
python step1_materials.py
```

## Step 1: materials
- Composition in atom densities, unit atoms/(barn·cm) = 1e24 atoms/cm³.
- `set_density("sum")` means total density = sum of the nuclide densities → 18.74 g/cm³ (uranium metal ≈ 19 g/cm³, so this is plausible).
- `depletable="true"` matters only for burnup calculations.

## Step 2: geometry
- Surface → region (`-s` inside, `+s` outside) → cell (region + fill) → geometry.
- `boundary_type="vacuum"`: neutrons crossing this surface are killed. This is how **leakage** enters the model.
- Always plot the geometry before running (geometry_xy.png). Most beginner errors are geometry errors.
- Version gotcha: OpenMC 0.16 uses `openmc.SlicePlot()`. Older tutorials use `openmc.Plot()`.

## Check questions (steps 1–2)
1. The cell's region in geometry.xml is `"-1"`. What would `"+1"` mean, and why would that model break?
2. Using the atom densities above, roughly what is the U-235 enrichment in atom %?
3. If you deleted `boundary_type="vacuum"`, what do you think OpenMC would do with a neutron that reaches r = 8.74 cm?

## Step 2b: breaking it on purpose (step2b_break_it.py)
| Change | OpenMC's reaction | Why |
|---|---|---|
| region `+sphere` instead of `-sphere` | `ERROR: Exceeded maximum number of source rejections per sample` | The source is at the origin, which is now in no cell. OpenMC can't place a starting neutron anywhere. If it could run, the "outside" region is infinite uranium, so nothing could ever leak. |
| no `boundary_type="vacuum"` | `ERROR: No boundary conditions were applied to any surfaces!` | Without a boundary, a neutron that leaves the sphere is in undefined space (a "lost particle"). OpenMC refuses to start rather than lose neutrons. |

Lesson: OpenMC checks for these mistakes and stops, but only for gross errors. A wrong radius or density runs without complaint.

## Step 2c: pictures (step2c_visualize.py)
- geometry_annotated.png: surface / regions / cell labelled on 2D slices
- geometry_3d.png: 3D render with `openmc.SolidRayTracePlot`

## Step 3: settings (step3_settings.py)
- Eigenvalue mode runs in **generations (batches)**: the fission sites from one batch are the starting points of the next. k per batch = neutrons produced / neutrons started.
- `particles=10000, batches=120, inactive=20` → 100 active batches, 1,000,000 histories averaged into k-eff, 1,200,000 simulated.
- **Inactive batches** exist because the starting source is a guess (here, a point at the centre). Early batches still "remember" that wrong guess and would bias k. *(This is the answer to Stage 0 Q2: it is about simulation generations, not fuel-management batches.)*
- **Shannon entropy** (on `entropy_mesh`): one number per batch describing how spread out the fission source is. When it levels off, the source has converged and the inactive batches can end. We'll see it in the step 5 output.
- The source has no energy specified, so OpenMC uses its default: a Watt fission spectrum (mean ≈ 2 MeV).

### Check questions (step 3)
1. The entropy mesh spans −9 to +9 cm. Why not −50 to +50 cm?
2. If you set `inactive = 0`, would the final k-eff be too high, too low, or unaffected? Why?
3. Why is a point source at the centre a deliberately bad first guess for this sphere?

## Step 3b: watching the source converge (step3b_watch_source.py)
| batch | k of that batch | Shannon entropy |
|---|---|---|
| 1 | 1.351 | 6.89 |
| 2 | 1.171 | 7.60 |
| 3 | 1.083 | 7.82 |
| 5 | 1.002 | 7.94 |
| 20 | 1.001 | 7.96 |
Final k (batches 21–120) = 1.00025 ± 0.00070. With inactive = 0 it would be 1.00540, biased **high** by ~500 pcm.

- Batch 1 starts every neutron at the centre. A neutron born at the centre is ~8.7 cm from any escape route, so it rarely leaks → too many fissions → k too HIGH.
- Fission sites then spread out (mean distance from centre 4.0 → 5.9 cm). Once they fill the sphere (~batch 5), leakage reaches its true value and k settles to ≈1.
- Shannon entropy measures that spreading. It rises from 6.9 and levels off at ~7.96 by batch ~5. Flat entropy = converged source = safe to start averaging. 20 inactive batches is comfortably enough here.
- Entropy mesh size is a *measuring-instrument* choice. It doesn't change the physics. A mesh from −50 to +50 cm puts the whole sphere into very few boxes, so the entropy barely changes and can't tell you whether the source converged.

## Step 4: tallies (step4_tallies.py)
k-eff is computed automatically. Everything else must be requested: **tally = filters × scores**.
- **Filters** select *where / which energy / which cell* (CellFilter, EnergyFilter, MeshFilter, ...).
- **Scores** select *what* is counted (flux, fission, nu-fission, absorption, (n,gamma), ...).
- `nuclides` splits a reaction rate by isotope.
- In eigenvalue mode, results are **per source neutron**.

| Tally | Filters | Scores | Question |
|---|---|---|---|
| 1 spectrum | cell × 200 log energy bins (0.01 eV–20 MeV) | flux | fast or thermal system? |
| 2 reactions | cell; nuclides U234/U235/U238/total | fission, nu-fission, absorption, (n,γ) | where do neutrons go? |
| 3 radial flux | spherical mesh, 20 shells | flux, fission | how does flux fall toward the surface? |

Bookkeeping that ties it together (per source neutron):
- nu-fission (total) = neutrons produced ≈ k-eff
- absorption (total) = neutrons absorbed
- **leakage = 1 − absorption**, since every neutron is either absorbed or leaks

Gotcha: creating two identical `CellFilter(core)` objects → `IDWarning`. Create one filter and reuse it.

### Check questions (predict before step 5/6)
1. Where on the energy axis (0.01 eV … 20 MeV) do you expect Godiva's spectrum to peak? Where would a water-moderated reactor's thermal peak be?
2. Per source neutron, roughly what number will total nu-fission give? Will the leakage fraction be more or less than half?
3. From the centre to the surface, will the flux be flat, rising, or falling? Why?

## Step 5: the run (step5_run.sh → step5_output.log)
Reading the console output, top to bottom:
1. **Header**: version, threads.
2. **Reading ...**: XML inputs, then one cross-section file per nuclide (`Reading U235 from ...ENDFB-8.1-NNDC_U235.h5`). Data temperature 294 K.
3. **Batch table**: `Bat./Gen.  k  Entropy  Average k`
   - batches 1–20: k and entropy only (inactive, not averaged)
   - batches 21–120: running average with its uncertainty, which shrinks as batches accumulate (±0.0052 at batch 23 → ±0.0009 at 120)
4. **Timing**: ~3.6 s total, ~470,000 neutrons/s.
5. **Results**: k is estimated three independent ways (collision, track-length, absorption) and combined into **1.00025 ± 0.00070**. **Leakage fraction = 0.573**: 57% of neutrons escape.

### Bug found and fixed: mesh ID clash (silent!)
The entropy mesh (step 3) and spherical tally mesh (step 4) were made in separate scripts and both got automatic ID 1. tallies.xml said "mesh 1", and OpenMC used the 8×8×8 entropy mesh → radial tally had 512 bins instead of 20. **No error, no warning.** Fix: explicit `mesh_id=1` and `mesh_id=2`.
Lesson: when objects are created in different scripts, give them explicit IDs, and check that each tally has the number of bins you expect.

### Results vs predictions (per source neutron)
| Quantity | Value |
|---|---|
| total nu-fission (neutrons produced) | 0.9999 (≈ k) |
| total fission | 0.385 → ν = 0.9999 / 0.385 ≈ 2.60 neutrons per fission |
| total absorption | 0.430 (fission 0.385 + capture 0.045) |
| (n,2n) extra neutrons | 0.0026 |
| leakage = 1 + (n,2n) − absorption | 0.573 (OpenMC: 0.5726 ± 0.0005) |
| U-235 share of fissions | 98.3% |
| spectrum peak (per log-energy bin) | 1.1–1.2 MeV; < 3% of flux below 100 keV; nothing below 1 eV |
| flux at surface / centre | 0.22 |

## Step 6: results (step6_results.py → step6_output.txt, results_*.png)
- `openmc.StatePoint("statepoint.120.h5")` opens the results file; `sp.keff` gives k with uncertainty.
- `sp.get_tally(name=...)` fetches a tally; `.get_values(scores=[...], nuclides=[...])` or `.get_pandas_dataframe()` gives the numbers.
- **Spectrum** is plotted as *flux per unit lethargy* (flux ÷ bin width in ln E), the standard for log energy axes. Godiva peaks at 1.17 MeV with zero thermal flux: a fast system.
- **Radial**: flux and fission rate fall to 0.22 of the centre value at the surface. Fission follows flux because the material is uniform.
- **Neutron balance**, checked: naive "leakage = 1 − absorption" gave 0.5704 vs OpenMC's 0.5726, a 45σ mismatch. The missing term is (n,2n): fast neutrons knocking out a second neutron (+0.0026). Correct balance: `1 + (n,2n) = absorption + leakage` → 0.5730 ✓.
  Lesson: when your bookkeeping disagrees with the code by much more than the statistical error, there's physics you left out. Find it; don't round it away.

## Lesson 1 summary: what you should now be able to explain
1. The 4 inputs (materials, geometry, settings, tallies) → XML → `openmc` → statepoint → post-processing.
2. Surface/region/cell, and why the vacuum boundary = leakage.
3. Generations, inactive batches, Shannon entropy, and why a centre point source biases k **high**.
4. σ ∝ 1/√N, and why ±70 pcm is good enough against a ±100 pcm experiment.
5. ν (≈2.6 per fission) vs nu-fission tally (≈k per source neutron).
6. Godiva: 57% leaks, 4% captured, 39% fissions; fast spectrum peaking ~1 MeV.
7. Two silent bugs we hit: wrong API for the version (loud), mesh ID clash (silent). Always check bin counts and balances.
