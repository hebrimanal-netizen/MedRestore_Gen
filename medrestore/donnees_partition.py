# -*- coding: utf-8 -*-
"""Données et partition pour MedRestore Gen (fiche 04, partie A).

Ce module charge des coupes CT réelles, les convertit en unités Hounsfield,
applique une fenêtre fixe, normalise, redimensionne, puis fige une partition
par patient. Il s'arrête avant toute simulation de bruit, toute paire
bruitée/référence, tout U-Net et toute diffusion (DDPM).

Formules, appliquées seulement aux voxels lus dans un DICOM :

    HU = valeur_stockée × RescaleSlope + RescaleIntercept
    HU_fenêtré = min(max(HU, -1000), 1000)
    x = (HU_fenêtré + 1000) / 2000

x vaut 0 à -1000 HU, 0,5 pour l'eau (0 HU) et 1 à +1000 HU.
La fenêtre est fixe : elle n'utilise pas le minimum ni le maximum de la coupe.
RescaleSlope et RescaleIntercept sont lus dans le fichier. S'ils manquent,
la coupe est refusée : l'intercept -1024 n'est jamais inventé.

Stockage imposé, sur le disque F: uniquement :

    data/raw          DICOM originaux (les ZIP ne restent qu'en cas d'échec)
    data/processed    volumes float32 (N, 256, 256) dans [0, 1]
    data/splits       train.txt, validation.txt, test.txt, protocole.json
    outputs/figures   planches avant/après
    outputs/logs      journal
    outputs/checkpoints   NOTE.txt, aucun poids
    outputs/rapports  rapport_verification.json et bilan_partie_a.md
"""

from __future__ import annotations  # Annotations de type non évaluées à l'import.

import argparse  # Lecture des arguments sans modifier le source à chaque essai.
import csv  # Tableaux de métadonnées ouvrables dans un tableur.
import hashlib  # Empreinte SHA-256 des archives et des volumes.
import json  # Réponses de l'API NBIA et rapport de vérification.
import random  # Générateur random.Random, exigé pour le gel reproductible.
import shutil  # Espace disque et suppression d'un ZIP déjà contrôlé.
import sys  # Console Windows et code de retour.
import time  # Durées et pauses entre deux tentatives réseau.
import traceback  # Trace conservée dans le journal si une série échoue.
import urllib.error  # Distinction d'une coupure réseau.
import urllib.parse  # Construction des URL sans coller les paramètres à la main.
import urllib.request  # Téléchargement du catalogue et des ZIP TCIA.
import zipfile  # Contrôle CRC puis extraction.
from collections import Counter  # Comptages du catalogue réellement reçu.
from datetime import datetime, timezone  # Horodatage universel du rapport.
from pathlib import Path  # Chemins identiques quel que soit le séparateur.

import matplotlib  # Figures avant/après, sans affichage interactif.

matplotlib.use("Agg")  # Backend fichier : les PNG s'écrivent sans fenêtre graphique.
import matplotlib.pyplot as plt  # Planches et histogrammes HU.
import numpy as np  # Fenêtrage, normalisation et volumes.
import PIL  # Version de Pillow enregistrée dans le rapport.
import pydicom  # Lecture DICOM stricte.
from PIL import Image  # Redimensionnement bilinéaire 256 × 256.

try:  # pydicom 3 expose la conversion HU dans pydicom.pixels.
    from pydicom.pixels import apply_modality_lut  # RescaleSlope et RescaleIntercept selon la norme.
except ImportError:  # Versions plus anciennes : même fonction, autre module.
    from pydicom.pixel_data_handlers.util import apply_modality_lut  # Secours, même rôle.

# Adresse officielle de l'API publique. Elle ne délivre pas les images restreintes de la tête.
URL_API = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
COLLECTION_LDCT = "LDCT-and-Projection-data"  # Nom exact de la collection dans NBIA.
COLLECTION_LIDC = "LIDC-IDRI"  # Repli public, utilisé seulement si le thorax LDCT est inaccessible.
DESCRIPTION_DOSE_PLEINE = "Full Dose Images"  # Reconstruction pleine dose. Projections et faible dose exclues.
BORNE_HU_MIN = -1000.0  # Borne basse de la fenêtre fixe, en unités Hounsfield.
BORNE_HU_MAX = 1000.0  # Borne haute de la fenêtre fixe, en unités Hounsfield.
TAILLE_IMAGE = 256  # Côté de la coupe enregistrée, en pixels.
GRAINE_PARTITION = 42  # Graine imposée. Un autre tirage n'est pas lancé si le protocole existe déjà.
PART_TRAIN = 0.70  # Proportion visée des patients d'entraînement.
PART_VALIDATION = 0.15  # Proportion visée des patients de validation.
PART_TEST = 0.15  # Proportion visée des patients de test.
RESERVE_OCTETS = 10 * 1024 ** 3  # 10 Gio : plancher d'espace libre sur F:, jamais franchi volontairement.
EMPREINTE_TRAITEMENT = "v1-hu-fenetre-1000-1000-norm-256"  # Identifie la recette. Un changement force un recalcul.
AGENT_HTTP = "MedRestoreGen-donnees-partition/1.0"  # Nom du client envoyé à TCIA.
CITATION_TCIA = (
    "McCollough, C. et al. (2020). Low Dose CT Image and Projection Data "
    "(LDCT-and-Projection-data). The Cancer Imaging Archive. https://doi.org/10.7937/9npb-2637"
)  # Citation demandée pour cette collection. Ce n'est pas une mesure relue dans les pixels.
TEXTE_ACCES_TETE = (
    "Accès aux images de la tête non obtenu. Le préfixe PatientID « N » est cherché dans "
    "la réponse de l'API publique de cette exécution ; ce script ne télécharge aucune série tête "
    "et ne présente pas ces images comme disponibles. Action manuelle : un investigateur principal "
    "(PI) doit déposer la demande dbGaP. Un étudiant ne peut pas la déposer seul. "
    "Politique : https://www.cancerimagingarchive.net/nih-controlled-data-access-policy/ . "
    "Collection : https://www.cancerimagingarchive.net/collection/ldct-and-projection-data/ . "
    "Le numéro PHS souvent cité pour les jeux TCIA dont les images montrent le visage est phs004225. "
    "Ce numéro doit être confirmé auprès du helpdesk TCIA avant tout dépôt : l'API publique ne le fournit pas."
)  # Consigne documentaire, distincte des comptages mesurés.
COLONNES_INDEX = [
    "patient_id", "partition", "series_uid", "sop_uid", "numero_instance", "position_z_mm",
    "index_dans_npy", "chemin_npy", "lignes_origine", "colonnes_origine",
    "espacement_ligne_mm", "espacement_colonne_mm", "espacement_ligne_apres_mm",
    "espacement_colonne_apres_mm", "epaisseur_mm", "rescale_slope", "rescale_intercept",
    "hu_min", "hu_max", "ecart_lut_hu", "paire_bruitee_reference",
]  # Colonnes fixes de l'index, dans cet ordre, pour que chaque ligne ait la même forme.


class EspaceReserveAtteint(RuntimeError):
    """Le prochain fichier ferait descendre F: sous la réserve de 10 Gio."""


def reconfigurer_console():
    """Force l'UTF-8 pour que le journal français reste lisible sous Windows."""
    for flux in (sys.stdout, sys.stderr):  # Les deux flux reçoivent le journal.
        if hasattr(flux, "reconfigure"):  # Certaines consoles capturées n'ont pas cette méthode.
            flux.reconfigure(encoding="utf-8", errors="replace")  # Un caractère impossible ne stoppe pas le script.


def racine_du_projet():
    """Dossier qui contient le paquet medrestore, déduit de l'emplacement de ce fichier."""
    return Path(__file__).resolve().parents[1]  # medrestore/donnees_partition.py → MedRestore_Gen.


def exiger_sur_f(chemin):
    """Refuse toute écriture de données hors du lecteur F:."""
    disque = Path(chemin).resolve().drive.upper()  # Lecteur Windows du chemin déjà normalisé.
    if disque != "F:":  # C: est trop plein et n'est pas la racine imposée. D: non plus.
        raise RuntimeError(f"écriture refusée hors de F: ({disque}) : {chemin}")  # Arrêt avant d'écrire.
    return Path(chemin)  # Chemin accepté.


def maintenant_utc():
    """Horodatage à la seconde, indépendant du fuseau de la machine."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()  # Suffixe +00:00.


def convertir_json(objet):
    """Convertit les scalaires NumPy pour que le rapport s'écrive en JSON."""
    if isinstance(objet, np.integer):  # int64 d'une forme de tableau, par exemple.
        return int(objet)  # Entier Python.
    if isinstance(objet, np.floating):  # float32 ou float64.
        return float(objet)  # Flottant Python.
    if isinstance(objet, np.ndarray):  # Un tableau ne doit pas entrer dans le rapport, mais on le convertit plutôt que d'échouer.
        return objet.tolist()  # Liste.
    raise TypeError(f"objet non sérialisable : {type(objet)!r}")  # Échec explicite.


def espace_libre_octets(chemin, essais=6):
    """Octets encore libres sur le volume qui porte ce chemin.

    Une disparition brève du lecteur (lettre F: absente une seconde) est
    retentée. La valeur renvoyée est toujours une mesure du système.
    """
    derniere_erreur = None  # Conservée si toutes les mesures échouent.
    for numero in range(1, essais + 1):  # Six mesures, pauses croissantes.
        try:  # disk_usage lève WinError 3 si la lettre de lecteur n'existe plus.
            return shutil.disk_usage(chemin).free  # Mesure du système, pas une valeur recopiée.
        except OSError as erreur:  # Lecteur absent ou chemin inaccessible.
            derniere_erreur = erreur  # Cause réelle.
            time.sleep(3 * numero)  # Laisse le disque se remonter avant la mesure suivante.
    raise OSError(f"espace disque illisible après {essais} mesures : {chemin}") from derniere_erreur  # Arrêt franc.


def en_gio(octets):
    """Conversion d'affichage en gibioctets (1024³), à partir d'un comptage d'octets."""
    return round(octets / (1024 ** 3), 3)  # Trois décimales suffisent pour suivre la réserve.


class Journal:
    """Écrit chaque message à l'écran et dans outputs/logs/journal.txt."""

    def __init__(self, chemin):
        """Ouvre le journal en ajout, pour conserver une reprise éventuelle."""
        self.chemin = Path(chemin)  # Fichier de log.
        self.chemin.parent.mkdir(parents=True, exist_ok=True)  # Crée outputs/logs si besoin.
        exiger_sur_f(self.chemin)  # Le journal reste sur F:.
        self._fichier = self.chemin.open("a", encoding="utf-8")  # Ajout, sans effacer l'historique.

    def ligne(self, message):
        """Une ligne horodatée, poussée immédiatement sur le disque."""
        texte = f"{maintenant_utc()}  {message}"  # Le préfixe permet d'ordonner les étapes.
        print(texte, flush=True)  # Visible pendant un long téléchargement.
        self._fichier.write(texte + "\n")  # Copie fichier.
        self._fichier.flush()  # Survécu à un arrêt brutal mieux qu'un tampon.

    def fermer(self):
        """Ferme le fichier de journal."""
        self._fichier.close()  # Libère le descripteur.


def obtenir_json(url, journal, essais=3):
    """Télécharge une réponse JSON de l'API officielle. Aucun catalogue n'est inventé si le réseau échoue."""
    derniere_erreur = None  # Conservée si les tentatives échouent toutes.
    for numero in range(1, essais + 1):  # Trois essais : une coupure brève n'est pas un catalogue vide.
        requete = urllib.request.Request(url, headers={"User-Agent": AGENT_HTTP})  # Client identifié.
        try:  # Une erreur doit rester une erreur.
            with urllib.request.urlopen(requete, timeout=180) as reponse:  # Délai de socket, pas un catalogue fictif.
                statut = reponse.status  # Code HTTP réellement reçu.
                type_contenu = reponse.headers.get("Content-Type", "")  # Sert à refuser une page HTML.
                brut = reponse.read()  # Corps complet.
        except urllib.error.URLError as erreur:  # DNS, délai ou refus.
            derniere_erreur = erreur  # Mémorise la cause.
            journal.ligne(f"API essai {numero}/{essais} échoué : {erreur}")  # Trace.
            time.sleep(2 * numero)  # Pause croissante avant de retenter.
            continue  # Essai suivant.
        if statut != 200:  # Un autre code n'est pas un accès aux données.
            derniere_erreur = RuntimeError(f"statut HTTP {statut}")  # Cause mémorisée.
            journal.ligne(f"API essai {numero}/{essais} statut {statut}")  # Trace.
            time.sleep(2 * numero)  # Pause.
            continue  # Essai suivant.
        if "html" in type_contenu.lower():  # Une page web n'est pas un catalogue DICOM.
            raise RuntimeError(f"L'API a renvoyé du HTML au lieu de JSON : {url}")  # Inutile de retenter le même leurre.
        return json.loads(brut.decode("utf-8"))  # Objet décrit par NBIA.
    raise RuntimeError(f"API TCIA injoignable : {url}") from derniere_erreur  # Arrêt franc, sans liste inventée.


def empreinte_sha256(chemin):
    """SHA-256 lu par blocs, pour ne pas charger une archive entière en mémoire."""
    hachage = hashlib.sha256()  # Algorithme d'intégrité.
    with Path(chemin).open("rb") as fichier:  # Octets exacts du fichier sur le disque.
        while True:  # Jusqu'au dernier bloc.
            bloc = fichier.read(1024 * 1024)  # Bloc de 1 Mio.
            if not bloc:  # Fin de fichier.
                break  # Sortie.
            hachage.update(bloc)  # Ajoute le bloc à l'empreinte.
    return hachage.hexdigest()  # Chaîne hexadécimale.


def besoin_estime_octets(serie):
    """Octets supplémentaires au pic : ZIP + DICOM extraits + volume .npy.

    FileSize annoncé par l'API est pris comme taille des DICOM. Le ZIP coexiste
    avec l'extraction tant que le CRC et le décompte ne sont pas confirmés.
    Le volume float32 vaut N × 256 × 256 × 4 octets. Si FileSize manque,
    la fonction renvoie None : on n'invente pas une taille pour continuer.
    """
    taille = int(serie.get("FileSize") or 0)  # Taille annoncée, en octets.
    nombre = int(serie.get("ImageCount") or 0)  # Nombre d'images annoncé.
    if taille <= 0 or nombre <= 0:  # Sans ces deux nombres, l'estimation n'est pas honnête.
        return None  # L'appelant doit s'arrêter plutôt que de deviner.
    volume = nombre * TAILLE_IMAGE * TAILLE_IMAGE * 4  # NPY float32 au maximum, si aucune coupe n'est écartée.
    return taille + taille + volume  # Pic : archive + DICOM + volume en même temps.


def marge_suffisante(dossier, besoin):
    """Vrai si écrire `besoin` octets laisserait au moins la réserve libre."""
    libre = espace_libre_octets(dossier)  # Mesure immédiate.
    return libre - besoin >= RESERVE_OCTETS, libre  # Comparaison avant d'ouvrir le fichier.


_JETON_PUBLIC = {"valeur": None, "expiration": 0.0}  # Cache en mémoire. Le jeton n'est pas écrit sur le disque.


def jeton_public_tcia(journal, forcer=False):
    """Jeton du compte public nbia_guest, publié par TCIA pour les collections ouvertes.

    Depuis 2026, getImage sans ce jeton répond HTTP 500 avec le texte
    « token is null ». Le mot de passe publié est une chaîne vide. Le jeton
    n'est pas un secret personnel : il n'est pas recopié dans le journal.
    """
    maintenant = time.time()  # Sert seulement à savoir si le jeton est encore valable.
    if not forcer and _JETON_PUBLIC["valeur"] and maintenant < _JETON_PUBLIC["expiration"] - 120:  # Marge de 2 minutes.
        return _JETON_PUBLIC["valeur"]  # Réutilise le jeton déjà obtenu pendant cette passe.
    corps_requete = urllib.parse.urlencode({
        "username": "nbia_guest",  # Identifiant public documenté par NBIA.
        "password": "",  # Mot de passe publié : vide.
        "grant_type": "password",  # Flux demandé par l'endpoint oauth/token.
        "client_id": "NBIA",  # Client public.
    }).encode("utf-8")  # Corps du POST.
    requete = urllib.request.Request(
        "https://services.cancerimagingarchive.net/nbia-api/oauth/token",
        data=corps_requete,
        headers={"User-Agent": AGENT_HTTP, "Content-Type": "application/x-www-form-urlencoded"},
    )  # Pas d'en-tête Accept: application/zip, qui fait répondre 406.
    with urllib.request.urlopen(requete, timeout=60) as reponse:  # JSON du jeton.
        contenu = json.loads(reponse.read().decode("utf-8"))  # access_token et expires_in.
    jeton = contenu.get("access_token")  # Chaîne à placer dans Authorization.
    if not jeton:  # Sans ce champ, les images ne peuvent pas être demandées.
        raise RuntimeError("l'API TCIA n'a pas renvoyé access_token pour nbia_guest")  # Arrêt, sans inventer un jeton.
    duree = int(contenu.get("expires_in") or 3600)  # Durée annoncée, en secondes.
    _JETON_PUBLIC["valeur"] = jeton  # Mémoire du processus seulement.
    _JETON_PUBLIC["expiration"] = maintenant + duree  # Échéance calculée.
    journal.ligne(f"  jeton public nbia_guest obtenu, valable {duree} s")  # Preuve d'obtention, pas la valeur.
    return jeton  # En-tête Authorization de getImage.


