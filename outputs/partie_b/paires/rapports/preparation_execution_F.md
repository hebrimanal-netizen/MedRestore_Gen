# Préparation d'exécution sur F:

Relevé en lecture seule, puis deux fichiers nouveaux. Heure du relevé d'espace retenu : 2026-12-06 14:04:18 UTC.

Aucune suppression. Aucun fichier de résultat réécrit. `generer_paires.py` non modifié. Génération non relancée.

## Chemins qui utilisent encore C:

L'interpréteur attendu est bien là : `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe` (103 192 octets, mtime 2024-04-02 11:43:20 UTC). `Get-Command python` dans ce shell pointe vers le même fichier. Dans le même dossier : `python311.dll` (5 800 216 octets), `VCRUNTIME140.dll` (119 192 octets), `VCRUNTIME140_1.dll` (49 528 octets). Ces fichiers n'ont pas été déplacés.

`site-packages` du même préfixe, présence testée sans import : `numpy`, `scipy`, `skimage`, `matplotlib`, `joblib` et `pip` sont présents. Le dossier `numba` est absent. Le dossier `huggingface_hub` est absent.

`F:\MedRestore_Gen\logs\lancer_complet.cmd` n'existe pas. Le lanceur présent, non modifié, est `F:\MedRestore_Gen\outputs\partie_b\paires\logs\lancer_complet.cmd` (1 037 octets, mtime 2026-12-06 12:13:15 UTC). Il fixe TEMP, TMP, TMPDIR, MPLCONFIGDIR, PYTHONPYCACHEPREFIX, XDG_CACHE_HOME, PIP_CACHE_DIR, HF_HOME, MPLBACKEND, NUMBA_CACHE_DIR et JOBLIB_TEMP_FOLDER sur F:, puis appelle explicitement :

`C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires.py --complet --je-confirme-les-32073-coupes`

La sortie de cette commande est ajoutée à `F:\MedRestore_Gen\outputs\partie_b\paires\logs\generation.log`. `detacher_complet.cmd`, dans le même dossier, ne contient aucun chemin C: : il démarre seulement ce lanceur. Il n'a pas été modifié et n'a pas été lancé.

Variables mesurées dans ce shell, et dans le registre, sans écriture :

| Variable | Processus (ce shell) | Utilisateur | Machine |
| --- | --- | --- | --- |
| TEMP | `C:\Users\info\AppData\Local\Temp` | `C:\Users\info\AppData\Local\Temp` | `C:\Windows\TEMP` |
| TMP | `C:\Users\info\AppData\Local\Temp` | `C:\Users\info\AppData\Local\Temp` | `C:\Windows\TEMP` |
| TMPDIR | vide | vide | vide |
| MPLCONFIGDIR | vide | vide | vide |
| PYTHONPYCACHEPREFIX | vide | vide | vide |
| XDG_CACHE_HOME | vide | vide | vide |
| PIP_CACHE_DIR | vide | vide | vide |
| HF_HOME | vide | vide | vide |
| MPLBACKEND | vide | vide | vide |
| NUMBA_CACHE_DIR | vide | vide | vide |
| JOBLIB_TEMP_FOLDER | vide | vide | vide |

PID 25804 est mort. Aucun `python.exe` n'était vivant au relevé. Il n'y a donc pas d'environnement de processus 25804 à lire.

Caches constatés par `Test-Path`, sans parcours de C: :

