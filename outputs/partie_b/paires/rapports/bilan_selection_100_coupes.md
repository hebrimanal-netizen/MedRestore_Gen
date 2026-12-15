# Bilan — 100 coupes du même patient, avant toute génération

Mesure : 2026-12-08T13:06:04Z. Lecture seule. Aucune génération lancée, aucun volume relu en entier, aucun Radon, aucun `chkdsk`, aucun processus arrêté ni modifié. Seul fichier écrit : celui-ci.

Les `.part` ne comptent pas comme patients terminés. Les fichiers `y` déjà finaux n'ont pas été ouverts : noms, tailles et dates seulement. Le N de chaque patient vient de l'en-tête NPY de `data\processed` (128 octets, décalage des pixels = 128) recoupé avec le nombre de lignes de `outputs\rapports\index_coupes.csv`.

## Protocole cité tel quel

Partie A déjà faite : `data\processed\{patient}.npy` float32 (N,256,256) dans [0,1], fenêtre HU [-1000,1000], x=(HU+1000)/2000, resize 256.

Bruit Partie B : Radon 360 angles circle=False, Poisson N0_ref=27000, dose25 N0=6750, dose10 N0=2700, graine SeedSequence([42, patient_int, slice_index, dose_code]), FBP iradon ramp linear output 256 circle=False, clip [0,1]. Deux doses, pas un seul « Noisy » arbitraire : le projet a dose25 ET dose10.

Aucun paramètre nouveau n'est choisi ici. Les constantes lues dans `medrestore\generer_paires.py` et `config\bruit.json` sont les mêmes : `N0_REFERENCE = 27000`, `DOSES = ((25, 6750), (10, 2700))`, `CIRCLE = False`, `theta = linspace(0, 180, 360, endpoint=False)` (dernier angle 179,5°), filtre rampe, interpolation linéaire, sortie 256, clip [0,1].

## 1. Effectifs

| Population | Nombre |
| --- | ---: |
| Cohorte, volumes Partie A `data\processed\*.npy` | 99 |
| Splits (`train.txt` / `validation.txt` / `test.txt`) | 69 / 15 / 15 |
| Union des splits, identique aux 99 volumes | 99 |
| Exclu, toujours `EXCLU_EN_ATTENTE` | 1 (C158) |
| Admissibles (99 − C158) | 98 |
| Terminés : un `.npy` final dans `y\dose25` et dans `y\dose10` | 34 |
| Restants admissibles | 64 |
| Restants avec N ≥ 100 | 64 |
| Restants avec N < 100 | 0 |

`etat_generation.json` (mtime 2026-12-08T08:34:45Z) : `statut = en_cours`, `patients_termines = 34`, `fichiers_dose25 = 34`, `fichiers_dose10 = 34`, `coupes_terminees = 11011`, `coupes_attendues = 32073`, `dernier = C296`, `patients_en_echec = {}`, `patients_exclus_en_attente.C158.statut = EXCLU_EN_ATTENTE`.

Les deux dossiers `y` ont exactement les mêmes 34 noms. Aucun patient n'a une seule des deux doses. La somme des N des 34 volumes sources est 11 011, égale à `coupes_terminees`. La somme des N des 99 volumes est 32 073, égale à `coupes_attendues` et au nombre de lignes de `index_coupes.csv`. Aucun en-tête n'est en désaccord avec l'index (forme (N, 256, 256), `descr` float32 little-endian, taille = 128 + N × 262 144).

C158 reste dans `data\splits\train.txt`. Il n'est pas complété, et pas avec un autre patient. Son volume Partie A a N = 363. L'index y compte 5 coupes dont `hu_min = hu_max = -1000` (les index 0 à 4 déjà décrits dans `rapports\anomalie_C158.md`).

Le générateur n'a pas avancé depuis 09:40 UTC. Dernier `.npy` final : `C296.npy`, mtime 2026-12-08T08:18:15Z dans les deux doses (l'écriture a commencé à cette heure ; le journal marque `PATIENT_FIN C296` à 08:34:44Z).

Patients terminés, les deux `.npy` finaux :

C002, C023, C027, C030, C050, C098, C107, C113, C115, C125, C130, C135, C140, C141, C150, C155, C160, C170, C180, C182, C186, C193, C203, C219, C221, C224, C234, C238, C246, C266, C267, C268, C280, C296.

