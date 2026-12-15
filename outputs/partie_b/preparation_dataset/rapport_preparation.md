# Préparation technique — dataset Partie B

Date : 2 décembre 2026.  
Périmètre : préparatifs seulement. Ce rapport remplace le brouillon précédent du même fichier par les mesures de cette session.

Lectures : espace disque (PowerShell), `medrestore\simuler_bruit.py`, `medrestore\donnees_partition.py` (branche de lecture des méta, lignes 1161 à 1165), `config\bruit.json`, `data\splits\protocole.json`, `data\splits\train.txt`, `data\splits\validation.txt`, `data\splits\test.txt`, les 99 fichiers `data\processed\*.meta.json`, les tailles des 99 `*.npy` par le système de fichiers, et les 256 premiers octets de `C219.npy` (en-tête seulement).

Base scientifique déjà écrite : `F:\MedRestore_Gen\outputs\partie_b\validation_scientifique\rapport_audit_scientifique.md`.

## 1. Espace, emplacement, périmètre

Préparation seulement. Aucune simulation. Aucun code modifié. Aucun fichier supprimé ou déplacé. `data\raw`, `data\processed`, `data\splits`, `outputs\figures`, les rapports de la Partie A et `outputs\partie_b\prototype_C219_slice172` n'ont pas été modifiés. Les 99 tableaux de pixels n'ont pas été chargés.

Le projet lu est bien `F:\MedRestore_Gen` :

- `F:\MedRestore_Gen\medrestore\simuler_bruit.py`
- `F:\MedRestore_Gen\data\splits` (`train.txt`, `validation.txt`, `test.txt`, `protocole.json`)
- `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172`
- `F:\MedRestore_Gen\notebooks\Partie_B_Simulation_CT.ipynb`
- `F:\MedRestore_Gen\config\bruit.json`

L'interpréteur vu sur le disque est `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe`. Il reste sur C:.

### Espace libre mesuré

Trois lectures PowerShell dans cette session. F: est identique à chaque fois. C: baisse pendant la session : les journaux du terminal sont sur C:, le projet est sur F:.

| Instant | C: octets libres | F: octets libres |
| --- | --- | --- |
| Début de session, Win32_LogicalDisk | 261 242 880 | 52 141 379 584 |
| Début de session, Get-PSDrive | 261 832 704 | 52 141 379 584 |
| 23:50:10, les trois méthodes d'accord | 197 185 536 | 52 141 379 584 |
| 23:55:17, Win32_LogicalDisk.FreeSpace | 99 516 416 | 52 141 379 584 |
| 23:55:17, Get-PSDrive.Free | 99 319 808 | 52 141 379 584 |
| 23:55:17, DriveInfo.TotalFreeSpace et AvailableFreeSpace | 99 254 272 | 52 141 379 584 |

Lecture retenue, 23:55:17 :

- **C: 99 516 416 octets** (Win32_LogicalDisk). Les deux autres compteurs de la même seconde sont 99 319 808 et 99 254 272. L'écart tient dans la seconde, le volume bouge.
- **F: 52 141 379 584 octets.** Win32_LogicalDisk, Get-PSDrive et DriveInfo donnent le même nombre. Taille du volume F: 255 387 680 768 octets.

Entre la première lecture Win32 (261 242 880) et celle de 23:55:17 (99 516 416), C: a perdu 161 726 464 octets. F: n'a pas bougé : cette préparation n'a rien écrit sur F: avant le présent rapport.

L'audit du même jour indiquait C: à 0 octet et F: à 52 141 248 512 octets. Le chiffre qui sert aux calculs ci-dessous est la mesure de 23:55:17.

Le seul fichier écrit par cette préparation est ce rapport, sur F:.

## 2. Caches qui pourraient être nettoyés plus tard

Identification seulement. Rien n'a été supprimé. Les tailles de dossiers datent du 2 décembre 2026, 23:50:10.

