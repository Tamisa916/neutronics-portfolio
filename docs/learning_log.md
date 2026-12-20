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

## Lesson 2: reflectors (to be answered in my own words)
1. Why does U-238 give the most k at thin thicknesses, but heavy water catches up at 20 cm and is still rising?
2. Heavy water increased *capture* in the core (0.045 → 0.079). Why would slowed-down neutrons be captured more?
3. A reflected core needs less uranium to be critical. If you were designing a small reactor, what would be the downside of each reflector?
