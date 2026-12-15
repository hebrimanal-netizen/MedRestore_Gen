# Diagnostic d'espace disque — Partie B

Relevés en lecture seule le 2026-12-06, de 13:22:12 UTC à 13:38:08 UTC. Fuseau de la machine : Morocco Standard Time, décalage 00:00:00, donc les horodatages `dir` sont en UTC.

Aucune suppression, aucun déplacement, aucune troncature. PID 25804 non arrêté, non suspendu, non relancé. Aucune seconde génération. `generer_paires.py` non modifié. `C:\Windows` et `Program Files` non parcourus. Pas de débogueur.

Les octets ci-dessous viennent des relevés de cette mission. Go = octets / 1 000 000 000, Gio = octets / 1 073 741 824, tous deux arrondis à 6 décimales. Les octets font foi.

## État de PID 25804

Heure des contrôles : 13:22:12 UTC, 13:24:10 UTC, 13:28:24 UTC, 13:36:30 UTC, 13:38:08 UTC.

Le PID 25804 est absent à chacun de ces contrôles. Aucun `python.exe` ni `pythonw.exe` n'était en cours. Ligne de commande, processus parent, enfants, compteurs d'E/S, temps CPU, mémoire de travail et handles ne sont plus lisibles : le processus n'existe plus. L'environnement du PID n'a pas pu être lu. Aucun outil de handles ni débogueur n'a été utilisé.

Le journal `outputs\partie_b\paires\logs\generation.log` se termine par :

- `LANCEUR_FIN code=-1073741818` le 2026-12-06 à 12:15:34,73 UTC. Ce code signé vaut `0xC0000006` (page illisible). C'est le premier lancement.
- Second lancement à 12:28:10,08 UTC. `PATIENT_OK C219 1/99`, puis `PATIENT_DEBUT C180` et `PATIENT_ECRITURE C180`.
- Exception `numpy._core._exceptions._ArrayMemoryError` : impossible d'allouer 5,62 Mio pour un tableau `(1024, 360)` complex128, dans `skimage` `iradon` (`fft`).
- `LANCEUR_FIN code=1` le 2026-12-06 à 13:19:57,73 UTC.

`etat_generation.json`, lu tel quel, n'a pas été mis à jour après cet arrêt : `statut` `en_cours`, `patients_termines` 1, `patients_attendus` 99, `coupes_terminees` 344, `dernier` `C219`, horodatage `2026-12-06T12:54:55.162642+00:00`.

Fichiers de résultats revus à 13:38:07 UTC :

- `y\dose25\C219.npy` : 90 177 664 octets, dernière écriture 12:28:15 UTC
- `y\dose10\C219.npy` : 90 177 664 octets, dernière écriture 12:28:15 UTC
- aucun fichier `C180` et aucun `.part` dans ces deux dossiers

Le lanceur `outputs\partie_b\paires\logs\lancer_complet.cmd` montre la commande qu'il lance. Ce n'est pas une lecture du processus, puisque le PID est mort :

`C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires.py --complet --je-confirme-les-32073-coupes`

## Espace libre C: et F:

Source : `Win32_LogicalDisk`. Taille des volumes inchangée : C: 247 857 147 904 octets, F: 255 387 680 768 octets.

| Heure UTC | C: libre (octets) | C: utilisé (octets) | F: libre (octets) | F: utilisé (octets) |
| --- | ---: | ---: | ---: | ---: |
| 13:22:12,725 | 120 434 688 | 247 736 713 216 | 51 432 570 880 | 203 955 109 888 |
| 13:27:53,475 | 121 929 728 | 247 735 218 176 | 51 432 570 880 | 203 955 109 888 |
| 13:28:23,992 | 121 757 696 | 247 735 390 208 | 51 432 570 880 | 203 955 109 888 |
| 13:36:30,469 | 125 120 512 | 247 732 027 392 | 51 722 399 744 | 203 665 281 024 |
| 13:38:08,222 | 124 538 880 | 247 732 609 024 | 51 724 492 800 | 203 663 187 968 |

Relevé le plus récent, 13:38:08 UTC :

- C: libre 124 538 880 octets (0,124539 Go, 0,115986 Gio) ; utilisé 247 732 609 024 octets (247,732609 Go, 230,718971 Gio)
- F: libre 51 724 492 800 octets (51,724493 Go, 48,172188 Gio) ; utilisé 203 663 187 968 octets (203,663188 Go, 189,676125 Gio)

