# -*- coding: utf-8 -*-
"""Génération parallèle de la Partie B, un patient par worker.

Ce fichier ne calcule rien à l'import. Il n'appelle pas ``generer_paires.main``.
L'entrée est ``main``, uniquement sous ``if __name__ == "__main__"``, et elle
s'arrête sans ``--je-confirme-le-parallele``.

Les pixels viennent des mêmes formules exactes que ``generer_paires.py``
(Variante B bit-exacte : ``max |diff float64| == 0.0``). ``generer_paires.py`` n'est pas modifié.

Lancement ultérieur, non effectué par la préparation de ce fichier :

    python F:\\MedRestore_Gen\\medrestore\\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele

Ne pas utiliser ``python -m`` : ``medrestore/__init__.py`` importerait la Partie A.
"""

from __future__ import annotations

import importlib.util
import multiprocessing
import os
import queue
import subprocess
import sys
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
TEMP_FUTUR = RACINE / "temp"
PAIRES = RACINE / "outputs" / "partie_b" / "paires"
JOURNAL = PAIRES / "logs" / "generation_parallele.log"
GENERATEUR = RACINE / "medrestore" / "generer_paires.py"

# Jamais recalculés si les deux volumes finaux passent volume_y_valide.
# S'ils ne passent pas, le worker s'arrête sans écrire.
HUIT = frozenset({"C002", "C027", "C098", "C115", "C180", "C219", "C267", "C224"})

_MODULE = None
_GEOM_RAPIDE: dict | None = None


def initialiser_geometrie_rapide(gp) -> dict:
    """Précalcule une fois par worker la géométrie exacte Radon/iRadon (256x256, 360 angles, circle=False)."""
    global _GEOM_RAPIDE
    if _GEOM_RAPIDE is not None:
        return _GEOM_RAPIDE
    if gp.np is None:
        raise SystemExit("STOP géométrie rapide demandée avant l'import scientifique")
    from scipy.fft import fft as _fft, ifft as _ifft
    from skimage.transform._warps_cy import _warp_fast
    from skimage.transform.radon_transform import _get_fourier_filter

    np = gp.np
    theta = gp.theta_radon()
    angles_rad = np.deg2rad(theta)
    center = 181
    out_shape = np.array([363, 363], dtype=np.intp)
    matrices = []
    for ang in angles_rad:
        ca, sa = np.cos(ang), np.sin(ang)
        matrices.append(
            np.array(
                [
                    [ca, sa, -center * (ca + sa - 1)],
                    [-sa, ca, -center * (ca - sa - 1)],
                    [0.0, 0.0, 1.0],
                ],
                dtype=np.float64,
            )
        )
    xpr, ypr = np.mgrid[:256, :256] - 128
    x_grid = np.arange(363) - 181
    fourier_filter = _get_fourier_filter(1024, "ramp")
    _GEOM_RAPIDE = {
        "fft": _fft,
        "ifft": _ifft,
        "warp_fast_f64": _warp_fast["float64_t"],
        "out_shape": out_shape,
        "matrices": tuple(matrices),
        "angles_rad": angles_rad,
        "pad_radon": np.zeros((363, 363), dtype=np.float64),
        "fft_buf": np.zeros((1024, 360), dtype=np.float64),
        "rad_filt": np.empty((3, 360, 363), dtype=np.float64),
        "fourier_filter": fourier_filter,
        "xpr": xpr,
        "ypr": ypr,
        "x_grid": x_grid,
    }
    return _GEOM_RAPIDE


def _lire_coupe_flux(gp, fichier_x, meta: dict, index: int):
    """Même lecture et mêmes contrôles que gp.lire_une_coupe, sur descripteur déjà ouvert."""
    np = gp.np
    if np is None:
        raise SystemExit("STOP lecture pixel avant l'import scientifique")
    entete = meta["entete"]
    n = entete["shape"][0]
    if not 0 <= int(index) < n:
        raise SystemExit(f"STOP index {index} hors volume {meta['patient_id']} (N={n})")
    decalage = entete["decalage"] + int(index) * gp.OCTETS_COUPE
    if fichier_x.tell() != decalage:
        fichier_x.seek(decalage)
    brut = fichier_x.read(gp.OCTETS_COUPE)
    if len(brut) != gp.OCTETS_COUPE:
        raise SystemExit(f"STOP coupe tronquée {meta['patient_id']} index {index}")
    coupe = np.frombuffer(brut, dtype="<f4").copy().reshape(256, 256)
    if coupe.dtype != np.float32 or coupe.shape != (256, 256):
        raise SystemExit(f"STOP coupe lue inattendue {meta['patient_id']} index {index}")
    if not np.isfinite(coupe).all():
        raise SystemExit(f"STOP NaN ou Inf dans x, {meta['patient_id']} index {index}")
    if float(coupe.min()) < 0.0 or float(coupe.max()) > 1.0:
        raise SystemExit(
            f"STOP x hors [0, 1] pour {meta['patient_id']} index {index} : "
            f"min {float(coupe.min())}, max {float(coupe.max())}"
        )
    return coupe


