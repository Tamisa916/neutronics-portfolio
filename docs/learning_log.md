# Learning log

This file is interview preparation: if you can't explain an entry here without notes, you don't understand it yet.
Each answer keeps **my original answer** (written before seeing results) next to the **corrected answer** from review, so the log shows what I got wrong and what I learned.

## Stage 0: sanity check
Result: k-eff = 1.00025 ± 0.00070 for the bare HEU sphere (experiment: 1.0000 ± 0.0010).

### 1. What does k-eff = 1 mean? What would k = 0.95 mean?
- **My answer:** k = 1 means critical; neutron production equals absorption. k = 0.95 means subcritical.
- **Verdict:** partly right.
- **Corrected:** k = 1 means each generation produces exactly as many neutrons as the previous one: **production = absorption + leakage**. Leakage was missing from my answer, and for Godiva it is the *largest* loss (57% of neutrons). k = 0.95 means each generation has 5% fewer neutrons than the last, so the chain reaction dies out.

### 2. Why are the first 20 batches thrown away ("inactive")?
- **My answer:** fuel-management batches: low-enriched fuel is removed to make space for new fuel, flatten power, reduce fission products.
- **Verdict:** wrong. I confused two meanings of "batch".
- **Corrected:** in Monte Carlo a batch is one **simulated generation of neutrons**. Each generation starts at the previous one's fission sites. The first generation starts from a guess (a point at the centre), which is wrong, so early generations carry a bias. They're discarded until the fission source has spread into its true shape. Shown in Lesson 1 step 3b: batch 1 gave k = 1.351. Including all batches would bias k by +500 pcm. Convergence is checked with **Shannon entropy**, which rose from 6.9 to 7.96 and was flat after ~5 batches.

### 3. What happens to the ± 0.00070 with 4× more particles?
- **My answer:** didn't know.
- **Result:** 2,500 → 10,000 → 40,000 particles/batch gave σ = 135 → 70 → 33 pcm.
- **Corrected:** **σ ∝ 1/√N**. 4× the particles halves σ. 10× better precision costs 100× more computing time.

### 4. Where does the experiment's ± 0.0010 come from?
- **My answer:** not answered.
- **Corrected (from review):** from how well the physical system was known: measured mass and dimensions of the uranium pieces, density, exact isotopic composition and impurities, small gaps between pieces, the support structure and room around it, and corrections made to turn the real assembly into an ideal bare sphere. It's a different kind of uncertainty from our statistical σ. Since the experiment is only known to ±100 pcm, making our σ much smaller than ~70 pcm doesn't improve the comparison.

### 5. k at r = 8.0 and 9.5 cm; what radius gives k = 1?
- **My answer:** predicted 9.5 cm gives k = 1 "as neutrons have more space to interact".
- **Verdict:** wrong prediction; the mechanism was half right.
- **Result:** 8.0 cm → 0.927, 8.74 cm → 1.000, 9.5 cm → 1.071. Critical radius ≈ 8.74 cm.
- **Corrected:** I didn't check where I started: the original 8.74 cm was already critical, so 9.5 cm is **supercritical**. The mechanism isn't "more space". A bigger sphere has less surface per unit volume, so a smaller fraction of neutrons **leaks out** before causing fission. About 10% change in k per cm of radius.

### 6. Why does bare HEU need no moderator, while natural uranium does?
- **My answer:** HEU has more U-235, the main component for criticality.
- **Verdict:** true, but doesn't explain the physics.
- **Corrected:** U-235 fissions far more readily with slow (thermal) neutrons than with fast ones (cross-section roughly 2–3 orders of magnitude larger). Natural uranium is 99.3% U-238, which captures neutrons and rarely fissions, so a fast chain reaction can't sustain itself; a moderator is needed to slow neutrons to where U-235 fissions readily. In 94% HEU there's almost no U-238 to capture neutrons, so U-235's small fast-fission cross-section is enough. Lesson 1 confirmed it: Godiva's spectrum peaks at 1.17 MeV with **zero** thermal flux, and 98% of fissions are in U-235.

## Lesson 1: check questions
| Question | My answer | Verdict / correction |
|---|---|---|
| What would region `+1` mean? | outside the surface; "the surface is infinity" | Half right. `+1` = everything outside the sphere out to infinity: infinite uranium with a hole. The source point (centre) is then in no cell → OpenMC error "source rejections". |
| U-235 enrichment from atom densities? | ~94% | ✓ 0.04499 / 0.04798 = 93.8% |
| What happens without a vacuum boundary? | didn't know | OpenMC refuses: "No boundary conditions were applied". A neutron leaving would be "lost" in undefined space. |
| Why not an entropy mesh of −50 to +50 cm? | larger mesh spreads fission sites, needs more batches | Wrong mechanism. The mesh is a ruler; it doesn't change where fissions happen. Too coarse a ruler puts the whole sphere in a few boxes, so entropy can't show whether the source converged. |
| `inactive = 0`: k too high or too low? | too low ("throwing in the dark") | Wrong direction. Neutrons start at the centre, rarely leak → k too **high** (batch 1: 1.351; overall +500 pcm). |
| Why is a centre point a bad guess? | didn't know | True fission sites fill the whole sphere; a point puts them all in one place. |
| Where does Godiva's spectrum peak? | ~2 MeV, no moderator | ✓ reasoning. Peak 1.17 MeV; 2 MeV is the *mean birth* energy, and neutrons lose some energy in collisions. |
| nu-fission per source neutron; leakage more/less than half? | > 2; less than half leaks | Wrong. I confused ν (≈2.6 per *fission*) with the nu-fission tally (≈ k ≈ 1 per *source neutron*). 57% leaks: more than half. |
| Flux from centre to surface? | falling, due to leakage | ✓ Surface flux = 0.22 × centre. |

