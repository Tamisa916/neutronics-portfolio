#!/usr/bin/env bash
# Lesson 1, Step 5: RUN.
# 1. Python writes the 4 input files (steps 1-4).
# 2. The `openmc` executable reads them and does the transport.
# Console output is saved to step5_output.log.
set -euo pipefail
cd "$(dirname "$0")"

python step1_materials.py  > /dev/null   # -> materials.xml
python -c "from step2_geometry import geometry; geometry.export_to_xml()"  # -> geometry.xml
python step3_settings.py   > /dev/null   # -> settings.xml
python step4_tallies.py    > /dev/null   # -> tallies.xml
rm -f plots.xml model.xml                # make sure openmc reads the separate files

echo "input files: $(ls materials.xml geometry.xml settings.xml tallies.xml | tr '\n' ' ')"
openmc | tee step5_output.log            # <- the actual simulation
