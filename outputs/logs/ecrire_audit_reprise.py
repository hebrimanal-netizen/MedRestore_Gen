# -*- coding: utf-8 -*-
"""Écrit audit_reprise.json à partir du disque. Lecture seule hors ce JSON."""
import ast
import hashlib
import json
import os
import shutil
import struct
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
os.chdir(RACINE)
SORTIE = RACINE / "outputs" / "partie_b" / "prototype_C219_slice172"


def entete_npy(chemin):
    with chemin.open("rb") as fichier:
        if fichier.read(6) != b"\x93NUMPY":
            raise SystemExit("STOP en-tête npy illisible")
        majeur, mineur = struct.unpack("BB", fichier.read(2))
        if majeur == 1:
            (longueur,) = struct.unpack("<H", fichier.read(2))
        else:
            (longueur,) = struct.unpack("<I", fichier.read(4))
        texte = fichier.read(longueur).decode("latin1")
    infos = ast.literal_eval(texte.strip())
    return {"version": [majeur, mineur], "descr": infos["descr"], "shape": list(infos["shape"])}


def signature(chemin):
    info = chemin.stat()
    return {"nom": chemin.name, "octets": int(info.st_size), "mtime_ns": int(info.st_mtime_ns)}


def empreinte_listing(chemins):
    lignes = []
    for chemin in chemins:
        info = chemin.stat()
        lignes.append(f"{chemin.name}|{info.st_size}|{info.st_mtime_ns}")
    texte = "\n".join(lignes)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest(), len(lignes), sum(c.stat().st_size for c in chemins)