| Chemin | Constat |
| --- | --- |
| `F:\MedRestore_Gen\outputs\logs\tmp` | 2 fichiers, 94 915 octets. `fontlist-v3.11.0.json` 94 544 octets, `ipython\profile_default\startup\README` 371 octets. Régénérable. |
| `F:\MedRestore_Gen\outputs\logs\cache` | 1 446 fichiers, 36 396 013 octets. Bytecode déjà redirigé vers F:. Régénérable. Inutile pour loger les `y`. |
| `F:\MedRestore_Gen\outputs\logs\__pycache__` | 2 fichiers, 90 077 octets (`finir_partie_a.cpython-311.pyc` 40 103, `reprendre_manquants.cpython-311.pyc` 49 974). |
| `F:\MedRestore_Gen\medrestore\__pycache__` | 2 fichiers, 152 016 octets (`donnees_partition.cpython-311.pyc` 151 573, `__init__.cpython-311.pyc` 443). |
| `F:\MedRestore_Gen\data\tmp_zip` | Dossier présent, 0 fichier, 0 octet. Le vider plus tard ne rend aucun octet. |
| `F:\MedRestore_Gen\notebooks\.ipynb_checkpoints` | non trouvé |
| `F:\MedRestore_Gen\.pytest_cache` | non trouvé |
| `F:\MedRestore_Gen\outputs\partie_b\paires` | non trouvé. Dossier proposé à la section 4, non créé. |
| `C:\Users\info\AppData\Local\pip\Cache` | présent. Taille non mesurée : C: se remplit, pas de parcours récursif. |
| `C:\Users\info\AppData\Local\Temp` | présent. Taille non mesurée, même raison. Ne pas le vider en bloc. |

### À ne jamais supprimer

- `F:\MedRestore_Gen\data\raw`
- `F:\MedRestore_Gen\data\processed` (volumes `x` et méta)
- `F:\MedRestore_Gen\data\splits`
- `F:\MedRestore_Gen\outputs\figures`
- `F:\MedRestore_Gen\outputs\rapports`
- `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172`
- `F:\MedRestore_Gen\notebooks`
- `F:\MedRestore_Gen\medrestore\*.py`
- `F:\MedRestore_Gen\config\bruit.json`

### Variables proposées, non appliquées globalement

Le prototype les pose dans son propre processus, lignes 34 à 40 de `simuler_bruit.py`, puis `verifier_caches_sur_f` (lignes 115 à 135) refuse un chemin dont le lecteur n'est pas F:. Cette préparation ne les a pas exportées dans la session Windows.

```text
TEMP=F:\MedRestore_Gen\outputs\logs\tmp
TMP=F:\MedRestore_Gen\outputs\logs\tmp
TMPDIR=F:\MedRestore_Gen\outputs\logs\tmp
MPLCONFIGDIR=F:\MedRestore_Gen\outputs\logs\cache
PYTHONPYCACHEPREFIX=F:\MedRestore_Gen\outputs\logs\cache
XDG_CACHE_HOME=F:\MedRestore_Gen\outputs\logs\cache
PIP_CACHE_DIR=F:\MedRestore_Gen\outputs\logs\cache
```

Python reste sur C:. Une génération future devra poser ces variables avant l'import de numpy, matplotlib ou scikit-image, et écrire hors du dossier du prototype.

## 3. Lecteur actuel et schémas réels

### Splits, fichiers non modifiés

`protocole.json` : graine 42, effectifs train 69, validation 15, test 15, `paires_creees` = false, `patients_non_assignes` vide. Les trois fichiers texte sont identiques aux trois listes du protocole, ordre compris. Aucun doublon, aucun patient dans deux splits.

| Fichier | Patients | Première ligne | Dernière ligne |
| --- | --- | --- | --- |
| `data\splits\train.txt` | 69 | C219 | C074 |
| `data\splits\validation.txt` | 15 | C001 | C295 |
| `data\splits\test.txt` | 15 | C012 | C245 |

