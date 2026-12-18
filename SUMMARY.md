# Project summary so far (Stage 0 + Lesson 1)

**Goal:** learn Monte Carlo neutronics with OpenMC by modelling **Godiva**, a bare sphere of highly enriched uranium (HEU) that was a real critical experiment at Los Alamos (ICSBEP benchmark HEU-MET-FAST-001, measured k-eff = 1.0000 ± 0.0010). If our model gives k ≈ 1, the tools and our understanding are working.

---

## Part A: Setting up (Stage 0)

| What | Why | How | Result |
|---|---|---|---|
| Install OpenMC | Free, open-source Monte Carlo neutron transport code used in many PhD groups | Not available via pip, so installed `micromamba` (a small conda) and created the environment `nx` from conda-forge | OpenMC 0.16.0 working |
| Get nuclear data | OpenMC needs cross sections (probability of each reaction vs energy) for every isotope | Official host was blocked from this cloud machine; used `openmc_data_downloader` to fetch **ENDF/B-VIII.1** files from GitHub, only the isotopes needed | 13 isotopes (U, Pu, Ga, H, O), 404 MB. Missing: thermal scattering for water (needed later) |
| Sanity check | Prove the whole chain works before learning details | Bare HEU sphere, r = 8.7407 cm | k = 1.00025 ± 0.00070 ✓ |
| Version control | Cloud machine is temporary | GitHub repo `Tamisa916/neutronics-portfolio`; push after every step | Everything saved |

Reproduce anywhere: `bash stage0_setup/setup_env.sh`.

---

## Part B: Two first experiments (Stage 0)

### B1. How precise is the answer? (σ vs number of neutrons)
- **Why:** Monte Carlo = random sampling, so every answer has a statistical uncertainty σ.
- **How:** same model with 2,500 / 10,000 / 40,000 neutrons per batch.
- **Result:** σ = 135 → 70 → 33 pcm (1 pcm = 0.00001 in k). 4× neutrons → σ halves: **σ ∝ 1/√N**. 10× better precision costs 100× more computing time.

### B2. How does size affect k? (k vs radius)
- **Why:** to see leakage in action.
- **How:** radius 7.5 → 10 cm.
- **Result:** k = 0.878 (7.5 cm), 0.927 (8.0), **1.000 (8.74)**, 1.071 (9.5), 1.114 (10.0). Critical radius ≈ 8.74 cm. Bigger sphere → less surface per volume → fewer neutrons escape → higher k. About 10% in k per cm of radius.

---

## Part C: Lesson 1, building the simulation step by step

Every OpenMC simulation is: **4 inputs → XML files → run `openmc` → results file → analysis.** The Python code only writes the XML files; the `openmc` program does the physics.

### Step 1: Materials, "what is it made of?"
- **How:** `openmc.Material` with U-234, U-235, U-238 in atoms/(barn·cm), `set_density("sum")`.
- **Result:** density 18.74 g/cm³ (close to uranium metal, ~19, plausible); U-235 enrichment 93.8%.
- **Why it matters:** wrong composition or density gives a wrong k **with no error message**, so always sanity-check numbers like this.

### Step 2: Geometry, "where is it?"
- **How:** surface (sphere r = 8.7407 cm, `boundary_type="vacuum"`) → region (`-sphere` = inside) → cell (region filled with HEU) → geometry. Plotted 2D slices and a 3D render.
- **Why:** the vacuum boundary is how **leakage** enters the model: any neutron crossing it is lost.
- **Experiments (step 2b):** broke it on purpose.
  - `+sphere` (outside) → OpenMC can't place starting neutrons (`source rejections` error).
  - no vacuum boundary → `No boundary conditions` error.
  - OpenMC catches *gross* errors, but not a wrong radius or density.

### Step 3: Settings, "how should it run?"
- **How:** eigenvalue mode, 10,000 neutrons/batch, 120 batches, 20 inactive, starting guess = point at centre, Shannon entropy mesh.
- **Why:** k is found generation by generation; each generation starts at the previous one's fission sites. The first guess is wrong, so the early batches are discarded.
- **Experiment (step 3b):** watched where neutrons start, generation by generation.
  - Neutrons spread from the centre to fill the sphere in ~5 generations (mean distance from centre 4.0 → 5.9 cm).
  - Shannon entropy rose 6.9 → 7.96 then went flat (= converged).
  - k of batch 1 = **1.351**: too **high**, because neutrons born at the centre rarely leak.
  - Without discarding: k = 1.0054 (+500 pcm bias). With 20 discarded: 1.00025.

### Step 4: Tallies, "what do we want to measure?"
- **How:** tally = filters (where/which energy) × scores (what). Three tallies:
  1. energy spectrum (200 log-spaced bins)
  2. reaction rates per isotope (fission, nu-fission, absorption, capture, (n,2n))
  3. flux vs radius (20 spherical shells)
- **Why:** k alone says nothing about *why* the system is critical.

### Step 5: Run
- **How:** `step5_run.sh` writes the 4 XML files and runs `openmc` (~3.6 s, 1.2 million neutrons).
- **Output read line by line:** batch table (k, entropy, running average), timing, three independent k estimates combined, leakage fraction.

### Step 6: Results, "what did it find?"
- **How:** `openmc.StatePoint` reads `statepoint.120.h5`; plotted spectrum, radial flux, neutron balance.

---

## Part D: Results

| Quantity | Value | Meaning |
|---|---|---|
| **k-eff** | **1.00025 ± 0.00070** | Matches experiment 1.0000 ± 0.0010 ✓ |
| Leakage | 0.573 | 57% of neutrons escape the sphere |
| Capture (n,γ) | 0.044 | 4% absorbed without fission |
| Fission | 0.385 | 39% cause a fission |
| ν (neutrons per fission) | 2.60 | 0.385 × 2.60 = 1.000 → critical |
| (n,2n) | 0.0026 | fast neutrons knocking out a 2nd neutron |
| U-235 share of fissions | 98% | U-238 barely fissions |
| Spectrum peak | 1.17 MeV, zero thermal flux | a **fast** system: no moderator needed with 94% U-235 |
| Flux at surface / centre | 0.22 | flux falls toward the surface where neutrons leak |

**One-sentence physics story:** Godiva is critical because each fission's 2.6 neutrons are just enough to make up for the 57% that leak out and the 4% that are captured: 2.6 × 0.385 ≈ 1.

---

## Part E: Mistakes and lessons (the most valuable part)

| Problem | Loud or silent? | Lesson |
|---|---|---|
| `openmc.Plot` renamed in v0.16 | Loud (error) | Check which version a tutorial was written for |
| Two meshes both auto-numbered ID 1 → radial tally used the wrong mesh (512 bins instead of 20) | **Silent** | Give explicit IDs; check every tally has the expected number of bins |
| Leakage "1 − absorption" = 0.5704 vs OpenMC 0.5726 (45σ apart) | Silent until checked | Missing physics: (n,2n). If your bookkeeping disagrees with the code by far more than σ, find the missing term |
| Centre point source → early k too high | Handled by inactive batches | Check convergence with Shannon entropy rather than assuming |

## Where things are
- `stage0_setup/`: environment, data, sanity check, σ and radius experiments
- `lessons/01_godiva_step_by_step/`: step1–step6 scripts, plots, `NOTES.md` (detailed), `step5_output.log` (raw run output)
- `docs/learning_log.md`: your own answers (to be written by you)