def telecharger_fichier(url, destination, journal, essais=3):
    """Télécharge un ZIP et contrôle sa taille ainsi que son empreinte relue sur le disque."""
    destination = exiger_sur_f(destination)  # Interdit C: et tout autre lecteur.
    destination.parent.mkdir(parents=True, exist_ok=True)  # Dossier du patient.
    derniere_erreur = None  # Dernière cause d'échec.
    for numero in range(1, essais + 1):  # Trois tentatives au plus.
        if destination.exists():  # Un essai précédent a pu laisser un fichier tronqué.
            destination.unlink()  # On ne reprend pas au milieu d'un ZIP douteux : on le recommence.
        hachage = hashlib.sha256()  # Empreinte du flux réellement écrit.
        octets_recus = 0  # Compteur du flux.
        debut = time.perf_counter()  # Pour afficher un débit.
        jeton = jeton_public_tcia(journal)  # Compte public. Sans lui, getImage répond 500.
        requete = urllib.request.Request(
            url,
            headers={"User-Agent": AGENT_HTTP, "Authorization": "Bearer " + jeton},
        )  # Accept: application/zip est refusé (HTTP 406). Le ZIP est reconnu par sa signature PK.
        try:  # Un échec de cet essai ne doit pas être déclaré comme un téléchargement réussi.
            with urllib.request.urlopen(requete, timeout=180) as reponse:  # Socket : 180 s sans aucun octet = échec.
                if reponse.status != 200:  # TCIA doit renvoyer 200 pour une série publique.
                    raise RuntimeError(f"statut HTTP {reponse.status}")  # Cet essai est rejeté.
                type_contenu = reponse.headers.get("Content-Type", "")  # Contrôle du type annoncé.
                if "html" in type_contenu.lower():  # Page d'erreur.
                    raise RuntimeError(f"HTML reçu à la place d'un ZIP ({type_contenu})")  # Pas une archive.
                with destination.open("wb") as fichier:  # Écriture binaire sur F:.
                    while True:  # Jusqu'à la fin du flux.
                        bloc = reponse.read(1024 * 1024)  # 1 Mio reçu.
                        if not bloc:  # Plus rien à lire.
                            break  # Fin de cet essai.
                        libre = espace_libre_octets(destination.parent)  # Mesure avant d'engager le bloc.
                        if libre - len(bloc) < RESERVE_OCTETS:  # Ce bloc franchirait la réserve.
                            raise EspaceReserveAtteint(
                                f"réserve de 10 Gio atteinte pendant le téléchargement ({libre} octets libres)"
                            )  # Le fichier partiel sera supprimé par l'appelant.
                        fichier.write(bloc)  # Conserve le bloc.
                        hachage.update(bloc)  # Empreinte du même bloc.
                        octets_recus += len(bloc)  # Taille cumulée.
                        if octets_recus % (20 * 1024 * 1024) < len(bloc):  # Environ toutes les 20 Mio.
                            debit = octets_recus / max(time.perf_counter() - debut, 1e-6) / 1e6  # Mio/s.
                            journal.ligne(f"  reçu {octets_recus / 1e6:.1f} Mo, {debit:.2f} Mo/s")  # Suivi.
            if octets_recus < 1024:  # Une série CT ne tient pas dans moins d'un kilo-octet.
                raise RuntimeError(f"archive trop petite ({octets_recus} octets)")  # Probable message d'erreur.
            taille_disque = destination.stat().st_size  # Taille relue après fermeture du fichier.
            if taille_disque != octets_recus:  # Le compteur de flux et le fichier doivent coïncider.
                raise RuntimeError(f"taille disque {taille_disque} différente du flux {octets_recus}")  # Fichier incomplet.
            signature = destination.read_bytes()[:2]  # Un ZIP commence par PK.
            if signature != b"PK":  # Sinon le serveur n'a pas envoyé une archive.
                raise RuntimeError("le fichier reçu n'est pas une archive ZIP")  # On n'extrait pas.
            empreinte_flux = hachage.hexdigest()  # Empreinte calculée à la volée.
            empreinte_disque = empreinte_sha256(destination)  # Seconde lecture, depuis le disque.
            if empreinte_disque != empreinte_flux:  # Les deux lectures doivent décrire le même fichier.
                raise RuntimeError("empreinte disque différente de l'empreinte du flux")  # On ne fait pas confiance au tampon.
            journal.ligne(f"  ZIP écrit, essai {numero}, {octets_recus} octets, sha256 {empreinte_disque[:16]}…")  # Preuve.
            return {
                "octets": octets_recus,  # Taille du flux.
                "taille_disque": taille_disque,  # Taille relue.
                "sha256": empreinte_disque,  # Empreinte relue.
                "secondes": round(time.perf_counter() - debut, 1),  # Durée mesurée.
            }  # Preuves de ce téléchargement.
        except EspaceReserveAtteint:  # La réserve est un arrêt de toute la cohorte, pas un simple essai.
            if destination.exists():  # Le ZIP partiel n'est pas une archive vérifiée.
                destination.unlink()  # On le retire pour ne pas rester sous la réserve.
            raise  # Propage l'arrêt au pipeline.
        except Exception as erreur:  # Réseau, statut ou contenu.
            derniere_erreur = erreur  # Mémorise.
            journal.ligne(f"  essai {numero}/{essais} échoué : {erreur}")  # Visible.
            if destination.exists():  # Fichier incomplet ou invalide.
                destination.unlink()  # Pas un ZIP vérifié : on ne le conserve pas comme s'il l'était.
            if "401" in str(erreur) or "403" in str(erreur):  # Jeton refusé : on le redemandera au prochain essai.
                _JETON_PUBLIC["valeur"] = None  # Invalide le cache.
            attente = 15 * numero if "getaddrinfo" in str(erreur) else 3 * numero  # Le DNS demande une pause plus longue.
            time.sleep(attente)  # Pause avant de retenter.
    raise RuntimeError(f"téléchargement impossible après {essais} essais : {url}") from derniere_erreur  # Arrêt de cette série.


def telecharger_serie(uid, destination, journal):
    """Essaie l'endpoint v1, puis v2 si v1 ne livre pas d'archive. L'URL qui a réussi est conservée."""
    erreurs = []  # Causes, pour le journal si les deux échouent.
    for version in ("v1", "v2"):  # v1 est l'API demandée. v2 n'est utilisé qu'après l'échec de v1.
        url = f"https://services.cancerimagingarchive.net/nbia-api/services/{version}/getImage?{urllib.parse.urlencode({'SeriesInstanceUID': uid})}"  # Endpoint de cette tentative.
        try:  # Un échec de v1 ne doit pas empêcher v2.
            preuve = telecharger_fichier(url, destination, journal, essais=4)  # Quatre essais, pauses plus longues sur HTTP 500.
            preuve["url"] = url  # URL réellement utilisée.
            preuve["version_api"] = version  # v1 ou v2.
            return preuve  # Archive écrite et empreinte relue.
        except EspaceReserveAtteint:  # La réserve arrête toute la cohorte, pas seulement cet endpoint.
            raise  # Propage.
        except Exception as erreur:  # Réseau ou contenu.
            erreurs.append(f"{version}: {erreur}")  # Mémorise.
            journal.ligne(f"  endpoint {version} épuisé : {erreur}")  # Trace.
    raise RuntimeError("téléchargement impossible après v1 et v2 : " + " | ".join(erreurs))  # Les deux endpoints ont échoué.


def extraire_archive(chemin_zip, dossier):
    """Extrait l'archive après contrôle CRC. Refuse un chemin qui sortirait du dossier."""
    dossier = exiger_sur_f(dossier)  # Extraction sur F: seulement.
    dossier.mkdir(parents=True, exist_ok=True)  # Dossier dicom du patient.
    dossier_resolu = dossier.resolve()  # Cible canonique.
    with zipfile.ZipFile(chemin_zip) as archive:  # Ouvre le ZIP.
        defectueux = archive.testzip()  # CRC de chaque membre. None si tout est intact.
        if defectueux is not None:  # CRC faux : archive corrompue.
            raise RuntimeError(f"CRC ZIP invalide pour {defectueux}")  # On n'utilise pas ces DICOM comme s'ils étaient bons.
        for membre in archive.infolist():  # Chaque entrée est contrôlée avant extraction.
            if membre.is_dir():  # Un dossier n'a pas de pixels.
                continue  # Passer à l'entrée suivante. extractall créera l'arborescence.
            morceaux = Path(membre.filename).parts  # Segments du chemin interne.
            if membre.filename.startswith(("/", "\\")) or ".." in morceaux:  # Chemin absolu ou remontée.
                raise RuntimeError(f"chemin d'archive refusé : {membre.filename}")  # Zip mal formé.
            cible = (dossier / membre.filename).resolve()  # Destination réelle.
            if not cible.is_relative_to(dossier_resolu):  # Doit rester dans le dossier du patient.
                raise RuntimeError(f"chemin d'archive refusé : {membre.filename}")  # Protection.
        archive.extractall(dossier)  # Extraction seulement après le CRC et le contrôle des chemins.
    return dossier  # Dossier qui contient les DICOM.


def supprimer_zip_verifie(chemin_zip):
    """Supprime le ZIP et vérifie qu'il n'est plus là. À n'appeler qu'après CRC, extraction et décompte."""
    chemin = Path(chemin_zip)  # Normalise.
    if not chemin.exists():  # Rien à supprimer.
        return False  # On ne prétend pas avoir effacé un fichier absent.
    chemin.unlink()  # Suppression du seul ZIP.
    return not chemin.exists()  # Vrai seulement si le fichier a réellement disparu.


def est_fichier_dicom_ct(chemin):
    """Retourne l'en-tête si le fichier est un DICOM de modalité CT, sinon None."""
    chemin = Path(chemin)  # Accepte une chaîne ou un Path.
    if not chemin.is_file():  # Un dossier n'a pas de pixels.
        return None  # Ignoré.
    if chemin.suffix.lower() in {".txt", ".html", ".xml", ".csv", ".json", ".zip"}:  # Notices, catalogue, archive.
        return None  # Ces fichiers ne sont pas des coupes.
    if "licen" in chemin.name.lower():  # Fichier de licence joint par TCIA.
        return None  # Pas une image.
    try:  # pydicom lève une exception si le fichier n'est pas DICOM.
        entete = pydicom.dcmread(str(chemin), stop_before_pixels=True, force=False)  # En-tête seul, lecture stricte.
    except Exception:  # Illisible.
        return None  # Le décompte final verra un DICOM manquant.
    if getattr(entete, "Modality", None) != "CT":  # Écarte un DICOMDIR ou une autre modalité.
        return None  # Non retenu.
    return entete  # En-tête CT exploitable.


def lister_dicom_ct(dossier):
    """Chemins des DICOM CT trouvés sous le dossier, triés par leur nom."""
    if not Path(dossier).exists():  # Rien n'a encore été extrait.
        return []  # Liste vide : il faudra télécharger.
    trouves = []  # Chemins retenus.
    for chemin in sorted(Path(dossier).rglob("*")):  # Parcours stable.
        if est_fichier_dicom_ct(chemin) is not None:  # En-tête CT réellement lu.
            trouves.append(chemin)  # Conservé pour la suite.
    return trouves  # Le nombre de cette liste est comparé à ImageCount.


def orientation_axiale(entete):
    """Vrai si la normale à la coupe est alignée avec l'axe z du patient.

    ImageOrientationPatient contient les cosinus directeurs des lignes puis
    des colonnes. La composante z de leur produit vectoriel vaut ±1 pour une
    coupe axiale et près de 0 pour un topogramme sagittal ou coronal.
    """
    orientation = [float(valeur) for valeur in entete.ImageOrientationPatient]  # Six cosinus.
    rangee_x, rangee_y, rangee_z, colonne_x, colonne_y, colonne_z = orientation  # Lignes, puis colonnes.
    normale_z = rangee_x * colonne_y - rangee_y * colonne_x  # Composante z du produit vectoriel.
    return abs(normale_z) > 0.95  # Proche de 1 : coupe axiale.


def hu_par_formule(valeurs_stockees, pente, intercept):
    """HU = valeur_stockée × RescaleSlope + RescaleIntercept, en float32.

    La pente et l'intercept viennent du fichier appelant. Cette fonction
    n'impose pas -1024 : le contrôle algébrique plus bas utilise -1024
    seulement sur des nombres fictifs, jamais comme valeur par défaut d'un DICOM.
    """
    return valeurs_stockees.astype(np.float32) * np.float32(pente) + np.float32(intercept)  # Produit puis décalage.


def fenetrer_hu(image_hu, borne_min=BORNE_HU_MIN, borne_max=BORNE_HU_MAX):
    """Écrête à la fenêtre fixe [-1000, 1000] HU. Les pixels hors fenêtre sont saturés, pas effacés."""
    return np.clip(image_hu, np.float32(borne_min), np.float32(borne_max))  # min(max(HU, -1000), 1000).


def normaliser_fenetre(image_fenetree, borne_min=BORNE_HU_MIN, borne_max=BORNE_HU_MAX):
    """x = (HU_fenêtré − borne_min) / (borne_max − borne_min) = (HU_fenêtré + 1000) / 2000.

    L'échelle est la même pour toutes les coupes. Elle n'est pas recalculée
    selon le minimum et le maximum de la coupe.
    """
    largeur = np.float32(borne_max - borne_min)  # 2000 HU pour la fenêtre retenue.
    if largeur <= 0:  # Une fenêtre vide rendrait la division impossible.
        raise ValueError("la fenêtre HU doit avoir une largeur positive")  # Erreur de paramètre.
    return (image_fenetree.astype(np.float32) - np.float32(borne_min)) / largeur  # Résultat théorique dans [0, 1].


def redimensionner_256(image, taille=TAILLE_IMAGE):
    """Réduit la coupe à taille × taille par interpolation bilinéaire.

    Le bilinéaire est une moyenne pondérée des quatre pixels voisins.
    Les poids sont positifs et de somme 1, donc une image déjà dans [0, 1]
    y reste, aux erreurs d'arrondi près.
    """
    resample = getattr(getattr(Image, "Resampling", Image), "BILINEAR")  # Constante Pillow, avec repli ancien nom.
    source = np.ascontiguousarray(image, dtype=np.float32)  # Tableau dense exigé par Pillow.
    tableau = Image.fromarray(source, mode="F")  # Mode F : un canal flottant, sans passage en 8 bits.
    redimensionne = tableau.resize((taille, taille), resample=resample)  # 256 × 256.
    return np.asarray(redimensionne, dtype=np.float32)  # Retour NumPy.


def verifier_controles_algebriques():
    """Contrôle les formules sur des nombres et une image plate. Ce ne sont pas des images médicales."""
    valeurs = np.array([0, 24, 1024, 2024, 3024], dtype=np.float32)  # Valeurs stockées fictives.
    hu = hu_par_formule(valeurs, pente=1.0, intercept=-1024.0)  # Pente 1 et intercept -1024, uniquement pour ce contrôle.
    attendu = np.array([-1024, -1000, 0, 1000, 2000], dtype=np.float32)  # Résultats calculés à la main.
    if not np.allclose(hu, attendu):  # La fonction doit coïncider avec ce calcul.
        raise RuntimeError(f"formule HU incorrecte : {hu.tolist()}")  # On ne traite aucune image.
    fenetre = fenetrer_hu(hu)  # -1024 devient -1000 et 2000 devient 1000.
    norme = normaliser_fenetre(fenetre)  # Puis 0, 0, 0,5, 1 et 1.
    attendu_norme = np.array([0.0, 0.0, 0.5, 1.0, 1.0], dtype=np.float32)  # Eau au milieu de l'échelle.
    if not np.allclose(norme, attendu_norme):  # Contrôle de la deuxième formule.
        raise RuntimeError(f"normalisation incorrecte : {norme.tolist()}")  # Arrêt.
    plateau = np.full((64, 64), 0.25, dtype=np.float32)  # Image synthétique constante, sans anatomie.
    sortie = redimensionner_256(plateau)  # Doit rester un plateau après le bilinéaire.
    if sortie.shape != (TAILLE_IMAGE, TAILLE_IMAGE):  # Forme imposée.
        raise RuntimeError(f"forme après redimensionnement : {sortie.shape}")  # Arrêt.
    if not np.allclose(sortie, 0.25, atol=1e-5):  # Un plateau ne doit pas être déformé.
        raise RuntimeError("le bilinéaire n'a pas conservé un champ plat")  # Arrêt.
    return {
        "formule_hu": "conforme",  # Contrôle algébrique.
        "normalisation": "conforme",  # Contrôle algébrique.
        "redimensionnement_champ_plat": "conforme",  # Pas une image médicale.
        "image_medicale": False,  # Ces nombres ne viennent d'aucun patient.
    }  # Trace pour le rapport.


def lire_coupe(chemin):
    """Lit une coupe CT, compare la formule HU à apply_modality_lut, fenêtres et normalise.

    Retourne None si la coupe est un LOCALIZER ou n'est pas axiale.
    Lève une erreur si la pente ou l'intercept est absent, ou si l'écart
    avec apply_modality_lut dépasse 0,1 HU.
    """
    jeu = pydicom.dcmread(str(chemin), force=False)  # Lecture stricte, pixels inclus.
    if "RescaleSlope" not in jeu or "RescaleIntercept" not in jeu:  # Sans ces étiquettes l'échelle HU est inconnue.
        raise RuntimeError(f"RescaleSlope ou RescaleIntercept absent, intercept non inventé : {chemin.name}")  # Refus.
    if "SOPInstanceUID" not in jeu:  # Sans identifiant, la coupe ne peut pas entrer dans l'index.
        raise RuntimeError(f"SOPInstanceUID absent : {chemin.name}")  # Refus.
    if "ImagePositionPatient" not in jeu:  # Sans position, on ne peut pas empiler le volume dans l'ordre anatomique.
        raise RuntimeError(f"ImagePositionPatient absent : {chemin.name}")  # Refus.
    if "PixelSpacing" not in jeu:  # Sans espacement, l'index mentirait sur la taille du pixel.
        raise RuntimeError(f"PixelSpacing absent : {chemin.name}")  # Refus.
    pente = float(jeu.RescaleSlope)  # Multiplicateur lu, non supposé.
    intercept = float(jeu.RescaleIntercept)  # Décalage lu, non supposé.
    valeurs_stockees = jeu.pixel_array  # Matrice des valeurs stockées, décodée une seule fois.
    hu_formule = hu_par_formule(valeurs_stockees, pente, intercept)  # Formule explicite du rapport.
    hu_norme_dicom = np.asarray(apply_modality_lut(valeurs_stockees, jeu), dtype=np.float32)  # Même conversion par pydicom.
    ecart = float(np.max(np.abs(hu_formule - hu_norme_dicom)))  # Plus grand écart, en HU.
    if ecart > 0.1:  # 0,1 HU : tolérance d'arrondi. Au-delà, les deux chemins ne décrivent pas la même physique.
        raise RuntimeError(f"formule HU et apply_modality_lut divergent de {ecart} HU dans {chemin.name}")  # Échec.
    if not np.isfinite(hu_formule).all():  # NaN ou infini : pas une unité Hounsfield.
        raise RuntimeError(f"HU non finies dans {chemin.name}")  # Refus.
    type_image = [str(element) for element in getattr(jeu, "ImageType", [])]  # ORIGINAL, PRIMARY, AXIAL, parfois LOCALIZER.
    if any(element.upper() == "LOCALIZER" for element in type_image):  # Topogramme de repérage.
        return None  # Exclu et compté par l'appelant.
    if "ImageOrientationPatient" not in jeu or not orientation_axiale(jeu):  # Normale trop éloignée de l'axe z, ou inconnue.
        return None  # Coupe non axiale écartée.
    position = [float(valeur) for valeur in jeu.ImagePositionPatient]  # Coin supérieur gauche, en millimètres.
    espacement = [float(valeur) for valeur in jeu.PixelSpacing]  # Millimètres par pixel.
    hu_fenetre = fenetrer_hu(hu_formule)  # Fenêtre fixe, encore en HU.
    normalisee = normaliser_fenetre(hu_fenetre)  # Passage à [0, 1].
    voxels_sous = int(np.count_nonzero(hu_formule < BORNE_HU_MIN))  # Voxels saturés en bas.
    voxels_sur = int(np.count_nonzero(hu_formule > BORNE_HU_MAX))  # Voxels saturés en haut.
    image_256 = redimensionner_256(normalisee)  # Seule cette matrice est destinée au fichier .npy.
    hors = int(np.count_nonzero((image_256 < -1e-4) | (image_256 > 1.0 + 1e-4)))  # Arrondis anormaux.
    if hors:  # Le bilinéaire d'une image [0, 1] ne doit pas sortir franchement de [0, 1].
        raise RuntimeError(f"normalisation hors [0, 1] après redimensionnement : {chemin.name}")  # Incohérence.
    image_256 = np.clip(image_256, 0.0, 1.0).astype(np.float32)  # Enlève seulement le bruit flottant inférieur à 10⁻⁴.
    return {
        "hu": hu_formule,  # HU natifs, conservés le temps des figures de cette série.
        "normalisee_256": image_256,  # Coupe qui sera empilée.
        "sop_uid": str(jeu.SOPInstanceUID),  # Identifiant DICOM de la coupe.
        "numero_instance": int(getattr(jeu, "InstanceNumber", 0)),  # Numéro de coupe.
        "position_z": position[2],  # Position axiale, pour ordonner le volume.
        "lignes": int(jeu.Rows),  # Hauteur native.
        "colonnes": int(jeu.Columns),  # Largeur native.
        "espacement_mm": espacement,  # PixelSpacing d'origine.
        "epaisseur_mm": float(getattr(jeu, "SliceThickness", np.nan)),  # Épaisseur nominale, si elle est présente.
        "pente": pente,  # RescaleSlope lu.
        "intercept": intercept,  # RescaleIntercept lu.
        "hu_min": float(hu_formule.min()),  # Minimum de la coupe.
        "hu_max": float(hu_formule.max()),  # Maximum de la coupe.
        "hu_somme": float(hu_formule.sum()),  # Somme pour la moyenne de série.
        "voxels": int(hu_formule.size),  # Nombre de voxels natifs.
        "voxels_sous_fenetre": voxels_sous,  # Effectif saturé en bas.
        "voxels_sur_fenetre": voxels_sur,  # Effectif saturé en haut.
        "ecart_lut_hu": ecart,  # Écart max de cette coupe entre la formule et apply_modality_lut.
        "constructeur": str(getattr(jeu, "Manufacturer", "")),  # Constructeur lu dans le DICOM.
        "noyau": str(getattr(jeu, "ConvolutionKernel", "")),  # Noyau de reconstruction, métadonnée.
        "image_type": type_image,  # Image Type de cette coupe.
    }  # Dictionnaire de la coupe acceptée.


