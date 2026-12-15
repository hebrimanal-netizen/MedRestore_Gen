# -*- coding: utf-8 -*-
"""Audit en lecture seule avant reprise du prototype C219 index 172.

Aucun import scientifique. N'écrit rien dans data/. Écrit seulement le JSON
d'audit dans le dossier du prototype, s'il existe déjà.
"""
import json
import os
import struct
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
os.chdir(RACINE)
SORTIE = RACINE / "outputs" / "partie_b" / "prototype_C219_slice172"


def entete_npy(chemin):
    with chemin.open("rb") as fichier:
        magie = fichier.read(6)
        if magie != b"\x93NUMPY":
            raise SystemExit(f"STOP en-tête npy illisible : {chemin.name}")
        majeur, mineur = struct.unpack("BB", fichier.read(2))
        if majeur == 1:
            (longueur,) = struct.unpack("<H", fichier.read(2))
        else:
            (longueur,) = struct.unpack("<I", fichier.read(4))
        texte = fichier.read(longueur).decode("latin1").strip()
    return {"version": [majeur, mineur], "texte": texte}


def signature(chemin):
    info = chemin.stat()
    return {
        "nom": chemin.name,
        "octets": int(info.st_size),
        "mtime_ns": int(info.st_mtime_ns),
    }


def main():
    npy_dir = RACINE / "data" / "processed"
    npys = sorted(p for p in npy_dir.glob("*.npy") if p.is_file())
    c219 = npy_dir / "C219.npy"
    meta_path = npy_dir / "C219.meta.json"
    proto_path = RACINE / "data" / "splits" / "protocole.json"
    entete = entete_npy(c219) if c219.is_file() else None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    proto = json.loads(proto_path.read_text(encoding="utf-8"))

    schema = "autre"
    ligne_172 = None
    if isinstance(meta.get("lignes_index"), list):
        schema = "lignes_index"
        hits = [ligne for ligne in meta["lignes_index"] if ligne.get("index_dans_npy") == 172]
        ligne_172 = hits[0] if len(hits) == 1 else {"ambigu": len(hits)}
    elif isinstance(meta.get("lignes"), list):
        schema = "lignes"
    elif isinstance(meta.get("stats"), dict):
        schema = "stats"

    cles_espacement = {
        cle: valeur
        for cle, valeur in meta.items()
        if "espacement" in str(cle).lower() and not isinstance(valeur, (dict, list))
    }
    if isinstance(ligne_172, dict) and "ambigu" not in ligne_172:
        cles_ligne = {
            cle: ligne_172.get(cle)
            for cle in (
                "index_dans_npy",
                "espacement_ligne_apres_mm",
                "espacement_colonne_apres_mm",
                "sop_uid",
                "numero_instance",
                "position_z_mm",
            )
            if cle in ligne_172
        }
    else:
        cles_ligne = ligne_172

    prototype = []
    if SORTIE.is_dir():
        for chemin in sorted(SORTIE.iterdir()):
            if chemin.is_file():
                prototype.append(signature(chemin))

    figures = []
    fig_dir = RACINE / "outputs" / "figures"
    if fig_dir.is_dir():
        for chemin in sorted(p for p in fig_dir.rglob("*") if p.is_file()):
            figures.append(signature(chemin))

    splits = [signature(p) for p in sorted((RACINE / "data" / "splits").iterdir()) if p.is_file()]
    rapport = {
        "npy_count": len(npys),
        "npy_bytes": sum(p.stat().st_size for p in npys),
        "npy_mtime_ns_min": min(p.stat().st_mtime_ns for p in npys),
        "npy_mtime_ns_max": max(p.stat().st_mtime_ns for p in npys),
        "c219_entete": entete,
        "c219_octets": c219.stat().st_size,
        "c219_mtime_ns": c219.stat().st_mtime_ns,
        "meta_cles": sorted(meta.keys()),
        "meta_schema": schema,
        "meta_patient": meta.get("patient_id"),
        "meta_espacement_plat": cles_espacement,
        "ligne_172": cles_ligne,
        "meta_octets": meta_path.stat().st_size,
        "meta_mtime_ns": meta_path.stat().st_mtime_ns,
        "graine": proto.get("graine"),
        "effectifs": proto.get("effectifs"),
        "train_n": len(proto.get("train", [])),
        "validation_n": len(proto.get("validation", [])),
        "test_n": len(proto.get("test", [])),
        "c219_dans_train": "C219" in proto.get("train", []),
        "prototype": prototype,
        "splits": splits,
        "figures_partie_a": figures,
        "caches": {
            "TEMP": os.environ.get("TEMP"),
            "TMP": os.environ.get("TMP"),
            "MPLCONFIGDIR": os.environ.get("MPLCONFIGDIR"),
            "PYTHONPYCACHEPREFIX": os.environ.get("PYTHONPYCACHEPREFIX"),
            "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME"),
        },
    }
    print(json.dumps(rapport, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