- `C:\Users\info\AppData\Local\pip\Cache` existe, mtime 2026-12-01 01:52:19 UTC. Taille non recalculée. `PIP_CACHE_DIR` est vide dans le registre, donc un `pip` lancé hors du cmd utiliserait cet emplacement.
- `C:\Users\info\.matplotlib` existe, mtime 2026-10-11 18:34:36 UTC. Deux fichiers au premier niveau : `fontlist-v3.11.0.json` (94 544 octets) et `fontlist-v390.json` (73 613 octets). `MPLCONFIGDIR` est vide dans ce shell, donc un import matplotlib dans ce shell irait ici.
- `C:\Users\info\.cache\huggingface` existe, mtime 2026-11-15 14:07:30 UTC. Taille non recalculée. `HF_HOME` est vide. `generer_paires.py` n'importe pas Hugging Face, et `huggingface_hub` n'est pas dans `site-packages`.
- `C:\Users\info\AppData\Local\numba` est absent.
- `C:\Users\info\AppData\Local\Temp` existe (mtime du dossier 2026-12-06 13:46:07 UTC au moment du test). C'est le TEMP de ce shell.
- `C:\Users\info\AppData\Roaming\Python` existe, mtime 2026-02-09 23:29:28 UTC. Non parcouru.

Ce que `medrestore\generer_paires.py` fait réellement, sans que ce diagnostic l'ait modifié :

