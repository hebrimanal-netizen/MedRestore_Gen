#!/usr/bin/env bash
# Affiche la commande rsync. Ne contacte aucun hôte tant que
# CONFIRM_TRANSFER n'est pas exactement 1 et que DEST n'est pas défini.
# DEST a la forme utilisateur@hote:/chemin/MedRestore_Gen
set -euo pipefail
RACINE="$(cd "$(dirname "$0")/../.." && pwd)"
LISTE="$RACINE/outputs/cloud_preparation/liste_fichiers_train_validation.txt"
if [[ ! -f "$LISTE" ]]; then
  echo "Liste absente : $LISTE"
  echo "Lancer d'abord : python scripts/cloud/preparer_copie_travail.py"
  exit 1
fi
COMMANDE="rsync -a --info=progress2 --files-from=\"$LISTE\" \"$RACINE/\" \"\${DEST}/\""
echo "Transfert non lancé."
echo "Les volumes de test ne figurent pas dans la liste."
echo "F: reste la source. La copie distante est temporaire."
echo "$COMMANDE"
if [[ "${CONFIRM_TRANSFER:-0}" != "1" || -z "${DEST:-}" ]]; then
  echo "Pour exécuter plus tard, sur une machine où rsync est installé :"
  echo "CONFIRM_TRANSFER=1 DEST=utilisateur@hote:/chemin/MedRestore_Gen bash scripts/cloud/transfert_rsync.sh"
  exit 0
fi
rsync -a --info=progress2 --files-from="$LISTE" "$RACINE/" "${DEST}/"
