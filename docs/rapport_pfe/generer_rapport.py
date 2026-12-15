# -*- coding: utf-8 -*-
"""Génère le rapport PFE Word, le PDF si Word répond, et l'inventaire des figures.

N'écrit que dans docs/rapport_pfe. Ne modifie ni data, ni checkpoints, ni configs.
Les caches de cette exécution restent sous F:/MedRestore_Gen/temp.
"""

from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
TEMP = RACINE / "temp"
SORTIE = RACINE / "docs" / "rapport_pfe"
DOCX = SORTIE / "Rapport_PFE_MedRestore_Gen.docx"
PDF = SORTIE / "Rapport_PFE_MedRestore_Gen.pdf"
INVENTAIRE = SORTIE / "INVENTAIRE_FIGURES.md"
JOURNAL_PDF = SORTIE / "conversion_pdf.txt"

os.environ["TEMP"] = str(TEMP)
os.environ["TMP"] = str(TEMP)
os.environ["TMPDIR"] = str(TEMP)
sys.path.insert(0, str(SORTIE))

from moteur_docx import Rapport  # noqa: E402
from texte_front import rediger_front  # noqa: E402
from texte_partie_1 import rediger_partie_1  # noqa: E402
from texte_partie_2 import rediger_partie_2  # noqa: E402
from texte_partie_3 import rediger_partie_3  # noqa: E402
from texte_parties_4_7 import ajouter_listes, rediger_parties_4_a_7  # noqa: E402


def ecrire_inventaire(rapport: Rapport) -> None:
    lignes = [
        "# Inventaire des figures — MedRestore Gen",
        "",
        "Date du rapport : 15 décembre 2026.",
        "Document : `F:/MedRestore_Gen/docs/rapport_pfe/Rapport_PFE_MedRestore_Gen.docx`.",
        "",
        "Tous les cadres du Word sont vides. Aucune image n'a été inventée.",
        "La colonne source donne le chemin connu lorsqu'un fichier du dépôt peut être inséré, ou indique qu'il faut dessiner le schéma à partir du code.",
        "",
        f"Nombre de figures : {len(rapport.figures)}.",
        f"Nombre de tableaux : {len(rapport.tables)}.",
        f"Nombre d'équations numérotées : {len(rapport.equations)}.",
        "",
        "## Figures",
        "",
    ]
    for figure in rapport.figures:
        lignes.extend(
            [
                f"### Figure {figure['numero']} — {figure['titre']}",
                "",
                f"- Partie : {figure['partie']}",
                f"- Titre : {figure['titre']}",
                f"- Description de ce qu'il faut insérer : {figure['description']}",
                f"- Légende provisoire : {figure['legende']}",
                f"- Source : {figure['source']}",
                "",
            ]
        )
    lignes.extend(["## Tableaux", ""])
    for table in rapport.tables:
        lignes.append(f"- Tableau {table['numero']}. {table['titre']}")
    lignes.extend(["", "## Équations", ""])
    for equation in rapport.equations:
        lignes.append(f"- ({equation['numero']}) {equation['texte']}")
    lignes.append("")
    INVENTAIRE.write_text("\n".join(lignes), encoding="utf-8")


def convertir_pdf() -> str:
    try:
        import win32com.client
    except Exception as exc:  # pragma: no cover
        return f"ÉCHEC : pywin32 indisponible ({exc})"
    word = None
    document = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        document = word.Documents.Open(str(DOCX), ReadOnly=False)
        document.Fields.Update()
        try:
            for index in range(1, document.TablesOfContents.Count + 1):
                document.TablesOfContents(index).Update()
        except Exception:
            pass
        document.Save()
        if PDF.exists():
            PDF.unlink()
        document.ExportAsFixedFormat(
            OutputFileName=str(PDF),
            ExportFormat=17,
            OpenAfterExport=False,
            OptimizeFor=0,
            Range=0,
            Item=0,
            IncludeDocProps=True,
            KeepIRM=False,
            CreateBookmarks=1,
            DocStructureTags=True,
            BitmapMissingFonts=True,
            UseISO19005_1=False,
        )
        document.Close(SaveChanges=0)
        document = None
        word.Quit()
        word = None
        if not PDF.exists() or PDF.stat().st_size < 1000:
            return "ÉCHEC : Word a terminé sans produire un PDF de taille plausible."
        return f"OK : {PDF} ({PDF.stat().st_size} octets)"
    except Exception:
        detail = traceback.format_exc()
        return "ÉCHEC :\n" + detail
    finally:
        if document is not None:
            try:
                document.Close(SaveChanges=0)
            except Exception:
                pass
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass


def main() -> None:
    TEMP.mkdir(parents=True, exist_ok=True)
    SORTIE.mkdir(parents=True, exist_ok=True)
    rapport = Rapport()
    rapport.doc.core_properties.title = "MedRestore Gen — Rapport PFE"
    rapport.doc.core_properties.subject = "Débruitage TDM simulé par diffusion conditionnelle"
    rapport.doc.core_properties.category = "Projet de fin d'études"
    rapport.doc.core_properties.comments = (
        "Rapport du 15 décembre 2026. Chiffres vérifiés sur F:/MedRestore_Gen. "
        "Les nombres d'entraînement de la version C annoncés hors disque ne sont pas des résultats."
    )
    rediger_front(rapport)
    rediger_partie_1(rapport)
    rediger_partie_2(rapport)
    rediger_partie_3(rapport)
    rediger_parties_4_a_7(rapport)
    ajouter_listes(rapport)
    rapport.save(str(DOCX))
    ecrire_inventaire(rapport)
    message_pdf = convertir_pdf()
    JOURNAL_PDF.write_text(message_pdf + "\n", encoding="utf-8")
    print(f"DOCX {DOCX} {DOCX.stat().st_size}")
    print(f"FIGURES {len(rapport.figures)}")
    print(f"TABLES {len(rapport.tables)}")
    print(f"EQUATIONS {len(rapport.equations)}")
    print(message_pdf)


if __name__ == "__main__":
    main()
