# -*- coding: utf-8 -*-
"""Releve les chemins reels et les coins de C219[172], sans radon ni bruit.

Les variables de cache sont posees avant numpy et matplotlib.
Aucun paquet n'est installe. Le volume n'est pas reecrit.
"""
import os
import sys
import json
import shutil
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
os.chdir(RACINE)
TMP = RACINE / "outputs" / "logs" / "tmp"
CACHE = RACINE / "outputs" / "logs" / "cache"
SORTIE = RACINE / "outputs" / "partie_b" / "prototype_C219_slice172"
TMP.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)
SORTIE.mkdir(parents=True, exist_ok=True)

os.environ["TEMP"] = str(TMP)
os.environ["TMP"] = str(TMP)
os.environ["TMPDIR"] = str(TMP)
os.environ["MPLCONFIGDIR"] = str(CACHE)
os.environ["XDG_CACHE_HOME"] = str(CACHE)
os.environ["PIP_CACHE_DIR"] = str(CACHE)
os.environ["PYTHONPYCACHEPREFIX"] = str(CACHE)

import numpy as np

libre_f = shutil.disk_usage("F:\\").free
libre_c = shutil.disk_usage("C:\\").free

chemins = {
    "cwd": os.getcwd(),
    "executable_python": sys.executable,
    "executable_note": (
        "L'interpreteur est installe sous C:\\Users\\info\\AppData\\Local\\Programs\\Python. "
        "Il n'est pas sur F:."
    ),
    "TEMP": os.environ.get("TEMP"),
    "TMP": os.environ.get("TMP"),
    "TMPDIR": os.environ.get("TMPDIR"),
    "MPLCONFIGDIR": os.environ.get("MPLCONFIGDIR"),
    "PYTHONPYCACHEPREFIX": os.environ.get("PYTHONPYCACHEPREFIX"),
    "PIP_CACHE_DIR": os.environ.get("PIP_CACHE_DIR"),
    "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME"),
    "script": str(RACINE / "medrestore" / "simuler_bruit.py"),
    "config": str(RACINE / "config" / "bruit.json"),
    "dossier_sorties": str(SORTIE),
    "espace_libre_F_octets": libre_f,
    "espace_libre_C_octets": libre_c,
    "simulation_lancee": False,
}
(SORTIE / "chemins_session.json").write_text(
    json.dumps(chemins, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)

# Bibliotheques deja installees seulement. Pas de pip.
import importlib
skimage_ok = False
skimage_version = None
radon_params = None
iradon_params = None
ssim_ok = False
erreur_import = None
try:
    skimage = importlib.import_module("skimage")
    skimage_version = getattr(skimage, "__version__", None)
    radon_mod = importlib.import_module("skimage.transform")
    import inspect
    radon_params = list(inspect.signature(radon_mod.radon).parameters)
    iradon_params = list(inspect.signature(radon_mod.iradon).parameters)
    importlib.import_module("skimage.metrics")
    ssim_ok = True
    skimage_ok = True
except Exception as exc:  # Import manquant : on n'installe rien.
    erreur_import = f"{type(exc).__name__}: {exc}"

meta_path = RACINE / "data" / "processed" / "C219.meta.json"
with meta_path.open(encoding="utf-8") as fichier:
    meta = json.load(fichier)
ligne = next(item for item in meta["lignes_index"] if item["index_dans_npy"] == 172)
esp_l = float(ligne["espacement_ligne_apres_mm"])
esp_c = float(ligne["espacement_colonne_apres_mm"])

volume = np.load(RACINE / "data" / "processed" / "C219.npy", mmap_mode="r")
coupe = np.array(volume[172], dtype=np.float64, copy=True)
del volume

coins = {}
for nom, bloc in {
    "haut_gauche": coupe[:8, :8],
    "haut_droit": coupe[:8, -8:],
    "bas_gauche": coupe[-8:, :8],
    "bas_droit": coupe[-8:, -8:],
}.items():
    coins[nom] = {
        "min": float(bloc.min()),
        "max": float(bloc.max()),
        "moyenne": float(bloc.mean()),
    }

n = coupe.shape[0]
yy, xx = np.ogrid[:n, :n]
centre = n // 2
rayon = n // 2
exterieur = (yy - centre) ** 2 + (xx - centre) ** 2 > rayon ** 2
hors = coupe[exterieur]

probe = {
    "forme_volume_lue": [int(x) for x in (344, 256, 256)],
    "forme_coupe": list(coupe.shape),
    "dtype_coupe": "float64_copie",
    "x_min": float(coupe.min()),
    "x_max": float(coupe.max()),
    "x_moyenne": float(coupe.mean()),
    "espacement_ligne_apres_mm": esp_l,
    "espacement_colonne_apres_mm": esp_c,
    "ecart_espacements": abs(esp_l - esp_c),
    "coins_8x8": coins,
    "hors_cercle_n": int(exterieur.sum()),
    "hors_cercle_max": float(hors.max()) if hors.size else None,
    "hors_cercle_p95": float(np.percentile(hors, 95)) if hors.size else None,
    "hors_cercle_moyenne": float(hors.mean()) if hors.size else None,
    "fraction_hors_cercle_sup_0_02": float(np.mean(hors > 0.02)) if hors.size else None,
    "skimage_ok": skimage_ok,
    "skimage_version": skimage_version,
    "radon_params": radon_params,
    "iradon_params": iradon_params,
    "ssim_ok": ssim_ok,
    "erreur_import": erreur_import,
    "numpy_version": np.__version__,
}
(SORTIE / "probe_c219_172.json").write_text(
    json.dumps(probe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print(json.dumps({"chemins": chemins, "probe": probe}, ensure_ascii=False))
