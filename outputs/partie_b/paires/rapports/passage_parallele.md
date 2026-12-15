# Passage parallèle — bloqué

Décision : le mode parallèle à 2 processus n'a pas été lancé. PID 24128 est vivant, inchangé. Aucun autre `generer_paires` n'a été démarré. Aucun processus n'a été arrêté. Aucun `.npy` ni `.part` n'a été supprimé. `generer_paires.py` n'a pas été modifié. Les 99 patients ne sont pas terminés.

Contrôles 1, 2, 3, 4 et 6 sont documentés ci-dessous. Le contrôle 5 (RAM) échoue. La phase 2 n'a donc pas eu lieu : pas d'arrêt, pas d'attente de 20 s après arrêt, pas de lanceur parallèle, pas de mesure de débit, pas de comparaison bit à bit en mémoire.

Horodatage des mesures : 2026-12-06, après 19:28 UTC. Deux relevés RAM : un avant la lecture pixel, un après.

## 1. Processus

PID 24128 vivant aux deux relevés.

- Nom : `python.exe`
- Parent : 8808, `cmd.exe /d /c F:\MedRestore_Gen\outputs\partie_b\paires\logs\lancer_complet.cmd`
- Création : 2026-12-06 18:56:01 (heure locale de la machine)
- Commande : `"C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe" -u "F:\MedRestore_Gen\medrestore\generer_paires.py" --complet --je-confirme-les-32073-coupes`
- Seul processus `python.exe` / `pythonw.exe` vu : 24128. Aucun second `generer_paires`.

Le journal `outputs\partie_b\paires\logs\generation.log` de ce lancement (ligne `LANCEUR_DEBUT 06/12/2026 18:56:01,22`) se termine par :

```
PATIENT_FIN C224 N=332
PATIENT_OK C224 8/99
PATIENT_DEBUT C050 N=394 split=train schema=lignes_index
PATIENT_ECRITURE C050 doses=[25, 10] octets=206577664 F_LIBRE=52728938496
```

Il n'y a pas de `PATIENT_FIN C050`. Le processus est dans l'écriture memmap de C050, pas dans le `os.replace` d'un des 7.

`etat_generation.json` (utc `2026-12-06T19:23:51.223721+00:00`) : statut `en_cours`, `patients_termines` 8, `patients_attendus` 99, `coupes_terminees` 2520, `coupes_attendues` 32073, `dernier` C224, `generation_complete_cohorte` false. 2520 = 344+347+333+298+287+299+280+332.

## 2. Intégrité des 7

Lecture seule. Deux `.npy` par dose, en-tête NumPy v1, `descr=<f4`, `fortran_order=False`, décalage 128, shape `(N, 256, 256)`, taille `N*262144+128`. Pixels lus par blocs de 32 coupes en `mmap_mode=r` : finis, min 0.0, max 1.0. Aucune réécriture. Les mtime ci-dessous sont identiques avant et après cette lecture.

| Patient | N | Octets (chaque dose) | mtime UTC dose25 | mtime UTC dose10 |
| --- | ---: | ---: | --- | --- |
| C002 | 280 | 73400448 | 2026-12-06T18:03:24.6711975Z | 2026-12-06T18:03:24.6711975Z |
| C027 | 298 | 78119040 | 2026-12-06T16:33:58.2232872Z | 2026-12-06T16:33:58.2232872Z |
| C098 | 299 | 78381184 | 2026-12-06T17:41:08.9899129Z | 2026-12-06T17:41:08.9899129Z |
| C115 | 287 | 75235456 | 2026-12-06T17:18:27.6158973Z | 2026-12-06T17:18:27.6287576Z |
| C180 | 347 | 90964096 | 2026-12-06T15:40:02.1353319Z | 2026-12-06T15:40:02.1393320Z |
| C219 | 344 | 90177664 | 2026-12-06T12:28:15.8262085Z | 2026-12-06T12:28:15.8302069Z |
| C267 | 333 | 87294080 | 2026-12-06T16:06:50.2057960Z | 2026-12-06T16:06:50.2087965Z |