Total 99. Il y a 99 `*.meta.json` et 99 `*.npy` dans `data\processed`. Chaque identifiant de méta est dans un seul split, et chaque identifiant de split a une méta. Le champ `partition` du JSON est le même que le split du fichier texte, pour les 99 patients.

### Comptage réel des schémas

Les 99 JSON ont été parsés. Aucun volume `.npy` n'a été chargé. Deux schémas, zéro fichier d'un troisième type.

| Schéma | Fichiers | Où |
| --- | --- | --- |
| Plat, clé racine `lignes_index`, `patient_id` à la racine, pas de clé `stats` | 75 | les 69 du train, plus 5 validation et 1 test |
| Imbriqué, racine exactement `{stats, lignes}`, pas de clé `lignes_index` | 24 | 10 validation et 14 test |
| Autre | 0 | |

Les 24 imbriqués sont exactement la liste attendue, et **aucun n'est dans `train.txt`**.

Validation : C095, C099, C102, C189, C218, C232, C249, C258, C261, C295.

Test : C009, C031, C042, C049, C067, C100, C111, C121, C166, C213, C227, C245, C257, C290.

Les six fichiers plats hors train : validation C001, C162, C174, C272, C293 ; test C012.

Pour les 99 : `coupes_enregistrees` = nombre de lignes d'index = `forme_npy[0]`, `dtype_npy` = `float32`, `forme_npy` = `[N, 256, 256]`. Somme des N : **32 073**. Minimum 229 (C238, train, plat). Maximum 396 (C166, test, imbriqué).

Les 32 073 lignes ont les deux axes après resize égaux à 0,0001 mm près. Chaque patient a un seul pas. Le pas après resize va de 1,101562 mm à 1,953125 mm. Le pas natif va de 0,550781 mm à 0,9765625 mm. `pas_cm` = espacement après resize en mm / 10, par coupe. Sur cette cohorte il est constant à l'intérieur d'un patient, et différent d'un patient à l'autre.

Les 75 plats ont un `fichier_dicom` dans leurs lignes. Les 24 imbriqués n'ont ni `fichier_dicom` ni `chemin_dicom`. Écart de clés de ligne : le plat a `fichier_dicom` et `ecart_hu_pydicom` ; l'imbriqué a `ecart_lut_hu`. Les deux ont `index_dans_npy` et les quatre espacements.

### Fichiers ouverts en détail

Schéma plat, `C219.meta.json`, train, 344 coupes, forme `[344, 256, 256]`, float32, 323 431 octets de JSON. Racine sans `stats`, avec `lignes_index`. Une seule ligne d'index 172 : PixelSpacing natif 0,703125 mm sur 512 × 512, après resize 1,40625 mm sur les deux axes. `pas_cm` = 1,40625 / 10 = 0,140625 cm. L'index 0 a les mêmes pas. `octets_npy` dans la méta : 90 177 664. La taille fichier de `C219.npy` est 90 177 664. `config\bruit.json` et `parametres.json` du prototype portent le même 1,40625 mm et le même 0,140625 cm.

Schéma plat hors C219, `C001.meta.json`, validation, 314 coupes, forme `[314, 256, 256]`, float32. Racine `lignes_index`, pas de `stats`. Les lignes ont `fichier_dicom`.

Schéma imbriqué, `C095.meta.json`, validation, 322 coupes, forme `[322, 256, 256]`, float32, 228 706 octets, une racine `{stats, lignes}`. Première ligne : natif 0,6640625 mm, après resize 1,328125 mm, origine 512. Pas de chemin DICOM.

Schéma imbriqué de test, `C009.meta.json`, 281 coupes, forme `[281, 256, 256]`, float32. Même racine `{stats, lignes}`. Première ligne : natif 0,775391 mm, après resize 1,550782 mm, origine 512. Pas de chemin DICOM.