def classer_serie_ldct(serie):
    """Décide si une série du catalogue LDCT est téléchargée. Les projections et la faible dose ne le sont pas."""
    description = str(serie.get("SeriesDescription") or "")  # Libellé TCIA.
    patient = str(serie.get("PatientID") or "")  # C thorax, L foie, N tête si elle était publique.
    modalite = str(serie.get("Modality") or "")  # Doit être CT.
    bas = description.lower()  # Comparaisons de mots, insensibles à la casse.
    if modalite != "CT":  # Autre modalité.
        return "non", "modalite_non_ct"  # Listée, pas téléchargée.
    if patient.startswith("N"):  # Tête : absente de l'API publique lors des contrôles, et jamais téléchargée ici.
        return "non", "tete"  # Même si une ligne apparaissait, elle ne serait pas rapatriée.
    if "projection" in bas:  # Full dose projections ou Low dose projections.
        return "non", "projection"  # Pas de pixels de projection dans cette étape.
    if "low dose" in bas:  # Low Dose Images.
        return "non", "faible_dose"  # Pas de paire faible dose / pleine dose dans cette étape.
    if description == DESCRIPTION_DOSE_PLEINE and patient.startswith("C"):  # Thorax pleine dose.
        return "oui", "thorax_pleine_dose"  # Seule sélection téléchargée sur le chemin LDCT.
    if description == DESCRIPTION_DOSE_PLEINE and patient.startswith("L"):  # Foie pleine dose, public mais hors périmètre.
        return "non", "foie_pleine_dose"  # Listé dans le catalogue, pas téléchargé.
    if description == DESCRIPTION_DOSE_PLEINE:  # Autre préfixe éventuel.
        return "non", "pleine_dose_autre_region"  # Pas téléchargé.
    return "non", "autre"  # Tout le reste est listé et écarté.


def catalogue_ldct(journal):
    """Interroge l'API publique et renvoie la liste des séries réellement reçues."""
    requete = urllib.parse.urlencode({"Collection": COLLECTION_LDCT, "format": "json"})  # Paramètres encodés.
    url = f"{URL_API}/getSeries?{requete}"  # URL exacte de cette exécution.
    series = obtenir_json(url, journal)  # Liste de dictionnaires.
    if not isinstance(series, list) or not series:  # Une liste vide n'est pas une collection exploitable.
        raise RuntimeError("le catalogue LDCT public est vide ou illisible")  # Aucun patient inventé.
    return series, url  # Séries et URL qui les a produites.


def catalogue_lidc(journal):
    """Interroge le catalogue CT LIDC-IDRI. Appelé seulement si le thorax LDCT est inaccessible."""
    requete = urllib.parse.urlencode({"Collection": COLLECTION_LIDC, "Modality": "CT", "format": "json"})  # Filtre CT.
    url = f"{URL_API}/getSeries?{requete}"  # URL du repli.
    series = obtenir_json(url, journal)  # Réponse réelle.
    if not isinstance(series, list) or not series:  # Repli lui aussi vide : on n'invente pas de patients.
        raise RuntimeError("le catalogue LIDC-IDRI CT est vide ou illisible")  # Échec du repli.
    return series, url  # Séries CT annoncées.


def series_ct_lidc(catalogue):
    """Une série CT par patient LIDC : la plus longue, hors topogrammes courts et hors localizers nommés.

    Le topogramme LIDC tient souvent en une ou deux images. Le seuil de 20 images
    écarte ces repérages avant même la lecture des pixels. Le filtre LOCALIZER
    de lire_coupe reste appliqué plus tard, coupe par coupe.
    """
    par_patient = {}  # Meilleure série de chaque patient.
    for serie in catalogue:  # Chaque ligne renvoyée par l'API.
        if str(serie.get("Modality") or "") != "CT":  # Sécurité si le filtre d'URL a été ignoré.
            continue  # Ignorée.
        description = str(serie.get("SeriesDescription") or "")  # Libellé.
        if "LOCALIZER" in description.upper() or "SCOUT" in description.upper():  # Repérage nommé.
            continue  # Pas une pile axiale.
        nombre = int(serie.get("ImageCount") or 0)  # Images annoncées.
        if nombre < 20:  # Trop court pour un volume thoracique ou pulmonaire de cette collection.
            continue  # Écarté avant téléchargement.
        patient = str(serie.get("PatientID") or "")  # Identifiant LIDC-IDRI-xxxx.
        if not patient:  # Sans identifiant, pas de partition par patient.
            continue  # Écarté.
        courant = par_patient.get(patient)  # Série déjà retenue pour ce patient.
        if courant is None or nombre > int(courant.get("ImageCount") or 0):  # On garde la pile la plus longue.
            par_patient[patient] = serie  # Remplace le choix précédent.
    return [par_patient[cle] for cle in sorted(par_patient)]  # Ordre stable par identifiant.


def ecrire_catalogue_csv(lignes, chemin):
    """Enregistre le catalogue interrogé, y compris les séries qui ne seront pas téléchargées."""
    chemin = exiger_sur_f(chemin)  # CSV sur F:.
    chemin.parent.mkdir(parents=True, exist_ok=True)  # Dossier parent.
    colonnes = [
        "PatientID", "SeriesInstanceUID", "SeriesDescription", "Modality", "BodyPartExamined",
        "ImageCount", "FileSize", "Manufacturer", "ManufacturerModelName", "LicenseName",
        "LicenseURI", "StudyInstanceUID", "selectionnee", "motif",
    ]  # Métadonnées API plus la décision de cette étape.
    with chemin.open("w", newline="", encoding="utf-8-sig") as fichier:  # BOM : Excel reconnaît les accents.
        auteur = csv.DictWriter(fichier, fieldnames=colonnes, extrasaction="ignore")  # Colonnes fixées.
        auteur.writeheader()  # Noms.
        for serie, decision, motif in lignes:  # Une ligne par série reçue.
            ligne = {colonne: serie.get(colonne, "") for colonne in colonnes}  # Valeur vide si l'API omet un champ.
            ligne["selectionnee"] = decision  # oui ou non.
            ligne["motif"] = motif  # Raison lisible.
            auteur.writerow(ligne)  # Écriture.
    return chemin  # Chemin réellement écrit.


def tailles_des_trois_parts(nombre_patients):
    """Effectifs 70 % / 15 % / 15 % avec au moins un patient dans chaque part.

    Le test et la validation prennent round(0,15 × N), au moins 1.
    L'entraînement reçoit le reste, donc la somme vaut exactement N.
    """
    if nombre_patients < 3:  # Trois parts non vides sont impossibles en dessous.
        raise RuntimeError("moins de 3 patients : partition train/validation/test impossible")  # Refus.
    nombre_test = max(1, int(round(PART_TEST * nombre_patients)))  # 15 %, au moins un.
    nombre_validation = max(1, int(round(PART_VALIDATION * nombre_patients)))  # 15 %, au moins un.
    nombre_train = nombre_patients - nombre_validation - nombre_test  # Le complément.
    if nombre_train < 1:  # L'arrondi ne doit pas vider l'entraînement.
        raise RuntimeError("la part d'entraînement serait vide")  # Refus.
    return nombre_train, nombre_validation, nombre_test  # Entiers dont la somme vaut N.


def figer_partition(identifiants, dossier, graine, journal):
    """Crée ou recharge les listes de patients. Le tirage n'est jamais refait si la même graine est déjà sur le disque."""
    dossier = exiger_sur_f(dossier)  # data/splits sur F:.
    dossier.mkdir(parents=True, exist_ok=True)  # Crée le dossier.
    protocole_chemin = dossier / "protocole.json"  # Gel : graine, proportions, listes.
    if protocole_chemin.exists():  # Une partition déjà écrite est la référence.
        protocole = json.loads(protocole_chemin.read_text(encoding="utf-8"))  # Relecture.
        if int(protocole["graine"]) != int(graine):  # Une autre graine ne doit pas écraser le gel en silence.
            raise RuntimeError("une partition figée existe avec une autre graine ; elle n'a pas été recalculée")  # Arrêt.
        for nom in ("train", "validation", "test"):  # Trois fichiers attendus.
            chemin_liste = dossier / f"{nom}.txt"  # Fichier de la part.
            if not chemin_liste.exists():  # Le JSON est là mais pas le texte : on le régénère depuis le JSON, sans nouveau tirage.
                chemin_liste.write_text("\n".join(protocole[nom]) + "\n", encoding="utf-8")  # Même ordre que le gel.
                journal.ligne(f"liste {nom}.txt réécrite depuis protocole.json, sans nouveau tirage")  # Trace.
            else:  # Le fichier existe : il doit coïncider avec le JSON.
                lu = [ligne.strip() for ligne in chemin_liste.read_text(encoding="utf-8").splitlines() if ligne.strip()]  # Relu.
                if lu != list(protocole[nom]):  # Divergence : on ne choisit pas silencieusement une des deux versions.
                    raise RuntimeError(f"{nom}.txt ne coïncide pas avec protocole.json ; pas de nouveau tirage")  # Arrêt.
        journal.ligne(
            f"partition existante conservée, graine {protocole['graine']}, "
            f"effectifs {protocole.get('effectifs')}"
        )  # Aucun shuffle.
        return protocole  # Gel d'origine.
    nombre_train, nombre_validation, nombre_test = tailles_des_trois_parts(len(identifiants))  # Effectifs de cette cohorte.
    ordre = list(identifiants)  # Copie. L'appelant a déjà trié les identifiants.
    random.Random(graine).shuffle(ordre)  # Mélange reproductible. N'utilise pas le générateur global.
    train = ordre[:nombre_train]  # Première part du mélange.
    validation = ordre[nombre_train:nombre_train + nombre_validation]  # Deuxième part.
    test = ordre[nombre_train + nombre_validation:]  # Dernière part.
    if set(train) & set(validation) or set(train) & set(test) or set(validation) & set(test):  # Fuite.
        raise RuntimeError("un patient apparaît dans deux partitions")  # On n'écrit pas.
    if set(train) | set(validation) | set(test) != set(identifiants):  # Couverture.
        raise RuntimeError("la partition ne couvre pas exactement la cohorte")  # On n'écrit pas.
    protocole = {
        "date_utc": maintenant_utc(),  # Moment du gel, avant les pixels.
        "graine": graine,  # Graine utilisée.
        "generateur": "random.Random",  # Générateur exigé.
        "proportions": {"train": PART_TRAIN, "validation": PART_VALIDATION, "test": PART_TEST},  # Cibles avant arrondi.
        "regle_effectifs": "round(0.15*N) pour test et pour validation, au moins 1, le reste pour train",  # Règle écrite.
        "effectifs": {"train": len(train), "validation": len(validation), "test": len(test)},  # Entiers réels.
        "unite": "patient",  # Aucune coupe d'un patient de test ne rejoint l'entraînement.
        "paires_creees": False,  # Le gel précède toute paire.
        "bruit_simule": False,  # Pas de bruit à cette étape.
        "cohorte": list(identifiants),  # Patients soumis au tirage, dans l'ordre trié d'entrée.
        "train": train,  # Identifiants.
        "validation": validation,  # Identifiants.
        "test": test,  # Identifiants.
    }  # Objet écrit tel quel.
    protocole_chemin.write_text(json.dumps(protocole, indent=2, ensure_ascii=False), encoding="utf-8")  # JSON.
    for nom, liste in (("train", train), ("validation", validation), ("test", test)):  # Trois listes.
        (dossier / f"{nom}.txt").write_text("\n".join(liste) + "\n", encoding="utf-8")  # Un patient par ligne.
    journal.ligne(
        f"partition créée, graine {graine}, train {len(train)}, validation {len(validation)}, test {len(test)}"
    )  # Trace avant tout ZIP.
    return protocole  # Partition utilisée ensuite.


def lire_listes_disque(dossier):
    """Relit les trois listes et le protocole depuis le disque."""
    protocole = json.loads((dossier / "protocole.json").read_text(encoding="utf-8"))  # JSON relu.
    listes = {}  # Nom de part → identifiants relus.
    for nom in ("train", "validation", "test"):  # Trois fichiers.
        texte = (dossier / f"{nom}.txt").read_text(encoding="utf-8")  # Contenu.
        listes[nom] = [ligne.strip() for ligne in texte.splitlines() if ligne.strip()]  # Patients.
    return protocole, listes  # Autorité du test : ce qui est sur le disque.


def tests_partition_disque(dossier, cohorte):
    """Intersections vides, union égale à la cohorte, fichiers cohérents avec le JSON."""
    protocole, listes = lire_listes_disque(dossier)  # Relecture.
    train, validation, test = set(listes["train"]), set(listes["validation"]), set(listes["test"])  # Ensembles.
    intersections = sorted((train & validation) | (train & test) | (validation & test))  # Patients en double.
    union = train | validation | test  # Patients assignés.
    manquants = sorted(set(cohorte) - union)  # Dans l'API, absents du gel.
    en_trop = sorted(union - set(cohorte))  # Dans le gel, absents de l'API de cette exécution.
    fichiers_ok = all(listes[nom] == list(protocole[nom]) for nom in ("train", "validation", "test"))  # Texte = JSON.
    somme_ok = len(train) + len(validation) + len(test) == len(cohorte) and len(union) == len(cohorte)  # Pas de doublon ni d'oubli.
    return [
        {
            "nom": "partition_intersections_vides",  # Aucun patient dans deux parts.
            "ok": len(intersections) == 0,  # Vrai si l'intersection est vide.
            "detail": {"chevauchements": intersections},  # Liste, vide si le test passe.
        },
        {
            "nom": "partition_union_cohorte",  # L'union doit être exactement la cohorte gelée.
            "ok": union == set(cohorte),  # Égalité d'ensembles.
            "detail": {"union": len(union), "cohorte": len(cohorte), "manquants": manquants, "en_trop": en_trop},  # Écarts.
        },
        {
            "nom": "partition_effectifs_couvrent_cohorte",  # La somme des trois parts égale la cohorte, sans doublon.
            "ok": somme_ok and len(train) >= 1 and len(validation) >= 1 and len(test) >= 1,  # Trois parts non vides.
            "detail": {"train": len(train), "validation": len(validation), "test": len(test), "cohorte": len(cohorte)},  # Effectifs lus.
        },
        {
            "nom": "fichiers_splits_coherents_avec_json",  # Les txt relus égalent le JSON relu.
            "ok": fichiers_ok,  # Comparaison stricte, ordre compris.
            "detail": {"graine_json": protocole.get("graine"), "unite": protocole.get("unite")},  # Rappel relu.
        },
        {
            "nom": "partition_graine_42",  # Graine imposée.
            "ok": int(protocole.get("graine", -1)) == GRAINE_PARTITION,  # 42.
            "detail": {"graine": protocole.get("graine"), "generateur": protocole.get("generateur")},  # Relu.
        },
    ]  # Cinq tests de gel.


def partition_de(protocole, patient):
    """Retrouve la part unique d'un patient dans les listes déjà figées."""
    presents = [nom for nom in ("train", "validation", "test") if patient in protocole[nom]]  # Zéro, une ou plusieurs.
    if len(presents) != 1:  # Exactement une part.
        raise RuntimeError(f"patient {patient} absent ou dupliqué dans la partition figée")  # On ne devine pas.
    return presents[0]  # Nom de la part.