Les 14 fichiers passent. Ils n'ont pas été recalculés.

## 3. C224 et le patient en cours

Le constat « C224 encore en `.part`, sans `.npy` final » n'est plus celui du disque.

C224 a deux `.npy` finaux et zéro `.part` :

| Fichier | N | Octets | mtime UTC | Pixels |
| --- | ---: | ---: | --- | --- |
| `y/dose25/C224.npy` | 332 | 87031936 | 2026-12-06T18:57:10.9724770Z | fini, min 0.0, max 1.0 |
| `y/dose10/C224.npy` | 332 | 87031936 | 2026-12-06T18:57:10.9759624Z | fini, min 0.0, max 1.0 |

332*262144+128 = 87031936. `etats_patients/C224.json` a `termine: true` et utc `2026-12-06T19:23:51.113813+00:00`. Le journal a `PATIENT_FIN` puis `PATIENT_OK C224 8/99`. Même contrôle que les 7 : volume fini. Il n'a pas été supprimé et il n'est pas à recalculer sur la base de ces fichiers.

Le travail partiel actuel est C050. Pas de `.npy` final. Deux `.part`, créés à l'ouverture du memmap, déjà à la taille d'un volume complet (un `.part` de cette taille n'est pas un volume fini, et une reprise au milieu du memmap n'est pas utilisée par le code) :

| Fichier | Octets | mtime UTC |
| --- | ---: | --- |
| `y/dose25/C050.npy.part` | 103284864 | 2026-12-06T19:23:51.2464362Z |
| `y/dose10/C050.npy.part` | 103284864 | 2026-12-06T19:23:51.2494311Z |

394*262144+128 = 103284864. N méta de C050 = 394. Ces `.part` n'ont pas été supprimés : le processus les a ouverts, et la consigne ne permettait de retirer que d'éventuels `.part` de C224, après un arrêt qui n'a pas eu lieu.

91 autres patients des splits n'ont ni `.npy` final ni `.part`. Seul C050 a des `.part`.

## 4. Le code actuel et deux processus

`medrestore/generer_paires.py`, lecture seule.

Sûr, déjà en place :

- Graine par coupe, pas un RNG global partagé : `simuler_poisson` construit `np.random.default_rng(np.random.SeedSequence(graine_liste(...)))` avec `[42, entier_patient, index, dose_code]`.
- `volume_y_valide` exige taille, shape, dtype, puis pixels finis dans [0, 1]. Un `.part` n'est pas un volume fini. Si les deux doses sont valides, `generer_un_patient` journalise `PATIENT_REPRISE` et ne réécrit pas.
- Chemins distincts : `paires/y/dose25/{patient}.npy` et `paires/y/dose10/{patient}.npy`.
- Physique lue, non modifiée : `N0_REFERENCE = 27000`, doses `(25, 6750)` et `(10, 2700)`, `theta_radon` = `linspace(0, 180, 360, endpoint=False)`, Poisson, FBP `iradon` rampe, `output_size=256`, `interpolation="linear"`, `circle=False`.

Pas sûr pour 2 processus sans modification :

- Aucun verrou par patient. Les deux processus parcourent le même ordre. Les deux peuvent voir le même patient non valide et ouvrir le même `.part`. Le second appelle `PART_ORPHELIN_SUPPRIME` puis `unlink` sur le fichier que le premier écrit.
- `executer_complet` commence par `ecrire_suivi_generation` avec une liste `termines` vide (`note` = `démarrage`), ce qui remplace `etat_generation.json`, `bilan_patients.csv` et `rapports/rapport_generation.md`.
- Après chaque patient, ces trois fichiers sont réécrits depuis la seule liste `termines` de ce processus, qui part de zéro. `ecrire_texte_atomique` fait un `os.replace`, donc chaque remplacement est atomique, mais le contenu est le compteur de ce processus-là. Deux écrivains s'écrasent.
- `enregistrer_index_complet` relit tout `index.csv`, retire le patient, réécrit le fichier entier. Deux écritures simultanées perdent des lignes.
- `journal` est un `print`. Le lanceur actuel redirige vers un seul `generation.log` en ajout. Deux processus sur ce fichier se mélangent sans verrou.

