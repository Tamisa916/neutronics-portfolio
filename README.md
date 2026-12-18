# Neutronics portfolio

A self-directed project in reactor and fusion neutronics using open-source tools
([OpenMC](https://docs.openmc.org), ENDF/B-VIII.1 nuclear data).

| Stage | Topic | Status |
|---|---|---|
| 0 | Environment + sanity check (bare HEU sphere) | done |
| L1 | Lesson 1: Godiva built step by step (see SUMMARY.md) | done |
| 1 | Fundamentals: own 1D diffusion solver + toy Monte Carlo, checked against analytical results and OpenMC | next |
| 2 | Validation against ICSBEP critical benchmarks (Godiva, Jezebel, one thermal lattice) | planned |
| 3 | Capstone: fusion breeding blanket, with tritium breeding ratio (TBR) and magnet shielding | planned |

## Setup
```bash
bash stage0_setup/setup_env.sh          # no conda: installs micromamba + env + data
# or, with conda:  conda env create -f environment.yml && bash stage0_setup/get_data.sh
export OPENMC_CROSS_SECTIONS=$HOME/nuclear_data/endfb81/cross_sections.xml
python stage0_setup/sanity_godiva.py
```

## Results log
| Date | Case | Library | k-eff | Reference |
|---|---|---|---|---|
| 2026-12-15 | Bare HEU sphere (Godiva-like, simplified) | ENDF/B-VIII.1 | 1.00025 ± 0.00070 | 1.0000 ± 0.0010 (HEU-MET-FAST-001) |

## Known gaps
- Thermal scattering data (S(α,β) for H in H2O) is not in the ENDF/B-VIII.1 GitHub mirror. It's needed for the thermal benchmark in Stage 2, so we need another source or a different library for that case.