Intervalle de 30 s demandé, PID déjà mort : de 13:27:53,475 à 13:28:23,992, C: libre passe de 121 929 728 à 121 757 696 octets, soit −172 032 octets. F: reste à 51 432 570 880 octets. Les compteurs d'écriture du PID 25804 ne sont pas disponibles. Ce petit mouvement de C: ne vient pas d'une génération encore active.

Entre 13:28:23 et 13:36:30, F: libre augmente de 289 828 864 octets. Ce diagnostic n'a rien supprimé. Les deux `C219.npy` ont encore la même taille à 13:38:07. La cause de cette hausse n'a pas été identifiée.

Le seuil du script est `SEUIL_C_OCTETS` = 150 000 000. Au relevé de 13:38:08, il manque 25 461 120 octets pour l'atteindre. Un nouveau lancement s'arrêterait avant les imports scientifiques. Aucun lancement n'a été fait ici.

Mémoire au relevé de 13:27:53 UTC (`Win32_OperatingSystem`) : RAM visible 16 408 876 Kio, RAM libre 3 520 516 Kio, mémoire virtuelle libre 2 997 208 Kio, fichier d'échange stocké 11 223 068 Kio, espace libre dans les fichiers d'échange 10 603 348 Kio. Dernier démarrage : 2026-12-05 10:19:41 UTC.

`Win32_PageFileUsage` au même moment : `C:\pagefile.sys`, alloué 10 960 Mo, usage courant 605 Mo, pic 2 074 Mo. `Win32_PageFileSetting` n'a rien renvoyé. Taille du fichier par `dir` : 11 527 733 248 octets, horodatage 2026-12-06 12:44 UTC. `swapfile.sys` : 16 777 216 octets, horodatage 2026-12-05 10:19 UTC. Pas de `hiberfil.sys`.

## Principaux dossiers volumineux sur C:

Parcours `robocopy /L` (liste seule, mêmes source et destination, aucune copie) entre 13:33:49 et 13:34:01 UTC. Colonne Total. Les jonctions sont exclues (`/XJ`). Quand les colonnes Total et Ignoré divergent, le dossier bougeait pendant le parcours : le chiffre publié est la colonne Total.

Les cinq plus gros dossiers mesurés :

| Dossier | Octets (Total) | Fichiers | Dernière écriture du dossier (UTC) | Note |
| --- | ---: | ---: | --- | --- |
| `C:\Users\info\VirtualBox VMs` | 15 840 685 267 | 15 | 2026-04-21 23:13:13 | deux disques VDI, voir plus bas |
| `C:\Users\info\anaconda3` | 13 471 395 589 | 299 304 | 2026-03-06 11:19:42 | colonne Ignoré 13 473 233 860 pendant le parcours |
| `C:\Users\info\AppData\Local\Programs` | 11 191 244 202 | 96 080 | 2026-08-21 11:43:27 | contient l'installation Python du lanceur |
| `C:\ProgramData` | 8 258 531 935 | 5 930 | 2026-10-16 22:01:31 | code robocopy 8, parcours incomplet ; colonne Ignoré 8 337 731 373 |
| `C:\Users\info\Downloads` | 8 232 450 843 | 37 886 | 2026-12-04 22:02:55 | |

Fichier système plus gros que `Programs` et que `Downloads` : `C:\pagefile.sys`, 11 527 733 248 octets.

Autres dossiers mesurés, du plus gros au plus petit :

