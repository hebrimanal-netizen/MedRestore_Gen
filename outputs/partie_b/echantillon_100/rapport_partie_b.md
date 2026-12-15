# Partie B — échantillon 100 coupes

La Partie B est terminée : les 64 patients × 100 coupes × 2 doses sont validés (6 400 coupes, 12 800 images).

Les images sont simulées (Radon 360 projections, bruit de Poisson, rétroprojection filtrée FBP, valeurs clippées dans [0, 1] en float32). Ce ne sont pas des acquisitions LDCT cliniques.

## Compte

- Patients échantillonnés : 64 (7 déjà validés avant cette reprise, 57 produits par le PID 8908).
- Coupes : 6 400. Images : 12 800 (dose 25 % et dose 10 %).
- K = 100 pour chaque patient et chaque dose. Forme (100, 256, 256), float32, taille 26 214 528 octets, aucun NaN/Inf, valeurs dans [0, 1].
- Rejets du contrôle sans bruit : 0. Aucun patient n'a été complété artificiellement.
- Splits de l'échantillon : train 34, validation 15, test 15.
- C158 reste exclu (`EXCLU_EN_ATTENTE`), documenté, non compté dans les 64.
- Les 34 volumes complets de `paires/y` sont inchangés. Les deux `C157.npy.part` sont toujours là et n'ont pas été supprimés.

## Génération

- Commande : `python -u F:\MedRestore_Gen\medrestore\generer_echantillon_100.py --generer`
- PID : 8908, arrêté de lui-même sur `BOUCLE_FIN patients_nouveaux=57`. Aucun second worker.
- Journal : `F:\MedRestore_Gen\outputs\partie_b\echantillon_100\logs\generer_reprise_20261210_192829.log`
- Début : 2026-12-10T19:28:42Z. Fin du journal : 2026-12-11T00:21:07Z.
- Durée : 4 h 52 min 25 s (17 545 s).
- Débit mesuré par le générateur à la dernière coupe : 1 170 coupes/h.
- Débit mural sur les 5 700 coupes nouvelles : 1 169,56 coupes/h.

Protocole non modifié : 100 coupes, indices `unique(round(linspace(0, N-1, 100)))`, N0 6 750 (dose 25 %) et 2 700 (dose 10 %), Radon 360, Poisson, FBP.

## Vérification

Chaque `.npy` final a été relu. Un `.encours` ou un `.part` n'a pas été compté. Les 7 patients déjà validés (C001, C004, C009, C012, C016, C019, C021) ont des dates d'écriture du 9 décembre 2026, antérieures à la reprise. Leurs 14 empreintes SHA-256 dans `manifeste_paires.csv` coïncident avec les fichiers et n'ont pas été réécrites.

Les SHA-256 des 57 nouveaux patients étaient déjà présents dans le manifeste et coïncident avec les fichiers. Aucune empreinte manquante : le manifeste n'a pas été réécrit.

`bilan_par_patient.csv` : 64 patients, 6 400 acceptées, 0 rejetée, contrôle `patients à 100 indices = 64/64 ; OK`.

Étendue observée sur l'ensemble des voxels : dose 25 % de 0 à 1, dose 10 % de 0 à 1.

## Figures

Aucune figure nouvelle n'a été calculée par cette génération. Aucun PSNR n'a été mesuré. Les figures déjà présentes ailleurs dans `outputs/partie_b` (prototype, pilote, analyse de bruit) ne décrivent pas cet échantillon de 64 patients.

## Chemins

- Dose 25 % : `F:\MedRestore_Gen\outputs\partie_b\echantillon_100\y\dose25`
- Dose 10 % : `F:\MedRestore_Gen\outputs\partie_b\echantillon_100\y\dose10`
- Bilan : `F:\MedRestore_Gen\outputs\partie_b\echantillon_100\bilan_par_patient.csv`
- Manifeste des paires : `F:\MedRestore_Gen\outputs\partie_b\echantillon_100\manifeste_paires.csv`
- Vérification : `F:\MedRestore_Gen\outputs\partie_b\echantillon_100\rapport_verification_partie_b.json`

## Patients