def chercher_textes_licence(dossier):
    """Repère les fichiers de licence extraits avec les DICOM et note s'ils mentionnent Creative Commons."""
    trouvailles = []  # Résumés, pas le texte intégral.
    if not Path(dossier).exists():  # Rien d'extrait.
        return trouvailles  # Liste vide.
    for chemin in sorted(Path(dossier).rglob("*")):  # Tous les fichiers du patient.
        if not chemin.is_file():  # Ignore les dossiers.
            continue  # Suite.
        if "licen" not in chemin.name.lower():  # Nom sans le mot licence.
            continue  # Pas le fichier cherché.
        apercu = ""  # Début du texte, si le fichier est lisible.
        mention = False  # Vrai si les mots Creative Commons apparaissent.
        try:  # Le fichier peut être binaire.
            apercu = chemin.read_text(encoding="utf-8", errors="replace")[:400]  # Quatre cents caractères.
            mention = "creative commons" in apercu.lower()  # Mention observée, pas supposée.
        except Exception as erreur:  # Illisible.
            apercu = f"illisible : {erreur}"  # Note d'échec de lecture.
        trouvailles.append({
            "nom": chemin.name,  # Nom de fichier.
            "octets": chemin.stat().st_size,  # Taille relue.
            "sha256": empreinte_sha256(chemin),  # Empreinte du fichier de licence.
            "mention_creative_commons": mention,  # Observation sur l'aperçu.
            "apercu": apercu,  # Court extrait.
        })  # Une entrée par fichier.
    return trouvailles  # Peut être vide si TCIA n'a pas joint de licence dans le ZIP.


def sauver_figures(figures, dossier):
    """Enregistre la planche avant/après et l'histogramme HU d'un patient réel."""
    dossier = exiger_sur_f(dossier)  # Figures sur F:.
    dossier.mkdir(parents=True, exist_ok=True)  # Crée le dossier.
    patient = figures["patient"]  # Identifiant affiché.
    etapes = []  # Trois profondeurs.
    for legende, cle_hu, cle_norm in (
        ("premier quart selon z", "hu_25", "norm_25"),
        ("coupe médiane selon z", "hu_50", "norm_50"),
        ("troisième quart selon z", "hu_75", "norm_75"),
    ):  # Positions relatives dans le volume trié, pas des numéros choisis à la main.
        image_hu = figures[cle_hu]  # HU natifs de cette coupe.
        fenetree = fenetrer_hu(image_hu)  # Même fenêtre que celle enregistrée, encore à la résolution native.
        etapes.append((legende, image_hu, fenetree, figures[cle_norm]))  # Quatre éléments pour une ligne.
    figure, axes = plt.subplots(3, 3, figsize=(10, 10), constrained_layout=True)  # 3 coupes × 3 états.
    for ligne, (legende, image_hu, fenetree, normalisee) in enumerate(etapes):  # Une ligne par profondeur.
        bas, haut = np.percentile(image_hu, [1, 99])  # Affichage seulement : rend l'anatomie visible.
        if haut <= bas:  # Coupe presque constante.
            haut = bas + 1.0  # Un HU d'écart, uniquement pour l'affichage.
        axes[ligne, 0].imshow(image_hu, cmap="gray", vmin=bas, vmax=haut)  # Avant le fenêtrage fixe.
        axes[ligne, 0].set_title(f"Avant\n{legende}\naffichage percentiles 1–99")  # Le percentile n'est pas la donnée sauvée.
        axes[ligne, 1].imshow(fenetree, cmap="gray", vmin=BORNE_HU_MIN, vmax=BORNE_HU_MAX)  # Fenêtre fixe, résolution native.
        axes[ligne, 1].set_title("Fenêtrage fixe\n[-1000, 1000] HU")  # Deuxième opération.
        axes[ligne, 2].imshow(normalisee, cmap="gray", vmin=0, vmax=1)  # Image identique à la coupe du .npy.
        axes[ligne, 2].set_title("Après\nnormalisation [0, 1]\n256 × 256 enregistrés")  # Produit conservé.
        for colonne in range(3):  # Les trois cases de la ligne.
            axes[ligne, colonne].axis("off")  # Pas d'axes numériques sur l'anatomie.
    figure.suptitle(f"{patient} — partition {figures['partition']} — coupe CT réelle")  # Provenance.
    chemin_planche = dossier / f"{patient}_avant_apres.png"  # Nom stable.
    figure.savefig(chemin_planche, dpi=120)  # PNG.
    plt.close(figure)  # Libère la figure.
    figure_hist, axe = plt.subplots(figsize=(8, 4), constrained_layout=True)  # Histogramme de la coupe médiane.
    axe.hist(figures["hu_50"].ravel(), bins=80, range=(-1200, 2000), color="0.35")  # Distribution HU observée.
    axe.axvline(BORNE_HU_MIN, color="tab:blue", linestyle="--", label="-1000 HU")  # Borne basse.
    axe.axvline(BORNE_HU_MAX, color="tab:red", linestyle="--", label="+1000 HU")  # Borne haute.
    axe.set_xlabel("Unités Hounsfield de la coupe médiane, avant fenêtrage")  # Axe physique.
    axe.set_ylabel("Nombre de voxels")  # Effectif.
    axe.set_title(f"{patient} — histogramme HU réel")  # Titre.
    axe.legend()  # Légende des bornes.
    chemin_hist = dossier / f"{patient}_histogramme_hu.png"  # Nom stable.
    figure_hist.savefig(chemin_hist, dpi=120)  # PNG.
    plt.close(figure_hist)  # Libère la figure.
    return [str(chemin_planche), str(chemin_hist)]  # Chemins écrits.