| Dossier | Octets | Fichiers | Dernière écriture UTC |
| --- | ---: | ---: | --- |
| `C:\Users\info\AppData\Local\Android` | 4 557 587 411 | 28 541 | 2025-11-01 08:02:24 |
| `C:\Users\info\AppData\Local\Docker` | 4 314 700 487 | 54 | 2025-11-05 10:38:58 |
| `C:\Oracle19c` | 3 884 350 959 | 54 938 | 2025-12-13 08:14:40 |
| `C:\Users\info\AppData\Local\Microsoft` | 3 727 132 317 | 28 005 | 2026-12-06 13:19:45 |
| `C:\Users\info\AppData\Local\Google` | 3 439 731 964 | 17 469 | 2026-08-26 20:48:14 |
| `C:\Users\info\AppData\Local\wsl` | 2 872 086 871 | 2 | 2025-12-18 09:18:22 |
| profil éditeur, données itinérantes | 2 377 318 049 | 8 685 | 2026-12-06 11:54:03 |
| `C:\FetoVision-main` | 2 085 028 001 | 57 364 | 2026-10-11 18:29:37 |
| `C:\Users\info\AppData\Local\uv` | 2 023 069 028 | 54 059 | 2026-10-11 17:48:35 |
| `C:\Users\info\.venvs` | 1 868 867 091 | 23 047 | 2026-05-07 17:52:14 |
| `C:\hadoopsetup` | 1 195 997 510 | 22 828 | 2026-10-29 21:53:50 |
| modèles locaux sous le profil | 986 069 426 | 11 | 2026-09-27 11:58:20 |
| `C:\Users\info\AppData\Local\Packages` | 875 601 983 | 8 331 | 2026-12-06 13:33:40 |
| `C:\SQL2025` | 883 561 122 | 425 | 2025-11-21 21:57:31 |
| `C:\xampp` | 815 448 361 | 17 803 | 2026-05-11 20:30:17 |
| journaux de session sous le profil | 793 864 367 | 1 474 | 2026-12-02 05:49:06 |
| `C:\Users\info\AppData\Local\JetBrains` | 690 930 559 | 5 848 | 2026-03-05 17:51:42 |
| `C:\Users\info\Documents` | 519 696 105 | 8 259 | 2026-12-06 13:33:39 |
| `C:\Users\info\AppData\Local\Temp` | 307 877 324 | 116 | 2026-12-06 13:33:49 |
| `C:\Users\info\PycharmProjects` | 126 366 455 | 3 015 | 2026-05-07 16:30:21 |
| `C:\SWSetup` | 100 711 912 | 26 | 2023-12-28 16:48:20 |
| `C:\Users\info\.m2` | 191 585 417 | 2 042 | 2026-04-18 01:38:55 |
| `C:\Users\info\AppData\Local\pip` et `pip\Cache` | 76 570 167 | 428 | 2026-12-01 01:52:19 |
| configuration locale de l'éditeur | 61 730 380 | 2 752 | 2026-12-06 11:54:39 |

Somme des totaux mesurés sans compter deux fois le même arbre (Python compté dans `Programs`, le cache pip compté une fois, Hugging Face compté dans `.cache`) : 107 364 086 407 octets. Espace utilisé de C: à 13:36:30 UTC : 247 732 027 392 octets. Écart indicatif : 140 367 940 985 octets. Cet écart couvre `C:\Windows`, `Program Files`, `Program Files (x86)` et `System Volume Information`, qui n'ont pas été parcourus, plus les dossiers non mesurés. Les deux chiffres ne sont pas simultanés à la seconde près.

Détail des plus gros fichiers identifiés dans les dossiers du haut :

- `Cloudera-quickstart-vm-5.12.0-0-virtualbox-disk1.vdi` : 9 878 634 496 octets, 2026-03-11 12:06:38 UTC
- `CentOS_7.9.2009_VBG_LinuxVMImages.COM-disk001.vdi` : 5 960 105 984 octets, 2025-11-20 07:36:39 UTC
- `C:\Users\info\AppData\Local\Docker\wsl\disk\docker_data.vhdx` n'a pas été repris par son chemin complet ; le fichier `docker_data.vhdx` fait 4 180 672 512 octets, 2026-08-10 15:15:23 UTC
- `C:\Users\info\AppData\Local\wsl\{f5a1d74a-cb02-430f-a5cb-85f5fc4ea98c}\ext4.vhdx` : 2 872 049 664 octets, 2026-09-11 14:16:37 UTC
- Python du lanceur, `C:\Users\info\AppData\Local\Programs\Python` : 2 542 957 092 octets, 65 770 fichiers, 2026-05-07 17:44:10 UTC

Dans `C:\ProgramData`, les plus gros enfants lus : `Microsoft` 4 674 953 723 octets (code 8), `Package Cache` 1 401 508 667 octets (code 0), `MySQL` 978 843 336 octets (code 8). `Packages` et `WindowsHolographicDevices` : code robocopy 16, taille non obtenue.

## Dossiers demandés

