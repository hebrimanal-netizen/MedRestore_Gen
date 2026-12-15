# Reprise Partie B après suppression de la VM CentOS

Date du constat : 2026-12-06. Les heures ci-dessous sont en UTC lorsque la commande les a imprimées. Les deux lectures Win32 d'espace disque entourant `unregistervm` n'ont pas été horodatées à la seconde ; la relance, elle, l'est.

## 1. Suppression de la VM CentOS

Identité relue avant la commande :

- Dossier : `C:\Users\info\VirtualBox VMs\CentOS_7.9.2009_VBG_LinuxVMImages.COM` (présent).
- Fichier : `CentOS_7.9.2009_VBG_LinuxVMImages.COM.vbox`.
- UUID dans le `.vbox` et dans `VBoxManage showvminfo` : `{f311ebca-8c32-41c0-929a-c9a51064d8a4}`.
- État : `VMState=poweroff`. Aucune VM en cours (`list runningvms` vide).

Commande exécutée, code de sortie 0 :

```
& "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" unregistervm "{f311ebca-8c32-41c0-929a-c9a51064d8a4}" --delete
```

Après :

- `C:\Users\info\.VirtualBox\VirtualBox.xml` ne contient plus `{f311ebca-8c32-41c0-929a-c9a51064d8a4}`.
- Le dossier CentOS n'existe plus.
- VirtualBox n'a pas été désinstallé.
- VM restantes dans `VirtualBox.xml` : `{f4cd4ffb-ca67-42c0-a2a4-4fe0f4b1f68f}` (ubuntu client), `{5cf843bc-5115-49d4-9fb6-e6065606cb62}` (ubuntu server), `{79c30bcc-1338-43bc-9840-9025a8ac0960}` (cloudera, source `F:\MANAL\...`). Aucune de ces VM n'a été désenregistrée.
- `F:\MANAL` n'a pas été modifié.

Cloudera, relu après la suppression, sans modification :

| Emplacement | Présent | Taille du dossier | Taille du `.vbox` | mtime UTC du `.vbox` |
|---|---|---:|---:|---|
| `C:\Users\info\VirtualBox VMs\cloudera-quickstart-vm-5.12.0-0-virtualbox` | oui | 9 879 357 764 | 8 482 | 2026-03-25 09:24:24.7509417Z |
| `F:\MANAL\cloudera-quickstart-vm-5.12.0-0-virtualbox` | oui | 16 126 310 689 | 9 871 | 2026-05-19 20:04:49.7876598Z |

Le `.vbox` sous `F:\MANAL` avait déjà cette taille et ce mtime avant la suppression.

## 2. Espace disque (Win32_LogicalDisk, octets libres)

| Moment | C: | F: |
|---|---:|---:|
| Immédiatement avant `unregistervm` | 69 464 064 | 53 811 105 792 |
| Immédiatement après `unregistervm` | 4 429 463 552 | 53 811 105 792 |
| Immédiatement avant la relance (2026-12-06T15:39:49.861Z) | 3 345 543 168 | 53 810 995 200 |

Octets libres gagnés sur C: par la suppression : 4 429 463 552 − 69 464 064 = **4 359 999 488**. F: est resté à 53 811 105 792. Le VDI supprimé annonçait `Length` = 5 960 105 984 ; le gain Win32 est le delta de `FreeSpace`, pas cette longueur logique.

Entre la mesure d'après suppression et la relance, C: est passé de 4 429 463 552 à 3 345 543 168. Au moment de la relance il restait au-dessus de 500 000 000 octets, et au-dessus du seuil du code `SEUIL_C_OCTETS` = 150 000 000 (non modifié). Le journal de la relance confirme `C_LIBRE 3345543168`.

