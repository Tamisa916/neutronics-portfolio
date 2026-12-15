#!/usr/bin/env bash
# One-shot setup for a fresh Linux machine/container without conda.
# Installs micromamba, creates the `nx` env from environment.yml, downloads nuclear data.
# On a machine that already has conda/mamba:  conda env create -f environment.yml
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
MM_DIR="${MM_DIR:-$HOME/.micromamba}"
export MAMBA_ROOT_PREFIX="$MM_DIR/root"

if [[ ! -x "$MM_DIR/bin/micromamba" ]]; then
  mkdir -p "$MM_DIR"
  curl -sSL https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.0.5-0.tar.bz2 \
    | tar -xj -C "$MM_DIR" bin/micromamba
fi
"$MM_DIR/bin/micromamba" create -y -n nx -f "$REPO/environment.yml"

ENV_BIN="$MAMBA_ROOT_PREFIX/envs/nx/bin"
PATH="$ENV_BIN:$PATH" bash "$REPO/stage0_setup/get_data.sh"

cat <<EOF

Done. In each new shell:
  export PATH=$ENV_BIN:\$PATH
  export OPENMC_CROSS_SECTIONS=\$HOME/nuclear_data/endfb81/cross_sections.xml
Then test:  python stage0_setup/sanity_godiva.py
EOF