def simuler_coupe_rapide(gp, image_f32, pas_cm, patient_id: str, index: int) -> dict:
    """Variante B bit-exacte (0.0 diff float64 et float32 avec gp.simuler_coupe).

    Conserve 100 % des formules, graines SeedSequence, filtres et garde-fous de
    gp.simuler_coupe ; factorise uniquement la géométrie constante des 360 angles
    et omet les 3 appels gp.metriques() dont le retour n'est pas utilisé ici.
    """
    np = gp.np
    if (
        np is None
        or gp.CIRCLE is not False
        or tuple(gp.DOSES) != ((25, 6750), (10, 2700))
        or not isinstance(pas_cm, (int, float, np.floating))
        or not np.isfinite(pas_cm)
        or float(pas_cm) <= 0.0
    ):
        return gp.simuler_coupe(image_f32, pas_cm, patient_id, index)

    image = np.asarray(image_f32, dtype=np.float64)
    if (
        image.ndim != 2
        or image.shape != (256, 256)
        or not np.isfinite(image).all()
        or float(np.min(image)) < -1e100
        or float(np.max(image)) > 1e100
    ):
        return gp.simuler_coupe(image_f32, pas_cm, patient_id, index)

    geom = _GEOM_RAPIDE if _GEOM_RAPIDE is not None else initialiser_geometrie_rapide(gp)
    _hu, _mu, integrale = gp.vers_integrale(image, pas_cm)

    pad_radon = geom["pad_radon"]
    pad_radon.fill(0.0)
    pad_radon[53:309, 53:309] = integrale
    sinogramme = np.empty((363, 360), dtype=np.float64)
    wf = geom["warp_fast_f64"]
    out_shape = geom["out_shape"]
    for i, mat in enumerate(geom["matrices"]):
        sinogramme[:, i] = wf(
            pad_radon, mat, output_shape=out_shape, order=1, mode="constant", cval=0.0
        ).sum(0)

    if not np.isfinite(sinogramme).all() or float(np.min(sinogramme)) < -30.0:
        return gp.simuler_coupe(image_f32, pas_cm, patient_id, index)

    proj25, bruit25 = gp.simuler_poisson(sinogramme, patient_id, index, 25)
    proj10, bruit10 = gp.simuler_poisson(sinogramme, patient_id, index, 10)

    fft_buf = geom["fft_buf"]
    rad_filt = geom["rad_filt"]
    fourier_filter = geom["fourier_filter"]
    _fft = geom["fft"]
    _ifft = geom["ifft"]
    for k, sino in enumerate((sinogramme, proj25, proj10)):
        fft_buf[:363, :] = sino
        fft_buf[363:, :] = 0.0
        proj_fft = _fft(fft_buf, axis=0) * fourier_filter
        rad_filt[k] = np.real(_ifft(proj_fft, axis=0)[:363, :]).T

    rec_sb = np.zeros((256, 256), dtype=np.float64)
    rec_25 = np.zeros((256, 256), dtype=np.float64)
    rec_10 = np.zeros((256, 256), dtype=np.float64)
    xpr = geom["xpr"]
    ypr = geom["ypr"]
    x_grid = geom["x_grid"]
    rf_sb = rad_filt[0]
    rf_25 = rad_filt[1]
    rf_10 = rad_filt[2]
    for i, ang in enumerate(geom["angles_rad"]):
        t = ypr * np.cos(ang) - xpr * np.sin(ang)
        rec_sb += np.interp(t, x_grid, rf_sb[i], left=0, right=0)
        rec_25 += np.interp(t, x_grid, rf_25[i], left=0, right=0)
        rec_10 += np.interp(t, x_grid, rf_10[i], left=0, right=0)

    f_hat = (rec_sb * np.pi) / (2 * 360)
    if not np.isfinite(f_hat).all():
        raise SystemExit(f"STOP FBP sans bruit non finie {patient_id} index {index}")
    retour = gp.integrale_vers_image(f_hat, pas_cm)
    correlation = gp.correlation_centree(image, retour["image"])
    ecart_absolu = float(np.mean(np.abs(retour["image"] - image)))
    problemes = gp.controler_sans_bruit(retour["image"], correlation, ecart_absolu, retour["hu"])
    if problemes:
        raise SystemExit(
            "STOP avant le bruit, "
            f"{patient_id} index {index} : " + " | ".join(problemes)
        )

    doses = {}
    for dose_code, rec_d, bruit_d in ((25, rec_25, bruit25), (10, rec_10, bruit10)):
        f_dose = (rec_d * np.pi) / (2 * 360)
        if not np.isfinite(f_dose).all():
            raise SystemExit(f"STOP FBP dose {dose_code} non finie {patient_id} index {index}")
        retour_dose = gp.integrale_vers_image(f_dose, pas_cm)
        mse = float(np.mean((retour_dose["image"] - image) ** 2))
        if not np.isfinite(mse) or mse <= 0.0:
            raise SystemExit(f"STOP métriques non finies {patient_id} index {index} dose {dose_code}")
        doses[int(dose_code)] = {
            "image": retour_dose["image"],
            "bruit": bruit_d,
            "fraction_hors_01_avant_clip": retour_dose["fraction_hors_01_avant_clip"],
        }
    return {
        "sans_bruit": retour["image"],
        "doses": doses,
    }


