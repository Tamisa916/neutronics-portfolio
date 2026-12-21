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

- Diffusion is off by **−4,900 pcm** in k and +0.5 cm (6%) in critical radius. That's 50–70× bigger than the Monte Carlo statistical uncertainty: a real model error.
- It **overestimates leakage** (0.591 vs 0.573), so it predicts lower k and needs a bigger sphere.
- The flux shape (analytical_vs_openmc.png) matches well in the centre but diffusion overestimates flux near the surface.
- Without the extrapolation distance, k = 0.685. That small boundary correction is worth +27% in k.

**Why diffusion struggles here:** it assumes neutrons collide many times before escaping, so that flux is smooth and nearly the same in all directions. Godiva is only ~3.5 mean free paths in radius, and near a vacuum surface the flux is strongly directional (everything heading outward is lost). A power reactor core is ~150 cm in radius with a mean free path of ~1 cm, where diffusion works well.

Note: these one-group constants were averaged using OpenMC's exact spectrum, so this is diffusion's *best case*. With a guessed spectrum it would be worse.

## Check questions
1. In the equation, which term is leakage? What would k be if D = 0, and what does that physically mean?
2. Diffusion overestimates leakage. Using k = k∞ × P_NL and the numbers above, show why that gives k = 0.951 instead of ~1.
3. Why should diffusion work better for a 3 m power reactor than for Godiva?