`TEMP` du compte qui a exécuté ce relevé : `C:\Users\info\AppData\Local\Temp`. `TMP` pointe au même endroit. `TMPDIR` est vide dans ce shell. `%LOCALAPPDATA%\Temp` est donc le même dossier.

| Dossier demandé | Résultat au relevé 13:33–13:34 UTC |
| --- | --- |
| `%TEMP%` et `%LOCALAPPDATA%\Temp` | présent, 307 877 324 octets, 116 fichiers, 16 répertoires, dernière écriture 13:33:49 UTC |
| profil éditeur local | présent, 5 891 755 octets, 57 fichiers, 101 répertoires, 2026-11-29 22:41:55 UTC |
| `%LOCALAPPDATA%\pip\Cache` | présent, 76 570 167 octets, 428 fichiers, 813 répertoires, 2026-12-01 01:52:19 UTC |
| `%APPDATA%\pip` | absent |
| `%USERPROFILE%\.matplotlib` | présent, 168 157 octets, 2 fichiers, 2026-10-11 18:34:36 UTC |
| `%LOCALAPPDATA%\matplotlib` | absent |
| `%USERPROFILE%\.cache\huggingface` | présent, 46 087 octets, 2 fichiers, 2026-11-15 14:07:30 UTC |
| `%USERPROFILE%\.huggingface` et `%LOCALAPPDATA%\huggingface` | absents |
| journaux de session sous le profil | présent, 793 864 367 octets, 1 474 fichiers, 508 répertoires, dossier daté 2026-12-02 05:49:06 UTC |

Complément sur l'éditeur, hors la liste stricte mais ciblé : données itinérantes 2 377 318 049 octets ; cache de compilation 5 486 208 octets ; configuration locale 61 730 380 octets.

Aucun de ces parcours ne s'est arrêté sur ENOSPC. Le code 8 de `ProgramData` est un accès refusé partiel, pas un disque plein.

## Origine probable de la saturation

C: n'a pas été rempli par les temporaires de cette génération. Au second démarrage, le journal note déjà `C_LIBRE 252280832` (12:28:10 UTC) et `F_LIBRE 51596722176`. Le disque C: était donc déjà au-delà de 99 % plein avant C180.

Le lanceur pose `TEMP`, `TMP` et `TMPDIR` sur `F:\MedRestore_Gen\temp`, puis `preparer_processus()` dans `generer_paires.py` les remplace par `F:\MedRestore_Gen\outputs\logs\tmp` et quitte si le lecteur n'est pas F:. À 13:27:53 UTC, `F:\MedRestore_Gen\temp` ne contenait aucun fichier listé. `F:\MedRestore_Gen\outputs\logs\tmp` faisait 94 915 octets (2 fichiers, 9 répertoires). Les écritures prévues du script sont sur F:.

Le volume des 230 Gio utilisés est déjà là : machines VirtualBox, Anaconda, `Programs`, fichier d'échange, téléchargements, Android, Docker, Oracle, WSL, et le reste non mesuré sous Windows et Program Files.

Ce qui a pu consommer les derniers mégaoctets pendant la génération, sans expliquer les 230 Gio :

- `pagefile.sys` est sur C: et a été réécrit à 12:44 UTC, pendant le calcul. Avec environ 120 Mo libres, Windows ne peut plus l'agrandir.
- Des journaux Office sous `%TEMP%\Diagnostics`, plusieurs fichiers de 20 971 520 octets, horodatés 12:44 UTC et 13:00 UTC. Word est ouvert (PID 4508 et 19392 à 13:38:07 UTC).
- `AppData\Local\Microsoft`, dernière écriture 13:19:45 UTC, proche de l'arrêt à 13:19:57 UTC. Taille du dossier : 3 727 132 317 octets, pas un fichier unique identifié comme cause.

L'environnement du PID 25804 n'a pas pu être lu. La déduction vient du lanceur et du script : les variables TEMP prévues pointent vers F:, et les dossiers correspondants sur F: sont presque vides. Rien n'indique que la génération continuait d'écrire sur C: après 13:19:57. Le PID est mort, et sur 30 secondes F: n'a pas bougé pendant que C: ne bougeait que de 172 032 octets.

## Fichiers temporaires potentiellement supprimables

Rien n'a été supprimé.