## 2. N de chaque patient restant

Source : en-tête des 128 premiers octets de `data\processed\{patient}.npy`, et le même N dans `index_coupes.csv`. Tous les 64 ont N ≥ 100. Le plus petit est C019 (N = 257), le plus grand C166 (N = 396). Somme des coupes restantes : 20 699. Aucune coupe de ces 64 n'a `hu_min` égal à `hu_max` dans l'index.

Patients avec N < 100 : aucun.

| Patient | N | Patient | N | Patient | N | Patient | N |
| --- | ---: | --- | ---: | --- | ---: | --- | ---: |
| C001 | 314 | C070 | 313 | C128 | 345 | C202 | 326 |
| C004 | 361 | C072 | 329 | C129 | 309 | C213 | 277 |
| C009 | 281 | C074 | 278 | C137 | 308 | C217 | 339 |
| C012 | 351 | C077 | 386 | C145 | 316 | C218 | 357 |
| C016 | 319 | C078 | 309 | C151 | 297 | C227 | 303 |
| C019 | 257 | C081 | 356 | C157 | 322 | C231 | 289 |
| C021 | 378 | C092 | 296 | C162 | 343 | C232 | 353 |
| C031 | 301 | C095 | 322 | C166 | 396 | C241 | 366 |
| C037 | 309 | C099 | 332 | C169 | 277 | C245 | 313 |
| C042 | 284 | C100 | 284 | C174 | 321 | C249 | 350 |
| C049 | 304 | C102 | 299 | C175 | 308 | C252 | 363 |
| C052 | 342 | C111 | 305 | C179 | 334 | C255 | 303 |
| C067 | 365 | C120 | 347 | C181 | 307 | C257 | 357 |
| | | C121 | 392 | C189 | 307 | C258 | 322 |
| | | C124 | 383 | C190 | 303 | C261 | 329 |
| | | C126 | 309 | | | C272 | 276 |
| | | | | | | C290 | 303 |
| | | | | | | C293 | 322 |
| | | | | | | C295 | 303 |
| | | | | | | C299 | 349 |

C157 est dans cette liste. Il a deux fichiers `C157.npy.part` (dose25 et dose10), 128 octets chacun, mtime 2026-12-08T08:34:45Z : en-tête seul, aucune coupe écrite. Ce n'est pas un patient terminé. Son N source est 322, pas 100.

Aucun patient restant n'a besoin d'être complété par les coupes d'un autre. La règle reste : un patient, ses propres coupes.

## 3. Coupe exploitable

Il n'existe pas de masque précalculé des coupes exploitables.

Le critère déjà écrit dans `generer_paires.py`, fonction `controler_sans_bruit`, s'applique à la reconstruction sans bruit, avant le Poisson. Une coupe est refusée si l'une de ces conditions est vraie (ce ne sont pas des seuils cliniques) :

- NaN ou Inf dans la reconstruction ou dans les HU reconstruits ;
- écart-type de la reconstruction < `ECART_TYPE_MIN` = 1e-3 (« presque constante ») ;
- corrélation centrée non finie ou < `CORR_MIN_SANS_BRUIT` = 0,70 ;
- écart absolu moyen > `EAM_MAX_SANS_BRUIT` = 0,35 ;
- fraction de pixels reconstruits hors HU [-1500, 3000] > `FRACTION_HU_SAUVAGE_MAX` = 0,05.

Le générateur actuel ne saute pas une coupe refusée : il arrête le patient (`STOP avant le bruit`). C'est ce qui s'est produit pour C158 index 0. Ce contrôle n'a pas été exécuté sur la cohorte pour ce bilan, et aucun Radon n'a été lancé.

Estimation, à partir de l'index seulement. Une coupe dont `hu_min` égale `hu_max` est constante à la source. C'est le cas documenté des index 0 à 4 de C158 (5 coupes, toutes à -1000). Les index 5 et 6 de C158, quasi vides, ne sont pas constants au sens de l'index : ce proxy ne les voit pas. Sur les 64 restants, le compte de coupes `hu_min = hu_max` est 0. Chacun a donc N coupes non constantes à la source, et N ≥ 257. Les 34 patients déjà terminés avaient aussi 0 coupe constante dans l'index, et leurs 11 011 coupes ont passé ce contrôle.