Conclusion : le code actuel n'est pas sûr pour 2 processus sans modification. Une modification minimale (lanceur ou `--parallele`, verrou exclusif par patient, skip des volumes valides, journal par processus ou append verrouillé, un seul écrivain pour l'état) n'est permise qu'après l'arrêt. L'arrêt n'a pas été fait. Le fichier n'a pas été modifié.

## 5. RAM — cause du blocage

Machine : `TotalVisibleMemorySize` 16024,3 Mo.

Relevé A, avant la lecture pixel des volumes :

| Mesure | Valeur |
| --- | ---: |
| Mémoire physique libre (`FreePhysicalMemory`) | 2312,2 Mo |
| Disponible (`AvailableMBytes`) | 2321 Mo |
| Working set PID 24128 | 171,7 Mo |
| Mémoire privée PID 24128 | 835,8 Mo |
| Commit utilisé / limite | 30651215872 / 37877424128 octets |

Estimation de disponible après arrêt de 24128 = disponible + working set = 2321 + 171,7 = 2492,7 Mo (2,43 Gio). Plafond haut, en ajoutant toute la mémoire privée (au-dessus du working set, donc au-dessus de la RAM physique réellement rendue) : 2321 + 835,8 = 3156,8 Mo (3,08 Gio).

Relevé B, après la lecture pixel, PID toujours 24128 :

| Mesure | Valeur |
| --- | ---: |
| Mémoire physique libre | 2487,1 Mo |
| Disponible (`AvailableMBytes`) | 2478 Mo |
| Working set PID 24128 | 155,2 Mo |
| Mémoire privée PID 24128 | 835,2 Mo |
| Commit utilisé / limite | 30457692160 / 37877424128 octets |

Estimation après arrêt = 2478 + 155,2 = 2633,2 Mo (2,57 Gio). Plafond privé = 2478 + 835,2 = 3313,2 Mo (3,24 Gio). Commit libre sur ce relevé : 7419731968 octets (6,91 Gio). Le commit n'est pas le mur. La RAM physique l'est.

Règle appliquée : 2 × 1,2 Gio + 1 Gio de marge = 3,4 Gio (3482 Mo). Les deux estimations physiques (2,43 et 2,57 Gio) sont en dessous. Les deux plafonds privés (3,08 et 3,24 Gio) sont aussi en dessous. Écart du relevé B : 848 Mo sous l'estimation physique, 168 Mo encore sous le plafond privé.

Les plus gros working sets vus en même temps, hors 24128 : Chrome 548 Mo et 539 Mo, Explorer 413 Mo, éditeur 361 Mo, puis d'autres processus Chrome entre 200 et 410 Mo. Ils n'ont pas été fermés.

Conséquence : 24128 n'a pas été arrêté. Deux workers n'ont pas été démarrés. Pas de passage à 3 ou 4.

## 6. Espace F:

| Mesure | Octets |
| --- | ---: |
| Libre F: | 52522360832 |
| Reste à écrire (formule du générateur : par dose sans `.npy` valide, `N*262144+4096`) | 15495028736 |
| Libre F: moins ce reste | 37027332096 |
| Seuil du code | 10000000000 |
| Libre C: | 8069689344 |

37027332096 ≥ 10000000000. F: passe. C: est au-dessus du seuil de 150000000 octets du script. Le disque n'est pas la cause du blocage. Le reste à écrire compte C050 en entier, alors que ses `.part` occupent déjà 2×103284864 octets : la marge réelle est un peu plus large que le chiffre ci-dessus. Cela ne change pas la décision RAM.

## Phase 2 et phase 3

Phase 2 non exécutée. Pas de PID parallèle. Pas de patients en cours côté parallèle. Pas de débit. Pas de test `array_equal` en mémoire. Les mtime des 7 sont ceux du tableau de la section 2, relus après le contrôle pixel, identiques.

PID 24128 vivant à la fin de ce rapport. Cohorte : 8 volumes patients valides sur 99, 2520 coupes sur 32073. Génération non terminée.