def _garde_generateur_ok(chemin: Path) -> None:
    """Refuse l'import si le générateur exécuterait main au chargement."""
    lignes = chemin.read_text(encoding="utf-8").splitlines()
    a_garde = False
    for ligne in lignes:
        if ligne.startswith('if __name__ == "__main__":'):
            a_garde = True
            continue
        if ligne.strip() == "main()" and not a_garde:
            raise SystemExit("STOP main() est appelé hors du garde __main__ de generer_paires.py")
    if not a_garde:
        raise SystemExit("STOP generer_paires.py n'a pas de garde __main__, import refusé")


def importer_generateur():
    """Charge generer_paires.py par chemin, sans passer par le paquet ni par main."""
    global _MODULE
    if _MODULE is not None:
        return _MODULE
    if not GENERATEUR.is_file():
        raise SystemExit(f"STOP générateur absent : {GENERATEUR}")
    _garde_generateur_ok(GENERATEUR)
    spec = importlib.util.spec_from_file_location("_generer_paires_via_parallele", GENERATEUR)
    if spec is None or spec.loader is None:
        raise SystemExit("STOP import de generer_paires.py impossible")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    _MODULE = module
    return module


def verifier_contrat(gp) -> None:
    """Constantes importées. Aucun radon, aucun tirage Poisson."""
    if gp.CIRCLE is not False:
        raise SystemExit("STOP circle importé n'est pas False")
    if int(gp.N0_REFERENCE) != 27000:
        raise SystemExit("STOP N0_REFERENCE importé n'est pas 27000")
    if tuple(gp.DOSES) != ((25, 6750), (10, 2700)):
        raise SystemExit("STOP doses importées différentes de (25, 6750) et (10, 2700)")
    if int(gp.COUPES_ATTENDUES) != 32073:
        raise SystemExit("STOP le nombre de coupes importé n'est pas 32073")
    if gp.graine_liste("C219", 172, 25) != [42, 219, 172, 25]:
        raise SystemExit("STOP graine_liste ne suit pas [42, patient, index, dose]")
    if gp.graine_liste("C050", 0, 10) != [42, 50, 0, 10]:
        raise SystemExit("STOP graine_liste ne suit pas [42, patient, index, dose]")


def poser_environnement_futur() -> None:
    """Caches sur F: pour ce processus seulement. Appelé par main ou un worker."""
    logs_tmp = RACINE / "outputs" / "logs" / "tmp"
    cache = RACINE / "outputs" / "logs" / "cache"
    TEMP_FUTUR.mkdir(parents=True, exist_ok=True)
    logs_tmp.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "pip").mkdir(parents=True, exist_ok=True)
    (cache / "huggingface").mkdir(parents=True, exist_ok=True)
    os.chdir(RACINE)
    os.environ["TEMP"] = str(TEMP_FUTUR)
    os.environ["TMP"] = str(TEMP_FUTUR)
    os.environ["TMPDIR"] = str(TEMP_FUTUR)
    os.environ["MPLCONFIGDIR"] = str(logs_tmp)
    os.environ["PYTHONPYCACHEPREFIX"] = str(cache)
    os.environ["XDG_CACHE_HOME"] = str(cache)
    os.environ["PIP_CACHE_DIR"] = str(cache / "pip")
    os.environ["HF_HOME"] = str(cache / "huggingface")
    os.environ["MPLBACKEND"] = "Agg"
    attendus = {
        "TEMP": TEMP_FUTUR,
        "TMP": TEMP_FUTUR,
        "TMPDIR": TEMP_FUTUR,
        "MPLCONFIGDIR": logs_tmp,
        "PYTHONPYCACHEPREFIX": cache,
        "XDG_CACHE_HOME": cache,
        "PIP_CACHE_DIR": cache / "pip",
        "HF_HOME": cache / "huggingface",
    }
    for nom, chemin in attendus.items():
        valeur = os.environ.get(nom)
        if not valeur or Path(valeur).resolve() != chemin.resolve() or Path(valeur).drive.upper() != "F:":
            raise SystemExit(f"STOP {nom} inattendu : {valeur}")
    if os.environ.get("MPLBACKEND") != "Agg":
        raise SystemExit(f"STOP MPLBACKEND inattendu : {os.environ.get('MPLBACKEND')}")
    if Path.cwd().resolve() != RACINE.resolve():
        raise SystemExit(f"STOP cwd inattendu : {Path.cwd()}")


