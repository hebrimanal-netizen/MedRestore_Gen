# Rapport scientifique — Partie B : simulation de paires CT basse dose

Projet MedRestore Gen, Fiche 04 « Débruitage de CT par diffusion résiduelle conditionnelle ».
Rédaction : 2026-12-07 (UTC). **Génération en cours au moment de la rédaction** : ce rapport ne déclare pas la cohorte complète.

Les blocs encadrés par `<!-- AUTO:… -->` sont réécrits par `construire_livrables.py` à chaque exécution. Le reste du texte est fixe ;
les endroits marqués **[À METTRE À JOUR]** devront être relus à la fin de la génération, après la dernière exécution du script.

---

## 1. Objectif

Construire, pour chaque coupe CT propre x de la Partie A, deux observations bruitées y simulant une acquisition à dose réduite
(25 % et 10 % d'une intensité de référence), afin d'entraîner et d'évaluer un modèle de débruitage par diffusion résiduelle
conditionnelle (apprendre x à partir de y). La Partie B produit uniquement les paires (x, y) ; elle n'entraîne aucun modèle.

La simulation est une **approximation physique** (projection parallèle, bruit de Poisson sur les comptes, FBP rampe), pas une
calibration scanner : N0 et μ_eau ne correspondent à aucune dose clinique mesurée (`config/bruit.json` : `n0_statut` = `initial_non_valide`).

## 2. Données

Sources : `data\splits\protocole.json`, `data\processed\*.meta.json`, `outputs\partie_b\preparation_dataset\rapport_preparation.md`.

- Cohorte : **99 patients thoraciques**, **32 073 coupes** au total (somme des `coupes_enregistrees`, minimum 229 pour C238, maximum 396 pour C166).
- Volumes x : `data\processed\<patient>.npy`, float32, forme (N, 256, 256), valeurs dans [0, 1] (recette Partie A `v1-hu-fenetre-1000-1000-norm-256`).
- Split **par patient**, gelé, graine 42 : **69 train / 15 validation / 15 test** (`protocole.json`, `unite` = `patient`). Non recalculé.
- Deux schémas de métadonnées coexistent : `lignes_index` plat (**75 patients** : tout le train, C001/C162/C174/C272/C293 en validation, C012 en test)
  et `{stats, lignes}` imbriqué (**24 patients** : 10 validation, 14 test). Le lecteur de `generer_paires.py` (`lire_meta`) accepte les deux et s'arrête sur tout autre schéma.
- Espacement après resize : de 1,101562 mm à 1,953125 mm selon le patient, constant dans un patient, isotrope à 0,0001 mm près sur les 32 073 lignes.
- Patients admissibles : **98** (C158 exclu temporairement, § 8), soit **31 710 coupes admissibles** (32 073 − 363).

## 3. Protocole et formules (recopiés des sources, non reformulés)

Sources : `medrestore\generer_paires.py` (SHA-256 `3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB`, vérifié le 2026-12-07),
`config\bruit.json`, `outputs\partie_b\validation_scientifique\rapport_audit_scientifique.md`.

### 3.1 Fenêtre et normalisation (Partie A, déjà appliquées dans le .npy)

```text
HU_fenêtré = min(max(HU, -1000), 1000)
x = (HU_fenêtré + 1000) / 2000
```

### 3.2 Des intensités à l'intégrale d'atténuation (`vers_integrale`)

```text
x = (HU_fenêtré + 1000) / 2000 est déjà dans le NPY.
HU = x * 2000 - 1000, fenêtre [-1000, 1000].
mu_rel = max(HU / 1000 + 1, 0). L'eau vaut 1, l'air au plancher vaut 0.
f = mu_rel * mu_eau * pas_cm. mu_eau = 0,20 cm-1 est imposé, pas mesuré.
```

`config\bruit.json` : `"HU": "x*2000-1000"`, `"mu_rel": "max(HU/1000+1, 0)"`, `"f": "mu_rel*mu_eau*pas_cm"`,
`"approximation": "mu_rel = max(HU/1000+1, 0), f = mu_rel*mu_eau*pas_cm. Pas une calibration."`

Pas : `pas_cm = espacement_ligne_apres_mm / 10` (docstring de `controler_espacement` : « Pas en cm = espacement après resize, en mm, divisé par 10.
Arrêt si l'axe n'est pas isotrope. »), avec `espacement_apres_mm = PixelSpacing_mm * taille_native / 256` (Partie A). Exemple C219 : 0,140625 cm.

### 3.3 Projection (Radon)

```text
theta = np.linspace(0.0, 180.0, 360, endpoint=False)      # 360 angles, 0 inclus, 180 exclu. Le dernier vaut 179,5.
sinogramme = radon(integrale, theta=theta, circle=CIRCLE, preserve_range=True)    # CIRCLE = False
```

### 3.4 Bruit de Poisson (`simuler_poisson`)

```text
lambda = N0 * exp(-p), puis p_bruité = -log(max(comptes, 1) / N0).
generateur = np.random.default_rng(np.random.SeedSequence(graine))
comptes = generateur.poisson(lam)
projection = -np.log(np.maximum(comptes, 1) / float(n0))
```

Les comptes nuls sont comptés avant le plancher. Doses (division entière du prototype, `n0_attendu`) :

```text
N0 = 27000 * dose_code // 100      N0_REFERENCE = 27000
dose25 : dose_code = 25, N0 = 6750
dose10 : dose_code = 10, N0 = 2700
```

### 3.5 Reconstruction (FBP) et retour en image

```text
iradon(sinogramme, theta=theta, output_size=256, filter_name="ramp", interpolation="linear", circle=CIRCLE, preserve_range=True)
```

Retour (`integrale_vers_image`, recopié de l'audit § 3) :

```text
facteur = mu_eau * pas_cm
mu_rel = max(intégrale / facteur, 0)
HU = mu_rel * 1000 - 1000
HU_fenêtré = clip(HU, -1000, 1000)
x = clip((HU_fenêtré + 1000) / 2000, 0, 1)
```

y est ensuite converti en float32 et écrit dans `paires\y\dose25\<patient>.npy` et `paires\y\dose10\<patient>.npy`, forme (N, 256, 256). x n'est pas dupliqué.

### 3.6 Métriques (`metriques`)

PSNR et SSIM sur [0, 1] avec `data_range` = 1 (`skimage.metrics.peak_signal_noise_ratio`, `structural_similarity`, référence x) ;
contrôle `PSNR skimage` = `10·log10(1 / MSE)` à 1e-6 près. « RMSE_HU = RMSE * 2000, largeur de la fenêtre. »

## 4. Reproductibilité

- Graine par coupe et par dose : `SeedSequence([42, patient_int, index_dans_npy, dose_code])`, avec `patient_int` = partie numérique de l'identifiant
  (`entier_patient` : « C219 -> 219. Jamais hash() de Python, dont la graine n'est pas stable. »). Les graines de chaque coupe sont écrites dans `paires\index.csv` (`graine_dose25`, `graine_dose10`).
- Versions enregistrées au prototype : numpy 2.4.6, scikit-image 0.26.0 (identiques à l'interpréteur Python 3.11.9 utilisé).
- **Prototype C219 index 172** (`prototype_C219_slice172\metriques.csv`) : PSNR 35,5557634322 dB (sans bruit), 25,305788438 dB (dose 25), 21,7677981762 dB (dose 10).
- **Pilote 6 coupes** (`pilote\`, 2026-12-03) : C219 index 172 recalculé, chaînes `.12g` de PSNR, SSIM et RMSE identiques au CSV du prototype ;
  second passage dose 25 « égal bit à bit » (`rapport_controles.md`).
- **Génération complète** : `verifier_reproductibilite_c219` relance C219 index 172 et compare au prototype ; `generation.log` contient
  `C219_172_OK chaînes .12g identiques au CSV du prototype`.
- **Pilote contre volumes générés** : `construire_livrables.py --statistiques` compare octet par octet les coupes bruitées du pilote aux mêmes coupes des volumes complets (résultat au § 6.3).
- Le mode parallèle (`generer_paires_parallele.py`) appelle `gp.simuler_coupe` sans redéfinir Radon, Poisson, SeedSequence ni FBP (`lancement_parallele.md`, contrôle 6) : la parallélisation par patient ne change pas les graines.

## 5. Contrôles scientifiques appliqués par coupe (`generer_paires.py`, non modifiés)

| Étape | Contrôle | Seuil (constante du code) |
| --- | --- | --- |
| Splits | fuite entre splits, effectifs 69/15/15, 99 patients, schéma attendu par patient | arrêt |
| Méta | N = lignes = `forme_npy[0]`, dtype float32, partition = split, index 0..N−1 | arrêt |
| Espacement | axes après resize et natifs isotropes | `TOLERANCE_ESPACEMENT` = 1e-4 mm |
| Lecture x | NaN/Inf, x dans [0, 1] | arrêt |
| Sans bruit (`controler_sans_bruit`) | NaN/Inf ; écart-type de la reconstruction sans bruit | `ECART_TYPE_MIN` = 1e-3 |
| | corrélation centrée finie et suffisante | `CORR_MIN_SANS_BRUIT` = 0,70 |
| | écart absolu moyen | `EAM_MAX_SANS_BRUIT` = 0,35 |
| | fraction de HU hors [−1500, 3000] | `FRACTION_HU_SAUVAGE_MAX` = 0,05 |
| Bruit | lambda fini et ≥ 0, projection bruitée finie, FBP finie, métriques finies | arrêt |
| Sortie | shape (256, 256), finie, dans [0, 1] après clip, cast float32 | arrêt |
| Volume écrit | `volume_y_valide` : taille, shape, dtype, puis pixels finis dans [0, 1] par blocs de 32 coupes | arrêt |
| Reproductibilité | C219 index 172 contre le prototype (chaînes `.12g`) | arrêt |
| Disque | F: libre ≥ 10 Go après écriture ; C: ≥ 150 Mo | arrêt |

Écriture atomique : `.part` (memmap) puis `os.replace` vers le `.npy` final ; un `.npy` final valide n'est jamais réécrit.

## 6. Résultats disponibles

### 6.1 Prototype et pilote (recopiés)

| Coupe | Cas | N0 | PSNR (dB) | SSIM | RMSE fenêtre (HU) |
| --- | --- | --- | --- | --- | --- |
| C219 i172 (prototype = pilote) | sans bruit | | 35.5557634322 | 0.963883226953 | 33.361212311 |
| | dose 25 | 6750 | 25.305788438 | 0.547476670011 | 108.577684 |
| | dose 10 | 2700 | 21.7677981762 | 0.398298111381 | 163.169914834 |
| C219 i0 (pilote) | sans bruit / 25 / 10 | | 36.9746869192 / 16.685738342 / 13.7692618473 | 0.957 / 0.171 / 0.108 | 28.3 / 292.9 / 409.8 |
| C238 i114 (pilote) | sans bruit / 25 / 10 | | 38.732883869 / 22.6407352902 / 18.5518726577 | 0.981 / 0.332 / 0.208 | 23.1 / 147.6 / 236.3 |
| C001 i157 (pilote) | sans bruit / 25 / 10 | | 37.5080826051 / 25.333748104 / 21.4694301078 | 0.978 / 0.463 / 0.317 | 26.6 / 108.2 / 168.9 |
| C095 i161 (pilote) | sans bruit / 25 / 10 | | 34.6229045 / 27.2931898157 / 23.8931495447 | 0.962 / 0.613 / 0.458 | 37.1 / 86.4 / 127.8 |
| C009 i140 (pilote) | sans bruit / 25 / 10 | | 38.1329810585 / 22.2296911817 / 18.2588505838 | 0.980 / 0.345 / 0.222 | 24.8 / 154.7 / 244.4 |

Valeurs complètes (12 chiffres, comptes nuls) : `statistiques_bruit.md` et `metriques_disponibles_sources.csv`.
Lecture (audit § 6) : l'erreur ajoutée par la dose dépasse l'erreur d'aller-retour sans bruit ; ce n'est pas une performance clinique.

### 6.2 Métriques non disponibles

La génération complète calcule PSNR/SSIM/RMSE par coupe en mémoire mais **ne les sauvegarde pas** : `index.csv`, `etats_patients\*.json`,
`bilan_patients.csv` et `etat_generation.json` ne contiennent aucune métrique. La reconstruction sans bruit, la corrélation centrée,
l'écart absolu moyen et les comptes nuls par coupe ne sont pas non plus conservés. Les seules métriques de la cohorte sont donc
celles du prototype, du pilote et de l'échantillon léger ci-dessous (recalculé sur les volumes écrits, sans Radon ni FBP).

### 6.3 Statistiques d'échantillon

<!-- AUTO:STATISTIQUES_ECHANTILLON:DEBUT -->
Calculé par `construire_livrables.py --statistiques` le **2026-12-07T10:47:07Z** (UTC). Lecture seule.

Échantillon léger (au plus 3 coupes par patient terminé, détail et méthode dans `statistiques_bruit.md`) :

| Dose | N0 | Patients | Coupes | σ(y−x) moyenne | PSNR dB moy. ± ET | PSNR [min ; max] | SSIM moy. ± ET | SSIM [min ; max] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dose25 | 6750 | 14 | 42 | 0.090111 | 21.6737 ± 3.90576 | [14.8876 ; 29.1126] | 0.347652 ± 0.153984 | [0.110887 ; 0.642656] |
| dose10 | 2700 | 14 | 42 | 0.123064 | 18.6992 ± 3.29024 | [13.5807 ; 25.6966] | 0.238522 ± 0.114289 | [0.0852929 ; 0.479709] |

Pilote contre génération complète : **6 / 6** coupes bruitées comparables identiques octet par octet (`reproductibilite_pilote_vs_generation.csv`).
<!-- AUTO:STATISTIQUES_ECHANTILLON:FIN -->

**[À METTRE À JOUR]** à la fin : relancer `--statistiques` pour étendre l'échantillon aux patients validation et test (aujourd'hui seuls des patients train sont terminés).

## 7. État de la génération

<!-- AUTO:ETAT_GENERATION:DEBUT -->
Relevé automatique du **2026-12-07T11:51:30Z** (UTC) par `construire_livrables.py` — état : **génération en cours** (non terminée).
aucun processus generer_paires* actif au moment du relevé.

| Split | Patients | Admissibles | Terminés | En cours | En attente | Exclus | Échecs | Coupes générées | Coupes admissibles | Coupes total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| train | 69 | 68 | 16 | 0 | 52 | 1 | 0 | 5 010 | 22 044 | 22 407 |
| validation | 15 | 15 | 0 | 0 | 15 | 0 | 0 | 0 | 4 850 | 4 850 |
| test | 15 | 15 | 0 | 0 | 15 | 0 | 0 | 0 | 4 816 | 4 816 |
| **total** | 99 | 98 | 16 | 0 | 82 | 1 | 0 | 5 010 | 31 710 | 32 073 |

Patients terminés : **16 / 98 admissibles** (99 dans la cohorte). Coupes générées : **5 010 / 31 710 admissibles** (32 073 au total). Reste : 26 700 coupes.
<!-- AUTO:ETAT_GENERATION:FIN -->

Contrôle des fichiers :

<!-- AUTO:VALIDATION_FICHIERS:DEBUT -->
- En-têtes des `.npy` finaux présents : **32 / 32 OK** (shape, dtype, offset, taille).
- Manifeste SHA-256 du 2026-12-07 (lecture intégrale) : **28 / 28 OK**.
- Vérification intégrale `--complet` : **non exécutée** (à lancer à la fin de la génération).
<!-- AUTO:VALIDATION_FICHIERS:FIN -->

Détail par patient : `index_patients_coupes.csv` ; bilan par split : `bilan_patients_statut.md` ; fichiers : `rapport_validation_fichiers.md`.
Les 14 premiers patients terminés (C002, C027, C030, C050, C098, C115, C160, C180, C182, C219, C224, C238, C266, C267 ; 4 366 coupes) ont été vérifiés
intégralement le 2026-12-07 : 28 / 28 fichiers OK (SHA-256, shape, NaN/Inf, min 0,0, max 1,0), `rapports\manifeste_28_npy_20261207.csv`.
C268 (N = 370) est à recalculer intégralement après l'incident USB du 2026-12-07 08:06 UTC : ses deux `.part` ne contenaient que l'en-tête (128 octets).

**[À METTRE À JOUR]** à la fin : comptes définitifs, résultat de `--complet`, phrase de conclusion du § 10.

## 8. Cas C158 — exclu en attente de décision

Source : `paires\rapports\anomalie_C158.md`.

- **Constat** : arrêt `STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan`
  (2026-12-06T21:32:48Z). Les coupes 0 à 4 de C158 valent exactement 0 partout (HU = −1000, air hors corps) ; les coupes 5 et 6 sont quasi vides
  (écart-type de x < 1e-3 pour les index 0 à 6).
- **Cause** : sinogramme nul → FBP sans bruit constante → écart-type < `ECART_TYPE_MIN` et corrélation centrée `nan` (dénominateur nul).
  Le contrôle fait ce pour quoi il a été écrit ; ce n'est pas un bug de calcul.
- **Décision temporaire** : contrôles, seuils et formules **non modifiés** ; C158 lancé avec `--exclure C158`, statut `EXCLU_EN_ATTENTE`
  dans `etat_generation.json`, non compté dans les terminés ni dans les coupes. Tant que C158 n'est pas tranché, la cohorte ne peut pas atteindre 99 patients.
- **Options scientifiques à trancher par l'utilisateur (aucune n'est appliquée)** :
  1. exclure définitivement les coupes vides de C158 (index 0–4, voire 0–6) : N de C158 change, et il faut décider si `index_dans_npy` (donc la graine) garde la numérotation de la Partie A ;
  2. définir une règle documentée pour les coupes d'air (par exemple ne pas simuler une coupe dont x est constant, ou adapter le contrôle à ce cas) : c'est une modification du protocole, à justifier ;
  3. exclure le patient C158 entier : cohorte 98 patients, train 68, 31 710 coupes ; le split reste celui de la Partie A, avec un patient en moins ;
  4. dans tous les cas, vérifier si d'autres patients ont des coupes d'extrémité vides avant de choisir une règle (le contrôle les arrêtera de la même façon).

## 9. Incidents techniques

Sources : `paires\rapports\diagnostic_stockage_F_20261207.md`, `diagnostic_espace_disque.md`, `bilan_final_generation.md`,
`rapport_optimisation_performances.md`, `suivi_parallele.md`, `etat_temps_reel.md`.

| Date (UTC) | Incident | Cause retenue dans les rapports | Conséquence |
| --- | --- | --- | --- |
| 2026-12-03 12:09 | crash Python `0xc0000006` (ntdll), alerte « mémoire virtuelle insuffisante » | pression mémoire, fichier d'échange sur C: plein | aucun fichier final touché |
| 2026-12-06 12:15 | crash `0xC0000006` (VCRUNTIME140), premier lancement | coupure USB de F: (pages du memmap illisibles) | `.part` de C219 invalides, recalculés |
| 2026-12-06 13:19 | `ArrayMemoryError` (5,62 Mio dans `iradon`), `LANCEUR_FIN code=1` | mémoire / C: plein (124 Mo libres) | arrêt pendant C180 |
| 2026-12-06 ~17:12 et ~18:50 | arrêts silencieux des PID 5804 et 23224 | échecs d'écriture différée NTFS sur `.part`, réinitialisation USB | `.part` de C115 puis C224 supprimés par le générateur et recalculés |
| 2026-12-06 19:44 | crash `0xC0000006` (PID 24128) | coupure USB de F: | relance en parallèle à 20:31 (2 workers) |
| 2026-12-07 08:06 | veille moderne à la **fermeture du capot** (`Lid`), départ du disque 1,2 s après, crash worker 6520 `0xc0000006` / `0xC000026E` | coupure USB déclenchée par la veille | C268 à recalculer intégralement |
| 2026-12-07 10:09 | deux nouvelles déconnexions/reconnexions de F: | lien USB instable | relance différée, puis reprise vers 10:44 avec 1 worker (`--workers 1 --exclure C158`) |

Diagnostic de fond : 69 départs et 70 retours du disque F: (boîtier USB Realtek RTL9210B) en 7 jours, lien rétrogradé en USB 2.0/BOT, volume F:
« non intègre » (`Full Repair Needed`, bit dirty). Cause la plus probable : le lien USB / boîtier (≈ 75 %), pas le système de fichiers ni le SSD
(aucune erreur de média relevée). Mesures prises : action du capot sur « Ne rien faire », suspension sélective USB, LPM USB3, arrêt disque et veille désactivés.
Mémoire : RAM libre de l'ordre de 1 à 3 Go pendant le calcul ; C: régulièrement saturé (fichier d'échange de 19,9 Go sur C:).
Aucun des 28 fichiers vérifiés n'a été modifié par ces incidents (taille et mtime identiques au manifeste, voir § 7).

## 10. Limites et travaux restants

Limites scientifiques (audit § 4 et § 7) : N0 = 27 000 et μ_eau = 0,20 cm⁻¹ non calibrés ; faisceau parallèle 2D ; pas de filtre papillon,
de diffusé, de bruit électronique, de spectre polychromatique ni de modulation de dose ; plancher des comptes à 1 (biais si lambda ≪ 1) ;
biais de −log ; clip des lobes négatifs de la FBP rampe ; HU hors fenêtre perdus dès la Partie A.

Travaux restants avant de déclarer la Partie B close :

1. **Terminer la génération** des patients admissibles non terminés (voir § 7 ; estimation du temps restant dans `bilan_patients_statut.md`).
   Au débit mesuré (≈ 727 coupes/h par worker), elle ne peut pas être finie le 2026-12-07 à 22:00 UTC : la livraison du jour porte sur l'état partiel, daté.
2. **Validation intégrale finale** : `construire_livrables.py --complet` (SHA-256, NaN/Inf, [0, 1] sur tous les `.npy` finaux), une fois la génération arrêtée.
3. **Sauvegarde externe** des `.npy` finaux sur un support distinct de F:, puis contrôle des SHA-256 contre le manifeste et `validation_integrale.csv`.
4. **chkdsk** : `chkdsk F: /scan` en administrateur, générateur arrêté, résultats présentés à l'utilisateur avant tout `/f`.
5. **Décision C158** (§ 8), puis éventuelle génération de C158 selon la règle retenue.
6. **Statistiques finales** : relancer `--statistiques` pour couvrir validation et test.
7. **Interface** de visualisation des paires : non commencée (hors périmètre de ces livrables).

**[À METTRE À JOUR]** Conclusion : à la date du relevé automatique du § 7, la génération est en cours ; les paires disponibles sont celles des patients « terminés » listés dans `index_patients_coupes.csv`.
