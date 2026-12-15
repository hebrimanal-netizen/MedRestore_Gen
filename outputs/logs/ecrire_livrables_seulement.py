# -*- coding: utf-8 -*-
"""Réécrit les 4 livrables à partir d'une relecture réelle des .npy."""
import importlib.util
import json
import os
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
os.environ["TEMP"] = str(RACINE / "outputs" / "logs" / "tmp")
os.environ["TMP"] = os.environ["TEMP"]
os.environ["MPLCONFIGDIR"] = os.environ["TEMP"]
Path(os.environ["TEMP"]).mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "reprise", RACINE / "outputs" / "logs" / "reprendre_manquants.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
journal = mod.journal_resistant(mod.Journal(RACINE / "outputs" / "logs" / "journal.txt"))
suivi = {}
if mod.SUIVI.exists():
    suivi = json.loads(mod.SUIVI.read_text(encoding="utf-8"))
mod.ecrire_livrables(journal, suivi)
journal.fermer()