Cette estimation ne certifie pas 100 coupes exploitables au sens de `controler_sans_bruit`. Elle dit qu'aucun des 64 n'a de coupe strictement constante dans l'index, que le seul arrêt documenté du contrôle est C158 (déjà exclu), et que 100 coupes du même patient sont disponibles en nombre pour chacun des 64. Une coupe presque vide, du type C158 index 5-6, resterait invisible jusqu'au contrôle.

## 4. Volume disque

Convention du code : 1 Go = 10⁹ octets, réserve `SEUIL_F_OCTETS` = 10 000 000 000 octets. Une coupe float32 256×256 = 262 144 octets. Chaque fichier NPY ajoute 128 octets d'en-tête (décalage mesuré sur les 99 volumes Partie A).

Deux doses par patient :

- 100 coupes : 2 × (128 + 100 × 262 144) = 52 429 056 octets.
- N coupes : 2 × (128 + N × 262 144) octets.

| Scénario | Patients | Octets à écrire | Go (10⁹) |
| --- | ---: | ---: | ---: |
| 100 coupes × 2 doses, les 64 (tous N ≥ 100) | 64 | 3 355 459 584 | 3,355 |
| Cas N < 100, N coupes × 2 | 0 | 0 | 0 |
| Toutes les coupes restantes × 2 doses (somme N = 20 699) | 64 | 10 852 253 696 | 10,852 |

Les `.part` de C157 font 256 octets au total. Ils ne changent pas ces Go.

Lecteur F:, lecture Win32 à 2026-12-08T13:06:04Z, confirmée identique juste avant l'écriture de ce fichier :

| | Octets | Go (10⁹) |
| --- | ---: | ---: |
| Taille de F: | 255 387 680 768 | 255,388 |
| Libre | 47 984 340 992 | 47,984 |
| Réserve à ne pas entamer | 10 000 000 000 | 10,000 |
| Marge actuelle au-dessus de 10 Go | 37 984 340 992 | 37,984 |
| Libre après les 100 coupes × 2 doses | 44 628 881 408 | 44,629 |
| Marge alors au-dessus de 10 Go | 34 628 881 408 | 34,629 |
| Libre si l'on gardait toutes les coupes restantes × 2 | 37 132 087 296 | 37,132 |
| Marge alors au-dessus de 10 Go | 27 132 087 296 | 27,132 |

Les deux scénarios restent au-dessus de la réserve de 10 Go. Le scénario demandé par le professeur (100 coupes du même patient, deux doses) occupe 3,355 Go. Garder toutes les coupes restantes en occuperait 10,852 Go, soit 7,497 Go de plus.

Le journal, à l'ouverture de C157 (2026-12-08T08:34:45Z), indiquait `F_LIBRE=48132423680`. L'écart avec la mesure de 13:06:04Z est de 148 082 688 octets. Les `.part` de C157 n'expliquent pas cet écart (256 octets). Le chiffre retenu pour la marge est la mesure de 13:06:04Z.

## 5. Traçabilité

Les splits ne sont pas modifiés par ce bilan, et le générateur n'a pas le droit de les écrire : `data\` est dans `zones_interdites()`, et `exiger_sortie` refuse toute sortie sous `data\`. Effectifs relus : 69 train, 15 validation, 15 test, union égale aux 99 identifiants des volumes. `protocole.json` porte les mêmes effectifs (date 2026-12-01). C158 y reste, dans le train.