def journal_append(message: str) -> None:
    """Ajout sous verrou, fichier distinct du journal mono, sur F:."""
    import msvcrt

    dossier = JOURNAL.parent
    dossier.mkdir(parents=True, exist_ok=True)
    if JOURNAL.drive.upper() != "F:":
        raise SystemExit(f"STOP journal hors de F: : {JOURNAL}")
    verrou = JOURNAL.with_name("generation_parallele.log.lock")
    fd = os.open(str(verrou), os.O_CREAT | os.O_RDWR)
    try:
        if os.fstat(fd).st_size < 1:
            os.write(fd, b"\0")
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        try:
            from datetime import datetime, timezone

            ligne = f"{datetime.now(timezone.utc).isoformat()} {message}\n"
            with JOURNAL.open("a", encoding="utf-8", newline="\n") as fichier:
                fichier.write(ligne)
                fichier.flush()
                os.fsync(fichier.fileno())
            print(message, flush=True)
        finally:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)


def _pid_vivant(pid: int) -> bool:
    """Vrai si le PID existe encore. Ne le termine pas."""
    if pid <= 0:
        return False
    import ctypes

    accès = 0x1000
    handle = ctypes.windll.kernel32.OpenProcess(accès, False, int(pid))
    if not handle:
        return False
    code = ctypes.c_ulong()
    ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(handle)
    if not ok:
        return False
    return int(code.value) == 259


def _verrou_perime(chemin: Path) -> bool:
    """Un verrou dont le PID est mort peut être retiré. Un PID vivant bloque."""
    try:
        texte = chemin.read_text(encoding="ascii").strip().splitlines()
    except OSError:
        return False
    if not texte or not texte[0].isdigit():
        return False
    return not _pid_vivant(int(texte[0]))


def prendre_verrou(gp, patient_id: str):
    """Création atomique. Deux writers sur le même patient s'arrêtent."""
    dossier = gp.exiger_sortie(gp.PAIRES / "verrous", "complet")
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"{patient_id}.lock"
    for essai in (1, 2):
        try:
            fd = os.open(str(chemin), os.O_CREAT | os.O_EXCL | os.O_RDWR)
        except FileExistsError:
            if essai == 2 or not _verrou_perime(chemin):
                raise SystemExit(f"STOP verrou déjà tenu, aucune écriture : {patient_id}")
            try:
                chemin.unlink()
            except OSError as erreur:
                raise SystemExit(f"STOP verrou illisible : {patient_id} ({erreur})") from erreur
            continue
        os.write(fd, f"{os.getpid()}\n".encode("ascii"))
        return fd, chemin
    raise SystemExit(f"STOP verrou impossible : {patient_id}")


def relacher_verrou(fd, chemin) -> None:
    if fd is not None:
        try:
            os.close(fd)
        except OSError:
            pass
    if chemin is not None:
        try:
            Path(chemin).unlink()
        except OSError:
            pass


def lister_python() -> list[tuple[int, str]]:
    commande = (
        "Get-CimInstance Win32_Process | "
        "Where-Object { $_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe' } | "
        "ForEach-Object { '{0}`t{1}' -f $_.ProcessId, $_.CommandLine }"
    )
    créé = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", commande],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        creationflags=0x08000000,
    )
    if créé.returncode != 0:
        détail = (créé.stderr or créé.stdout or "").strip()
        raise SystemExit(f"STOP vérification des processus impossible, parallèle non lancé : {détail}")
    trouvés = []
    for brut in créé.stdout.splitlines():
        if not brut.strip():
            continue
        pid_txt, sep, cmd = brut.partition("\t")
        if sep and pid_txt.strip().isdigit():
            trouvés.append((int(pid_txt.strip()), cmd))
    return trouvés