| Patient | Split | Origine | K | Dose 25 % | Dose 10 % |
|---|---|---|---:|---|---|
| C001 | validation | déjà validé | 100 | OK | OK |
| C004 | train | déjà validé | 100 | OK | OK |
| C009 | test | déjà validé | 100 | OK | OK |
| C012 | test | déjà validé | 100 | OK | OK |
| C016 | train | déjà validé | 100 | OK | OK |
| C019 | train | déjà validé | 100 | OK | OK |
| C021 | train | déjà validé | 100 | OK | OK |
| C031 | test | cette reprise | 100 | OK | OK |
| C037 | train | cette reprise | 100 | OK | OK |
| C042 | test | cette reprise | 100 | OK | OK |
| C049 | test | cette reprise | 100 | OK | OK |
| C052 | train | cette reprise | 100 | OK | OK |
| C067 | test | cette reprise | 100 | OK | OK |
| C070 | train | cette reprise | 100 | OK | OK |
| C072 | train | cette reprise | 100 | OK | OK |
| C074 | train | cette reprise | 100 | OK | OK |
| C077 | train | cette reprise | 100 | OK | OK |
| C078 | train | cette reprise | 100 | OK | OK |
| C081 | train | cette reprise | 100 | OK | OK |
| C092 | train | cette reprise | 100 | OK | OK |
| C095 | validation | cette reprise | 100 | OK | OK |
| C099 | validation | cette reprise | 100 | OK | OK |
| C100 | test | cette reprise | 100 | OK | OK |
| C102 | validation | cette reprise | 100 | OK | OK |
| C111 | test | cette reprise | 100 | OK | OK |
| C120 | train | cette reprise | 100 | OK | OK |
| C121 | test | cette reprise | 100 | OK | OK |
| C124 | train | cette reprise | 100 | OK | OK |
| C126 | train | cette reprise | 100 | OK | OK |
| C128 | train | cette reprise | 100 | OK | OK |
| C129 | train | cette reprise | 100 | OK | OK |
| C137 | train | cette reprise | 100 | OK | OK |
| C145 | train | cette reprise | 100 | OK | OK |
| C151 | train | cette reprise | 100 | OK | OK |
| C157 | train | cette reprise | 100 | OK | OK |
| C162 | validation | cette reprise | 100 | OK | OK |
| C166 | test | cette reprise | 100 | OK | OK |
| C169 | train | cette reprise | 100 | OK | OK |
| C174 | validation | cette reprise | 100 | OK | OK |
| C175 | train | cette reprise | 100 | OK | OK |
| C179 | train | cette reprise | 100 | OK | OK |
| C181 | train | cette reprise | 100 | OK | OK |
| C189 | validation | cette reprise | 100 | OK | OK |
| C190 | train | cette reprise | 100 | OK | OK |
| C202 | train | cette reprise | 100 | OK | OK |
| C213 | test | cette reprise | 100 | OK | OK |
| C217 | train | cette reprise | 100 | OK | OK |
| C218 | validation | cette reprise | 100 | OK | OK |
| C227 | test | cette reprise | 100 | OK | OK |
| C231 | train | cette reprise | 100 | OK | OK |
| C232 | validation | cette reprise | 100 | OK | OK |
| C241 | train | cette reprise | 100 | OK | OK |
| C245 | test | cette reprise | 100 | OK | OK |
| C249 | validation | cette reprise | 100 | OK | OK |
| C252 | train | cette reprise | 100 | OK | OK |
| C255 | train | cette reprise | 100 | OK | OK |
| C257 | test | cette reprise | 100 | OK | OK |
| C258 | validation | cette reprise | 100 | OK | OK |
| C261 | validation | cette reprise | 100 | OK | OK |
| C272 | validation | cette reprise | 100 | OK | OK |
| C290 | test | cette reprise | 100 | OK | OK |
| C293 | validation | cette reprise | 100 | OK | OK |
| C295 | validation | cette reprise | 100 | OK | OK |
| C299 | train | cette reprise | 100 | OK | OK |

Les SHA-256, minima et maxima par dose sont dans `rapport_verification_partie_b.json`.

## Analyses des paires alignées

Section ajoutée après la génération, sans modification des volumes ni des manifestes historiques. Les nombres viennent du calcul streaming sur les paires dont l'alignement a été vérifié.

Les 98 patients alignés ont leur volume net et leurs deux doses associés. Coupes des volumes complets : 11011. Coupes de l'échantillon : 6400. Total : 17411 coupes, donc 17411 images par dose.

dose25 : n = 17411 coupes, PSNR moyen 23,283 (médiane 23,872, écart-type 3,900, min 13,737, max 45,692) ; SSIM moyen 0,4151 (médiane 0,4236, écart-type 0,1572) ; RMSE moyen 0,07600.

dose10 : n = 17411 coupes, PSNR moyen 19,927 (médiane 20,093, écart-type 3,545, min 12,854, max 41,849) ; SSIM moyen 0,2889 (médiane 0,2823, écart-type 0,1250) ; RMSE moyen 0,10947.

Groupes : volumes complets 11011 paires par dose ; échantillon 6400 paires par dose.

Wilcoxon bilatéral sur les moyennes par patient, dose 25 % contre dose 10 %, n = 98. PSNR : statistique 0.0, p = 8.33039747348591e-18. SSIM : statistique 0.0, p = 8.33039747348591e-18. Ce test n'est pas un test coupe par coupe.

Les images restent des simulations (Radon 360, Poisson, FBP, clip [0, 1]). Ce ne sont pas des acquisitions LDCT cliniques. Durée du passage de mesure : 879.9 s.

Fichiers produits : `outputs/partie_b/metriques_par_coupe.csv`, `outputs/partie_b/bilan_global_dataset.csv`, `outputs/partie_b/rapport_metriques.json`, `outputs/partie_b/figures/`, `notebooks/Partie_B_Complete_98_Patients.ipynb`.