| Information | Où elle est |
| --- | --- |
| Identifiant patient | Nom `Cxxx` du `.npy`, champ `patient_id` de `data\processed\{patient}.meta.json`, listes `data\splits\train.txt`, `validation.txt`, `test.txt`, colonne `PatientID` de `data\raw\catalogue_series.csv` |
| Série DICOM | `series_uid` dans le `.meta.json`, `SeriesInstanceUID` dans `data\raw\catalogue_series.csv`, colonne `series_uid` de `outputs\rapports\index_coupes.csv` |
| SOP et index de coupe | `sop_uid`, `fichier_dicom`, `numero_instance`, `position_z_mm`, `index_dans_npy` dans `lignes_index` du `.meta.json` ; les mêmes colonnes dans `outputs\rapports\index_coupes.csv` |
| Fichier DICOM | `data\raw\{patient}\*.dcm`, chemin porté par `fichier_dicom` |
| PixelSpacing | `espacement_ligne_mm` et `espacement_colonne_mm` (natif), `espacement_ligne_apres_mm` et `espacement_colonne_apres_mm` (après resize 256), `pas_cm`, dans le `.meta.json` et dans `index_coupes.csv` |
| Volume Partie A | `data\processed\{patient}.npy`, float32 (N, 256, 256), [0, 1] |
| Sorties Partie B | `outputs\partie_b\paires\y\dose25\{patient}.npy` et `outputs\partie_b\paires\y\dose10\{patient}.npy` |
| Préparation | `outputs\partie_b\preparation_dataset\rapport_preparation.md` |

L'index de paire déjà écrit (`outputs\partie_b\paires\index.csv`) ne couvre que des coupes des patients terminés. Il n'a pas été réécrit.

## 6. Patients déjà traités

Les 34 patients ci-dessous ont toutes leurs coupes, pas 100. Leurs deux `.npy` finaux restent la référence. Ils ne sont pas à retraiter. Aucun n'a N = 100. Minimum C238 (N = 229), maximum C050 (N = 394), somme 11 011.

| Patient | N | Patient | N | Patient | N |
| --- | ---: | --- | ---: | --- | ---: |
| C002 | 280 | C125 | 338 | C203 | 302 |
| C023 | 283 | C130 | 379 | C219 | 344 |
| C027 | 298 | C135 | 355 | C221 | 324 |
| C030 | 303 | C140 | 262 | C224 | 332 |
| C050 | 394 | C141 | 294 | C234 | 380 |
| C098 | 299 | C150 | 331 | C238 | 229 |
| C107 | 391 | C155 | 274 | C246 | 363 |
| C113 | 288 | C160 | 315 | C266 | 331 |
| C115 | 287 | C170 | 359 | C267 | 333 |
| | | C180 | 347 | C268 | 370 |
| | | C182 | 274 | C280 | 369 |
| | | C186 | 289 | C296 | 329 |
| | | C193 | 365 | | |

## 7. Générateur

Aucun processus `python`, `pythonw` ni commande contenant `generer_paires` au moment de la mesure (13:06:04Z). Rien n'a été arrêté.

Dernière ligne de `outputs\partie_b\paires\logs\generation_parallele.log` (mtime du fichier 2026-12-08T08:36:15Z) :

`2026-12-08T08:36:15.321589+00:00 PARENT_ERREUR un worker s'est arrêté pendant un patient`

Le worker était sur C157, démarré à 08:34:45Z avec `PATIENT_DEBUT C157 N=322` et `doses=[25, 10]`. Il produisait toutes les coupes (N = 322), pas 100. L'arrêt a laissé les deux `.part` de 128 octets. Depuis 09:40 UTC, le compte de `.npy` finaux est resté à 34 et 34.

## Question ouverte

Le professeur demande une version Noisy. Le protocole validé en produit deux : dose25 (N0 = 6750) et dose10 (N0 = 2700), toutes deux déjà écrites pour les 34 patients terminés. Ce bilan ne choisit pas l'une des deux, et n'introduit pas un troisième « Noisy ». Tant que cette question n'est pas tranchée, une génération de 100 coupes qui ne produirait qu'une dose ne serait plus le protocole validé, et une génération qui produirait les deux resterait le protocole déjà en place.

## Chiffres retenus

- Restants : 64 admissibles, sur 98 admissibles et 99 de cohorte. C158 exclu.
- N < 100 : aucun. Minimum restant : C019, N = 257.
- 100 coupes × 2 doses : 3 355 459 584 octets, soit 3,355 Go.
- Libre sur F: : 47 984 340 992 octets, soit 47,984 Go.
- Marge au-dessus de 10 Go après cette écriture : 34 628 881 408 octets, soit 34,629 Go.
- Générateur : arrêté depuis 08:36:15Z, pas de PID en cours. Dernière ligne : `PARENT_ERREUR un worker s'est arrêté pendant un patient` (C157, toutes les coupes, N = 322).
- Question ouverte : dose25 et dose10, ou une seule version Noisy. Non tranchée. Aucune génération lancée.