Les JSON d'origine n'ont pas été réécrits.

### Ce que le lecteur de `simuler_bruit.py` accepte et refuse

`charger_coupe`, lignes 238 à 292, ne sert que le prototype. Constantes en tête de fichier : `PATIENT = "C219"`, `INDEX = 172`, `ENTROPIE_PATIENT = 219`, `N0_REFERENCE = 27000`, doses `(25, 6750)` et `(10, 2700)`, `MU_EAU = 0.20`, tolérance d'espacement `1e-4`.

La fonction ouvre uniquement `data\processed\C219.meta.json` et `data\processed\C219.npy`. Elle exige `meta.get("patient_id") == "C219"`. Sinon elle s'arrête par `SystemExit("STOP meta autre patient")`, lignes 244 et 245. Elle lit ensuite `meta["lignes_index"]` et ne garde que l'unique ligne dont `index_dans_npy` vaut 172. Elle compare les deux espacements après resize à `outputs\rapports\index_coupes.csv`, refuse un écart méta/CSV supérieur à 0,0001 mm, refuse le même écart entre les deux axes, puis pose `pas_cm = espacement_ligne_apres_mm / 10`. Le volume est ouvert en `mmap_mode="r"`, une seule coupe est copiée, la forme doit être `(N, 256, 256)`.

Sur les 24 fichiers réels `{stats, lignes}`, `patient_id` est dans `stats`, pas à la racine. `meta.get("patient_id")` vaut donc `None`. Le lecteur s'arrête à la ligne 245 avec « STOP meta autre patient ». Il n'atteint pas `lignes_index`. Un fichier dont la racine porterait `patient_id` = C219 sans la clé `lignes_index` lèverait `KeyError` à la ligne 246. Ce fichier n'existe pas dans les 99.

Le même arrêt « autre patient » vaut pour les 74 autres méta plates, y compris C001, qui ont pourtant `lignes_index`. Le lecteur accepte un seul cas : C219, index 172, schéma plat, espacements cohérents avec le CSV et entre eux, coupe finie de forme 256 × 256.

`simuler_dose` (lignes 408 à 417) refuse un N0 différent de `27000 * dose_code // 100`. La graine du code est `SeedSequence([42, 219, 172, dose_code])`, avec les constantes 219 et 172, pas avec un patient lu dans la boucle. `SORTIE` (ligne 25) est `outputs\partie_b\prototype_C219_slice172`.

`donnees_partition.tenter_reprise_volume` accepte déjà les deux schémas (lignes 1161 à 1165) pour la reprise de la Partie A. `simuler_bruit.py` ne l'appelle pas. Cette fonction recharge le volume entier : ce n'est pas le lecteur de cohorte à brancher tel quel.

`config\bruit.json` reste le réglage d'une seule coupe : `une_seule_coupe` = true, `n0_reference` = 27000, `n0_statut` = `initial_non_valide`, `mu_eau_cm_inv` = 0,2, graines `[42, 219, 172, 25]` et `[42, 219, 172, 10]`. Le prototype a enregistré numpy 2.4.6, matplotlib 3.11.2, scikit-image 0.26.0. Ces versions n'ont pas été réimportées ici.

### Lecture unique proposée, non appliquée

Elle n'est pas écrite dans `simuler_bruit.py`. `charger_coupe` du prototype peut rester fermé sur C219 index 172.

```python
def lire_meta_patient(chemin):
    """Accepte lignes_index et {stats, lignes}. Ne réécrit pas le JSON."""
    with open(chemin, encoding="utf-8") as fichier:
        brut = json.load(fichier)
    if isinstance(brut.get("stats"), dict) and isinstance(brut.get("lignes"), list):
        stats = brut["stats"]
        lignes = brut["lignes"]
        schema = "stats_lignes"
    elif isinstance(brut.get("lignes_index"), list):
        stats = brut
        lignes = brut["lignes_index"]
        schema = "lignes_index"
    else:
        raise ValueError(f"schéma méta inconnu : {chemin}")
    return {
        "patient": stats.get("patient_id"),
        "n_coupes": int(stats.get("coupes_enregistrees", len(lignes))),
        "partition": stats.get("partition"),
        "lignes": lignes,
        "schema": schema,
    }
```