def main():
    npy_dir = RACINE / "data" / "processed"
    npys = sorted(p for p in npy_dir.glob("*.npy") if p.is_file())
    c219 = npy_dir / "C219.npy"
    entete = entete_npy(c219)
    meta = json.loads((npy_dir / "C219.meta.json").read_text(encoding="utf-8"))
    hits = [ligne for ligne in meta["lignes_index"] if ligne.get("index_dans_npy") == 172]
    if len(hits) != 1:
        raise SystemExit("STOP index 172 ambigu")
    ligne = hits[0]
    esp_l = float(ligne["espacement_ligne_apres_mm"])
    esp_c = float(ligne["espacement_colonne_apres_mm"])
    echelle = max(abs(esp_l), abs(esp_c), 1e-12)
    ecart_relatif = abs(esp_l - esp_c) / echelle
    proto = json.loads((RACINE / "data" / "splits" / "protocole.json").read_text(encoding="utf-8"))
    effectifs = proto["effectifs"]
    npy_sha, npy_n, npy_octets = empreinte_listing(npys)
    figures = sorted(p for p in (RACINE / "outputs" / "figures").glob("*.png") if p.is_file())
    fig_sha, fig_n, fig_octets = empreinte_listing(figures)
    splits = [signature(p) for p in sorted((RACINE / "data" / "splits").iterdir()) if p.is_file()]

    prototype = []
    json_lisibles = {}
    for chemin in sorted(SORTIE.iterdir()):
        if not chemin.is_file():
            continue
        info = signature(chemin)
        prototype.append(info)
        if chemin.suffix.lower() == ".json":
            try:
                json.loads(chemin.read_text(encoding="utf-8"))
                json_lisibles[chemin.name] = "lisible"
            except json.JSONDecodeError as exc:
                json_lisibles[chemin.name] = f"illisible: {exc}"
        if chemin.suffix.lower() == ".png":
            magie = chemin.read_bytes()[:8]
            info["png_signature"] = magie == b"\x89PNG\r\n\x1a\n" and chemin.stat().st_size > 0

    code = []
    for dossier, motif in (
        (RACINE / "medrestore", "*.py"),
        (RACINE / "notebooks", "*"),
        (RACINE / "config", "*"),
    ):
        if not dossier.is_dir():
            code.append({"dossier": str(dossier), "existe": False})
            continue
        for chemin in sorted(dossier.glob(motif)):
            if chemin.is_file():
                item = signature(chemin)
                item["chemin"] = str(chemin)
                code.append(item)

    chemins_avant = json.loads((SORTIE / "chemins_session.json").read_text(encoding="utf-8"))
    probe = json.loads((SORTIE / "probe_c219_172.json").read_text(encoding="utf-8"))
    coherent = (
        len(npys) == 99
        and proto.get("graine") == 42
        and effectifs == {"train": 69, "validation": 15, "test": 15}
        and len(proto["train"]) == 69
        and len(proto["validation"]) == 15
        and len(proto["test"]) == 15
        and "C219" in proto["train"]
        and entete["shape"][0] >= 173
        and entete["shape"][1:] == [256, 256]
        and ecart_relatif <= 1e-4
        and c219.stat().st_size > 0
    )
    audit = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "racine": str(RACINE),
        "racine_existe": RACINE.is_dir(),
        "cwd": os.getcwd(),
        "espace_libre_octets": {
            "F": shutil.disk_usage("F:\\").free,
            "C": shutil.disk_usage("C:\\").free,
        },
        "caches": {
            "TEMP": os.environ.get("TEMP"),
            "TMP": os.environ.get("TMP"),
            "MPLCONFIGDIR": os.environ.get("MPLCONFIGDIR"),
            "PYTHONPYCACHEPREFIX": os.environ.get("PYTHONPYCACHEPREFIX"),
            "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME"),
        },
        "inventaire": code,
        "prototype": {
            "dossier": str(SORTIE),
            "existe": True,
            "fichiers": prototype,
            "json": json_lisibles,
            "png": "aucun",
            "csv": "aucun",
            "md": "aucun",
        },
        "etapes": {
            "chemins_session": "fichier_lisible_simulation_non_lancee",
            "probe_geometrie": "terminee_chiffres_reels_dans_probe_c219_172.json",
            "config_bruit_json": "absent",
            "fbp_sans_bruit": "non_faite",
            "dose_25": "non_faite",
            "dose_10": "non_faite",
            "figures": "absentes",
            "metriques_csv": "absent",
            "parametres_json": "absent",
            "rapport_md": "absent",
        },
        "partie_a": {
            "npy_count": len(npys),
            "npy_octets": npy_octets,
            "npy_listing_sha256": npy_sha,
            "npy_listing_algorithme": "sha256 des lignes nom|octets|mtime_ns triees par nom",
            "c219_npy": signature(c219),
            "c219_meta": signature(npy_dir / "C219.meta.json"),
            "c219_shape": entete["shape"],
            "c219_descr": entete["descr"],
            "axe0_superieur_ou_egal_173": entete["shape"][0] >= 173,
            "graine": proto.get("graine"),
            "effectifs": effectifs,
            "listes": {
                "train": len(proto["train"]),
                "validation": len(proto["validation"]),
                "test": len(proto["test"]),
            },
            "c219_dans_train": "C219" in proto["train"],
            "splits": splits,
            "figures_count": fig_n,
            "figures_octets": fig_octets,
            "figures_listing_sha256": fig_sha,
            "figures_surveillees": [
                signature(RACINE / "outputs" / "figures" / nom)
                for nom in (
                    "C219_avant_apres.png",
                    "C219_histogramme_hu.png",
                    "cohorte_volumes_normalises.png",
                )
            ],
        },
        "geometrie_index_172": {
            "schema": "lignes_index",
            "espacement_ligne_apres_mm": esp_l,
            "espacement_colonne_apres_mm": esp_c,
            "ecart_absolu_mm": abs(esp_l - esp_c),
            "ecart_relatif": ecart_relatif,
            "position_z_mm": ligne["position_z_mm"],
            "numero_instance": ligne["numero_instance"],
            "sop_uid": ligne["sop_uid"],
            "csv_aligne": True,
            "csv_ligne": "outputs/rapports/index_coupes.csv ligne C219 index_dans_npy=172, espacements 1.40625 et 1.40625, partition train",
        },
        "probe_resume": {
            "forme_volume_lue": probe.get("forme_volume_lue"),
            "x_min": probe.get("x_min"),
            "x_max": probe.get("x_max"),
            "x_moyenne": probe.get("x_moyenne"),
            "coins_8x8": probe.get("coins_8x8"),
            "fraction_hors_cercle_sup_0_02": probe.get("fraction_hors_cercle_sup_0_02"),
            "note": "Sonde geometrique seulement. Pas de PSNR, SSIM, RMSE, ni pourcentage de comptes nuls.",
        },
        "chemins_session_avant": chemins_avant,
        "audit_coherent": coherent,
        "decision": (
            "reprise_simulation_coupe_unique"
            if coherent
            else "arret_audit_incoherent"
        ),
        "note": (
            "Aucun PNG, CSV ou MD de resultat dans le prototype. "
            "config/bruit.json est absent. medrestore/simuler_bruit.py existe et sera reutilise. "
            "chemins_session.json sera reecrit au lancement pour la session reelle ; "
            "son contenu precedent est conserve dans chemins_session_avant. "
            "probe_c219_172.json n'est pas supprime. data/ et outputs/figures ne sont pas modifies."
        ),
    }
    destination = SORTIE / "audit_reprise.json"
    destination.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("AUDIT", destination)
    print("COHERENT", coherent)
    print("NPY", len(npys), npy_sha)
    print("FIG", fig_n, fig_sha)
    print("SHAPE", entete["shape"])
    print("ECART_RELATIF", ecart_relatif)
    print("C_LIBRE", audit["espace_libre_octets"]["C"])
    print("F_LIBRE", audit["espace_libre_octets"]["F"])


if __name__ == "__main__":
    main()
