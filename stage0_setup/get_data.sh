#!/usr/bin/env bash
# Download the nuclear data used in this project (ENDF/B-VIII.1, HDF5 for OpenMC).
# Usage: bash stage0_setup/get_data.sh [destination]   (default: ~/nuclear_data/endfb81)
# Afterwards: export OPENMC_CROSS_SECTIONS=<destination>/cross_sections.xml
set -euo pipefail
DEST="${1:-$HOME/nuclear_data/endfb81}"

# Godiva (HEU), Jezebel (Pu + Ga), water, heavy water; steel elements (Lesson 2).
# Add isotopes here as later stages need them.
ISOTOPES="U234 U235 U236 U238 Pu239 Pu240 Pu241 Pu242 Ga69 Ga71 H1 H2 O16 O17"
ELEMENTS="Fe Cr Ni Mn C Si"
SAB="c_D_in_D2O"   # thermal scattering; c_H_in_H2O and c_O_in_D2O are NOT in this mirror

openmc_data_downloader -l ENDFB-8.1-NNDC -i $ISOTOPES -e $ELEMENTS -p neutron -d "$DEST" --no-overwrite
openmc_data_downloader -l ENDFB-8.1-NNDC -s $SAB -d "$DEST" --no-overwrite

# Rebuild the index so it lists every .h5 file in DEST (neutron + thermal scattering)
python - "$DEST" <<'PY'
import glob, sys, openmc.data
lib = openmc.data.DataLibrary()
for f in sorted(glob.glob(sys.argv[1] + "/*.h5")):
    lib.register_file(f)
lib.export_to_xml(sys.argv[1] + "/cross_sections.xml")
print(len(lib.libraries), "data files indexed")
PY
echo "export OPENMC_CROSS_SECTIONS=$DEST/cross_sections.xml"