Place des `y` : 16 815 489 024 octets de pixels pour 32 073 coupes × 2 doses. Déjà écrit pour C219 : 344 × 262 144 × 2 = 180 355 072. Reste pixels = 16 635 133 952. Seuil utilisateur : 10 000 000 000 + 16 635 133 952 = 26 635 133 952. F: libre à la relance, 53 810 995 200, est au-dessus. Le code a calculé `reste_octets=16635936768` (pixels manquants plus 4 096 octets par volume absent) et a démarré : 53 810 995 200 − 16 635 936 768 = 37 175 058 432, au-dessus de `SEUIL_F_OCTETS` = 10 000 000 000.

## 3. État de la génération avant relance

Aucun processus `python.exe` / `pythonw.exe` n'était vivant. Aucun second processus n'a donc été évité pour cause de doublon ; un seul a été lancé.

`outputs\partie_b\paires\etat_generation.json` lu avant relance :

- `statut` : `en_cours`
- `patients_termines` : 1 / 99
- `coupes_terminees` : 344 / 32 073
- `dernier` : `C219`
- `utc` : `2026-12-06T12:54:55.162642+00:00`
- `generation_complete_cohorte` : false

`etats_patients\` ne contenait que `C219.json` (`termine: true`, `n_coupes: 344`, `utc: 2026-12-06T12:54:50.458267+00:00`).

Fin de `generation.log` avant relance : le lancement de 2026-12-06 12:28:10 a écrit C219 (`PATIENT_FIN C219`, `C219_172_OK`, `PATIENT_OK C219 1/99`), a commencé C180 (`PATIENT_ECRITURE C180`), puis s'est arrêté sur `numpy._core._exceptions._ArrayMemoryError` (allocation de 5,62 MiB). `LANCEUR_FIN code=1` à 13:19:57. Le journal n'est pas ouvert par `generer_paires.py` : `journal()` fait `print(..., flush=True)`. `logs\lancer_complet.cmd` ajoute avec `>>` vers `generation.log`.

## 4. Patients

Cohorte lue dans `data\splits` : train 69, validation 15, test 15, soit 99 identifiants distincts. Ordre de génération : train, puis validation, puis test. Premier identifiant : C219. Deuxième : C180.

Avant la relance :

- Terminé (les deux `.npy` présents, 90 177 664 octets chacun, contrôle `volume_y_valide` vrai) : **C219**.
- Incomplet (fichier `.part`) : **aucun**.
- Non commencés (ni `.npy` final ni `.part`) : **les 98 autres**, y compris **C180**. C180 n'est pas terminé : l'exécution précédente l'a commencé, le plantage a supprimé les `.part`, et aucun `C180.npy` n'était présent.

Train, non commencés avant relance : C180, C267, C027, C115, C098, C002, C224, C050, C182, C238, C030, C160, C266, C158, C268, C155, C130, C193, C107, C170, C221, C141, C113, C246, C203, C280, C023, C125, C234, C186, C150, C140, C135, C296, C157, C252, C037, C124, C081, C128, C129, C070, C190, C175, C231, C021, C120, C241, C145, C004, C052, C126, C169, C202, C078, C179, C092, C016, C019, C077, C151, C181, C299, C072, C217, C137, C255, C074.

Validation, tous non commencés : C001, C293, C174, C272, C162, C261, C095, C218, C249, C232, C189, C102, C099, C258, C295.

Test, tous non commencés : C012, C166, C227, C031, C213, C257, C042, C067, C100, C111, C121, C290, C009, C049, C245.

Condition de saut dans `medrestore\generer_paires.py`, fonction `generer_un_patient` : les deux volumes doivent passer `volume_y_valide` (fichier, en-tête float32 little-endian, forme `(n, 256, 256)`, taille = décalage d'en-tête + `n * 262144`, puis pixels finis dans `[0, 1]`). Si oui, le code journalise `PATIENT_REPRISE` et retourne sans `PATIENT_ECRITURE` ni `os.replace`. Lecture seule avant relance : C219, `n=344`, les deux doses `shape=(344, 256, 256)`, `descr=<f4`, décalage 128, taille 90 177 664, `volume_y_valide=True`. `index.csv` contient déjà 344 lignes C219, donc l'index n'est pas réécrit. `C219.json` existe, donc l'état patient n'est pas réécrit lorsque `deja=True`.

## 5. Relance

Conditions réunies : aucun `generer_paires` vivant, C219 valide et sauté par le code, F: suffisant, C: à 3 345 543 168 octets. `generer_paires.py` n'a pas été modifié.

Lancement détaché le 2026-12-06T15:39:50.304Z :

`Start-Process` de `cmd.exe /d /c F:\MedRestore_Gen\outputs\partie_b\paires\logs\lancer_complet.cmd`

Ce lanceur fixe, pour ce processus, `TEMP`/`TMP`/`TMPDIR`, `MPLCONFIGDIR`, `PYTHONPYCACHEPREFIX`, `XDG_CACHE_HOME`, `PIP_CACHE_DIR`, `HF_HOME`, `MPLBACKEND=Agg`, puis appelle :

`python.exe -u F:\MedRestore_Gen\medrestore\generer_paires.py --complet --je-confirme-les-32073-coupes`

stdout et stderr ajoutés (`>>`) à `F:\MedRestore_Gen\outputs\partie_b\paires\logs\generation.log`. Taille du journal avant ajout : 2 471 octets. L'historique antérieur est conservé.

Preuve, processus encore vivant à 2026-12-06T15:45:51.636Z :

- PID Python : **5804**. Parent : **12184** (`cmd.exe /d /c ...\lancer_complet.cmd`), créé à 15:39:50, Python créé à 15:39:51.
- Ligne de commande : `"C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe" -u "F:\MedRestore_Gen\medrestore\generer_paires.py" --complet --je-confirme-les-32073-coupes`

Nouvelles lignes du journal :

```
LANCEUR_DEBUT 06/12/2026 15:39:50,44
C_LIBRE 3345543168
F_LIBRE 53810995200
COMPLET_DEBUT patients=99 coupes=32073 reste_octets=16635936768 F_LIBRE=53810995200
PATIENT_DEBUT C219 N=344 split=train schema=lignes_index
PATIENT_REPRISE C219 volumes valides, non recalculés
C219_172_COMPARAISON début
C219_172_OK chaînes .12g identiques au CSV du prototype
PATIENT_OK C219 1/99
PATIENT_DEBUT C180 N=347 split=train schema=lignes_index
PATIENT_ECRITURE C180 doses=[25, 10] octets=181936128 F_LIBRE=53810995200
```

`PATIENT_DEBUT C219` est écrit avant le test de validité. Il n'y a pas de `PATIENT_ECRITURE C219`. La ligne `PATIENT_REPRISE` indique que les volumes ne sont pas recalculés. Le premier patient réellement écrit est **C180**.

À 15:45:51 UTC, C180 n'est pas terminé : `C180.npy.part` existe pour dose10 et dose25, 90 964 096 octets chacun (taille du memmap ouvert, pas un volume final). `etat_generation.json` relu alors : `patients_termines` 1, `dernier` `C219`, `utc` `2026-12-06T15:40:02.104867+00:00`, `statut` `en_cours`. Le processus n'était pas mort ; il n'a pas été relancé une seconde fois.

## 6. C219 non recalculé

| Fichier | Taille avant | mtime UTC avant | Taille après | mtime UTC après |
|---|---:|---|---:|---|
| `y\dose25\C219.npy` | 90 177 664 | 2026-12-06 12:28:15.8262085Z | 90 177 664 | 2026-12-06 12:28:15.8262085Z |
| `y\dose10\C219.npy` | 90 177 664 | 2026-12-06 12:28:15.8302069Z | 90 177 664 | 2026-12-06 12:28:15.8302069Z |

Les tailles et les mtime sont identiques avant la relance et après `PATIENT_REPRISE` / `PATIENT_ECRITURE C180` (contrôle répété à 2026-12-06T15:42:18.996Z).
