# Optimisation des performances — Partie B

Préparation seulement, le 2026-12-06 vers 19:51 UTC. Aucune génération n'a été lancée. Aucun radon ni iradon de contrôle n'a été exécuté. `medrestore/generer_paires.py` n'a pas été modifié (SHA-256 inchangé `3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB`, 71 188 octets, mtime `2026-12-06T12:09:35.6364843Z`). Les `.npy`, les `.part`, `etat_generation.json`, `bilan_patients.csv`, `index.csv`, le journal `generation.log`, la Partie A, les splits, les sources, le pilote et le prototype n'ont pas été écrits.

Le module préparé, non exécuté, est `medrestore/generer_paires_parallele.py`. Il a été relu. Son seul point d'entrée est `main()` sous `if __name__ == "__main__"`. L'import du fichier ne lance rien. Un contrôle de syntaxe a parsé le source sans l'exécuter.

## 1. Diagnostic du générateur actuel

`simuler_coupe` (`generer_paires.py`, lignes 710–753) enchaîne, pour chaque coupe :

1. Un seul `radon` sur l'intégrale, 360 angles, `circle=False`, `preserve_range=True` (ligne 717).
2. Un `iradon` sans bruit, rampe, interpolation linéaire, sortie 256, `circle=False`, `preserve_range=True` (`reconstruire`, lignes 621–631, appel ligne 720).
3. Pour la dose 25 puis la dose 10 : Poisson sur **le même** sinogramme (`simuler_poisson`, ligne 735), puis un `iradon` (ligne 736).

Bilan par coupe : **1 radon + 3 iradon**. Le radon est déjà réutilisé. Il n'est pas recalculé par dose.

`metriques` (lignes 634–652) calcule PSNR et SSIM. `simuler_coupe` les range dans le dictionnaire retourné (lignes 724 et 740–747). Sur le chemin complet, `generer_un_patient` ne conserve que `produit["doses"][dose]["image"]` (lignes 1620–1624), puis fait `del coupe, produit`. Les PSNR et SSIM du chemin complet sont donc calculés puis jetés. Le chemin pilote, lui, les écrit. Le module parallèle appelle la même `simuler_coupe` : ce coût reste, parce que la fonction n'est pas modifiée.

Le memmap est vidé en fin de patient, pas à chaque coupe. `fermer_memmap` (lignes 1509–1514) appelle `flush()` puis ferme le handle. `generer_un_patient` ne l'appelle qu'après la boucle des coupes, juste avant `os.replace` (lignes 1625–1628).

Contrat relu, non modifié : `N0_REFERENCE = 27000`, doses `(25, 6750)` et `(10, 2700)`, `CIRCLE = False`, plancher `max(comptes, 1)`, graine `SeedSequence([42, entier_patient, index, dose_code])` (lignes 193–194 et 688–690). `theta_radon` est `linspace(0, 180, 360, endpoint=False)`.

`generer_paires.py` se termine par `if __name__ == "__main__":` (ligne 1727). Importer le fichier n'appelle pas `main`. Le module parallèle charge ce fichier par chemin (`importlib`), après avoir vérifié ce garde, sans passer par `medrestore/__init__.py` (ce paquet importe le pipeline de la Partie A).

## 2. Goulots

Le disque n'est pas le goulot. Le CPU utile tient dans une fraction d'un cœur. Ce processus est mono-cœur au sens du temps CPU, malgré une réserve de threads BLAS.

**Mesuré auparavant, non refait ici.** Fenêtre `plan_acceleration.md`, 2026-12-06 19:16:49,812 à 19:17:14,924 UTC : 25,112 s d'horloge, 17,047 s de CPU, soit **67,9 % d'un cœur**, **5,02 s/coupe** (5 lectures de 262 144 octets, 0 octet écrit). Privé 831 Mio, working set environ 265 Mio. Cadences citées avant cette fenêtre, et non rejouées : **4,77 s/coupe** (intervalle C098 vers C002) et **6,33 s/coupe** vers 19:05 UTC, avec environ 48 % d'un cœur pour cette dernière. `passage_parallele.md`, après 19:28 UTC, PID encore vivant : privé environ 836 Mio, working set 156–172 Mio, mémoire disponible 2 321 Mo puis 2 478 Mo.

**Mesuré maintenant, une fois, sans intervalle.** À 19:50:16 UTC, `Get-Process -Id 24128` ne trouve plus le processus. À 19:51:12 UTC, `tasklist` ne le trouve pas non plus, et aucun `python.exe` ni `pythonw.exe` n'est en cours. Le journal se termine par `LANCEUR_FIN code=-1073741818 06/12/2026 19:44:18,10` (mtime du fichier `2026-12-06T19:44:18.1007235Z`). Ce code est `0xC0000006` (`STATUS_IN_PAGE_ERROR`). Le PID n'a pas été relancé. Aucun nouveau débit CPU, aucune nouvelle cadence en secondes par coupe : le processus était déjà mort au premier regard. `FreePhysicalMemory` à 19:51:12 UTC : **2 917 940 Ko (2 850 Mio, 2,78 Gio)**. Ce libre est celui d'une machine **sans** le générateur. Il ne remplace pas les 2,3–2,5 Gio mesurés pendant que 24128 tournait.

