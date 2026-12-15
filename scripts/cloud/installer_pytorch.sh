#!/usr/bin/env bash
# Documente l'installation PyTorch 2.13.0 pour Linux.
# N'exécute pip que si CONFIRM_INSTALL=1.
# Ne choisit pas une version CUDA au hasard : l'argument est obligatoire.
set -euo pipefail
USAGE="Usage: CONFIRM_INSTALL=1 bash scripts/cloud/installer_pytorch.sh cu126|cu130|cu132"
CHOIX="${1:-}"
case "$CHOIX" in
  cu126|cu130|cu132) ;;
  *) echo "$USAGE"; echo "Installation non lancée."; exit 0 ;;
esac
COMMANDE="python -m pip install torch==2.13.0 torchvision==0.28.0 --index-url https://download.pytorch.org/whl/${CHOIX}"
echo "$COMMANDE"
echo "Puis : python -m pip install -r requirements-cloud.txt"
if [[ "${CONFIRM_INSTALL:-0}" != "1" ]]; then
  echo "Installation non lancée."
  exit 0
fi
python -m pip install "torch==2.13.0" "torchvision==0.28.0" --index-url "https://download.pytorch.org/whl/${CHOIX}"
python -m pip install -r requirements-cloud.txt
