#!/usr/bin/env bash
# Entraînement Version A puis évaluation test.
# Refuse de tourner sans GPU CUDA. Ne lance pas le protocole de fumée.
set -euo pipefail
cd "$(dirname "$0")/../.."
export TEMP="${TEMP:-$PWD/temp}"
export TMP="${TMP:-$PWD/temp}"
export TMPDIR="${TMPDIR:-$PWD/temp}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-$PWD/temp}"
mkdir -p "$TEMP"
python scripts/cloud/check_gpu.py --exiger-cuda --disque .
if [[ -f outputs/cloud/version_a/checkpoints/dernier.pt ]]; then
  python -m src.partie_c.version_a.train --config configs/version_a_cloud.yaml --entrainement-complet --reprise
else
  python -m src.partie_c.version_a.train --config configs/version_a_cloud.yaml --entrainement-complet
fi
python -m src.partie_c.version_a.evaluer --config configs/version_a_cloud.yaml --evaluation-finale
