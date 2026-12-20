# Lesson 2: reflectors

**Question:** the bare Godiva sphere loses 57% of its neutrons by leakage. What happens if we surround it with material that sends some of them back, and does the *kind* of material matter?

## What was done
- **Core:** Godiva HEU sphere from Lesson 1, unchanged (r = 8.7407 cm).
- **Reflector:** spherical shell around it, thickness 2, 5, 10, 15, 20 cm. The vacuum boundary moves to the outside of the reflector.
- **Three reflector types, same conditions** (same core, settings and data library):

| Type | Material | Why chosen |
|---|---|---|
| light | heavy water D₂O, 1.105 g/cm³ | light nuclei: slows neutrons down; deuterium barely absorbs |
| heavy | stainless steel 304, 8.0 g/cm³ | heavier nuclei: scatters neutrons back with little slowing; some capture |
| fertile | U-238 metal, 19.05 g/cm³ | very dense scatterer, **and** fast-fissions above ~1 MeV |

- **Settings:** 10,000 neutrons × 130 batches (30 inactive), ENDF/B-VIII.1.
- **Thermal scattering:** D₂O uses `c_D_in_D2O` (deuterium bound in the molecule). The oxygen part (`c_O_in_D2O`) isn't in our data source, so oxygen is a free gas. This is a small approximation, because deuterium does almost all the moderating.

## How (OpenMC concepts that are new compared with Lesson 1)
- **Two cells:** core `-core_sphere`, reflector `+core_sphere & -outer_sphere` (`&` = intersection: outside the core AND inside the outer sphere).
- **Vacuum boundary** only on the outermost surface. The core surface becomes an ordinary internal surface.
- **Thermal scattering data:** `material.add_s_alpha_beta("c_D_in_D2O")`. Without it, D₂O would be modelled as free deuterium gas, which is wrong for slow neutrons.
- **Mixtures by weight:** steel with `add_element(..., percent_type="wo")`. OpenMC expands each element into its natural isotopes.
- **Parameter study:** one `build()` function, called in a loop. `openmc.reset_auto_ids()` and explicit filter IDs avoid the Lesson 1 ID-clash bug.
- **Leakage** read directly from the statepoint: `sp.global_tallies` (names are stored as bytes: `b"leakage"`).

## Results (results.csv, run_output.txt)
| Thickness | heavy water | steel | U-238 |
|---|---|---|---|
| 0 (bare) | 0.9993 | 0.9993 | 0.9993 |
| 2 cm | 1.0837 | 1.0815 | **1.1086** |
| 5 cm | 1.1532 | 1.1455 | **1.1954** |
| 10 cm | 1.2184 | 1.1965 | **1.2614** |
| 15 cm | 1.2606 | 1.2235 | **1.2854** |
| 20 cm | 1.2898 | 1.2416 | **1.2932** |
σ ≈ 0.0008 for all.

Fate of one source neutron at 10 cm:
| | fission core | fission refl. | capture core | capture refl. | leaks |
|---|---|---|---|---|---|
| bare | 0.385 | – | 0.045 | – | 0.573 |
| heavy water | **0.476** | 0.000 | **0.079** | 0.001 | 0.446 |
| steel | 0.464 | 0.000 | 0.059 | 0.009 | 0.470 |
| U-238 | 0.444 | **0.044** | 0.061 | **0.097** | **0.360** |

## What it means
1. **Every reflector raises k a lot**: +8% from just 2 cm, up to +29% at 20 cm. Neutrons that would leak are sent back into the core. Reflected cores need much less uranium to be critical, which is why real reactors and Flattop use them.
2. **U-238 wins at thin and medium thickness.** It's the densest, so it scatters back the most per cm. It also **fissions** (0.044 fissions/neutron, producing 0.124 new neutrons). It saturates near 20 cm because extra thickness mostly adds capture (0.097 already at 10 cm).
3. **Heavy water starts slower but is still rising at 20 cm.** Neutrons travel far in D₂O before returning (long diffusion length), so it needs much more thickness to reach its full effect. It also absorbs almost nothing (0.001).
4. **Heavy water changes the core's spectrum.** A tail of slowed-down neutrons (1 eV–100 keV) comes back from the reflector. Very few thermal neutrons reach the core interior, because the HEU absorbs them right at the surface. Slower neutrons are also captured more often relative to fission in U-235, so core capture rose 0.045 → 0.079.
5. **Steel is the weakest.** Its nuclei scatter well but also capture (0.009 at 10 cm), and it neither moderates nor fissions.
6. **Bookkeeping check:** each row sums to 1.002–1.006. The excess is (n,2n), largest for U-238 ✓.

## Known gaps / honest caveats
- Oxygen in D₂O has no thermal-scattering data (free gas). Expected to be a small effect, but not measured here.
- One `IDWarning` still appears on the first model. All filter IDs are set explicitly, so results are unaffected, but the cause hasn't been found.
- This is a comparison study, not a benchmark: none of these exact configurations was a real experiment. The closest real one is **Flattop** (HEU core in a natural-uranium reflector), which becomes the Stage 2 benchmark.