def refuser_si_deja_lance() -> None:
    """Ne démarre pas si generer_paires.py, ou un autre parallèle, tourne déjà."""
    moi = os.getpid()
    for pid, cmd in lister_python():
        if pid == moi or not cmd:
            continue
        texte = cmd.replace("/", "\\")
        if "generer_paires_parallele.py" in texte:
            raise SystemExit(f"STOP generer_paires_parallele.py tourne déjà, PID {pid}")
        if "generer_paires.py" in texte:
            raise SystemExit(
                f"STOP generer_paires.py tourne déjà, PID {pid}. "
                "Le parallèle ne démarre pas, pour ne pas doubler ce processus."
            )


def analyser(argv: list[str]) -> tuple[int, list[str]]:
    workers = 2
    confirme = False
    exclus: list[str] = []
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--je-confirme-le-parallele":
            if confirme:
                raise SystemExit("STOP argument répété")
            confirme = True
            index += 1
            continue
        if arg == "--workers":
            if index + 1 >= len(argv) or not argv[index + 1].isdigit():
                raise SystemExit("STOP --workers exige un entier")
            workers = int(argv[index + 1])
            index += 2
            continue
        if arg == "--exclure":
            if index + 1 >= len(argv):
                raise SystemExit("STOP --exclure exige une liste de patients, ex. C158 ou C158,C200")
            for brut in argv[index + 1].split(","):
                patient = brut.strip()
                if len(patient) != 4 or patient[0] != "C" or not patient[1:].isdigit():
                    raise SystemExit(f"STOP patient à exclure illisible : {brut!r}")
                if patient in HUIT:
                    raise SystemExit(f"STOP un patient protégé ne s'exclut pas : {patient}")
                if patient not in exclus:
                    exclus.append(patient)
            index += 2
            continue
        raise SystemExit(f"STOP argument refusé : {arg}")
    if not confirme:
        raise SystemExit(
            "STOP parallèle refusé sans --je-confirme-le-parallele. "
            "Aucun worker, aucun radon."
        )
    if workers not in (1, 2):
        raise SystemExit(
            "STOP --workers doit valoir 1 ou 2. "
            "4 workers sont refusés : la RAM ne les tient pas."
        )
    return workers, exclus


def chemins_doses(gp, patient_id: str) -> dict:
    return {dose: gp.chemin_y_complet(patient_id, dose) for dose, _n0 in gp.DOSES}


def volumes_finaux_valides(gp, patient_id: str, n: int) -> bool:
    """Les deux .npy finaux seulement. Un .part n'est jamais un volume fini."""
    for dose, _n0 in gp.DOSES:
        chemin = gp.chemin_y_complet(patient_id, dose)
        if not chemin.name.endswith(".npy") or chemin.name.endswith(".part"):
            return False
        if not gp.volume_y_valide(chemin, n):
            return False
    return True


def _meta_patient(gp, patient_id: str, affectation: dict):
    meta = gp.verifier_association(gp.lire_meta(patient_id), affectation)
    gp.verifier_npy(meta)
    return meta


