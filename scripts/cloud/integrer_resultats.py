# -*- coding: utf-8 -*-
"""Recopie dans le rapport les métriques lues sur disque. N'en invente aucune."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
RAPATRIEMENT = RACINE / "outputs" / "cloud" / "rapatriement"
RAPPORT = RACINE / "outputs" / "partie_c" / "version_a" / "rapport_version_a.md"
CIBLE = RACINE / "outputs" / "cloud" / "version_a"


def trouver_json() -> Path | None:
    if not RAPATRIEMENT.is_dir():
        return None
    trouves = list(RAPATRIEMENT.rglob("metriques_test.json"))
    return trouves[0] if trouves else None


def main() -> None:
    chemin = trouver_json()
    if chemin is None:
        print("RESULTATS_ABSENTS : metriques_test.json n'est pas sur F:. Le rapport n'est pas modifié.")
        raise SystemExit(2)
    bilan = json.loads(chemin.read_text(encoding="utf-8"))
    if not bilan.get("evaluation_finale") or bilan.get("split") != "test":
        raise SystemExit("Le fichier lu n'est pas l'évaluation finale du test.")
    if "moyennes" not in bilan or int(bilan.get("paires", 0)) < 1:
        raise SystemExit("Le fichier ne contient pas de moyennes mesurées.")
    CIBLE.mkdir(parents=True, exist_ok=True)
    for motif in ("historique_train.csv", "historique_validation.csv", "configuration_lancee.json"):
        trouves = list(RAPATRIEMENT.rglob(motif))
        if trouves:
            shutil.copy2(trouves[0], CIBLE / motif)
    evaluation = CIBLE / "evaluation_test"
    if evaluation.exists():
        shutil.rmtree(evaluation)
    shutil.copytree(chemin.parent, evaluation)
    destination_checkpoints = CIBLE / "checkpoints"
    destination_checkpoints.mkdir(parents=True, exist_ok=True)
    for fichier in RAPATRIEMENT.rglob("*.pt"):
        if "evaluation_test" in fichier.parts:
            continue
        shutil.copy2(fichier, destination_checkpoints / fichier.name)
    moyennes = bilan["moyennes"]
    texte = RAPPORT.read_text(encoding="utf-8")
    marqueur = "\n## Évaluation finale sur le test\n"
    if marqueur in texte:
        texte = texte.split(marqueur)[0].rstrip() + "\n"
    bloc = [
        "",
        "## Évaluation finale sur le test",
        "",
        "Nombres recopiés depuis `metriques_test.json` après entraînement GPU. Le checkpoint avait été choisi sur la perte de validation.",
        "",
        f"- Checkpoint : `{bilan['checkpoint']}`",
        f"- Époque retenue : {bilan['epoque']}, pas global {bilan['pas_global']}",
        f"- Perte de validation minimale : {bilan['perte_validation_min']}",
        f"- GPU : {bilan.get('gpu', '')}",
        f"- Méthode des images : {bilan['methode']} {bilan['pas_ddim']} pas, patch {bilan['patch']} sur source {bilan['source']}",
        f"- Paires de test mesurées : {bilan['paires']}",
        "",
        "| Dose | n | PSNR restauré | SSIM restauré | RMSE restauré | PSNR dose | SSIM dose | RMSE dose |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for dose in ("dose25", "dose10", "toutes"):
        ligne = moyennes[dose]
        bloc.append(
            f"| {dose} | {ligne['n']} | {ligne['psnr']} | {ligne['ssim']} | {ligne['rmse']} | "
            f"{ligne['psnr_dose']} | {ligne['ssim_dose']} | {ligne['rmse_dose']} |"
        )
    bloc.append("")
    bloc.append("Les planches CLEAN / NOISY / RESTORED et les cartes d'erreur sont dans `outputs/cloud/version_a/evaluation_test/`.")
    bloc.append("")
    RAPPORT.write_text(texte.rstrip() + "\n" + "\n".join(bloc), encoding="utf-8")
    print(f"RAPPORT_MIS_A_JOUR {RAPPORT}")


if __name__ == "__main__":
    main()
