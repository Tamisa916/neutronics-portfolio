#!/usr/bin/env bash
# Download the nuclear data used in this project (ENDF/B-VIII.1, HDF5 for OpenMC).
# Usage: bash stage0_setup/get_data.sh [destination]   (default: ~/nuclear_data/endfb81)
# Afterwards: export OPENMC_CROSS_SECTIONS=<destination>/cross_sections.xml
set -euo pipefail
DEST="${1:-$HOME/nuclear_data/endfb81}"

# Stage 1-2: Godiva (HEU), Jezebel (Pu + Ga), water.
# Add isotopes here as later stages need them (re-running regenerates cross_sections.xml).
ISOTOPES="U234 U235 U236 U238 Pu239 Pu240 Pu241 Pu242 Ga69 Ga71 H1 O16 O17"

openmc_data_downloader -l ENDFB-8.1-NNDC -i $ISOTOPES -p neutron -d "$DEST"
echo "export OPENMC_CROSS_SECTIONS=$DEST/cross_sections.xml"