def calculer_un_patient(gp, patient_id: str, affectation: dict) -> dict:
    """Un patient, mêmes appels que le générateur mono, sans les fichiers globaux."""
    meta = _meta_patient(gp, patient_id, affectation)
    n = meta["n"]
    chemins = {dose: gp.exiger_sortie(gp.chemin_y_complet(patient_id, dose), "complet") for dose, _n0 in gp.DOSES}
    fd, chemin_verrou = prendre_verrou(gp, patient_id)
    try:
        journal_append(f"PATIENT_DEBUT {patient_id} N={n} pid={os.getpid()}")
        if patient_id in HUIT:
            if not volumes_finaux_valides(gp, patient_id, n):
                journal_append(f"STOP_PROTEGE {patient_id} volume final non valide, aucune écriture")
                return {
                    "ok": False,
                    "patient_id": patient_id,
                    "action": "erreur",
                    "erreur": "patient protégé sans deux volumes valides",
                }
            journal_append(f"PATIENT_REPRISE {patient_id} protégé, volumes valides, non recalculé")
            return {"ok": True, "patient_id": patient_id, "action": "skip", "n": n}
        if volumes_finaux_valides(gp, patient_id, n):
            journal_append(f"PATIENT_REPRISE {patient_id} volumes valides, non recalculés")
            return {"ok": True, "patient_id": patient_id, "action": "skip", "n": n}
        manquantes = [dose for dose, _n0 in gp.DOSES if not gp.volume_y_valide(chemins[dose], n)]
        for dose in manquantes:
            part = chemins[dose].with_name(chemins[dose].name + ".part")
            if part.exists():
                journal_append(
                    f"PART_NON_FINI {part.name} octets={part.stat().st_size} "
                    "recalcul integral, un .part n'est pas un volume fini"
                )
        octets = sum(n * gp.OCTETS_COUPE + 4096 for _dose in manquantes)
        libre = gp.disque_libre("F:\\")
        if libre - octets < gp.SEUIL_F_OCTETS:
            return {
                "ok": False,
                "patient_id": patient_id,
                "action": "erreur",
                "erreur": f"F: passerait sous 10 Go : libre {libre}, ecriture {octets}",
            }
        journal_append(f"PATIENT_ECRITURE {patient_id} doses={manquantes} octets={octets} F_LIBRE={libre}")
        parties = {}
        remplaces = set()
        try:
            for dose in manquantes:
                part = chemins[dose].with_name(chemins[dose].name + ".part")
                if part.exists():
                    journal_append(f"PART_ORPHELIN_SUPPRIME {part}")
                    part.unlink()
                part.parent.mkdir(parents=True, exist_ok=True)
                parties[dose] = gp.np.lib.format.open_memmap(
                    part, mode="w+", dtype=gp.np.float32, shape=(n, 256, 256)
                )
            with meta["chemin_npy"].open("rb") as fichier_x:
                for index in range(n):
                    coupe = _lire_coupe_flux(gp, fichier_x, meta, index)
                    produit = simuler_coupe_rapide(
                        gp, coupe, meta["pas_par_index"][index]["pas_cm"], patient_id, index
                    )
                    for dose in manquantes:
                        parties[dose][index] = gp.en_float32(produit["doses"][dose]["image"])
                    del coupe, produit
            for dose in list(manquantes):
                gp.fermer_memmap(parties.pop(dose))
                part = chemins[dose].with_name(chemins[dose].name + ".part")
                os.replace(part, chemins[dose])
                remplaces.add(dose)
                if not gp.volume_y_valide(chemins[dose], n):
                    raise SystemExit(f"STOP volume écrit invalide : {chemins[dose]}")
        except BaseException:
            for tableau in list(parties.values()):
                try:
                    gp.fermer_memmap(tableau)
                except Exception:
                    pass
            parties.clear()
            for dose in manquantes:
                if dose in remplaces:
                    continue
                part = chemins[dose].with_name(chemins[dose].name + ".part")
                if part.exists() and not gp.npy_volume_valide(chemins[dose], n):
                    try:
                        part.unlink()
                    except OSError:
                        pass
            raise
        journal_append(f"PATIENT_FIN {patient_id} N={n}")
        return {"ok": True, "patient_id": patient_id, "action": "ecrit", "n": n}
    finally:
        relacher_verrou(fd, chemin_verrou)


def _boucle_worker(entree, sortie) -> None:
    """Un processus : environnement F:, import, puis un patient à la fois."""
    try:
        poser_environnement_futur()
        gp = importer_generateur()
        verifier_contrat(gp)
        gp.importer_scientifique()
        theta = gp.theta_radon()
        if tuple(theta.shape) != (360,) or float(theta[0]) != 0.0:
            raise SystemExit("STOP grille d'angles importée incorrecte")
        initialiser_geometrie_rapide(gp)
        affectation = gp.charger_splits()
        while True:
            patient_id = entree.get()
            if patient_id is None:
                return
            try:
                sortie.put(calculer_un_patient(gp, patient_id, affectation))
            except BaseException as erreur:
                sortie.put(
                    {
                        "ok": False,
                        "patient_id": patient_id,
                        "action": "erreur",
                        "erreur": f"{type(erreur).__name__}: {erreur}",
                    }
                )
    except BaseException as erreur:
        sortie.put({"ok": False, "patient_id": "", "action": "erreur", "erreur": f"worker: {erreur}"})


def charger_cohorte(gp) -> list[dict]:
    affectation = gp.charger_splits()
    ordre = []
    for nom in ("train", "validation", "test"):
        for brut in (gp.SPLITS / f"{nom}.txt").read_text(encoding="utf-8-sig").splitlines():
            patient = brut.strip()
            if patient:
                ordre.append(patient)
    if len(ordre) != 99 or len(set(ordre)) != 99:
        raise SystemExit("STOP le parallèle n'a pas 99 patients distincts")
    if not HUIT <= set(ordre):
        raise SystemExit("STOP un patient protégé est absent des splits")
    metas = []
    for patient in ordre:
        meta = gp.verifier_association(gp.lire_meta(patient), affectation)
        gp.verifier_npy(meta)
        metas.append(meta)
    total = sum(meta["n"] for meta in metas)
    if total != gp.COUPES_ATTENDUES:
        raise SystemExit(f"STOP {total} coupes, {gp.COUPES_ATTENDUES} attendues")
    return metas