- Il n'importe pas `tempfile` et n'appelle pas `tempfile.gettempdir()`.
- `preparer_processus()` (lignes 120-138), appelé au début de `main()`, crée si besoin `F:\MedRestore_Gen\outputs\logs\tmp` et `F:\MedRestore_Gen\outputs\logs\cache`, puis pose TEMP, TMP et TMPDIR sur `F:\MedRestore_Gen\outputs\logs\tmp`, MPLCONFIGDIR sur le même dossier, PYTHONPYCACHEPREFIX et XDG_CACHE_HOME sur `F:\MedRestore_Gen\outputs\logs\cache`, PIP_CACHE_DIR sur `F:\MedRestore_Gen\outputs\logs\cache` (le dossier parent, pas `cache\pip`), et MPLBACKEND=Agg. Il s'arrête si l'une de ces variables n'est pas sur F:.
- Cette fonction ne pose pas HF_HOME, NUMBA_CACHE_DIR ni JOBLIB_TEMP_FOLDER. Si le processus a été lancé par `lancer_complet.cmd`, ces trois variables restent celles du cmd, déjà sur F:. Si le module est lancé sans ce cmd, elles restent vides.
- Le cmd met TEMP sur `F:\MedRestore_Gen\temp`. Dès l'entrée dans `main()`, le Python le remplace par `F:\MedRestore_Gen\outputs\logs\tmp`. Le cmd met PIP_CACHE_DIR sur `cache\pip`. Le Python le remplace par `outputs\logs\cache`.
- Les sorties du mode complet passent par `exiger_sortie()`, qui refuse un chemin dont le lecteur n'est pas F:.
- Les volumes sont des `.part` à côté du `.npy` final, sous `F:\MedRestore_Gen\outputs\partie_b\paires\y\`. `numpy` sert aux tableaux et à `open_memmap` sur ce `.part`. Aucun dossier de cache numpy n'est configuré.
- `scipy` n'est pas importé par son nom. `skimage` est importé après le contrôle d'espace (`radon`, `iradon`, PSNR, SSIM). Le code n'appelle pas de téléchargement `skimage.data`. Le journal d'arrêt montre `iradon` chargé depuis `C:\Users\info\AppData\Local\Programs\Python\Python311\Lib\site-packages\skimage\transform\radon_transform.py`.
- `joblib` est installé dans `site-packages` et n'est pas importé. `numba` n'est pas installé à cet emplacement et n'est pas importé.
- `journal()` fait un `print`. Le fichier de log vient uniquement de la redirection du cmd, sur F:.
- Les seuls `C:\` du module sont des lectures d'espace libre (`disque_libre("C:\\")`, lignes 1227 et 1704). Le seuil codé est 150 000 000 octets. En dessous, `main()` s'arrête avant l'import scientifique.

Un `python -c` enfant, déjà terminé, avec les variables du cmd injectées seulement dans cet enfant, a imprimé `gettempdir=F:\MedRestore_Gen\temp` et les neuf variables sur F: ou `Agg`. Il n'a pas importé numpy. Deux essais précédents ont échoué sur les guillemets avant d'exécuter ce code. Aucun volume n'en est sorti. Ce shell, lui, a toujours TEMP sur `C:\Users\info\AppData\Local\Temp`.

## Chemins préparés sur F:

Préparé mais pas encore actif pour un processus :

- `F:\MedRestore_Gen\outputs\partie_b\paires\logs\env_F_seulement.cmd` a été écrit pendant ce relevé et n'a pas été exécuté. Il ne lance pas Python. Il ne modifie pas le registre. Pour un futur processus seulement, il définit TEMP et TMP sur `F:\MedRestore_Gen\temp`, TMPDIR sur `F:\MedRestore_Gen\temp`, MPLCONFIGDIR sur `F:\MedRestore_Gen\outputs\logs\tmp`, PYTHONPYCACHEPREFIX et XDG_CACHE_HOME sur `F:\MedRestore_Gen\outputs\logs\cache`, PIP_CACHE_DIR sur `F:\MedRestore_Gen\outputs\logs\cache\pip`, HF_HOME sur `F:\MedRestore_Gen\outputs\logs\cache\hf`, MPLBACKEND=Agg.
- Le shell courant et le registre utilisateur ne portent pas ces valeurs. Un nouveau terminal reste sur `C:\Users\info\AppData\Local\Temp` tant qu'un cmd ne les redéfinit pas pour son propre processus.
- `lancer_complet.cmd` contient déjà une redirection du même genre, plus NUMBA_CACHE_DIR, JOBLIB_TEMP_FOLDER et PYTHONUNBUFFERED. Ce fichier n'est pas en cours d'exécution. Ses variables ne sont pas actives.

Déjà présent sur le disque, inactif pour un processus vivant :

- `F:\MedRestore_Gen\temp` existait déjà. 0 enfant. mtime du dossier 2026-12-06 12:26:30 UTC.
- `F:\MedRestore_Gen\outputs\logs\tmp` existait déjà. Enfants laissés en place : `ipython`, `jupyter`, `fontlist-v3.11.0.json` (94 544 octets). mtime du dossier 2026-12-06 13:09:39 UTC.
- `F:\MedRestore_Gen\outputs\logs\cache` existait déjà. Enfants laissés en place : `deplaces_depuis_C` (vide), `hf`, `pip`, `Users`, `fontlist-v3.11.0.json` (94 544 octets).
- `F:\MedRestore_Gen\outputs\logs\cache\pip` existait déjà. 0 enfant.
- `F:\MedRestore_Gen\outputs\logs\cache\hf` existait déjà. 0 enfant.
- Aucun de ces cinq dossiers n'a été créé, vidé ou réécrit pendant ce relevé : ils étaient déjà là.

Aucun processus de génération n'a aujourd'hui ces variables. Le `python -c` de contrôle est terminé. Rien de cette redirection n'est actif dans le shell courant.

## Écritures restantes indispensables sur C:

À laisser où elles sont :

- Le binaire `python.exe`, `python311.dll`, les DLL du runtime et `site-packages` sous `C:\Users\info\AppData\Local\Programs\Python\Python311\`.
- Le lanceur de terminal et les journaux de cette session, sous le profil utilisateur sur C:.
- Le fichier d'échange de Windows sur C:. Il n'a pas été ouvert ni mesuré ici.
- TEMP du compte et TEMP machine, tant que Windows et les autres programmes s'en servent.

`C:\Windows`, `Program Files`, Anaconda et VirtualBox n'ont pas été parcourus et ne sont pas proposés au déplacement.

## Espace libre

Instant retenu : 2026-12-06 14:04:18.704 UTC.

- C: 133 431 296 octets libres.
- F: 53 811 142 656 octets libres.

F: est resté à 53 811 142 656 octets de 13:46:07 UTC à 14:04:18 UTC. C: a bougé pendant le relevé, hors de toute suppression de ce diagnostic : 124 014 592 octets à 13:46:07 UTC, 133 046 272 octets à 14:02:06 UTC, puis 133 431 296 octets à 14:04:18 UTC. Le chiffre retenu est celui de 14:04:18 UTC. Les valeurs du diagnostic de 13:38 UTC ne sont plus celles de cet instant.

Le seuil lu dans `generer_paires.py` est 150 000 000 octets sur C:. L'espace libre mesuré est en dessous. Un lancement futur de ce module s'arrêterait dans `main()` avant l'import scientifique. Ce seuil n'a pas été modifié.

## Modifications effectuées et risques

Effectué :

- Écriture de `F:\MedRestore_Gen\outputs\partie_b\paires\rapports\preparation_execution_F.md` (ce fichier). Il n'existait pas.
- Écriture de `F:\MedRestore_Gen\outputs\partie_b\paires\logs\env_F_seulement.cmd`. Il n'existait pas. Il n'a pas été exécuté.
- Un `python -c` d'une ligne, processus enfant déjà terminé, a seulement imprimé `tempfile.gettempdir()` et les variables. C: avait plus de 120 Mo libres au départ de cet essai. Aucun gros fichier n'a été écrit. F: est resté à 53 811 142 656 octets avant et après.

Non effectué :

- Aucun dossier créé : les cinq chemins demandés existaient déjà.
- Aucune variable permanente écrite dans le registre utilisateur.
- `lancer_complet.cmd` non modifié. `generer_paires.py` non modifié.
- PID 25804 non touché : il était déjà mort à 13:46:07 UTC, encore mort à 14:04:18 UTC.
- DLL, `pagefile.sys`, Windows, Program Files, Anaconda et VirtualBox non touchés.

Risques :

- Le script nouveau, s'il est un jour appelé par `call` dans une console, poserait ces variables dans cette console seulement. Tel qu'il est écrit, il ne démarre pas la génération. Un double-clic ouvre une console qui se ferme et n'exporte rien au-delà.
- `preparer_processus()` ne reprend pas à l'identique TEMP et PIP_CACHE_DIR du cmd : voir la section des chemins C:. Ce comportement est celui du code actuel. Il n'a pas été changé.
- L'espace libre de C: continue de bouger à cause d'autres processus. Il est sous le seuil de 150 000 000 octets du module.
- Les deux essais de `python -c` mal quotés ont démarré `python.exe` depuis C: et se sont arrêtés sur `NameError` avant d'imprimer un chemin. Ils n'ont pas écrit de volume.

## État de la génération

PID 25804 : mort. Aucun `python.exe` au relevé de 14:04:18 UTC.

Patients : le seul `.npy` dans `y\dose25` et le seul dans `y\dose10` est `C219.npy`. Le seul état dans `etats_patients` est `C219.json` (`termine` true, `generation_complete_cohorte` false, `n_coupes` 344, horodatage interne 2026-12-06T12:54:50.458267+00:00). Le journal contient la ligne `PATIENT_OK C219 1/99`.

C219, relu, non réécrit :

- `F:\MedRestore_Gen\outputs\partie_b\paires\y\dose25\C219.npy` : 90 177 664 octets, mtime 2026-12-06 12:28:15.826 UTC. Identique entre 13:46:07 UTC et 14:04:18 UTC.
- `F:\MedRestore_Gen\outputs\partie_b\paires\y\dose10\C219.npy` : 90 177 664 octets, mtime 2026-12-06 12:28:15.830 UTC. Identique sur le même intervalle.

C180 n'est pas un volume terminé. Sous `outputs\partie_b\paires`, il n'y a aucun fichier dont le nom contient `C180`, et aucun fichier `.part`. Le journal `generation.log` (2 471 octets, mtime 2026-12-06 13:19:57.732 UTC) montre `PATIENT_DEBUT C180` puis `PATIENT_ECRITURE C180`, puis un arrêt dans `iradon` (`Unable to allocate 5.62 MiB`). La dernière ligne du lanceur est `LANCEUR_FIN code=1 06/12/2026 13:19:57,73`. Le `.part` éventuel n'est plus sur le disque. Ce diagnostic ne l'a pas supprimé.

## Phrase finale

aucune suppression, aucun écrasement de résultat, génération non relancée, en attente d'autorisation
