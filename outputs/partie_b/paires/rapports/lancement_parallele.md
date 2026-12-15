# Lancement parallèle — 2026-12-06 20:31 UTC

Contrôles passés. Génération lancée avec 2 workers. Les 99 patients ne sont pas finis : 8 volumes protégés sautés, C050 et C182 en cours de calcul.

## Contrôles

1. `python -m py_compile` sur `generer_paires_parallele.py` : OK. L'import charge `simuler_coupe` depuis `generer_paires.py` sous le nom `_generer_paires_via_parallele`, sans appeler `main` (essai 3,5 s, mtime des 16 npy inchangés).
2. Les 16 npy des 8 patients existent, float32, shape `(N, 256, 256)`, offset 128, taille `N*262144+128`. Somme N = 2520. Le code les saute si `volume_y_valide` passe pour les deux doses ; le journal a `PATIENT_REPRISE` puis `PARENT_PROTEGES 8`, et aucune ligne `PATIENT_ECRITURE` pour ces huit.
3. C050 : méta `coupes_enregistrees` = 394, forme `[394, 256, 256]`. Pas de `.npy` final. Les deux `.part` faisaient 128 octets (en-tête seul, shape déclarée `(394, 256, 256)`). Le worker les a signalés `PART_NON_FINI`, puis supprimés après le verrou (`PART_ORPHELIN_SUPPRIME`) et a rouvert un calcul intégral.
4. Verrou par patient : `os.open(..., O_CREAT | O_EXCL | O_RDWR)` dans `paires/verrous/{patient}.lock`, PID écrit dedans. Les deux doses sont écrites dans `calculer_un_patient` par le processus qui tient ce verrou.
5. `etat_generation.json`, `bilan_patients.csv` et `index.csv` sont écrits par le parent (`enregistrer_parent` et le bloc après les protégés), pas par les workers.
6. Le fichier parallèle appelle `gp.simuler_coupe`. Il ne redéfinit pas Radon, Poisson, SeedSequence ni FBP. Graine importée : `[42, patient, index, dose]`.
7. RAM libre avant lancement : 3 372 187 648 octets (au-dessus de ~2,5 Gio et de la marge ~3 Gio). F: libre : 52 728 737 792 octets. Reste pixels 29 553 × 262 144 × 2 = 15 494 283 264 octets, plus la réserve de 10 000 000 000. Les variables TEMP/TMP/TMPDIR, MPLCONFIGDIR, caches et MPLBACKEND=Agg sont posées sur le processus lancé. `MPLCONFIGDIR` et `HF_HOME` ont été alignés dans le nouveau fichier seulement (avant : `MPLCONFIGDIR` pointait vers `temp`, `HF_HOME` absent).
8. Aucun `open` en écriture du nouveau fichier vers `data\processed`, `data\raw`, `data\splits` ou `outputs\figures`. Les sorties passent par `exiger_sortie` sous `outputs\partie_b\paires`.

## Processus

| Rôle | PID | Commande |
| --- | --- | --- |
| Superviseur (stdout ajouté au journal) | 23132 | `superviseur_parallele.py` |
| Parent | 10016 | `generer_paires_parallele.py --workers 2 --je-confirme-le-parallele` |
| Worker C050 | 9132 | enfant `spawn_main` de 10016 |
| Worker C182 | 372 | enfant `spawn_main` de 10016 |

Journal : `outputs\partie_b\paires\logs\generation_parallele.log`. `generation.log` historique inchangé (6 906 octets, mtime 2026-12-06T19:44:18Z). PID 24128 absent.

## Patients en cours

- C050, N=394, PID 9132, doses 25 et 10. `.part` passés de 128 octets à 103 284 864 octets (394 × 262 144 + 128) à 20:31:30Z. Pas de `.npy` final.
- C182, N=274, PID 372, doses 25 et 10. `.part` de 71 827 584 octets. Pas de `.npy` final.

## Mtime des 8, inchangés après 20:35:33Z

| Patient | dose25 | dose10 |
| --- | --- | --- |
| C002 | 2026-12-06T18:03:24.6711975Z | 2026-12-06T18:03:24.6711975Z |
| C027 | 2026-12-06T16:33:58.2232872Z | 2026-12-06T16:33:58.2232872Z |
| C098 | 2026-12-06T17:41:08.9899129Z | 2026-12-06T17:41:08.9899129Z |
| C115 | 2026-12-06T17:18:27.6158973Z | 2026-12-06T17:18:27.6287576Z |
| C180 | 2026-12-06T15:40:02.1353319Z | 2026-12-06T15:40:02.1393320Z |
| C219 | 2026-12-06T12:28:15.8262085Z | 2026-12-06T12:28:15.8302069Z |
| C267 | 2026-12-06T16:06:50.2057960Z | 2026-12-06T16:06:50.2087965Z |
| C224 | 2026-12-06T18:57:10.9724770Z | 2026-12-06T18:57:10.9759624Z |

## Débit mesuré

Fenêtre 20:32:49.754Z → 20:35:33.109Z, soit 163,36 s, pendant le calcul (après `PATIENT_ECRITURE`).

Compteur brut `IOReadBytesPersec` des deux workers : +8 650 752 octets chacun. 8 650 752 / 262 144 = 33 lectures, donc 33 coupes par worker.

- Un worker : 33 / 163,36 s = 4,95 s/coupe, soit 727 coupes/h.
- Les deux : 66 coupes / 163,36 s = 1 455 coupes/h.

Référence mono ~5 s/coupe, ~720 coupes/h. Les deux workers calculent en même temps : le débit mesuré est environ le double. Le `.part` ne grossit pas coupe par coupe : `open_memmap` réserve la taille finale dès l'ouverture. Le CPU a augmenté de +109 s (PID 9132) et +107 s (PID 372) sur la même fenêtre.

## Espace à 20:35:33Z

- C: 9 858 985 984 octets libres
- F: 52 378 353 664 octets libres
- RAM libre pendant le calcul : 2 946 682 880 octets