## Lesson 2: reflectors
Results used below: lessons/02_reflectors/NOTES.md (k at 10 cm: U-238 1.261, D₂O 1.218, steel 1.197).

### 1. Why does U-238 lead at thin thicknesses, while heavy water catches up at 20 cm?
- **My answer:** U-238 interacts with fast neutrons and can produce fissile atoms; heavy water absorbs and moderates at a thick thickness.
- **Verdict:** partly right, one claim wrong.
- **Corrected:**
  - U-238 leads for two reasons. (a) It's very dense (19 g/cm³), so a thin layer already scatters many neutrons back. (b) It **fast-fissions**: 0.044 fissions per source neutron at 10 cm, producing 0.124 extra neutrons.
  - "Produces fissile atoms" (U-238 capture → Pu-239) is true over months of operation, but it does **not** help k now: in a static calculation, a capture *removes* a neutron.
  - Heavy water does **not** absorb much: 0.001 per neutron, the lowest of all three. It needs thickness because D₂O is a light, low-density material: neutrons travel a long way and need many collisions before turning back. So it keeps improving past 20 cm, while U-238 has nearly saturated.

### 2. Why did heavy water increase capture in the core (0.045 → 0.079)?
- **My answer:** didn't know.
- **Corrected:** D₂O sends back *slowed-down* neutrons (the 1 eV–100 keV tail in spectra.png). At those energies U-235 has resonances where the chance of capture relative to fission is much higher than for fast neutrons. The small U-238 content in the core also captures strongly in its resonances. So slower neutrons → more captures per absorption, even though total fissions also rose (0.385 → 0.476).
- Confidence: likely. Our tally didn't split capture by nuclide and energy. To verify, add a nuclide + energy filter to the core capture tally.

### 3. Downside of each reflector for a small reactor?
- **My answer:** the thickness takes up a lot of space.
- **Verdict:** too general; it's also half-backwards. A reflector lets the *core* be smaller, so total size can shrink. The question asked what is specific to each material.
- **Corrected:**
  - **Heavy water:** needs the most thickness for full effect; it's a liquid, so it needs a tank and coolant; expensive; produces tritium (D + n → T); returning slow neutrons cause a power spike at the core surface.
  - **Steel:** smallest gain; captures neutrons; becomes radioactive by activation (e.g. Mn-54, Co-60 from cobalt impurities).
  - **U-238:** very heavy; fissions, so it makes heat and fission products in the reflector, which then needs cooling; breeds Pu-239 (proliferation concern); and, as part of the fission chain, it changes the reactor's control and safety behaviour.

## Stage 1: diffusion theory
Equation: `-D∇²φ (leakage) + Σa φ (absorption) = (1/k) νΣf φ (production)`. Godiva: k∞ = 2.327, diffusion k = 0.951 with the step 2 boundary shortcut (0.980 with the proper vacuum condition, step 3), OpenMC k = 1.000.

### 1. Which term is leakage? What is k if D = 0?
- **My answer:** the first term. With D = 0, k would be the ratio of absorption in the current generation to production in the next.
- **Verdict:** first part ✓; second part inverted and incomplete.
- **Corrected:** D = 0 removes leakage, so k = νΣf / Σa = **k∞ = 2.33** (production ÷ absorption, not the other way round). Physically: neutrons can't move away from where they're born, so nothing ever escapes. It's the same as an infinitely large sphere. Godiva would be 2.3× supercritical without leakage. Leakage removes more than half of its neutrons.

### 2. Show why overestimated leakage gives k = 0.951
- **My answer:** didn't know.
- **Corrected:** k = k∞ × P_NL, where P_NL = 1 − leakage.
  - Diffusion: 2.327 × (1 − 0.591) = 2.327 × 0.409 = **0.951**
  - With OpenMC's leakage: 2.327 × (1 − 0.573) = 2.327 × 0.427 ≈ **0.99**
  - A leakage error of only 0.018 becomes a 4–5% error in k, because every neutron that doesn't leak is worth k∞ = 2.3 neutrons. Small errors in leakage are amplified by k∞.

### 3. Why does diffusion work better for a 3 m power reactor than for Godiva?
- **My answer:** because of size.
- **Verdict:** a label, not a mechanism (same pattern as "more U-235" and "takes space").
- **Corrected:** size *measured in mean free paths* is what matters. Diffusion assumes each neutron collides many times before reaching a surface, so the flux is smooth and almost the same in every direction. Godiva's radius is only ~3.5 mean free paths: a large fraction of the sphere is near the vacuum surface, where the flux is strongly directional (everything heading outward is lost), and diffusion can't represent that. A power reactor core is ~150 cm in radius with a ~1 cm mean free path (~150 mean free paths), so the surface region is a tiny fraction of the core.