**Structurel, pas un profil.** Les 1 440 passages lourds (360 `warp` du radon, plus 3 × 360 interpolations d'iradon) dominent. Poisson, PSNR et SSIM sont du second ordre. Aucun pourcentage plus serré n'a été chronométré : un `perf_counter` autour de radon aurait été un calcul de plus.

## 3. Optimisations qui ne changent pas les pixels

La seule copie retenue est le **parallélisme par patient**, avec la même `simuler_coupe`, le même interpréteur et les mêmes arguments. Chaque worker traite un patient, les coupes de ce patient restent en série dans un seul thread d'appel. Les graines ne dépendent pas de l'ordre des processus.

Ce qui changerait les pixels, et qui **n'est pas** dans `generer_paires_parallele.py` :

- vectoriser ou réécrire les boucles de scikit-image ;
- changer de bibliothèque (Astra ou autre) ;
- changer le nombre de threads BLAS (`OMP_NUM_THREADS`, MKL) dans l'espoir d'un cœur plein : l'ordre des réductions peut bouger ;
- retirer le calcul SSIM/PSNR : il est **dans** `simuler_coupe`. L'enlever exigerait d'éditer `generer_paires.py`, ce qui est interdit. Le module parallèle paie donc encore ce coût.

Le flush memmap en fin de patient est conservé via `fermer_memmap` importée.

## 4. Ce qui est préparé dans `generer_paires_parallele.py`

Fichier non exécuté. Garde-fous :

- `--je-confirme-le-parallele` est obligatoire. Sans lui, sortie immédiate : pas de workers, pas d'import scientifique, pas de création de `F:\MedRestore_Gen\temp`.
- `--workers` vaut 1 ou 2, défaut 2. Toute autre valeur, dont 4, est refusée avant le démarrage.
- Au démarrage, liste des `python.exe` / `pythonw.exe`. Si la ligne de commande contient `generer_paires.py` (le script mono ; le nom parallèle ne contient pas cette chaîne), arrêt. Un second `generer_paires_parallele.py` est aussi refusé. En cas d'échec de la liste, arrêt aussi : on ne démarre pas à l'aveugle.
- Import de `generer_paires.py` par chemin, seulement après le garde `__main__`, et seulement depuis `main` ou un worker. Pas d'import au chargement du module parallèle.
- N workers, chacun un patient à la fois (`spawn`). Le parent ne donne le patient suivant qu'à un worker libre.
- Verrou exclusif par patient : création atomique `O_CREAT|O_EXCL` de `outputs\partie_b\paires\verrous\{patient}.lock`, PID dedans. Un verrou tenu par un PID vivant bloque toute écriture. Un verrou dont le PID est mort peut être retiré, une seule fois, puis la création atomique est retentée.
- Les workers n'appellent ni `enregistrer_index_complet`, ni `ecrire_suivi_generation`, ni `ecrire_etat_patient`. Seul le parent écrit `etat_generation.json`, `bilan_patients.csv` et `index.csv`, après un succès. La fonction existante `ecrire_suivi_generation` rafraîchit aussi `rapports/rapport_generation.md` : c'est le même écrivain que le mode mono, appelé uniquement par le parent.
- Les 8 patients protégés sont confirmés **tous** avant la première réécriture de ces fichiers globaux, pour ne pas remplacer l'état actuel (8 patients) par une liste plus courte si l'un d'eux échoue. Ensuite, chaque nouveau patient met à jour les trois fichiers.
- Skip si les **deux** `.npy` finaux passent `volume_y_valide` (taille, forme, dtype, puis pixels). Un chemin `.part` n'est jamais soumis à ce test.
- C002, C027, C098, C115, C180, C219, C267 et C224 : s'ils passent ce test, aucune écriture. S'ils ne le passent pas, arrêt **sans** écrire et **sans** effacer leurs fichiers.
- Un `.part` n'est pas un volume fini, même si sa taille égale un jour celle d'un volume. Au lancement futur, un patient non protégé dont les deux finaux ne sont pas valides est recalculé depuis l'index 0. Le `.part` n'est retiré qu'à ce moment-là, dans le worker, comme le `PART_ORPHELIN_SUPPRIME` du générateur actuel. Rien n'a été effacé pendant cette préparation.
- Contrat relu sur les constantes importées (`circle`, N0 27000, doses 6750 et 2700, 32 073 coupes, `graine_liste`) avant tout worker. Pas de tirage Poisson dans ce contrôle.
- Journal en ajout, verrou `msvcrt` sur le premier octet, fichier **distinct** `outputs\partie_b\paires\logs\generation_parallele.log` (F:). `generation.log` du mono n'est pas ouvert par ce module.
- `TEMP`, `TMP`, `TMPDIR` et `MPLCONFIGDIR` pointent vers `F:\MedRestore_Gen\temp` **dans le processus qui lancera ce script**, et dans ses workers. Ce réglage n'a pas été appliqué à un processus déjà là. Le dossier `temp` n'a pas été créé par cette préparation. Les caches Python restent sous `outputs\logs\cache`, déjà sur F:.
- Seuil disque inchangé : ne pas faire passer F: sous 10 Go. Le reste à écrire ignore les `.part` et ne compte que l'absence d'un `.npy` final à l'en-tête valide.
- Pas d'appel à `verifier_reproductibilite_c219` : cet appel relance `simuler_coupe`.

## 5. Performances

Aucun débit parallèle n'a été mesuré. Les facteurs ci-dessous sont une projection à partir du mono.

À 5,02 s/coupe et 68 % d'un cœur, deux processus identiques ne font pas ×2 garanti : le cœur n'était pas saturé, mais deux travailleurs partagent la mémoire et le même code BLAS. La bande retenue pour **2 workers**, si la RAM tient après l'arrêt du mono, est **×1,5 à ×1,8**. Ce n'est pas une mesure. Ce n'est pas un ×4.

Quatre workers ne sont pas un gain mesuré, et le script refuse `--workers 4`. Les présenter comme un ×4 serait faux.

Lancer **en plus** de 24128 était exclu par la RAM quand il vivait (environ 2,3–2,5 Gio disponibles, et chaque processus du même type tient 0,8–1,2 Gio privés). Il est mort depuis 19:44 UTC. Cela n'autorise pas un démarrage : la marge pour 2 workers reste à vérifier au moment de l'autorisation, pas maintenant.

## 6. Mémoire par configuration

| Configuration | Mémoire | Lecture |
| --- | --- | --- |
| 1 processus (le mono, mesuré) | Privé 831 Mio à 19:17 UTC, environ 836 Mio après 19:28. Working set 155–265 Mio. | Mesuré sur 24128, qui n'existe plus. |
| 2 workers | 1,6 à 2,4 Gio privés si chacun est dans la bande 0,8–1,2 Gio, plus un parent qui n'importe pas scikit-image. | Bande de planification. Le bas (0,8 Gio) est du même ordre que le privé mesuré (0,83 Gio). 1,2 Gio est une marge, pas une mesure. Libre **maintenant** 2,78 Gio, mono déjà absent. Deux fois 1,2 Gio laissent environ 0,4 Gio : la marge ne tient que si le working set reste très en dessous du privé, comme sur le mono. À trancher au lancement autorisé, pas ici. |
| 4 workers | 3,2 à 4,8 Gio privés. | Au-dessus du libre mesuré (2,78 Gio) et du disponible d'environ 2,5 Gio pendant que 24128 tournait. Refusé. |

Le commit n'était pas le mur dans le relevé d'après 19:28 (environ 6,9 Gio de commit libre). La RAM physique l'est. Chrome et les autres working sets cités dans `passage_parallele.md` n'ont pas été fermés.

## 7. Risques

- Course sur `etat_generation.json`, `bilan_patients.csv` et `index.csv` : le générateur mono n'a pas de verrou, et deux processus s'écrasent. Ici, un seul parent écrit ces fichiers, après le retour du worker. Les workers n'ouvrent pas ces chemins.
- Deux writers sur le même `.part` : empêché par le verrou `O_EXCL` et par l'attribution d'un patient à un seul worker.
- C050 : deux `.part` existent encore. Ils ne sont pas des volumes finis. Au passage futur ils seront recalculés en entier. Leurs `.part` n'ont pas été effacés aujourd'hui.
- Ordre des flottants : inchangé si c'est la même `simuler_coupe` dans un seul fil d'appel par coupe, mêmes arguments, sans changer les threads BLAS. Deux patients en parallèle ne mélangent pas les tableaux d'une même coupe.
- Un worker tué au milieu laisse un `.part` et peut laisser un fichier de verrou. Le `.part` n'est pas repris au milieu. Le verrou d'un PID mort est retiré au lancement suivant, puis la création atomique est retentée. Un PID vivant bloque.
- Réécriture de l'état global : elle n'a pas eu lieu. Au lancement futur, elle n'intervient qu'une fois les 8 protégés confirmés, puis après chaque patient nouveau.

## 8. Reproductibilité

La graine est `(42, entier du patient, index, code de dose)`, via `graine_liste` puis `SeedSequence` dans `simuler_poisson`. Elle ne dépend pas de l'ordre des workers ni de l'ordre des patients. Deux doses d'une même coupe partagent le sinogramme et ont deux graines distinctes (25 et 10).

Le test bit à bit d'une coupe déjà validée, par exemple C219 index 172, **n'a pas été fait**. Le faire maintenant appellerait `radon` et `iradon`. Il reste à faire après autorisation, en comparant une coupe recalculée en mémoire à un volume déjà validé, sans réécrire ce volume.

## 9. Reprise des 8

Lecture des en-têtes seuls, le 2026-12-06 vers 19:51 UTC. Les deux doses ont la même forme, `<f4`, en-tête 128 octets, taille `128 + N × 262144`. Aucun pixel chargé. `etat_generation.json` (utc `2026-12-06T19:23:51.223721+00:00`) dit la même chose : 8 patients, 2 520 coupes, dernier C224, cohorte non terminée.

| Patient | N | Octets par dose |
| --- | ---: | ---: |
| C002 | 280 | 73 400 448 |
| C027 | 298 | 78 119 040 |
| C098 | 299 | 78 381 184 |
| C115 | 287 | 75 235 456 |
| C180 | 347 | 90 964 096 |
| C219 | 344 | 90 177 664 |
| C224 | 332 | 87 031 936 |
| C267 | 333 | 87 294 080 |

Somme des N : **2 520**. Ces tailles sont celles de l'inventaire d'après 19:28. Cette préparation ne les a pas réécrites. Le skip futur exige encore `volume_y_valide` (pixels dans [0, 1], finis). L'en-tête seul ne suffit pas au script. S'ils passent, ils ne sont pas recalculés. S'ils échouent, le script s'arrête sans y toucher.

Aucun de ces huit n'a de `.part` dans `y/dose25` ni `y/dose10`.

## 10. Procédure de migration

1. Faire valider ce rapport. Ne pas lancer le parallèle avant cette validation, même si le mono est déjà arrêté.
2. PID 24128 est **mort** depuis le `LANCEUR_FIN` de 19:44:18 (code `0xC0000006`). Ne pas le relancer. Ne pas relancer `generer_paires.py --complet`.
3. Ne pas toucher aux 16 `.npy` des 8 patients, ni à la Partie A, ni aux splits, ni au prototype, ni au pilote.
4. Ne pas effacer les `.part` de C050 à la main. Le lancement autorisé les recalcule en entier et retire alors ces `.part`, comme le générateur actuel.
5. Lancer **uniquement** :

    `python F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele`

    Pas `python -m`. Pas un second `generer_paires.py`. Le script refuse de partir si un `generer_paires.py` est déjà là.
6. Vérifier que deux patients **différents** avancent (deux lignes `PATIENT_ECRITURE` de patients distincts dans `generation_parallele.log`, deux verrous distincts sous `paires\verrous\`). Vérifier que les mtime des 16 `.npy` des 8 patients sont inchangés.
7. Le test bit à bit d'une coupe validée vient après, sur autorisation séparée.

`TEMP` de ce lancement sera `F:\MedRestore_Gen\temp`. Ce n'est pas le `TEMP` qu'avait 24128 (`outputs\logs\tmp` via `preparer_processus`). Rien n'a été changé dans l'environnement d'un processus existant.

## 11. ETA

Coupes finales lues par les en-têtes, les deux doses d'accord : **2 520**. Attendues : **32 073**. Restantes : **32 073 − 2 520 = 29 553**. C050 (N = 394 dans l'en-tête de son `.part`) est dedans : il n'a pas de `.npy` final. 91 patients n'ont pas de volume final.

| Cadence | Origine | Durée sur 29 553 coupes |
| --- | --- | ---: |
| 5,02 s/coupe | Mesurée le 2026-12-06, fenêtre 19:16:49–19:17:14 UTC. Appliquée au reste d'aujourd'hui, pas une nouvelle mesure. | 41,2 h (41 h 13 min) |
| 5 s/coupe | Ordre demandé, proche de cette mesure. | 41,0 h (41 h 03 min) |
| 2,5 à 3,3 s/coupe | **Hypothèse non mesurée.** Correspond à la bande ×1,5–×1,8 seulement vers 2,8–3,3 s si la base est 5 s. 2,5 s serait un ×2,0, au-delà de la bande retenue. | 20,5 h à 27,1 h (20 h 31 min à 27 h 05 min) |

Les cadences anciennes 4,77 s et 6,33 s donneraient, sur les mêmes 29 553 coupes, environ 39,2 h et 52,0 h en mono. Elles ne sont pas la cadence de la fenêtre de 19:17.

Aucune de ces durées n'est un chrono de deux workers.