La génération future refuse `|espacement_ligne_apres_mm - espacement_colonne_apres_mm| > 0,0001` et calcule `pas_cm` sur chaque ligne. Le chemin DICOM peut être absent : `x` est le `.npy` déjà écrit. La comparaison au CSV de la Partie A, faite aujourd'hui par le prototype pour la seule coupe 172 de C219, reste à étendre si l'on veut le même verrou sur les 32 073 lignes. Elle n'a pas été rejouée ici.

## 4. Architecture retenue, non créée

Un seul endroit pour les cibles, à côté du prototype et hors de `data\` :

```text
F:\MedRestore_Gen\outputs\partie_b\paires\
    y\{patient}_dose25.npy
    y\{patient}_dose10.npy
    etat\{patient}.json
    index\index_paires.csv
```

Ce dossier n'existe pas. Il n'a pas été créé.

`x` reste `F:\MedRestore_Gen\data\processed\{patient}.npy`, float32, forme `(N, 256, 256)`, valeurs attendues dans [0, 1] selon le contrat de la Partie A. Ce contrat de valeurs n'a pas été remesuré : les tableaux n'ont pas été chargés. L'index garde le chemin de `x`. Le recopier ajouterait 8 407 757 184 octets, taille actuelle des 99 fichiers `.npy`.

Pour chaque coupe, le split est celui du patient, hérité de `train.txt`, `validation.txt` ou `test.txt`, dans cet ordre, sans nouveau tirage. Graine 42 déjà gelée.

Deux `y` par coupe, deux fichiers par patient :

- dose 25 %, N0 = 6 750, `dose_code` = 25
- dose 10 %, N0 = 2 700, `dose_code` = 10

N0 de référence = 27 000. `mu_eau` = 0,20 cm⁻¹. Graine proposée, identique à la formule du prototype une fois le suffixe du patient substitué à la constante 219 : `SeedSequence([42, patient_int, slice_index, dose_code])`. Pour C219 index 172 cela redonne `[42, 219, 172, 25]` et `[42, 219, 172, 10]`. Ce changement n'est pas dans le code.

Colonnes de l'index de paire, une ligne par coupe et par dose, ou une ligne par coupe avec les deux doses : patient, `index_dans_npy`, split hérité, N0, `dose_code`, graine, `espacement_ligne_apres_mm`, `espacement_colonne_apres_mm`, `pas_cm`, `mu_eau`, versions numpy et scikit-image du processus qui écrira.

Deux fichiers plutôt qu'un tableau `(N, 2, 256, 256)` : une dose déjà complète et de la bonne taille reste en place, l'autre peut être reprise seule.

`outputs\partie_b\prototype_C219_slice172` reste une référence à part. La génération future pourra recalculer la coupe C219 index 172 avec la même graine et comparer les métriques à `metriques.csv`, sans remplacer ce dossier, ses PNG, son CSV ni ses JSON. Le script actuel écrit dans ce dossier : une boucle de cohorte ne doit pas réutiliser `SORTIE`.

## 5. Octets, réserve, reprise

```text
une coupe float32 256×256 = 256 × 256 × 4 = 262 144 octets
32 073 coupes, une dose     = 8 407 744 512 octets
deux doses, les deux y      = 16 815 489 024 octets
```

`x` est déjà sur F:. Il n'entre pas dans ces 16 815 489 024 octets. La somme des tailles des 99 `.npy` est 8 407 757 184 octets, soit les pixels plus 12 672 octets d'en-têtes (128 octets par fichier en moyenne). L'en-tête de C219, seul lu, fait 128 octets de décalage (magic NUMPY, version 1.0, `descr` `<f4`, `shape` `(344, 256, 256)`), et la charge utile fait 90 177 536 octets = 344 × 262 144. Les 98 autres tableaux n'ont pas été ouverts.

L'index n'existe pas. Les 99 méta pèsent ensemble 28 396 222 octets pour des fiches plus riches qu'une ligne d'index. L'index futur est de cet ordre de grandeur, autour de 10⁷ octets. À côté des `y`, il ne change pas la comparaison.

Réserve demandée : 10 Go = 10 000 000 000 octets. Le plus gros patient est C166, 396 coupes, 103 809 024 octets de pixels pour une dose. Un lot tient dans cette marge.

| Quantité | Octets |
| --- | --- |
| F: libre, 23:55:17 | 52 141 379 584 |
| Réserve 10 Go | 10 000 000 000 |
| Espace restant après cette réserve | 42 141 379 584 |
| Les deux `y` | 16 815 489 024 |
| Reste au-dessus de la réserve une fois les deux `y` écrits | 25 325 890 560 |
| Plus gros lot, une dose (C166) | 103 809 024 |
| Seuil de départ : deux `y` + réserve + un lot C166 | 26 919 298 048 |

42 141 379 584 − 16 815 489 024 = 25 325 890 560. Les deux `y` tiennent dans l'espace qui reste après la réserve de 10 Go, avec encore 25 325 890 560 octets au-dessus de cette réserve. Le seuil de départ 26 919 298 048 est inférieur aux 52 141 379 584 mesurés.

Le garde-fou historique en 10 Gio vaut 10 737 418 240 octets. Après cette réserve-là, il resterait 41 403 961 344 octets, et encore 24 588 472 320 octets au-dessus d'elle une fois les deux `y` écrits. La réserve utilisée dans le seuil de départ de ce rapport est 10 000 000 000 octets.

Mémoire de travail : un patient à la fois. Trois tableaux de la taille de C219 font environ 270 Mo de pixels. Pas les 99 volumes, pas les 16,8 Go.

Reprise, à coder plus tard :

- un patient = un lot
- fichier d'état `etat\{patient}.json`, écrit après les deux doses acceptées
- écriture atomique sur F: : `y\{patient}_dose25.npy.part` puis renommage dans le même dossier, ensuite la dose 10
- avant d'écrire, si le NPY final existe : lire seulement son en-tête, et le garder lorsque le type est float32, la forme est `(N, 256, 256)` avec le N du patient, et la taille fichier égale le décalage d'en-tête plus `N × 262 144`
- un NPY final de cette taille n'est pas réécrit
- un `.part` incomplet peut être repris
- ne jamais écrire dans `prototype_C219_slice172`

## 6. Modifications de code proposées, non appliquées

Aucun patch n'a été écrit dans les fichiers Python, le notebook, `config\bruit.json` ou les splits.

1. Lecteur de méta de la section 3, pour une future boucle. `charger_coupe` reste fermé sur C219 index 172.
2. Boucle des patients dans l'ordre de `train.txt`, puis `validation.txt`, puis `test.txt`. `patient_int` = entier du suffixe (`C219` → 219). Graine `SeedSequence([42, patient_int, index_dans_npy, dose_code])`. N0 = `27000 * dose_code // 100`, donc 6 750 et 2 700. `mu_eau` = 0,20. `pas_cm` = espacement après resize en mm / 10.
3. Sortie vers `outputs\partie_b\paires\`, reprise de la section 5. `SORTIE` du prototype n'est pas réutilisé.
4. Variables d'environnement de la section 2, posées avant l'import scientifique, avec refus si un chemin de données ou de temporaire n'est pas sur F:.

`donnees_partition.py` et `verifier_partie_a.py` ne sont pas dans ce chantier.

## 7. Risques

- C: bouge et reste petit. Dernière lecture Win32 : 99 516 416 octets, après une perte de 161 726 464 octets pendant cette session de lecture. Un journal, un cache Python par défaut ou un `pip` peut renvoyer ENOSPC. F: est le seul volume des données et des `y`.
- `charger_coupe` s'arrête sur tout patient autre que C219. Les 24 méta imbriquées tombent dans cet arrêt, et les 74 autres méta plates aussi. Elles sont toutes hors de l'unique cas accepté. Une boucle qui ne lirait que `lignes_index` garderait les 69 patients de train et perdrait 10 validations sur 15 et 14 tests sur 15.
- N0 = 27 000 et `mu_eau` = 0,20 cm⁻¹ sont gelés pour rester comparables au prototype. `n0_statut` est `initial_non_valide`. Ce gel est celui du code actuel. Ce n'est pas une calibration clinique.
- 32 073 coupes et deux doses : la durée est longue. Une coupure laisse au plus le lot en cours si l'écriture est atomique et si un fichier final de bonne taille n'est pas repris.
- Le pas change d'un patient à l'autre (1,101562 mm à 1,953125 mm après resize). Le contrôler seulement sur C219 index 172 laisserait passer un patient anisotrope futur. Le contrôle 0,0001 mm doit porter sur chaque ligne. Aujourd'hui, les 32 073 lignes des JSON sont isotropes.
- Reproduire les métriques de C219 index 172 suppose les versions du prototype : numpy 2.4.6, scikit-image 0.26.0. La génération devra enregistrer les versions réellement importées.
- Lancer `simuler_bruit.py` tel qu'il est écrit enverrait les sorties dans le dossier du prototype et pourrait y remplacer des fichiers. La cohorte doit avoir un autre chemin de sortie.
- Le test de reprise qui comparerait seulement `N × 262 144` raterait l'en-tête (128 octets sur C219). Le contrôle inclut le décalage lu dans l'en-tête.
- C166, le plus gros volume (396 coupes), est un schéma imbriqué de test. Sa reprise dépend du nouveau lecteur.

## 8. Protocole de validation avant lancement

À faire après validation de ce rapport, et avant la première écriture d'un `y` de cohorte.

1. Relire F:. Rester au-dessus de 26 919 298 048 octets (les deux `y`, la réserve de 10 000 000 000 octets, et un lot C166 de 103 809 024 octets). En dessous, on ne démarre pas.
2. Poser les variables de la section 2 avant tout import scientifique. Refuser un chemin de données, de sortie ou de temporaire dont le lecteur n'est pas F:. L'exécutable Python peut rester sur C:.
3. Essayer le lecteur de la section 3, une fois qu'il existera dans le code, sur C219 (plat, train, index 172), C001 (plat, validation), C095 (imbriqué, validation) et C009 (imbriqué, test). Les comptes et les espacements doivent retrouver les chiffres de la section 3. Pas de Radon, pas de Poisson, pas de réécriture des JSON, pas d'ouverture des 99 volumes.
4. Vérifier que C219 index 172 se recalculerait avec les graines `[42, 219, 172, 25]` et `[42, 219, 172, 10]`, N0 6 750 et 2 700, `mu_eau` 0,20 et `pas_cm` 0,140625, sans écrire dans `outputs\partie_b\prototype_C219_slice172`.
5. Premier patient écrit, seulement après un accord séparé : un lot hors du dossier prototype, interrompu puis repris, pour montrer qu'un NPY final de bonne taille n'est pas réécrit. Ensuite les patients dans l'ordre des trois fichiers texte.
6. Après une génération complète ultérieure, comparer la coupe C219 index 172 aux métriques du prototype, toujours sans remplacer ce dossier.

## 9. Arrêt

Arrêt, en attente de validation avant toute modification du code ou génération.