def sauver_planche_cohorte(entrees, dossier, titre):
    """Montre la coupe médiane normalisée relue dans chaque volume .npy."""
    if not entrees:  # Aucun volume : pas de planche vide présentée comme une cohorte.
        return None  # L'appelant notera l'absence.
    dossier = exiger_sur_f(dossier)  # F:.
    dossier.mkdir(parents=True, exist_ok=True)  # Dossier des figures.
    vignettes = []  # Coupes médianes, petites.
    for entree in entrees:  # Un volume réussi.
        volume = np.load(entree["chemin_npy"], allow_pickle=False)  # Relecture du fichier écrit.
        vignettes.append((entree["patient"], entree["partition"], np.array(volume[volume.shape[0] // 2])))  # Coupe du milieu.
        del volume  # Libère le volume complet.
    colonnes = 10 if len(vignettes) > 6 else 3  # Grille compacte dès que la cohorte dépasse six patients.
    lignes = int(np.ceil(len(vignettes) / colonnes))  # Nombre de rangées.
    figure, axes = plt.subplots(lignes, colonnes, figsize=(colonnes * 1.6, lignes * 1.7), constrained_layout=True)  # Planche.
    axes_plats = np.atleast_1d(axes).ravel()  # Une liste d'axes, même s'il n'y en a qu'un.
    for axe, (patient, part, image) in zip(axes_plats, vignettes):  # Une case par patient.
        axe.imshow(image, cmap="gray", vmin=0, vmax=1)  # Coupe telle que relue dans le .npy.
        axe.set_title(f"{patient}\n{part}", fontsize=8)  # Patient et part gelée.
        axe.axis("off")  # Pas d'axes.
    for axe in axes_plats[len(vignettes):]:  # Cases vides.
        axe.axis("off")  # Masquées.
    figure.suptitle(titre)  # Titre fourni par l'appelant, selon ce qui a réellement été enregistré.
    chemin = dossier / "cohorte_volumes_normalises.png"  # Nom stable.
    figure.savefig(chemin, dpi=80)  # PNG de taille modérée.
    plt.close(figure)  # Libère la mémoire.
    return str(chemin)  # Chemin pour le rapport.


def controler_repli_lidc(journal):
    """Vérifie que l'API LIDC répond, sans télécharger de pixel tant que le thorax LDCT est accessible."""
    requete = urllib.parse.urlencode({
        "Collection": COLLECTION_LIDC,  # Collection de repli.
        "PatientID": "LIDC-IDRI-0001",  # Un patient public, contrôle de joignabilité seulement.
        "format": "json",  # JSON.
    })  # Paramètres.
    url = f"{URL_API}/getSeries?{requete}"  # Aucun getImage dans cette fonction.
    series = obtenir_json(url, journal)  # Métadonnées seulement.
    series_ct = [
        serie for serie in series
        if serie.get("Modality") == "CT" and int(serie.get("ImageCount") or 0) > 20
    ]  # Vraie série CT, pas un topogramme de deux images.
    if not series_ct:  # Le contrôle doit voir au moins une série CT.
        raise RuntimeError("LIDC-IDRI répond mais aucune série CT > 20 images pour LIDC-IDRI-0001")  # Repli non opérationnel.
    serie = max(series_ct, key=lambda element: int(element.get("ImageCount") or 0))  # La plus complète, non téléchargée.
    return {
        "collection": COLLECTION_LIDC,  # Nom.
        "bascule": False,  # Le chemin LDCT est celui qui fournit les pixels.
        "telecharge": False,  # Aucun pixel LIDC.
        "api_joignable": True,  # La requête a réussi.
        "patient_controle": "LIDC-IDRI-0001",  # Patient du contrôle.
        "series_uid": serie.get("SeriesInstanceUID"),  # UID observé.
        "image_count": int(serie.get("ImageCount") or 0),  # Nombre annoncé, non vérifié par un téléchargement.
        "file_size": int(serie.get("FileSize") or 0),  # Taille annoncée.
        "licence_api": serie.get("LicenseName"),  # Licence renvoyée par l'API pour cette série, si le champ existe.
        "licence_uri": serie.get("LicenseURI"),  # URI renvoyée, si elle existe.
        "raison": "Le thorax LDCT public a répondu : aucune image LIDC n'est téléchargée.",  # Motif.
        "url_controle": url,  # Requête exacte, sans getImage.
    }  # Contrôle de disponibilité.


def ecrire_index(lignes, chemin):
    """Écrit l'index des coupes réellement prétraitées."""
    chemin = exiger_sur_f(chemin)  # F:.
    chemin.parent.mkdir(parents=True, exist_ok=True)  # Dossier.
    with chemin.open("w", newline="", encoding="utf-8-sig") as fichier:  # UTF-8 avec BOM.
        auteur = csv.DictWriter(fichier, fieldnames=COLONNES_INDEX, extrasaction="ignore")  # Colonnes fixes.
        auteur.writeheader()  # En-tête même si aucune coupe n'a été retenue.
        if lignes:  # Des coupes ont été produites.
            auteur.writerows(lignes)  # Toutes les coupes de cette exécution.
    return chemin  # Fichier écrit.


def ecrire_note_checkpoints(dossier):
    """Explique que ce dossier ne contient aucun poids, parce qu'aucun modèle n'est entraîné."""
    dossier = exiger_sur_f(dossier)  # F:.
    dossier.mkdir(parents=True, exist_ok=True)  # Le dossier doit exister.
    chemin = dossier / "NOTE.txt"  # Seul fichier attendu.
    chemin.write_text(
        "Aucun modèle n'est entraîné dans la partie A (données et partition).\n\n"
        "Ce dossier est réservé à d'éventuels poids ultérieurs. Aucun poids n'y est écrit :\n"
        "pas de bruit simulé, pas de paires bruitées/référence, pas de U-Net, pas de DDPM,\n"
        "pas de diffusion résiduelle, pas d'apprentissage.\n\n"
        "Ce fichier documente seulement cette absence.\n",
        encoding="utf-8",
    )  # Texte de consigne, sans chiffre de performance inventé.
    return chemin  # Fichier écrit.


def poids_modeles_trouves(racine):
    """Cherche des fichiers de poids. Leur présence contredirait le périmètre de la partie A."""
    suffixes = {".pt", ".pth", ".ckpt", ".onnx", ".h5", ".keras", ".safetensors"}  # Extensions de poids usuelles.
    trouves = []  # Chemins.
    for chemin in Path(racine).rglob("*"):  # Tout le projet.
        if not chemin.is_file():  # Ignore les dossiers.
            continue  # Suite.
        if chemin.suffix.lower() in suffixes:  # Extension de poids.
            trouves.append(str(chemin))  # Signalé.
    return trouves  # Liste vide si le périmètre est respecté.


def tests_index(index, protocole, formes):
    """L'index doit suivre la partition gelée et la longueur relue de chaque volume."""
    problemes = []  # Descriptions courtes des écarts.
    par_patient = {}  # Patient → lignes d'index.
    for ligne in index:  # Chaque coupe enregistrée.
        patient = ligne["patient_id"]  # Identifiant.
        par_patient.setdefault(patient, []).append(ligne)  # Groupe.
        parts = [nom for nom in ("train", "validation", "test") if patient in protocole[nom]]  # Parts du gel.
        if parts != [ligne["partition"]]:  # La colonne partition doit être l'unique part du patient.
            problemes.append(f"{patient} : part index {ligne['partition']} contre gel {parts}")  # Incohérence.
        if ligne["paire_bruitee_reference"] != "non":  # Cette étape n'apparie rien.
            problemes.append(f"{patient} : une paire est marquée autrement que non")  # Hors périmètre.
    for patient, lignes in par_patient.items():  # Contrôle de l'ordre dans le volume.
        indices = [ligne["index_dans_npy"] for ligne in lignes]  # Positions annoncées.
        if indices != list(range(len(lignes))):  # Doit être 0, 1, …, N-1 sans trou.
            problemes.append(f"{patient} : index_dans_npy incohérent")  # Écart.
        if patient in formes and formes[patient] != len(lignes):  # La relecture du .npy fait foi.
            problemes.append(f"{patient} : {len(lignes)} lignes d'index pour un volume de {formes[patient]} coupes")  # Écart.
    for patient, longueur in formes.items():  # Chaque volume relu doit avoir ses lignes.
        if patient not in par_patient:  # Volume sans index.
            problemes.append(f"{patient} : volume relu absent de l'index")  # Écart.
        elif longueur != len(par_patient[patient]):  # Déjà couvert ci-dessus, gardé pour les deux sens.
            pass  # Le message précédent suffit.
    return {
        "nom": "index_coherent",  # Nom du test.
        "ok": len(problemes) == 0,  # Vrai si aucun écart.
        "detail": {"problemes": problemes[:30], "nombre_problemes": len(problemes), "patients_indexes": len(par_patient)},  # Extraits.
    }  # Un test.


def relecture_volumes(entrees):
    """Relit chaque .npy et contrôle dtype float32, forme (N, 256, 256) et valeurs dans [0, 1]."""
    formes = {}  # Patient → nombre de coupes relu.
    problemes = []  # Écarts.
    bornes = {}  # Patient → min et max relus.
    for entree in entrees:  # Volumes déclarés réussis.
        chemin = Path(entree["chemin_npy"])  # Fichier.
        patient = entree["patient"]  # Identifiant.
        try:  # Un fichier illisible est un échec de relecture, pas un volume valide.
            volume = np.load(chemin, allow_pickle=False)  # Relecture indépendante de la mémoire qui a servi à l'écrire.
        except Exception as erreur:  # np.load a échoué.
            problemes.append(f"{patient} : relecture impossible ({erreur})")  # Noté.
            continue  # Volume suivant.
        forme_ok = volume.ndim == 3 and volume.shape[1:] == (TAILLE_IMAGE, TAILLE_IMAGE) and volume.shape[0] > 0  # Forme.
        type_ok = volume.dtype == np.float32  # Type imposé.
        fini = bool(np.isfinite(volume).all())  # Pas de NaN.
        if not fini:  # Valeurs non numériques.
            problemes.append(f"{patient} : valeurs non finies")  # Noté.
            min_v, max_v = None, None  # Bornes non définies.
        else:  # Bornes réelles.
            min_v = float(volume.min())  # Minimum relu.
            max_v = float(volume.max())  # Maximum relu.
            if min_v < 0 or max_v > 1:  # Hors de l'intervalle de la normalisation.
                problemes.append(f"{patient} : valeurs relues [{min_v}, {max_v}] hors [0, 1]")  # Noté.
        if not forme_ok or not type_ok:  # Forme ou type inattendu.
            problemes.append(f"{patient} : forme {tuple(volume.shape)} dtype {volume.dtype}")  # Noté.
        else:  # Forme exploitable.
            formes[patient] = int(volume.shape[0])  # N relu.
        bornes[patient] = {
            "min": min_v,  # Minimum relu, ou None si les valeurs ne sont pas finies.
            "max": max_v,  # Maximum relu.
            "dtype": str(volume.dtype),  # dtype relu.
            "forme": [int(valeur) for valeur in volume.shape],  # Forme relue, entiers Python.
        }  # Trace de la relecture de fin.
        del volume  # Libère ce volume avant le suivant.
    return formes, bornes, {
        "nom": "volumes_relus_dans_0_1",  # Nom du test.
        "ok": len(problemes) == 0 and len(formes) == len(entrees),  # Tous les volumes annoncés passent.
        "detail": {"problemes": problemes[:30], "nombre_problemes": len(problemes), "volumes": len(formes)},  # Extraits.
    }  # Formes, bornes et test.


def ligne_index(patient, part, uid, chemin_volume, index_coupe, coupe):
    """Construit une ligne d'index à partir d'une coupe réellement lue."""
    return {
        "patient_id": patient,  # Patient de la coupe.
        "partition": part,  # Part gelée avant les pixels.
        "series_uid": uid,  # Série source.
        "sop_uid": coupe["sop_uid"],  # Coupe source.
        "numero_instance": coupe["numero_instance"],  # InstanceNumber.
        "position_z_mm": coupe["position_z"],  # Z utilisé pour trier.
        "index_dans_npy": index_coupe,  # Ligne du volume.
        "chemin_npy": str(chemin_volume),  # Fichier du volume.
        "lignes_origine": coupe["lignes"],  # Hauteur native.
        "colonnes_origine": coupe["colonnes"],  # Largeur native.
        "espacement_ligne_mm": coupe["espacement_mm"][0],  # PixelSpacing des lignes.
        "espacement_colonne_mm": coupe["espacement_mm"][1],  # PixelSpacing des colonnes.
        "espacement_ligne_apres_mm": coupe["espacement_mm"][0] * coupe["lignes"] / TAILLE_IMAGE,  # Échelle après 256, calculée.
        "espacement_colonne_apres_mm": coupe["espacement_mm"][1] * coupe["colonnes"] / TAILLE_IMAGE,  # Même calcul en colonnes.
        "epaisseur_mm": coupe["epaisseur_mm"],  # SliceThickness lu, ou NaN.
        "rescale_slope": coupe["pente"],  # Pente lue.
        "rescale_intercept": coupe["intercept"],  # Intercept lu.
        "hu_min": coupe["hu_min"],  # Minimum HU de la coupe.
        "hu_max": coupe["hu_max"],  # Maximum HU de la coupe.
        "ecart_lut_hu": coupe["ecart_lut_hu"],  # Écart formule contre apply_modality_lut.
        "paire_bruitee_reference": "non",  # Aucune paire n'est créée.
    }  # Ligne complète.


def volume_entete_compatible(chemin, nombre_annonce):
    """Vrai si l'en-tête .npy annonce un float32 (N, 256, 256) proche du nombre de DICOM.

    Seul l'en-tête est lu. Ce test sert à traiter d'abord les patients encore
    incomplets. Il ne déclare pas le volume valide : la relecture complète
    reste faite plus loin.
    """
    chemin = Path(chemin)  # Chemin du volume.
    if not chemin.is_file() or chemin.stat().st_size < 128:  # Fichier absent ou trop court pour un en-tête NPY.
        return False  # À traiter en priorité.
    try:  # Un en-tête illisible n'est pas un volume compatible.
        with chemin.open("rb") as fichier:  # Lecture binaire du seul en-tête.
            version = np.lib.format.read_magic(fichier)  # Version du format .npy.
            if version == (1, 0):  # Ancien en-tête.
                forme, _fortran, dtype = np.lib.format.read_array_header_1_0(fichier)  # Forme et type.
            else:  # En-tête actuel.
                forme, _fortran, dtype = np.lib.format.read_array_header_2_0(fichier)  # Forme et type.
    except Exception:  # En-tête tronqué, comme lors d'une coupure disque en cours d'écriture.
        return False  # Le patient sera retraité.
    if dtype != np.dtype(np.float32):  # Le volume enregistré doit être float32.
        return False  # Incompatible.
    if len(forme) != 3 or int(forme[1]) != TAILLE_IMAGE or int(forme[2]) != TAILLE_IMAGE:  # (N, 256, 256).
        return False  # Incompatible.
    n = int(forme[0])  # Nombre de coupes annoncé par l'en-tête.
    if n <= 0 or nombre_annonce <= 0:  # Effectif inutilisable.
        return False  # Incompatible.
    return (nombre_annonce - n) <= 0.05 * nombre_annonce  # Au plus 5 % de coupes écartées, comme la règle de série.


def chemin_meta_patient(dossiers, patient):
    """Bilan JSON d'une série déjà réussie. Ce n'est pas une copie des pixels."""
    return dossiers["processed"] / f"{patient}.meta.json"  # À côté du .npy du même patient.


def sauver_meta_serie(dossiers, stats, lignes):
    """Enregistre le bilan réel d'une série réussie pour une reprise ultérieure."""
    chemin = exiger_sur_f(chemin_meta_patient(dossiers, stats["patient_id"]))  # Toujours sur F:.
    chemin.parent.mkdir(parents=True, exist_ok=True)  # Dossier des volumes.
    contenu = {"stats": stats, "lignes": lignes}  # Bilan et index, sans les matrices HU.
    chemin.write_text(
        json.dumps(contenu, ensure_ascii=False, default=convertir_json), encoding="utf-8"
    )  # Texte relu à la reprise. Les nombres viennent du traitement qui vient de réussir.
    return chemin  # Fichier écrit.


def ligne_depuis_meta(ligne, part):
    """Reprend une ligne d'index déjà écrite, en imposant la part gelée."""
    return {
        "patient_id": ligne["patient_id"],  # Patient relu.
        "partition": part,  # Part du gel, pas un nouveau tirage.
        "series_uid": ligne["series_uid"],  # Série.
        "sop_uid": ligne["sop_uid"],  # Coupe.
        "numero_instance": ligne["numero_instance"],  # InstanceNumber.
        "position_z_mm": ligne["position_z_mm"],  # Z.
        "index_dans_npy": ligne["index_dans_npy"],  # Ligne du volume.
        "chemin_npy": ligne["chemin_npy"],  # Fichier.
        "lignes_origine": ligne["lignes_origine"],  # Hauteur native.
        "colonnes_origine": ligne["colonnes_origine"],  # Largeur native.
        "espacement_ligne_mm": ligne["espacement_ligne_mm"],  # PixelSpacing.
        "espacement_colonne_mm": ligne["espacement_colonne_mm"],  # PixelSpacing.
        "espacement_ligne_apres_mm": ligne["espacement_ligne_apres_mm"],  # Après 256.
        "espacement_colonne_apres_mm": ligne["espacement_colonne_apres_mm"],  # Après 256.
        "epaisseur_mm": ligne["epaisseur_mm"],  # Épaisseur.
        "rescale_slope": ligne["rescale_slope"],  # Pente lue à la création du volume.
        "rescale_intercept": ligne["rescale_intercept"],  # Intercept lu à la création.
        "hu_min": ligne["hu_min"],  # Minimum HU enregistré.
        "hu_max": ligne["hu_max"],  # Maximum HU enregistré.
        "ecart_lut_hu": ligne.get("ecart_lut_hu", ligne.get("ecart_hu_pydicom")),  # Écart formule / LUT.
        "paire_bruitee_reference": "non",  # Aucune paire.
    }  # Ligne au format de l'index de cette exécution.


def tenter_reprise_volume(patient, part, uid, nombre_annonce, chemins, dossiers, journal, zip_present):
    """Réutilise un volume déjà contrôlé au lieu de relire tous les pixels.

    Le .npy est relu dans cette exécution. Trois coupes réelles repassent par
    la formule HU et apply_modality_lut. Si un contrôle échoue, l'appelant
    recalcule le volume entier.
    """
    try:  # Toute incohérence renvoie None et déclenche le calcul complet.
        chemin_npy = dossiers["processed"] / f"{patient}.npy"  # Volume attendu.
        chemin_meta = dossiers["processed"] / f"{patient}.meta.json"  # Bilan de la création du volume.
        figures = [
            dossiers["figures"] / f"{patient}_avant_apres.png",  # Planche.
            dossiers["figures"] / f"{patient}_histogramme_hu.png",  # Histogramme.
        ]  # Les deux PNG demandés.
        if not chemin_npy.exists() or not chemin_meta.exists():  # Sans volume ou sans bilan, on recalcule.
            return None  # Pas une reprise.
        if any((not chemin.exists()) or chemin.stat().st_size < 1000 for chemin in figures):  # Figures absentes ou vides.
            return None  # On les refera avec les pixels.
        meta = json.loads(chemin_meta.read_text(encoding="utf-8"))  # Bilan relu sur le disque.
        if isinstance(meta.get("stats"), dict) and isinstance(meta.get("lignes"), list):  # Format écrit par sauver_meta_serie.
            lignes_src = meta["lignes"]  # Index emboîté.
            meta = meta["stats"]  # Bilan.
        else:  # Bilan plat, avec la clé lignes_index.
            lignes_src = meta.get("lignes_index") or []  # Index plat.
        if meta.get("partition") != part or str(meta.get("series_uid")) != str(uid):  # Le gel ou la série a changé.
            return None  # Recalcul.
        if int(meta.get("image_count_api") or -1) != int(nombre_annonce):  # L'API de cette exécution ne coïncide plus.
            return None  # Recalcul.
        if int(meta.get("dicom_ct_lus") or -1) != len(chemins):  # Le décompte DICOM de cette exécution.
            return None  # Recalcul.
        ecart_meta = meta.get("ecart_lut_hu_max", meta.get("ecart_hu_pydicom_max"))  # Écart enregistré sur toutes les coupes.
        if ecart_meta is None or float(ecart_meta) > 0.1:  # Seuil non respecté dans le bilan.
            return None  # Recalcul.
        volume = np.load(chemin_npy, allow_pickle=False)  # Relecture du volume dans cette exécution.
        forme_ok = volume.dtype == np.float32 and volume.ndim == 3 and tuple(volume.shape[1:]) == (TAILLE_IMAGE, TAILLE_IMAGE)  # Forme.
        if not forme_ok or int(volume.shape[0]) != int(meta.get("coupes_enregistrees") or -1):  # Incohérent avec le bilan.
            return None  # Recalcul.
        if (not np.isfinite(volume).all()) or float(volume.min()) < 0 or float(volume.max()) > 1:  # Hors [0, 1].
            return None  # Recalcul.
        echantillon = [chemins[0], chemins[len(chemins) // 2], chemins[-1]]  # Trois coupes réelles, pas une image fictive.
        ecarts = []  # Écarts LUT de cet échantillon, mesurés maintenant.
        for chemin in echantillon:  # Chaque coupe témoin.
            coupe = lire_coupe(chemin)  # Formule, LUT, fenêtre.
            if coupe is None or coupe["ecart_lut_hu"] > 0.1:  # Localizer ou écart trop grand.
                return None  # Recalcul complet.
            ecarts.append(coupe["ecart_lut_hu"])  # Écart observé.
        if len(lignes_src) != int(volume.shape[0]):  # L'index doit décrire chaque ligne du volume relu.
            return None  # Recalcul.
        lignes = [ligne_depuis_meta(ligne, part) for ligne in lignes_src]  # Même part gelée.
        if [ligne["index_dans_npy"] for ligne in lignes] != list(range(len(lignes))):  # 0..N-1.
            return None  # Recalcul.
        stats = {
            "patient_id": patient,  # Identifiant.
            "partition": part,  # Part gelée.
            "series_uid": uid,  # Série.
            "series_description": meta.get("series_description", "Full Dose Images"),  # Libellé connu.
            "url": meta.get("url"),  # URL enregistrée lors du téléchargement.
            "image_count_api": int(nombre_annonce),  # Annonce de cette exécution.
            "dicom_ct_lus": len(chemins),  # Décompte relu maintenant.
            "dicom_deja_presents": True,  # Pas un nouveau téléchargement.
            "telechargement_effectue": False,  # Aucun ZIP demandé.
            "zip_present_apres": zip_present,  # Constat.
            "zip_supprime_verifie": not zip_present,  # Vrai si le ZIP n'est plus là.
            "succes": True,  # Les contrôles de reprise ont passé.
            "empreinte_traitement": EMPREINTE_TRAITEMENT,  # Recette.
            "paires_creees": False,  # Hors périmètre.
            "bruit_simule": False,  # Hors périmètre.
            "reprise_volume": True,  # Les pixels n'ont pas tous été relus. Le volume et trois coupes l'ont été.
            "coupes_ecartees_non_axiales": int(meta.get("coupes_ecartees_non_axiales") or 0),  # Valeur du bilan relu.
            "coupes_enregistrees": int(volume.shape[0]),  # N relu.
            "forme_npy": [int(valeur) for valeur in volume.shape],  # Forme relue.
            "dtype_npy": "float32",  # Type relu.
            "sha256_npy": empreinte_sha256(chemin_npy),  # Empreinte relue maintenant.
            "chemin_npy": str(chemin_npy),  # Chemin.
            "hu_min": meta.get("hu_min"),  # Minimum HU du bilan de création, relu dans le fichier.
            "hu_max": meta.get("hu_max"),  # Maximum HU relu dans le bilan.
            "hu_moyenne": meta.get("hu_moyenne"),  # Moyenne relue dans le bilan.
            "fraction_sous_fenetre": meta.get("fraction_sous_fenetre"),  # Fraction relue.
            "fraction_sur_fenetre": meta.get("fraction_sur_fenetre"),  # Fraction relue.
            "ecart_lut_hu_max": max(float(ecart_meta), max(ecarts)),  # Le plus grand des deux contrôles.
            "ecart_lut_echantillon": max(ecarts),  # Mesuré dans cette exécution sur trois coupes.
            "constructeur": meta.get("constructeur"),  # Relu.
            "noyau": meta.get("noyau"),  # Relu.
            "pente": meta.get("pente"),  # Relu.
            "intercept": meta.get("intercept"),  # Relu. Non inventé : il vient du bilan issu des DICOM.
            "figures": [str(chemin) for chemin in figures],  # PNG présents.
            "brut_dicom_conserve": True,  # Les DICOM restent.
            "relecture_npy_min": float(volume.min()),  # Minimum du volume, cette exécution.
            "relecture_npy_max": float(volume.max()),  # Maximum du volume, cette exécution.
        }  # Bilan de reprise.
        del volume  # Libère la matrice.
        journal.ligne(
            f"  volume existant relu {stats['forme_npy']}, "
            f"écart LUT échantillon {stats['ecart_lut_echantillon']} HU, pas de nouveau téléchargement"
        )  # Trace.
        return stats, lignes  # L'appelant n'a pas à relire les autres coupes.
    except Exception as erreur:  # Bilan illisible ou coupe témoin refusée.
        journal.ligne(f"  reprise du volume impossible ({erreur}), recalcul des coupes")  # On ne masque pas l'échec.
        return None  # Calcul complet.


def traiter_serie(serie, protocole, dossiers, journal, description_attendue, prefixe_attendu):
    """Télécharge si nécessaire, contrôle les DICOM, enregistre le volume. Ne supprime pas les DICOM.

    Le ZIP est supprimé seulement après CRC valide, extraction, et nombre de
    DICOM CT égal à ImageCount. Sinon le ZIP reste sur le disque et la série
    est marquée en échec.
    """
    patient = str(serie["PatientID"])  # Identifiant.
    uid = str(serie["SeriesInstanceUID"])  # Série demandée à getImage.
    nombre_annonce = int(serie["ImageCount"])  # ImageCount de l'API, relu dans l'objet de cette exécution.
    description = str(serie.get("SeriesDescription") or "")  # Doit coincider avec le filtre si un filtre est exigé.
    part = partition_de(protocole, patient)  # Part déjà gelée.
    dossier_patient = dossiers["raw"] / patient  # Racine du patient dans data/raw.
    dossier_dicom = dossier_patient / "dicom"  # DICOM extraits, conservés.
    chemin_zip = dossier_patient / f"{uid}.zip"  # Archive temporaire.
    url = f"{URL_API}/getImage?{urllib.parse.urlencode({'SeriesInstanceUID': uid})}"  # Endpoint public.
    stats = {
        "patient_id": patient,  # Identifiant.
        "partition": part,  # Part gelée.
        "series_uid": uid,  # UID.
        "series_description": description,  # Libellé API.
        "url": url,  # URL exacte.
        "image_count_api": nombre_annonce,  # Annonce de cette exécution.
        "succes": False,  # Devient vrai seulement en fin de traitement.
        "empreinte_traitement": EMPREINTE_TRAITEMENT,  # Recette.
        "paires_creees": False,  # Hors périmètre.
        "bruit_simule": False,  # Hors périmètre.
    }  # Bilan initial, complété ensuite.
    lignes = []  # Index de cette série, vide tant que le volume n'est pas écrit.
    if description_attendue is not None and description != description_attendue:  # Défense : pas de projection par erreur.
        raise RuntimeError(f"{patient} : description {description!r} refusée")  # Série non conforme au filtre.
    if prefixe_attendu is not None and not patient.startswith(prefixe_attendu):  # Défense : pas de foie ni de tête.
        raise RuntimeError(f"{patient} : préfixe refusé")  # Série hors cohorte.
    journal.ligne(f"Patient {patient} ({part}), {nombre_annonce} coupes annoncées, série {uid}")  # Début de série.
    chemins = lister_dicom_ct(dossier_patient)  # DICOM déjà extraits, à la racine du patient ou dans dicom/.
    reprise_dicom = len(chemins) == nombre_annonce and nombre_annonce > 0  # Le décompte égale ImageCount : pas de nouveau ZIP.
    if reprise_dicom:  # Les fichiers sont déjà là et le nombre coïncide avec l'API de cette exécution.
        journal.ligne(f"  {len(chemins)} DICOM CT déjà extraits, égaux à ImageCount : pas de nouveau téléchargement")  # Reprise.
        stats["dicom_deja_presents"] = True  # On ne prétend pas avoir téléchargé pendant cette passe.
        stats["telechargement_effectue"] = False  # Aucun octet de ZIP n'a été demandé.
        if chemin_zip.exists():  # Un ZIP traîne à côté de DICOM déjà complets.
            try:  # On ne l'efface que si son CRC est valide.
                with zipfile.ZipFile(chemin_zip) as archive:  # Ouvre.
                    defectueux = archive.testzip()  # CRC.
                if defectueux is None:  # CRC bon, et les DICOM sont déjà au bon nombre.
                    stats["zip_supprime_verifie"] = supprimer_zip_verifie(chemin_zip)  # Suppression contrôlée.
                else:  # CRC mauvais : on garde le ZIP et on le dit.
                    stats["zip_supprime_verifie"] = False  # Conservé.
                    stats["zip_crc"] = f"invalide ({defectueux}), ZIP conservé"  # Motif.
            except Exception as erreur_zip:  # ZIP illisible.
                stats["zip_supprime_verifie"] = False  # Conservé.
                stats["zip_crc"] = f"illisible ({erreur_zip}), ZIP conservé"  # Motif.
        else:  # Pas de ZIP résiduel.
            stats["zip_supprime_verifie"] = False  # Rien à supprimer maintenant.
            stats["zip_absent"] = True  # Déjà absent, constaté par exists().
    else:  # Il faut une archive, soit déjà présente et valide, soit à télécharger.
        stats["dicom_deja_presents"] = False  # Le décompte local ne suffit pas.
        try:  # Toute erreur de ZIP laisse le ZIP en place s'il est complet, et n'efface pas les DICOM.
            if chemin_zip.exists() and chemin_zip.stat().st_size > 1024:  # Archive locale à contrôler avant de la retélécharger.
                journal.ligne("  ZIP local présent, contrôle CRC avant de décider")  # Pas un second téléchargement d'emblée.
                try:  # Le CRC décide.
                    with zipfile.ZipFile(chemin_zip) as archive:  # Ouvre.
                        defectueux = archive.testzip()  # CRC.
                    if defectueux is not None:  # Mauvais CRC.
                        raise RuntimeError(f"CRC invalide ({defectueux})")  # Bascule vers un nouveau téléchargement.
                    preuve = {
                        "octets": chemin_zip.stat().st_size,  # Taille relue.
                        "taille_disque": chemin_zip.stat().st_size,  # Même valeur, explicitement relue.
                        "sha256": empreinte_sha256(chemin_zip),  # Empreinte relue.
                        "reprise_zip": True,  # Pas un téléchargement de cette passe.
                    }  # Preuve du fichier local.
                    stats["telechargement_effectue"] = False  # On n'a pas retéléchargé.
                except Exception as erreur_locale:  # CRC faux ou ZIP tronqué.
                    journal.ligne(f"  ZIP local inutilisable ({erreur_locale}), nouveau téléchargement")  # Trace.
                    if chemin_zip.exists():  # On remplace le fichier inutilisable.
                        chemin_zip.unlink()  # Ce n'était pas un ZIP vérifié.
                    preuve = telecharger_serie(uid, chemin_zip, journal)  # v1, puis v2 si v1 échoue.
                    preuve["reprise_zip"] = False  # Téléchargement de cette passe.
                    stats["telechargement_effectue"] = True  # Des octets ont été reçus.
            else:  # Aucune archive locale exploitable.
                preuve = telecharger_serie(uid, chemin_zip, journal)  # v1, puis v2 si v1 échoue.
                preuve["reprise_zip"] = False  # Premier fichier.
                stats["telechargement_effectue"] = True  # Reçu maintenant.
            stats["sha256_zip"] = preuve["sha256"]  # Empreinte connue avant extraction.
            stats["octets_zip"] = preuve["octets"]  # Taille connue.
            stats["url"] = preuve.get("url", url)  # v1, ou v2 si v1 n'a pas livré l'archive.
            stats["reprise_zip"] = preuve["reprise_zip"]  # Origine du fichier.
            extraire_archive(chemin_zip, dossier_dicom)  # CRC déjà refait dans extraire_archive, puis extraction.
            chemins = lister_dicom_ct(dossier_patient)  # Décompte après extraction, en-têtes relus dans tout le dossier patient.
            stats["dicom_ct_lus"] = len(chemins)  # Nombre observé.
            if len(chemins) != nombre_annonce:  # Le critère de suppression du ZIP n'est pas rempli.
                stats["zip_supprime_verifie"] = False  # Le ZIP reste.
                stats["zip_present_apres"] = chemin_zip.exists()  # Constat.
                raise RuntimeError(
                    f"{patient} : {len(chemins)} DICOM CT pour {nombre_annonce} annoncés ; ZIP conservé"
                )  # Échec de série. Les DICOM déjà écrits ne sont pas supprimés.
            stats["zip_supprime_verifie"] = supprimer_zip_verifie(chemin_zip)  # CRC ok, extraction faite, décompte égal.
            if not stats["zip_supprime_verifie"]:  # unlink n'a pas suffi.
                raise RuntimeError(f"{patient} : le ZIP devrait être supprimé mais il est encore présent")  # On ne le déclare pas effacé.
        except EspaceReserveAtteint:  # Arrêt de cohorte.
            raise  # Propage sans transformer en simple échec de série.
    stats["dicom_ct_lus"] = len(chemins)  # Décompte final des en-têtes CT.
    stats["zip_present_apres"] = chemin_zip.exists()  # Constat après la décision de suppression.
    if len(chemins) != nombre_annonce:  # Sécurité si le chemin de reprise a été contourné.
        raise RuntimeError(f"{patient} : décompte DICOM {len(chemins)} ≠ ImageCount {nombre_annonce}")  # Refus du volume.
    reprise = tenter_reprise_volume(
        patient, part, uid, nombre_annonce, chemins, dossiers, journal, chemin_zip.exists()
    )  # Volume déjà mesuré : relecture du .npy et de trois coupes, pas de nouveau ZIP.
    if reprise is not None:  # Empreinte, forme et bornes viennent d'être contrôlées.
        return reprise  # Pas de second calcul des HU.
    if chemins:  # Au moins un fichier : on note l'orientation de la première coupe pour le journal.
        premiere = pydicom.dcmread(str(chemins[0]), stop_before_pixels=True, force=False)  # En-tête seul.
        stats["image_type_premiere_coupe"] = [str(element) for element in getattr(premiere, "ImageType", [])]  # Image Type lu.
        if "ImageOrientationPatient" in premiere:  # Présent.
            stats["orientation_premiere_coupe"] = [float(valeur) for valeur in premiere.ImageOrientationPatient]  # Six cosinus.
    coupes = []  # Coupes axiales conservées.
    ecartees = 0  # LOCALIZER ou non axiales.
    for chemin in chemins:  # Chaque DICOM CT.
        coupe = lire_coupe(chemin)  # HU, comparaison LUT, fenêtre, ou None.
        if coupe is None:  # Exclusion documentée.
            ecartees += 1  # Compteur.
            continue  # Coupe suivante.
        coupes.append(coupe)  # Acceptée.
    stats["coupes_ecartees_non_axiales"] = ecartees  # LOCALIZER et non axiales.
    if ecartees > 0.05 * len(chemins):  # Plus de 5 % : la série ne ressemble pas à une pile axiale pleine dose.
        raise RuntimeError(f"{patient} : {ecartees} coupes non axiales sur {len(chemins)} ; volume non enregistré")  # DICOM conservés.
    if not coupes:  # Rien à empiler.
        raise RuntimeError(f"{patient} : aucune coupe axiale")  # Échec.
    sops = [coupe["sop_uid"] for coupe in coupes]  # Identifiants.
    if len(sops) != len(set(sops)):  # Doublon.
        raise RuntimeError(f"{patient} : SOPInstanceUID dupliqué")  # Volume ambigu.
    coupes.sort(key=lambda coupe: (coupe["position_z"], coupe["numero_instance"]))  # Ordre anatomique.
    zs = [coupe["position_z"] for coupe in coupes]  # Positions après tri.
    if zs != sorted(zs):  # Le tri a échoué.
        raise RuntimeError(f"{patient} : positions z non ordonnées")  # Refus.
    volume = np.stack([coupe["normalisee_256"] for coupe in coupes], axis=0)  # (N, 256, 256).
    volume = np.ascontiguousarray(volume, dtype=np.float32)  # float32 contigu.
    if volume.ndim != 3 or volume.shape[1:] != (TAILLE_IMAGE, TAILLE_IMAGE):  # Forme imposée.
        raise RuntimeError(f"forme inattendue {volume.shape}")  # Pas d'enregistrement.
    if float(volume.min()) < 0 or float(volume.max()) > 1:  # Intervalle.
        raise RuntimeError(f"volume hors [0, 1] pour {patient}")  # Refus.
    dossiers["processed"].mkdir(parents=True, exist_ok=True)  # Dossier des volumes.
    chemin_volume = exiger_sur_f(dossiers["processed"] / f"{patient}.npy")  # Un fichier par patient.
    np.save(chemin_volume, volume)  # Écriture.
    volume_relu = np.load(chemin_volume, allow_pickle=False)  # Relecture immédiate.
    if volume_relu.dtype != np.float32 or volume_relu.shape != volume.shape or not np.allclose(volume_relu, volume):  # Contrôle.
        raise RuntimeError(f"relecture NPY incohérente pour {patient}")  # Le fichier n'est pas déclaré valide.
    del volume_relu  # Libère la copie relue.
    ecart_max = max(coupe["ecart_lut_hu"] for coupe in coupes)  # Plus grand écart LUT de la série.
    if ecart_max > 0.1:  # Seuil imposé. lire_coupe a déjà refusé une coupe au-dessus, ceci est une seconde barrière.
        raise RuntimeError(f"{patient} : écart LUT {ecart_max} HU")  # Échec.
    i25 = len(coupes) // 4  # Indice du premier quart.
    i50 = len(coupes) // 2  # Indice médian.
    i75 = (3 * len(coupes)) // 4  # Indice des trois quarts.
    figures = {
        "hu_25": coupes[i25]["hu"],  # HU natifs.
        "hu_50": coupes[i50]["hu"],  # HU natifs.
        "hu_75": coupes[i75]["hu"],  # HU natifs.
        "norm_25": coupes[i25]["normalisee_256"],  # Version enregistrée.
        "norm_50": coupes[i50]["normalisee_256"],  # Version enregistrée.
        "norm_75": coupes[i75]["normalisee_256"],  # Version enregistrée.
        "patient": patient,  # Titre.
        "partition": part,  # Titre.
    }  # Trois coupes pour la planche.
    chemins_figures = sauver_figures(figures, dossiers["figures"])  # PNG tant que les HU sont en mémoire.
    del figures  # Libère les matrices HU de la planche.
    for index_coupe, coupe in enumerate(coupes):  # index_coupe est la ligne du .npy.
        lignes.append(ligne_index(patient, part, uid, chemin_volume, index_coupe, coupe))  # Une ligne par coupe axiale.
    stats.update({
        "succes": True,  # Toutes les barrières ont passé.
        "coupes_enregistrees": int(volume.shape[0]),  # N.
        "forme_npy": [int(valeur) for valeur in volume.shape],  # Forme écrite, entiers Python.
        "dtype_npy": "float32",  # Type écrit.
        "sha256_npy": empreinte_sha256(chemin_volume),  # Empreinte du volume.
        "chemin_npy": str(chemin_volume),  # Chemin.
        "hu_min": min(coupe["hu_min"] for coupe in coupes),  # Minimum HU de la série.
        "hu_max": max(coupe["hu_max"] for coupe in coupes),  # Maximum HU.
        "hu_moyenne": float(sum(coupe["hu_somme"] for coupe in coupes) / sum(coupe["voxels"] for coupe in coupes)),  # Moyenne.
        "fraction_sous_fenetre": float(
            sum(coupe["voxels_sous_fenetre"] for coupe in coupes) / sum(coupe["voxels"] for coupe in coupes)
        ),  # Part saturée à -1000 avant fenêtre.
        "fraction_sur_fenetre": float(
            sum(coupe["voxels_sur_fenetre"] for coupe in coupes) / sum(coupe["voxels"] for coupe in coupes)
        ),  # Part saturée à +1000.
        "ecart_lut_hu_max": ecart_max,  # Max des écarts de coupes.
        "constructeur": coupes[0]["constructeur"],  # Constructeur de la première coupe axiale.
        "noyau": coupes[0]["noyau"],  # Noyau.
        "pente": coupes[0]["pente"],  # RescaleSlope observé.
        "intercept": coupes[0]["intercept"],  # RescaleIntercept observé.
        "figures": chemins_figures,  # PNG de ce patient.
        "licences_fichiers": chercher_textes_licence(dossier_patient),  # Fichiers de licence extraits, s'il y en a.
        "brut_dicom_conserve": True,  # Les DICOM originaux ne sont pas supprimés.
    })  # Bilan de série.
    del coupes  # Libère les HU natifs.
    del volume  # Libère le volume en mémoire. Le fichier reste.
    journal.ligne(
        f"  volume {stats['forme_npy']} écrit, DICOM conservés, "
        f"ZIP présent={stats['zip_present_apres']}, écart LUT max {ecart_max} HU"
    )  # Fin de série.
    sauver_meta_serie(dossiers, stats, lignes)  # Bilan réel, pour sauter ce patient à la prochaine reprise.
    return stats, lignes  # Preuves de cette série.


def taille_dossier(dossier):
    """Nombre de fichiers et somme des tailles relues sous un dossier."""
    total = 0  # Octets.
    nombre = 0  # Fichiers.
    if not Path(dossier).exists():  # Dossier absent.
        return 0, 0  # Rien.
    for chemin in Path(dossier).rglob("*"):  # Parcours.
        if chemin.is_file():  # Fichier seulement.
            total += chemin.stat().st_size  # Taille relue.
            nombre += 1  # Compteur.
    return total, nombre  # Somme et effectif.


def versions_logicielles():
    """Versions réellement importées pendant cette exécution."""
    return {
        "python": sys.version.split()[0],  # Version courte.
        "numpy": np.__version__,  # NumPy.
        "pydicom": pydicom.__version__,  # pydicom.
        "pillow": PIL.__version__,  # Pillow.
        "matplotlib": matplotlib.__version__,  # Matplotlib.
    }  # Pour le rapport.


def construire_rapport(etat):
    """Assemble le rapport à partir des mesures accumulées. N'ajoute pas de comptage fait à la main."""
    series = etat["series"]  # Bilans de séries.
    reussies = [serie for serie in series if serie.get("succes")]  # Volumes écrits.
    echecs = [serie for serie in series if not serie.get("succes")]  # Séries tentées sans volume valide.
    return {
        "date_utc": maintenant_utc(),  # Heure d'écriture du rapport.
        "empreinte_traitement": EMPREINTE_TRAITEMENT,  # Recette.
        "versions": etat["versions"],  # Bibliothèques importées.
        "racine": str(etat["racine"]),  # Dossier du projet.
        "chemins": {cle: str(valeur) for cle, valeur in etat["dossiers"].items()},  # Dossiers imposés.
        "espace_f_avant_octets": etat["espace_f_avant"],  # Mesure du début.
        "espace_f_apres_octets": etat.get("espace_f_apres"),  # Mesure de la fin, juste avant ce fichier.
        "espace_c_avant_octets": etat["espace_c_avant"],  # Témoin : le jeu n'est pas écrit sur C:.
        "espace_c_apres_octets": etat.get("espace_c_apres"),  # Témoin de fin.
        "reserve_octets": RESERVE_OCTETS,  # 10 Gio.
        "controle_algebrique": etat.get("controle_algebrique"),  # Pas une image médicale.
        "source_pixels": etat.get("source_pixels"),  # LDCT ou LIDC, selon le chemin réellement pris.
        "url_catalogue": etat.get("url_catalogue"),  # URL du catalogue utilisé pour les pixels.
        "bascule_lidc": bool(etat.get("bascule_lidc")),  # Vrai seulement si le thorax LDCT était inaccessible.
        "cause_bascule_lidc": etat.get("cause_bascule"),  # Texte d'erreur, ou None.
        "licence_api_thorax": etat.get("licences_api"),  # LicenseName observés sur les séries retenues.
        "licence_uri_api": etat.get("licences_uri"),  # LicenseURI observés.
        "citation_demandee": CITATION_TCIA,  # Citation TCIA de la collection LDCT. Pas un comptage.
        "acces_tete": TEXTE_ACCES_TETE,  # Action manuelle. Les effectifs sont dans patients_tete_dans_api.
        "patients_tete_dans_api": etat.get("patients_tete", []),  # Liste observée, attendue vide.
        "prefixes_patient_api": etat.get("prefixes"),  # Histogramme des préfixes reçus.
        "descriptions_api": etat.get("descriptions"),  # Histogramme des SeriesDescription reçues.
        "series_publiques_listees": etat.get("series_publiques_listees"),  # Taille du catalogue reçu.
        "motifs_catalogue": etat.get("motifs"),  # Combien de séries par motif de sélection.
        "patients_cohorte": etat.get("cohorte", []),  # Patients soumis au gel.
        "patients_cohorte_effectif": len(etat.get("cohorte", [])),  # Effectif.
        "effectifs_partition": (etat.get("protocole") or {}).get("effectifs"),  # Train, validation, test.
        "horodatage_partition": etat.get("horodatage_partition"),  # Avant les pixels.
        "horodatage_premier_pixel": etat.get("horodatage_premier_pixel"),  # Premier DICOM de pixel ouvert, ou None.
        "patients_telecharges_ou_traites": [serie["patient_id"] for serie in reussies],  # Volumes écrits cette exécution.
        "patients_en_echec": [serie["patient_id"] for serie in echecs],  # Tentés, non enregistrés.
        "patients_non_tentes": etat.get("patients_non_tentes", []),  # Arrêt réserve ou limite, avant même la tentative.
        "arret_reserve": etat.get("arret_reserve"),  # Texte, ou None.
        "max_series_argument": etat.get("max_series"),  # 0 signifie « toute la cohorte ».
        "coupes_dicom_ct": int(sum(serie.get("dicom_ct_lus") or 0 for serie in reussies)),  # En-têtes CT des séries réussies.
        "coupes_ecartees_non_axiales": int(sum(serie.get("coupes_ecartees_non_axiales") or 0 for serie in reussies)),  # Exclusions.
        "coupes_enregistrees": int(sum(serie.get("coupes_enregistrees") or 0 for serie in reussies)),  # Lignes des volumes.
        "coupes_enregistrees_relues": etat.get("coupes_enregistrees_relues"),  # Somme des N relus en fin d'exécution.
        "fenetre_hu": [BORNE_HU_MIN, BORNE_HU_MAX],  # Fenêtre fixe.
        "normalisation": "(HU_fenetre + 1000) / 2000",  # Formule.
        "resolution": [TAILLE_IMAGE, TAILLE_IMAGE],  # Taille enregistrée.
        "interpolation": "bilinéaire",  # Pillow.
        "paires_creees": False,  # Hors périmètre. Aucune fonction de ce module n'en crée.
        "bruit_simule": False,  # Hors périmètre.
        "unet_commence": False,  # Aucun modèle.
        "ddpm_commence": False,  # Aucune diffusion.
        "diffusion_residuelle_commencee": False,  # Hors périmètre.
        "modele_entraine": False,  # Aucun poids.
        "series": series,  # Preuves par patient. Les matrices d'image n'y sont pas.
        "figures": etat.get("figures", []),  # PNG.
        "repli_lidc": etat.get("repli"),  # Contrôle ou bascule, selon le chemin.
        "tests": etat.get("tests", []),  # Tests de cette exécution.
        "problemes": etat.get("problemes", []),  # Échecs expliqués.
        "probleme_fatal": etat.get("probleme_fatal"),  # Exception non rattachée à une série, ou None.
        "interrompu": bool(etat.get("interrompu")),  # Vrai si l'exécution a été coupée.
        "tailles_dossiers": etat.get("tailles_dossiers"),  # Octets relus par dossier.
        "zips_restants": etat.get("zips_restants", []),  # ZIP encore sur le disque, constatés par un parcours.
        "probe_c_present": etat.get("probe_c_present"),  # Le DICOM temporaire _probe_one.dcm est-il encore sur C: ?
        "checkpoints": etat.get("checkpoints"),  # Noms de fichiers dans outputs/checkpoints.
    }  # Rapport complet.


def ecrire_bilan(chemin, rapport):
    """Bilan lisible. Chaque nombre est relu dans le rapport de cette exécution."""
    tests = rapport["tests"]  # Liste des tests.
    reussis = [test["nom"] for test in tests if test.get("ok")]  # Noms des tests passés.
    echoues = [
        f"{test['nom']} : {json.dumps(test.get('detail'), ensure_ascii=False, default=convertir_json)}"
        for test in tests if not test.get("ok")
    ]  # Échecs, avec conversion des scalaires NumPy s'il en reste.
    effectifs = rapport.get("effectifs_partition") or {}  # Peut manquer si le gel n'a pas eu lieu.
    lignes = [
        "# Bilan partie A — données et partition",
        "",
        "Les nombres de ce fichier proviennent de l'exécution qui l'a écrit.",
        "",
        "## Chemins",
        "",
        f"- Racine : `{rapport['racine']}`",
        f"- DICOM : `{rapport['chemins'].get('raw')}`",
        f"- Volumes : `{rapport['chemins'].get('processed')}`",
        f"- Partition : `{rapport['chemins'].get('splits')}`",
        f"- Figures : `{rapport['chemins'].get('figures')}`",
        f"- Journaux : `{rapport['chemins'].get('logs')}`",
        f"- Points de contrôle : `{rapport['chemins'].get('checkpoints')}`",
        f"- Rapports : `{rapport['chemins'].get('rapports')}`",
        "",
        "## Espace disque",
        "",
        f"- F: avant : {rapport['espace_f_avant_octets']} octets ({en_gio(rapport['espace_f_avant_octets'])} Gio)",
        f"- F: après : {rapport['espace_f_apres_octets']} octets ({en_gio(rapport['espace_f_apres_octets'])} Gio)",
        f"- Réserve laissée libre : {rapport['reserve_octets']} octets ({en_gio(rapport['reserve_octets'])} Gio)",
        f"- Arrêt pour réserve : {rapport['arret_reserve']}",
        f"- C: avant : {rapport['espace_c_avant_octets']} octets ({en_gio(rapport['espace_c_avant_octets'])} Gio)",
        f"- C: après : {rapport['espace_c_apres_octets']} octets ({en_gio(rapport['espace_c_apres_octets'])} Gio)",
        "- Le jeu d'images n'est écrit que sous la racine, sur F:.",
        "",
        "## Jeu et licence",
        "",
        f"- Source des pixels : {rapport['source_pixels']}",
        f"- URL du catalogue : {rapport['url_catalogue']}",
        f"- Séries listées dans le catalogue interrogé : {rapport['series_publiques_listees']}",
        f"- LicenseName observés sur les séries retenues : {rapport['licence_api_thorax']}",
        f"- LicenseURI observés : {rapport['licence_uri_api']}",
        f"- Citation demandée pour LDCT : {rapport['citation_demandee']}",
        f"- Bascule LIDC : {rapport['bascule_lidc']}",
        f"- Cause de bascule : {rapport['cause_bascule_lidc']}",
        f"- Repli LIDC : {json.dumps(rapport['repli_lidc'], ensure_ascii=False, default=convertir_json)}",
        "",
        "## Tête",
        "",
        f"- Patients de préfixe N présents dans l'API de cette exécution : {rapport['patients_tete_dans_api']}",
        f"- {rapport['acces_tete']}",
        "",
        "## Patients et coupes",
        "",
        f"- Patients de la cohorte gelée : {rapport['patients_cohorte_effectif']}",
        f"- Patients dont un volume a été enregistré : {len(rapport['patients_telecharges_ou_traites'])}",
        f"- Identifiants enregistrés : {rapport['patients_telecharges_ou_traites']}",
        f"- Patients en échec : {rapport['patients_en_echec']}",
        f"- Patients non tentés : {rapport['patients_non_tentes']}",
        f"- DICOM CT des séries enregistrées : {rapport['coupes_dicom_ct']}",
        f"- Coupes écartées (LOCALIZER ou non axiales) : {rapport['coupes_ecartees_non_axiales']}",
        f"- Coupes enregistrées dans les volumes : {rapport['coupes_enregistrees']}",
        f"- Coupes relues dans les .npy en fin d'exécution : {rapport['coupes_enregistrees_relues']}",
        f"- Fenêtre HU : {rapport['fenetre_hu']}",
        f"- Normalisation : {rapport['normalisation']}",
        f"- Résolution : {rapport['resolution']}",
        "",
        "## Partition",
        "",
        f"- Effectifs : {effectifs}",
        f"- Horodatage du gel : {rapport['horodatage_partition']}",
        f"- Horodatage du premier pixel : {rapport['horodatage_premier_pixel']}",
        "",
        "## Tests",
        "",
        f"- Réussis ({len(reussis)}) : {reussis}",
        f"- Échoués ({len(echoues)}) :",
    ]  # Corps du bilan.
    if echoues:  # Au moins un test en échec.
        lignes.extend(f"  - {ligne}" for ligne in echoues)  # Un échec par ligne.
    else:  # Aucun échec dans la liste des tests.
        lignes.append("  - aucun")  # Mention explicite.
    lignes.extend([
        "",
        "## Problèmes",
        "",
    ])  # Section.
    if rapport["problemes"] or rapport["probleme_fatal"]:  # Quelque chose s'est mal passé.
        lignes.extend(f"- {probleme}" for probleme in rapport["problemes"])  # Problèmes de séries ou de réserve.
        if rapport["probleme_fatal"]:  # Exception hors série.
            lignes.append(f"- Fatal : {rapport['probleme_fatal']}")  # Texte.
    else:  # Rien à signaler dans cette liste.
        lignes.append("- aucun problème enregistré par le pipeline")  # Constat de cette exécution.
    lignes.extend([
        "",
        "## Hors périmètre",
        "",
        f"- Bruit simulé : {rapport['bruit_simule']}",
        f"- Paires bruitées/référence créées : {rapport['paires_creees']}",
        f"- U-Net commencé : {rapport['unet_commence']}",
        f"- DDPM commencé : {rapport['ddpm_commence']}",
        f"- Diffusion résiduelle commencée : {rapport['diffusion_residuelle_commencee']}",
        f"- Modèle entraîné : {rapport['modele_entraine']}",
        f"- Fichiers dans outputs/checkpoints : {rapport['checkpoints']}",
        f"- ZIP encore présents : {rapport['zips_restants']}",
        f"- Fichier temporaire C:\\Users\\info\\MedRestore_Gen\\_probe_one.dcm présent : {rapport['probe_c_present']}",
        "",
        f"Tailles relues des dossiers : {json.dumps(rapport['tailles_dossiers'], ensure_ascii=False, default=convertir_json)}",
        "",
    ])  # Fin du bilan.
    Path(chemin).write_text("\n".join(lignes), encoding="utf-8")  # Écriture.


def finaliser(etat, journal):
    """Relit les volumes, exécute les tests de fin et écrit le rapport de cette exécution."""
    reussies = [serie for serie in etat["series"] if serie.get("succes")]  # Volumes à relire.
    entrees = [
        {"patient": serie["patient_id"], "partition": serie["partition"], "chemin_npy": serie["chemin_npy"]}
        for serie in reussies
    ]  # Pointeurs vers les fichiers.
    formes, bornes, test_volumes = relecture_volumes(entrees)  # Relecture de fin.
    etat["coupes_enregistrees_relues"] = int(sum(formes.values())) if formes else 0  # Somme des N relus.
    for serie in reussies:  # Ajoute les bornes relues à chaque bilan.
        serie["relecture_fin"] = bornes.get(serie["patient_id"])  # Min, max, forme, dtype de la relecture.
    titre = (
        f"Coupes médianes normalisées — {len(entrees)} volumes enregistrés"
    )  # Le titre dit le nombre réel.
    planche = sauver_planche_cohorte(entrees, etat["dossiers"]["figures"], titre)  # Planche depuis les .npy.
    if planche:  # La planche a été écrite.
        etat["figures"].append(planche)  # Ajoutée à la liste.
    if etat.get("protocole") and etat["dossiers"]["splits"].joinpath("protocole.json").exists():  # Le gel existe.
        index_test = tests_index(etat["index"], etat["protocole"], formes)  # Cohérence index / volumes / parts.
    else:  # Pas de gel.
        index_test = {"nom": "index_coherent", "ok": False, "detail": {"problemes": ["partition absente"]}}  # Échec explicite.
    etat["tests"].append(test_volumes)  # Test des volumes.
    etat["tests"].append(index_test)  # Test de l'index.
    if etat.get("horodatage_partition") and etat.get("horodatage_premier_pixel"):  # Les deux dates existent.
        ordre_ok = etat["horodatage_partition"] <= etat["horodatage_premier_pixel"]  # Le gel précède les pixels.
    elif etat.get("horodatage_partition") and not etat.get("horodatage_premier_pixel"):  # Gel sans pixel : ordre respecté.
        ordre_ok = True  # Rien n'a été lu avant le gel.
    else:  # Pas de gel.
        ordre_ok = False  # Le test ne passe pas.
    etat["tests"].append({
        "nom": "partition_avant_pixels",  # Le gel précède la lecture des pixels.
        "ok": ordre_ok and etat.get("horodatage_partition") is not None,  # Date présente et ordre bon.
        "detail": {
            "horodatage_partition": etat.get("horodatage_partition"),  # Gel.
            "horodatage_premier_pixel": etat.get("horodatage_premier_pixel"),  # Premier pixel.
        },
    })  # Test d'ordre.
    ecarts = [serie.get("ecart_lut_hu_max") for serie in reussies if serie.get("ecart_lut_hu_max") is not None]  # Écarts de séries.
    etat["tests"].append({
        "nom": "ecart_lut_au_plus_0_1_HU",  # Seuil imposé.
        "ok": bool(reussies) and all(ecart <= 0.1 for ecart in ecarts),  # Toutes les séries réussies, et aucune au-dessus.
        "detail": {"ecart_max": max(ecarts) if ecarts else None, "series": len(ecarts)},  # Maximum observé.
    })  # Test LUT.
    zips = [str(chemin) for chemin in etat["dossiers"]["raw"].rglob("*.zip")] if etat["dossiers"]["raw"].exists() else []  # Parcours réel.
    etat["zips_restants"] = zips  # Liste constatée.
    zip_ok = True  # Hypothèse.
    details_zip = []  # Écarts.
    for serie in reussies:  # Une série enregistrée ne doit plus avoir son ZIP.
        if serie.get("zip_present_apres"):  # Le bilan de série dit que le ZIP est resté.
            zip_ok = False  # Contradiction avec la règle de suppression.
            details_zip.append(serie["patient_id"])  # Patient concerné.
    for chemin in zips:  # Chaque ZIP encore sur le disque.
        if any(serie["succes"] and serie["patient_id"] in chemin for serie in series_sans_risque(etat)):  # ZIP d'un patient réussi.
            zip_ok = False  # Il aurait dû disparaître.
            details_zip.append(chemin)  # Chemin.
    etat["tests"].append({
        "nom": "zip_absents_pour_series_verifiees",  # Suppression seulement après vérification, et effective.
        "ok": zip_ok,  # Vrai si aucun ZIP ne reste pour une série réussie.
        "detail": {"zips_restants": zips, "series_reussies_avec_zip": details_zip},  # Constat.
    })  # Test.
    poids = poids_modeles_trouves(etat["racine"])  # Parcours des extensions de poids.
    fichiers_checkpoints = sorted(chemin.name for chemin in etat["dossiers"]["checkpoints"].iterdir() if chemin.is_file())  # Noms relus.
    etat["checkpoints"] = fichiers_checkpoints  # Pour le bilan.
    etat["tests"].append({
        "nom": "aucun_poids_de_modele",  # Pas de U-Net ni de DDPM enregistré.
        "ok": len(poids) == 0 and fichiers_checkpoints == ["NOTE.txt"],  # Seulement la note.
        "detail": {"poids": poids, "checkpoints": fichiers_checkpoints},  # Constat.
    })  # Test.
    etat["tests"].append({
        "nom": "bruit_paires_unet_ddpm_non_commences",  # Le module n'a pas de chemin d'entraînement.
        "ok": True,  # Aucune fonction de ce fichier ne simule de bruit, ne forme de paire, ni n'entraîne.
        "detail": {
            "bruit_simule": False,  # Drapeau.
            "paires_creees": False,  # Drapeau.
            "unet_commence": False,  # Drapeau.
            "ddpm_commence": False,  # Drapeau.
        },
    })  # Test de périmètre, confirmé par l'absence de ces étapes dans le code exécuté.
    if etat.get("repli") is not None:  # Le repli a été documenté.
        if etat.get("bascule_lidc"):  # Le thorax LDCT était inaccessible : des pixels LIDC sont attendus si des volumes existent.
            repli_ok = etat["repli"].get("telecharge") is True and etat.get("source_pixels") == COLLECTION_LIDC  # Bascule réelle.
        else:  # LDCT accessible : LIDC ne doit pas avoir été téléchargé.
            repli_ok = etat["repli"].get("telecharge") is False and etat["repli"].get("bascule") is False  # Contrôle seul.
        etat["tests"].append({
            "nom": "repli_lidc_conforme",  # Soit contrôle sans pixel, soit vraie bascule.
            "ok": repli_ok,  # Selon le chemin.
            "detail": {
                "bascule": etat.get("bascule_lidc"),  # Chemin pris.
                "telecharge": etat["repli"].get("telecharge"),  # Drapeau du repli.
                "source_pixels": etat.get("source_pixels"),  # Collection des pixels.
            },
        })  # Test.
    if etat.get("max_series", 0) == 0 and not etat.get("arret_reserve") and etat.get("cohorte"):  # Exécution complète demandée.
        tentes = {serie["patient_id"] for serie in etat["series"]}  # Patients pour lesquels traiter_serie a été appelé.
        manquants = sorted(set(etat["cohorte"]) - tentes - set(etat.get("patients_non_tentes") or []))  # Ni tentés ni expliqués.
        etat["tests"].append({
            "nom": "cohorte_entiere_tentee",  # Chaque patient de la cohorte a été tenté, sauf arrêt de réserve déjà enregistré.
            "ok": len(manquants) == 0 and len(tentes) == len(etat["cohorte"]),  # Couverture.
            "detail": {"tentes": len(tentes), "cohorte": len(etat["cohorte"]), "manquants": manquants},  # Écarts.
        })  # Test.
    ecrire_index(etat["index"], etat["dossiers"]["rapports"] / "index_coupes.csv")  # Index des coupes de cette exécution.
    etat["espace_f_apres"] = espace_libre_octets(etat["racine"])  # Mesure de fin.
    etat["espace_c_apres"] = espace_libre_octets(Path("C:/"))  # Témoin C:.
    tailles = {}  # Octets par dossier.
    for cle, dossier in etat["dossiers"].items():  # Chaque dossier imposé.
        octets, nombre = taille_dossier(dossier)  # Relu.
        tailles[cle] = {"octets": octets, "fichiers": nombre}  # Enregistre.
    etat["tailles_dossiers"] = tailles  # Pour le rapport.
    rapport = construire_rapport(etat)  # Objet complet.
    if etat.get("max_series", 0):  # Essai limité : ne pas présenter ce fichier comme le bilan final de la cohorte.
        chemin_json = etat["dossiers"]["logs"] / "rapport_partiel.json"  # Journal, pas le rapport officiel.
        chemin_md = etat["dossiers"]["logs"] / "bilan_partiel.md"  # Idem.
    else:  # Exécution sans limite de séries.
        chemin_json = etat["dossiers"]["rapports"] / "rapport_verification.json"  # Rapport demandé.
        chemin_md = etat["dossiers"]["rapports"] / "bilan_partie_a.md"  # Bilan demandé.
    chemin_json.write_text(
        json.dumps(rapport, indent=2, ensure_ascii=False, default=convertir_json), encoding="utf-8"
    )  # JSON. Les scalaires NumPy restants sont convertis, pas inventés.
    ecrire_bilan(chemin_md, rapport)  # Markdown.
    journal.ligne(f"Rapport écrit : {chemin_json}")  # Trace.
    journal.ligne(
        f"Coupes enregistrées {rapport['coupes_enregistrees']}, "
        f"tests échoués {sum(1 for test in rapport['tests'] if not test['ok'])}"
    )  # Résumé.
    return rapport  # Pour le notebook et le code de retour.


def series_sans_risque(etat):
    """Séries marquées réussies. Fonction séparée pour garder le test des ZIP lisible."""
    return [serie for serie in etat["series"] if serie.get("succes")]  # Filtre.


def preparer_dossiers(racine):
    """Crée l'arborescence imposée et renvoie les chemins."""
    dossiers = {
        "raw": racine / "data" / "raw",  # DICOM originaux.
        "processed": racine / "data" / "processed",  # Volumes normalisés.
        "splits": racine / "data" / "splits",  # Partition.
        "figures": racine / "outputs" / "figures",  # PNG.
        "logs": racine / "outputs" / "logs",  # Journal.
        "checkpoints": racine / "outputs" / "checkpoints",  # Note, sans poids.
        "rapports": racine / "outputs" / "rapports",  # Rapport et bilan.
    }  # Sept dossiers.
    for dossier in dossiers.values():  # Chacun est créé sur F:.
        exiger_sur_f(dossier)  # Refus si le chemin quitte F:.
        dossier.mkdir(parents=True, exist_ok=True)  # Création.
    return dossiers  # Dictionnaire utilisé partout ensuite.


def executer_pipeline(graine=GRAINE_PARTITION, max_series=0):
    """Catalogue, gel de partition, puis séries CT une par une.

    max_series vaut 0 pour traiter toute la cohorte. Une valeur positive
    s'arrête après ce nombre de séries tentées : la partition, elle, reste
    celle de toute la cohorte. Le rapport officiel n'est écrit que si
    max_series vaut 0.
    """
    reconfigurer_console()  # Journal français.
    if int(graine) != GRAINE_PARTITION:  # La fiche fixe la graine.
        raise RuntimeError("la graine imposée est 42")  # On ne fige pas un autre tirage.
    racine = exiger_sur_f(racine_du_projet())  # Le code exécuté doit vivre sur F:.
    espace_f_avant = espace_libre_octets(racine)  # Avant toute écriture de cette exécution.
    espace_c_avant = espace_libre_octets(Path("C:/"))  # Témoin, sans écriture du jeu sur C:.
    dossiers = preparer_dossiers(racine)  # Arborescence.
    ecrire_note_checkpoints(dossiers["checkpoints"])  # Note sans poids, dès le début.
    journal = Journal(dossiers["logs"] / "journal.txt")  # Journal append.
    etat = {
        "racine": racine,  # Racine.
        "dossiers": dossiers,  # Chemins.
        "versions": versions_logicielles(),  # Bibliothèques.
        "espace_f_avant": espace_f_avant,  # Octets.
        "espace_c_avant": espace_c_avant,  # Octets.
        "series": [],  # Rempli dans la boucle.
        "index": [],  # Lignes de coupes.
        "figures": [],  # PNG.
        "tests": [],  # Tests.
        "problemes": [],  # Textes.
        "cohorte": [],  # Patients du gel.
        "patients_non_tentes": [],  # Rempli si on s'arrête avant la fin.
        "max_series": int(max_series),  # 0 = toute la cohorte.
        "probe_c_present": Path(r"C:\Users\info\MedRestore_Gen\_probe_one.dcm").exists(),  # Constat, sans suppression ici.
        "source_pixels": None,  # Rempli selon le chemin.
        "bascule_lidc": False,  # Devient vrai seulement si LDCT thorax est inaccessible.
        "horodatage_premier_pixel": None,  # Renseigné au premier DICOM ou ZIP, jamais avant le gel.
    }  # État partagé avec la finalisation.
    journal.ligne(
        f"Démarrage. F: {espace_f_avant} octets libres ({en_gio(espace_f_avant)} Gio). "
        f"C: {espace_c_avant} octets libres. Réserve {RESERVE_OCTETS} octets."
    )  # Première ligne vérifiable.
    try:  # Toute exception hors série est notée, puis le rapport est quand même écrit.
        etat["controle_algebrique"] = verifier_controles_algebriques()  # Bloque la suite si la formule est fausse.
        etat["tests"].append({"nom": "controles_algebriques", "ok": True, "detail": etat["controle_algebrique"]})  # Test.
        source, series, description_attendue, prefixe_attendu = preparer_source(etat, journal)  # LDCT ou bascule LIDC.
        if not series:  # preparer_source a déjà expliqué le blocage.
            journal.ligne("Aucune série à traiter.")  # Fin anticipée.
        else:  # Il y a une cohorte.
            identifiants = [str(serie["PatientID"]) for serie in series]  # Un patient par série retenue.
            if len(identifiants) != len(set(identifiants)):  # Deux séries pour le même patient.
                raise RuntimeError("plusieurs séries retenues pour un même patient")  # On ne choisit pas au hasard.
            etat["cohorte"] = identifiants  # Cohorte de cette exécution.
            etat["horodatage_partition"] = maintenant_utc()  # Juste avant le gel, encore avant les pixels.
            protocole = figer_partition(identifiants, dossiers["splits"], graine, journal)  # Gel ou rechargement.
            etat["protocole"] = protocole  # En mémoire.
            etat["horodatage_partition"] = protocole.get("date_utc", etat["horodatage_partition"])  # Date du gel, y compris s'il est ancien.
            tests_gel = tests_partition_disque(dossiers["splits"], identifiants)  # Relecture disque.
            etat["tests"].extend(tests_gel)  # Ajout.
            if not all(test["ok"] for test in tests_gel):  # Le gel ne décrit pas cette cohorte.
                etat["problemes"].append("partition non valide : aucun pixel n'est téléchargé")  # On s'arrête avant les images.
                journal.ligne("Partition non valide. Arrêt avant les pixels.")  # Trace.
            else:  # Le gel est cohérent : les pixels peuvent commencer.
                boucler_series(series, description_attendue, prefixe_attendu, etat, journal)  # Une série à la fois.
    except EspaceReserveAtteint as erreur:  # Sécurité si l'exception sort de la boucle.
        etat["arret_reserve"] = str(erreur)  # Motif.
        etat["problemes"].append(str(erreur))  # Visible dans le bilan.
        journal.ligne(f"Arrêt réserve : {erreur}")  # Trace.
    except Exception as erreur:  # Autre erreur fatale.
        etat["probleme_fatal"] = f"{type(erreur).__name__}: {erreur}"  # Message.
        etat["problemes"].append(etat["probleme_fatal"])  # Liste.
        journal.ligne("Erreur fatale :\n" + traceback.format_exc())  # Trace complète dans le journal.
    finally:  # Le rapport s'écrit même si la boucle s'est arrêtée.
        try:  # Une erreur d'écriture du rapport ne doit pas masquer la trace déjà journalisée.
            rapport = finaliser(etat, journal)  # Relectures, tests, fichiers.
        except Exception:  # Échec de la finalisation.
            journal.ligne("Échec d'écriture du rapport :\n" + traceback.format_exc())  # Trace.
            rapport = construire_rapport(etat)  # Objet incomplet plutôt que silence.
        journal.fermer()  # Ferme le journal après la dernière ligne.
    return rapport  # Même objet que le JSON, pour le notebook.


def preparer_source(etat, journal):
    """Choisit LDCT thorax pleine dose, ou bascule vers de vraies séries CT LIDC si ce thorax est inaccessible."""
    dossiers = etat["dossiers"]  # Raccourci.
    try:  # Seule une panne d'API ou un catalogue thorax vide déclenche le repli.
        catalogue, url = catalogue_ldct(journal)  # Requête réelle.
    except Exception as erreur:  # LDCT injoignable ou vide.
        journal.ligne(f"LDCT inaccessible ({erreur}). Bascule vers LIDC-IDRI.")  # Décision tracée.
        return basculer_lidc(etat, journal, str(erreur))  # Vraie bascule : catalogue LIDC puis pixels plus loin.
    etat["series_publiques_listees"] = len(catalogue)  # Effectif reçu.
    etat["prefixes"] = dict(Counter(str(serie.get("PatientID") or "")[:1] for serie in catalogue))  # Préfixes observés.
    etat["descriptions"] = dict(Counter(str(serie.get("SeriesDescription") or "") for serie in catalogue))  # Descriptions.
    etat["patients_tete"] = sorted({
        str(serie.get("PatientID")) for serie in catalogue if str(serie.get("PatientID") or "").startswith("N")
    })  # Préfixe N, liste possiblement vide.
    lignes = []  # Lignes du CSV.
    retenues = []  # Séries thorax pleine dose.
    for serie in catalogue:  # Chaque série reçue.
        decision, motif = classer_serie_ldct(serie)  # oui/non et motif.
        lignes.append((serie, decision, motif))  # Pour le CSV.
        if decision == "oui":  # Thorax pleine dose.
            nombre = int(serie.get("ImageCount") or 0)  # Annonce.
            if nombre <= 0 or nombre > 2000:  # Garde-fou : une reconstruction thoracique de cette collection reste sous ce seuil.
                raise RuntimeError(f"nombre de coupes inattendu pour {serie.get('PatientID')} : {nombre}")  # Pas une bascule : le catalogue répond.
            retenues.append(serie)  # Retenue.
    etat["motifs"] = dict(Counter(motif for _serie, _decision, motif in lignes))  # Comptage des motifs.
    ecrire_catalogue_csv(lignes, dossiers["raw"] / "catalogue_series.csv")  # Toutes les séries, pas seulement les retenues.
    journal.ligne(f"Catalogue LDCT : {len(catalogue)} séries, {len(retenues)} thorax pleine dose.")  # Trace.
    if not retenues:  # L'API répond mais aucune reconstruction thoracique pleine dose.
        journal.ligne("Aucune série thorax pleine dose. Bascule vers LIDC-IDRI.")  # Décision.
        return basculer_lidc(etat, journal, "aucune reconstruction thoracique pleine dose dans l'API publique")  # Vraie bascule.
    retenues.sort(key=lambda serie: str(serie["PatientID"]))  # Ordre stable.
    etat["source_pixels"] = COLLECTION_LDCT  # Les pixels viendront de LDCT.
    etat["url_catalogue"] = url  # URL.
    etat["licences_api"] = sorted({str(serie.get("LicenseName") or "") for serie in retenues})  # Observé sur les séries retenues.
    etat["licences_uri"] = sorted({str(serie.get("LicenseURI") or "") for serie in retenues})  # Observé.
    etat["bascule_lidc"] = False  # Pas de bascule.
    try:  # Le contrôle LIDC ne doit pas empêcher les téléchargements LDCT s'il échoue.
        etat["repli"] = controler_repli_lidc(journal)  # Métadonnées d'un patient, aucun pixel.
        journal.ligne(
            f"Contrôle LIDC sans téléchargement : {etat['repli'].get('patient_controle')} "
            f"ImageCount={etat['repli'].get('image_count')} telecharge={etat['repli'].get('telecharge')}"
        )  # Trace.
    except Exception as erreur:  # LIDC injoignable alors que LDCT répond.
        etat["repli"] = {
            "collection": COLLECTION_LIDC,  # Nom.
            "bascule": False,  # On reste sur LDCT.
            "telecharge": False,  # Rien n'a été téléchargé.
            "api_joignable": False,  # Le contrôle a échoué.
            "erreur": str(erreur),  # Cause.
            "raison": "LDCT thorax est accessible. L'échec du contrôle LIDC n'a pas déclenché de téléchargement LIDC.",  # Motif.
        }  # Repli documenté comme non utilisé.
        etat["problemes"].append(f"contrôle LIDC non joignable : {erreur}")  # Problème, pas une bascule.
        journal.ligne(f"Contrôle LIDC échoué, aucun pixel LIDC téléchargé : {erreur}")  # Trace.
    return COLLECTION_LDCT, retenues, DESCRIPTION_DOSE_PLEINE, "C"  # Source, séries, filtre, préfixe.


def basculer_lidc(etat, journal, cause):
    """Télécharge de vraies séries CT LIDC-IDRI. Appelée seulement si le thorax LDCT est inaccessible."""
    etat["bascule_lidc"] = True  # Le chemin change.
    etat["cause_bascule"] = cause  # Pourquoi.
    etat["problemes"].append(f"bascule LIDC : {cause}")  # Visible dans le bilan.
    catalogue, url = catalogue_lidc(journal)  # Vraie requête.
    series = series_ct_lidc(catalogue)  # Une série CT par patient.
    if not series:  # Repli sans série exploitable.
        raise RuntimeError("LIDC-IDRI ne fournit aucune série CT exploitable")  # Pas de patients inventés.
    lignes = [(serie, "oui", "repli_lidc_ct") for serie in series]  # Toutes ces séries sont candidates.
    etat["motifs"] = {"repli_lidc_ct": len(series)}  # Comptage.
    etat["series_publiques_listees"] = len(catalogue)  # Catalogue CT reçu.
    etat["descriptions"] = dict(Counter(str(serie.get("SeriesDescription") or "") for serie in catalogue))  # Descriptions.
    etat["prefixes"] = dict(Counter(str(serie.get("PatientID") or "")[:1] for serie in catalogue))  # Préfixes.
    etat["patients_tete"] = []  # LIDC n'est pas la collection tête LDCT. On ne prétend pas y trouver le préfixe N.
    ecrire_catalogue_csv(lignes, etat["dossiers"]["raw"] / "catalogue_series.csv")  # Catalogue du repli.
    etat["source_pixels"] = COLLECTION_LIDC  # Les pixels viendront de LIDC.
    etat["url_catalogue"] = url  # URL.
    etat["licences_api"] = sorted({str(serie.get("LicenseName") or "") for serie in series})  # Observé.
    etat["licences_uri"] = sorted({str(serie.get("LicenseURI") or "") for serie in series})  # Observé.
    etat["repli"] = {
        "collection": COLLECTION_LIDC,  # Nom.
        "bascule": True,  # Bascule réelle.
        "telecharge": True,  # Les pixels vont être demandés. Le drapeau est posé parce que cette fonction arme le téléchargement.
        "api_joignable": True,  # Le catalogue a répondu.
        "patients_candidats": len(series),  # Patients avant la réserve disque.
        "cause": cause,  # Motif de la bascule.
        "licence_api": etat["licences_api"],  # LicenseName du catalogue.
        "raison": "Le thorax LDCT était inaccessible. Des séries CT LIDC-IDRI sont téléchargées, dans la limite de la réserve.",  # Motif.
        "url_catalogue": url,  # URL.
    }  # Le téléchargement effectif est ensuite celui de la boucle, série par série.
    journal.ligne(f"Repli LIDC : {len(series)} patients candidats.")  # Trace.
    return COLLECTION_LIDC, series, None, None  # Pas de filtre « Full Dose Images » : le filtre CT a déjà été appliqué.


def boucler_series(series, description_attendue, prefixe_attendu, etat, journal):
    """Traite les séries une par une et s'arrête si la réserve de 10 Gio serait franchie."""
    protocole = etat["protocole"]  # Gel déjà écrit.
    dossiers = etat["dossiers"]  # Chemins.
    non_tentes = []  # Patients laissés de côté après un arrêt.
    arret = False  # Devient vrai quand on ne doit plus télécharger.
    incomplets = [
        str(serie["PatientID"]) for serie in series
        if not volume_entete_compatible(
            dossiers["processed"] / f"{serie['PatientID']}.npy", int(serie.get("ImageCount") or 0)
        )
    ]  # Patients dont le .npy manque ou dont l'en-tête n'est pas un volume (N, 256, 256).
    series = sorted(
        series,
        key=lambda serie: (
            0 if str(serie["PatientID"]) in set(incomplets) else 1,  # D'abord les téléchargements encore dus.
            str(serie["PatientID"]),  # Puis l'ordre alphabétique, stable.
        ),
    )  # La partition est déjà gelée : cet ordre ne change pas le tirage.
    journal.ligne(
        f"Ordre de reprise : {len(incomplets)} patients sans volume compatible d'abord, "
        f"puis {len(series) - len(incomplets)} volumes déjà présents."
    )  # Trace.
    for indice, serie in enumerate(series):  # Incomplets d'abord, sans retélécharger un volume déjà compatible.
        patient = str(serie["PatientID"])  # Identifiant.
        if arret:  # La réserve ou une limite a déjà stoppé les téléchargements.
            non_tentes.append(patient)  # Expliqué dans le rapport.
            continue  # Pas de téléchargement.
        if etat["max_series"] and indice >= etat["max_series"]:  # Limite d'essai, la partition reste celle de toute la cohorte.
            non_tentes.append(patient)  # Non tenté à cause de la limite.
            arret = True  # Les suivants aussi.
            continue  # Boucle.
        if not etat["series"] or not any(element.get("succes") for element in etat["series"]):  # Avant le premier succès, on peut encore refuser de commencer.
            pass  # Le test de réserve ci-dessous s'applique à chaque série, y compris la première.
        besoin = besoin_estime_octets(serie)  # Estimation du pic. None si FileSize manque.
        if besoin is None:  # On ne devine pas la taille.
            message = f"{patient} : FileSize ou ImageCount absent, arrêt pour ne pas franchir la réserve sans estimation"  # Motif.
            etat["arret_reserve"] = message  # Enregistré.
            etat["problemes"].append(message)  # Bilan.
            journal.ligne(message)  # Trace.
            non_tentes.append(patient)  # Celui-ci.
            arret = True  # Et les suivants.
            continue  # Ils seront ajoutés au tour suivant.
        try:  # Une coupure du lecteur ne doit pas tuer la passe avant le rapport.
            assez, libre = marge_suffisante(dossiers["raw"], besoin)  # Mesure actuelle, déjà retentée si F: clignote.
        except OSError as erreur:  # F: reste illisible après les mesures répétées.
            message = (
                f"arrêt : F: illisible avant {patient} ({erreur}). "
                "Les patients suivants ne sont pas marqués comme des échecs de données."
            )  # Motif.
            etat["problemes"].append(message)  # Bilan.
            journal.ligne(message)  # Trace.
            non_tentes.append(patient)  # Celui-ci n'a pas été tenté.
            arret = True  # On n'invente pas la suite sur un disque absent, et on ne bascule pas sur C:.
            continue  # Les suivants sont listés comme non tentés.
        if not assez:  # Le prochain fichier ferait passer sous 10 Gio.
            message = (
                f"arrêt avant {patient} : {libre} octets libres, besoin estimé {besoin} octets, "
                f"réserve {RESERVE_OCTETS} octets"
            )  # Motif chiffré avec les mesures de cette exécution.
            etat["arret_reserve"] = message  # Enregistré.
            etat["problemes"].append(message)  # Bilan.
            journal.ligne(message)  # Trace.
            non_tentes.append(patient)  # Non téléchargé.
            arret = True  # Stoppe les téléchargements. On ne bascule pas sur C:.
            continue  # Les suivants sont marqués non tentés.
        if etat["horodatage_premier_pixel"] is None:  # Premier patient dont on ouvre les pixels ou le ZIP.
            etat["horodatage_premier_pixel"] = maintenant_utc()  # Après le gel.
        try:  # Une série peut échouer sans arrêter les autres, sauf la toute première.
            stats, lignes = traiter_serie(serie, protocole, dossiers, journal, description_attendue, prefixe_attendu)  # Travail.
        except EspaceReserveAtteint as erreur:  # La réserve a été touchée au milieu d'un ZIP.
            etat["arret_reserve"] = str(erreur)  # Motif.
            etat["problemes"].append(str(erreur))  # Bilan.
            journal.ligne(str(erreur))  # Trace.
            non_tentes.append(patient)  # Ce patient n'est pas un volume valide.
            arret = True  # Stop.
            continue  # Les suivants seront listés.
        except Exception as erreur:  # Échec de cette série.
            stats = {
                "patient_id": patient,  # Identifiant.
                "succes": False,  # Pas de volume.
                "erreur": f"{type(erreur).__name__}: {erreur}",  # Message.
                "trace": traceback.format_exc(limit=6),  # Court extrait.
                "partition": partition_de(protocole, patient),  # Part quand même connue.
            }  # Bilan d'échec.
            lignes = []  # Pas d'index.
            journal.ligne(f"  échec {patient} : {erreur}")  # Trace.
        etat["series"].append(stats)  # Qu'elle réussisse ou non.
        etat["index"].extend(lignes)  # Coupes, vide si échec.
        etat["figures"].extend(stats.get("figures") or [])  # PNG éventuels.
        if not stats.get("succes"):  # Échec.
            etat["problemes"].append(f"{patient} : {stats.get('erreur')}")  # Bilan.
            if not any(element.get("succes") for element in etat["series"]):  # Aucune série de cette passe n'est encore valide.
                texte_erreur = str(stats.get("erreur") or "")  # Message de l'échec.
                echec_reseau = any(
                    mot in texte_erreur
                    for mot in ("téléchargement", "HTTP", "getaddrinfo", "URLError", "timed out", "Timeout", "IncompleteRead")
                )  # Une panne TCIA n'est pas un pipeline de conversion cassé.
                if not echec_reseau:  # Erreur de lecture, de HU ou de forme : on n'enchaîne pas toute la cohorte.
                    etat["problemes"].append(
                        "arrêt après l'échec de la première série : les séries suivantes ne sont pas téléchargées"
                    )  # Évite de rapatrier toute la cohorte avec un pipeline cassé.
                    journal.ligne("Arrêt : la première série n'est pas valide.")  # Trace.
                    non_tentes.extend(str(suivante["PatientID"]) for suivante in series[indice + 1:])  # Le reste.
                    break  # Sortie de la boucle.
                journal.ligne("  échec réseau de la première série : les suivantes sont quand même tentées")  # On continue.
    etat["patients_non_tentes"] = non_tentes  # Liste finale.


def main():
    """Point d'entrée en ligne de commande."""
    analyseur = argparse.ArgumentParser(
        description="Prépare les coupes CT et fige la partition par patient. N'entraîne aucun modèle."
    )  # Aide.
    analyseur.add_argument("--graine", type=int, default=GRAINE_PARTITION, help="Doit rester 42.")  # Graine.
    analyseur.add_argument(
        "--max-series", type=int, default=0,
        help="0 traite toute la cohorte. Une valeur positive limite le nombre de séries tentées.",
    )  # Limite d'essai. Le rapport officiel n'est écrit que pour 0.
    arguments = analyseur.parse_args()  # Lit la console.
    rapport = executer_pipeline(graine=arguments.graine, max_series=arguments.max_series)  # Chaîne réelle.
    tests_ko = [test for test in rapport.get("tests", []) if not test.get("ok")]  # Échecs.
    if rapport.get("probleme_fatal") or rapport.get("interrompu") or tests_ko:  # Quelque chose n'est pas conforme.
        sys.exit(1)  # Code de retour non nul.
    sys.exit(0)  # Tous les tests présents sont passés.


if __name__ == "__main__":  # Vrai seulement quand ce fichier est exécuté.
    main()  # Démarre la préparation.