| Cible | Taille relevée | Risque si une suppression manuelle était autorisée plus tard |
| --- | --- | --- |
| Journaux sous `C:\Users\info\AppData\Local\Temp\Diagnostics` (WINWORD, EXCEL, POWERPNT, ONENOTE) | le dossier Temp entier fait 307 877 324 octets ; les plus gros fichiers vus font 20 971 520 octets chacun | Word est ouvert. Fichiers probablement verrouillés. Risque faible pour les données MedRestore, risque de perturber Office. Gain trop petit pour rendre C: confortable. |
| `C:\Users\info\AppData\Local\pip\Cache` | 76 570 167 octets | Risque faible : un prochain `pip` retélécharge. Le lanceur dirige `PIP_CACHE_DIR` vers F:. |
| profil éditeur local, cache de compilation, `.matplotlib`, `.cache\huggingface`, `npm-cache` | 5 891 755 + 5 486 208 + 168 157 + 46 087 + 7 100 octets | Risque faible, gain négligeable. |
| données itinérantes de l'éditeur | 2 377 318 049 octets | Risque élevé : état de l'éditeur, pas un cache jetable isolé. |
| journaux de session sous le profil | 793 864 367 octets | Risque élevé pendant cette session : journaux de session. |
| `pagefile.sys` et `swapfile.sys` | 11 527 733 248 et 16 777 216 octets | Ne pas supprimer à chaud. Fichiers système en usage. |
| VDI VirtualBox, `anaconda3`, `Downloads`, Docker, WSL | voir le tableau | Données utilisateur ou environnements. Risque de perte définitive. Ce ne sont pas des temporaires. |
| `AppData\Local\Programs\Python` | 2 542 957 092 octets | Ne pas y toucher : c'est l'interpréteur du lanceur, `VCRUNTIME140.dll` y est chargé. |
| Résultats F:, `.npy`, `.part`, `outputs` | `C219.npy` 90 177 664 octets chacun | Ne pas y toucher. |

## Risques pour la génération

La génération est déjà arrêtée. Code de sortie 1 à 13:19:57 UTC, après `ArrayMemoryError` sur une allocation de 5,62 Mio. Le premier lancement était mort avec `0xC0000006` sur une page de `VCRUNTIME140.dll`.

C: a encore 124 538 880 octets libres, sous le seuil de 150 000 000. Le fichier d'échange est sur ce volume. S'il reste sans marge, un futur calcul `iradon` / FFT peut de nouveau échouer : soit par `0xC0000006` quand une page mise en fichier d'échange ne peut plus être relue, soit par `ArrayMemoryError` quand Windows refuse d'engager de la mémoire. Le seuil de 150 Mo du script évite un démarrage, il ne donne pas une marge confortable pour le fichier d'échange.

C219 est sur le disque, dose25 et dose10, 90 177 664 octets chacun, horodatage inchangé. C180 n'a pas de fichier de sortie. `etat_generation.json` indique toujours C219, 1/99. Reprendre la cohorte demanderait un lancement explicite. Ce diagnostic ne le fait pas.

F: a environ 51,7 Go libres au dernier relevé, au-dessus du seuil de 10 Go du script. Le blocage observé n'est pas le manque de place sur F:.

## Recommandations

Lecture seule, sans autorisation supplémentaire :

- Ne pas relancer `lancer_complet.cmd` tant que C: n'a pas été élargi volontairement.
- Ne pas toucher aux `C219.npy`, au journal, ni à `etat_generation.json`.
- Laisser le fichier d'échange en place.

Action manuelle, seulement après autorisation, du plus sûr au plus risqué :

1. Fermer Word, puis seulement ensuite envisager les journaux `Temp\Diagnostics`. Gain plafonné par les 307 877 324 octets du dossier Temp. Cela peut franchir le seuil de 150 Mo, pas fournir une marge de fichier d'échange.
2. Le cache pip de 76 570 167 octets est le second candidat le plus étroit. Gain modeste.
3. Pour une marge réelle sur C:, il faut une décision sur de gros dossiers déjà présents et étrangers à MedRestore, en premier les VDI VirtualBox (9 878 634 496 et 5 960 105 984 octets). Risque de perte des machines virtuelles.
4. Ne pas supprimer Anaconda, Python 3.11, le profil de l'éditeur, les journaux de session, le fichier d'échange, ni quoi que ce soit sous `F:\MedRestore_Gen`.

Aucune suppression n'a été faite, en attente d'autorisation.
