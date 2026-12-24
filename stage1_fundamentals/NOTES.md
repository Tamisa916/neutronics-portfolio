# Stage 1: neutron diffusion theory, checked against Monte Carlo

**Why:** OpenMC follows millions of random neutrons. Diffusion theory replaces that with one equation you can solve by hand. It's how reactor physics is taught and how many industrial core codes work. In this equation, leakage is a term you can see.

## The equation (one energy group, steady state)

```
   -D ∇²φ      +   Σa φ      =   (1/k) νΣf φ
   LEAKAGE         ABSORPTION     PRODUCTION
```
- φ = neutron flux, D = diffusion coefficient [cm], Σ = macroscopic cross sections [1/cm].
- Production is divided by k: that's the factor needed to make production balance losses. k = 1 → balanced without help.
- For a bare sphere: φ(r) = sin(Br)/r with B = π/R̃, where R̃ = R + 2.13 D (flux extrapolates to zero slightly *outside* the real surface).
- Result: **k = k∞ / (1 + L²B²)**, with k∞ = νΣf/Σa and L² = D/Σa.
  - 1/(1 + L²B²) = **P_NL**, the probability a neutron does not leak.
  - Small sphere → large B² → small P_NL → more leakage → lower k.

## Step 1: one-group constants from OpenMC (step1_one_group_constants.py)
Cross sections vary with energy, so they're averaged over Godiva's own spectrum, weighted by flux (Σ = reaction rate ÷ flux, both tallied in OpenMC).

| Constant | Value | Meaning |
|---|---|---|
| Σt | 0.395 /cm | mean free path 2.53 cm |
| Σs | 0.332 /cm | 84% of collisions are scattering |
| Σa | 0.0634 /cm | absorption |
| νΣf | 0.147 /cm | neutrons produced; ν = 2.60 |
| μ̄ | 0.336 | scattering is forward-biased |
| Σtr = Σt − μ̄Σs | 0.284 /cm | transport cross section |
| D = 1/(3Σtr) | 1.175 cm | diffusion coefficient |

Checks: Σt − Σs = Σa ✓ (bookkeeping), ν = 2.60 ✓ (matches Lesson 1).

## Step 2: analytical solution (step2_analytical.py)
| | diffusion | OpenMC |
|---|---|---|
| k∞ (infinite sphere) | 2.327 | – |
| diffusion length L | 4.31 cm | – |
| **k at R = 8.74 cm** | **0.951** | 1.000 |
| leakage fraction | 0.591 | 0.573 |
| **critical radius** | **9.24 cm** | 8.74 cm |

*(Step 3 found that this used a crude boundary shortcut. Corrected numbers are in step 3: k = 0.980, R_crit = 8.94 cm.)*
- Diffusion is off by **−4,900 pcm** in k and +0.5 cm (6%) in critical radius. That's 50–70× bigger than the Monte Carlo statistical uncertainty: a real model error.
- It **overestimates leakage** (0.591 vs 0.573), so it predicts lower k and needs a bigger sphere.
- The flux shape (analytical_vs_openmc.png) matches well in the centre but diffusion overestimates flux near the surface.
- Without the extrapolation distance, k = 0.685. That small boundary correction is worth +27% in k.

**Why diffusion struggles here:** it assumes neutrons collide many times before escaping, so that flux is smooth and nearly the same in all directions. Godiva is only ~3.5 mean free paths in radius, and near a vacuum surface the flux is strongly directional (everything heading outward is lost). A power reactor core is ~150 cm in radius with a mean free path of ~1 cm, where diffusion works well.

Note: these one-group constants were averaged using OpenMC's exact spectrum, so this is diffusion's *best case*. With a guessed spectrum it would be worse.

## Step 3: numerical solver (step3_numerical_solver.py → solver_output.txt)
**Method:** split the sphere into N shells, write a neutron balance per shell (leakage to neighbours via Fick's law, absorption, production), giving a matrix equation `M φ = (1/k) F φ`. Solve with **power iteration**: the deterministic twin of OpenMC's generations. Each iteration uses the previous flux as the fission source and updates k.

**Verification (does the code solve the equation correctly?):**
| Shells N | k | error vs analytical |
|---|---|---|
| 5 | 0.98954 | +944 pcm |
| 20 | 0.98069 | +59 pcm |
| 80 | 0.98014 | +3.7 pcm |
| 320 | 0.98010 | +0.2 pcm |
Error ∝ 1/N² exactly, as expected for this second-order method. Power iteration converges in 20 iterations, starting from k = 0.909, a similar pattern to OpenMC's inactive batches.

### Bug found: two different boundary conditions (and step 2 corrected)
The first comparison showed a constant 2,950 pcm gap that didn't shrink with N, which meant it wasn't a discretization error. Two tests proved the cause:
- Analytical solution with the *solver's* boundary condition: 0.980098 vs solver 0.980101 ✓
- Solver with *step 2's* boundary condition: converges to 0.950632, exactly step 2 ✓

| Boundary condition | k | Critical radius |
|---|---|---|
| Step 2 shortcut: sin(Br)/r reaches zero at R + 2.13 D | 0.951 | 9.24 cm |
| **Vacuum condition at the real surface**: flux extrapolates *linearly* to zero at R + 2.13 D | **0.980** | **8.94 cm** |
| OpenMC (Monte Carlo) / experiment | 1.000 | 8.74 cm |

The shortcut is only accurate when 2.13 D ≪ R (large reactors). Here 2.13 D = 2.5 cm ≈ 30% of R, so it costs ~3,000 pcm. **The better diffusion result is k = 0.980 (−2,000 pcm from Monte Carlo), not 0.951.** The remaining −2,000 pcm is the real limitation of diffusion theory for a system only ~3.5 mean free paths across.

Lesson: test a solver against a reference with *exactly* the same assumptions. A constant offset that doesn't change with mesh size means different equations, not a discretization error.

## Check questions
1. In the equation, which term is leakage? What would k be if D = 0, and what does that physically mean?
2. Diffusion overestimates leakage. Using k = k∞ × P_NL and the numbers above, show why that gives k = 0.951 instead of ~1.
3. Why should diffusion work better for a 3 m power reactor than for Godiva?
4. (step 3) Power iteration and OpenMC's batches both start from a guess and converge. What plays the role of the "fission source" in each?
5. (step 3) If the error at N = 20 is 59 pcm, roughly what will it be at N = 40? Why?