def estimer_reste_entetes(gp, metas) -> int:
    """Place disque d'après les en-têtes des .npy finaux. Un .part ne compte pas comme fait."""
    reste = 0
    for meta in metas:
        for dose, _n0 in gp.DOSES:
            chemin = gp.chemin_y_complet(meta["patient_id"], dose)
            if not gp.npy_volume_valide(chemin, meta["n"]):
                reste += meta["n"] * gp.OCTETS_COUPE + 4096
    return reste


def entetes_finaux_ok(gp, meta) -> bool:
    return all(
        gp.npy_volume_valide(gp.chemin_y_complet(meta["patient_id"], dose), meta["n"])
        for dose, _n0 in gp.DOSES
    )


# Patients jamais comptés terminés : ni état patient, ni bilan, ni index.
EXCLUS_EN_ATTENTE: dict[str, str] = {}
ECHECS: dict[str, str] = {}


def annoter_etat_non_termines(gp) -> None:
    """Le parent ajoute à etat_generation.json les patients exclus ou en échec."""
    chemin = gp.PAIRES / "etat_generation.json"
    etat = gp.json.loads(chemin.read_text(encoding="utf-8"))
    etat["patients_exclus_en_attente"] = {
        pid: {"statut": "EXCLU_EN_ATTENTE", "motif": motif} for pid, motif in EXCLUS_EN_ATTENTE.items()
    }
    etat["patients_en_echec"] = {pid: {"statut": "ECHEC", "erreur": err} for pid, err in ECHECS.items()}
    gp.ecrire_texte_atomique(chemin, gp.json.dumps(etat, ensure_ascii=False, indent=2) + "\n", "complet")


def enregistrer_parent(gp, metas, finis: set[str], msg: dict) -> None:
    """Seul le parent écrit l'état global, le bilan et l'index."""
    patient_id = msg["patient_id"]
    par_id = {meta["patient_id"]: meta for meta in metas}
    meta = par_id[patient_id]
    if patient_id in EXCLUS_EN_ATTENTE or patient_id in ECHECS:
        raise SystemExit(f"STOP le parent refuse d'enregistrer {patient_id} : exclu ou en échec")
    if not entetes_finaux_ok(gp, meta):
        raise SystemExit(f"STOP le parent refuse d'enregistrer {patient_id} : en-tête final absent")
    finis.add(patient_id)
    liste = [item["patient_id"] for item in metas if item["patient_id"] in finis]
    gp.ecrire_etat_patient(meta, chemins_doses(gp, patient_id), deja=(msg["action"] == "skip"))
    gp.enregistrer_index_complet(meta)
    statut = "termine" if len(liste) == 99 else "en_cours"
    gp.ecrire_suivi_generation(metas, liste, statut, patient_id)
    annoter_etat_non_termines(gp)
    journal_append(f"PARENT_OK {patient_id} {msg['action']} {len(liste)}/99")


def echec_patient_isolable(msg: dict) -> bool:
    """Un patient précis a échoué, son worker vit encore. L'espace disque reste fatal."""
    return bool(msg.get("patient_id")) and "passerait sous 10 Go" not in str(msg.get("erreur", ""))


def conduire(gp, metas, workers: int, entree, sortie, procs, patient_ids: list[str], finis: set[str], ecrire: bool):
    restants = list(patient_ids)
    en_vol = 0
    erreur = None
    while restants and en_vol < workers:
        entree.put(restants.pop(0))
        en_vol += 1
    while en_vol:
        try:
            msg = sortie.get(timeout=30)
        except queue.Empty:
            vivants = sum(1 for proc in procs if proc.is_alive())
            if vivants < en_vol and sortie.empty():
                erreur = {
                    "ok": False,
                    "patient_id": "",
                    "erreur": "un worker s'est arrêté pendant un patient",
                }
                journal_append(f"PARENT_ERREUR {erreur['erreur']}")
                break
            continue
        en_vol -= 1
        if not msg.get("ok") and ecrire and echec_patient_isolable(msg):
            ECHECS[msg["patient_id"]] = str(msg.get("erreur", ""))
            journal_append(f"PATIENT_ECHEC {msg['patient_id']} non terminé, non compté : {msg.get('erreur', '')}")
            annoter_etat_non_termines(gp)
        elif not msg.get("ok"):
            erreur = msg
            journal_append(f"PARENT_ERREUR {msg.get('patient_id', '')} {msg.get('erreur', '')}")
        elif ecrire:
            enregistrer_parent(gp, metas, finis, msg)
        else:
            if msg.get("action") != "skip" or msg.get("patient_id") not in HUIT:
                erreur = {"ok": False, "patient_id": msg.get("patient_id"), "erreur": "protégé inattendu"}
            else:
                finis.add(msg["patient_id"])
        if erreur is None and restants:
            entree.put(restants.pop(0))
            en_vol += 1
    return erreur


def arreter_workers(entree, procs) -> None:
    for _proc in procs:
        try:
            entree.put(None)
        except Exception:
            pass
    for proc in procs:
        proc.join()


def main(argv=None) -> None:
    if argv is None:
        argv = sys.argv[1:]
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    workers, exclus = analyser(list(argv))
    refuser_si_deja_lance()
    poser_environnement_futur()
    gp = importer_generateur()
    verifier_contrat(gp)
    metas = charger_cohorte(gp)
    connus = {meta["patient_id"] for meta in metas}
    for patient_id in exclus:
        if patient_id not in connus:
            raise SystemExit(f"STOP patient à exclure absent de la cohorte : {patient_id}")
        if entetes_finaux_ok(gp, next(m for m in metas if m["patient_id"] == patient_id)):
            raise SystemExit(f"STOP {patient_id} a déjà deux volumes finaux, exclusion refusée")
    reste = estimer_reste_entetes(gp, metas)
    libre = gp.disque_libre("F:\\")
    if libre - reste < gp.SEUIL_F_OCTETS:
        raise SystemExit(f"STOP F: passerait sous 10 Go : libre {libre}, reste {reste}")
    journal_append(f"PARALLELE_DEBUT workers={workers} reste_octets={reste} F_LIBRE={libre}")
    ctx = multiprocessing.get_context("spawn")
    entree = ctx.Queue()
    sortie = ctx.Queue()
    procs = [ctx.Process(target=_boucle_worker, args=(entree, sortie)) for _i in range(workers)]
    for proc in procs:
        proc.daemon = False
        proc.start()
    finis: set[str] = set()
    try:
        proteges = [meta["patient_id"] for meta in metas if meta["patient_id"] in HUIT]
        erreur = conduire(gp, metas, workers, entree, sortie, procs, proteges, finis, ecrire=False)
        if erreur is not None or finis != set(proteges):
            raise SystemExit(f"STOP reprise des patients protégés interrompue : {erreur}")
        for patient_id in proteges:
            meta = next(item for item in metas if item["patient_id"] == patient_id)
            if not entetes_finaux_ok(gp, meta):
                raise SystemExit(f"STOP en-tête final absent pour {patient_id}")
            gp.ecrire_etat_patient(meta, chemins_doses(gp, patient_id), deja=True)
            gp.enregistrer_index_complet(meta)
        liste = [meta["patient_id"] for meta in metas if meta["patient_id"] in finis]
        gp.ecrire_suivi_generation(metas, liste, "en_cours", liste[-1])
        for patient_id in exclus:
            EXCLUS_EN_ATTENTE[patient_id] = "exclu par --exclure, en attente de décision scientifique"
            journal_append(f"EXCLU_EN_ATTENTE {patient_id} non lancé, non terminé, non compté")
        annoter_etat_non_termines(gp)
        journal_append(f"PARENT_PROTEGES {len(liste)} volumes confirmés, non recalculés")
        suite = [
            meta["patient_id"]
            for meta in metas
            if meta["patient_id"] not in HUIT and meta["patient_id"] not in EXCLUS_EN_ATTENTE
        ]
        erreur = conduire(gp, metas, workers, entree, sortie, procs, suite, finis, ecrire=True)
        if erreur is not None:
            raise SystemExit(f"STOP patient en échec : {erreur}")
        if len(finis) != 99:
            liste = [meta["patient_id"] for meta in metas if meta["patient_id"] in finis]
            gp.ecrire_suivi_generation(metas, liste, "incomplet_en_attente", liste[-1])
            annoter_etat_non_termines(gp)
            journal_append(
                f"PARALLELE_FIN_INCOMPLET {len(finis)}/99 "
                f"exclus={sorted(EXCLUS_EN_ATTENTE)} echecs={sorted(ECHECS)}"
            )
            raise SystemExit(f"STOP cohorte incomplète : {len(finis)} patients")
        journal_append("PARALLELE_OK")
    finally:
        arreter_workers(entree, procs)


if __name__ == "__main__":
    main()
