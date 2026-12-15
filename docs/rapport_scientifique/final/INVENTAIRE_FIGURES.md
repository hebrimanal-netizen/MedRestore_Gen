# Inventaire des figures — MedRestore Gen, rapport illustré

Date : 15 décembre 2026.
Document source, non modifié : `F:/MedRestore_Gen/docs/rapport_pfe/Rapport_PFE_MedRestore_Gen.docx`.
Document illustré : `F:/MedRestore_Gen/docs/rapport_scientifique/final/MedRestore_Gen_Rapport_Illustre.docx`.

Statuts :

- **disponible** : image déjà produite par le projet, reprise sans nouvelle mesure.
- **généré** : schéma, relevé ou graphique construit pour ce rapport à partir du code ou d'un fichier réel.
- **indisponible** : résultat absent. La planche le dit explicitement. Aucune courbe, capture Colab ou restauration n'a été inventée.

Nombre de figures : 51.

- disponible : 15
- généré : 27
- indisponible : 9

Intégration Word : pas encore exécutée.

## Figure 1.1 — Architecture générale de MedRestore Gen

- Partie : Partie 1
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_1_1.png`
- Source : medrestore/donnees_partition.py, medrestore/generer_paires.py, src/partie_c/version_*/unet.py
- Note : Schéma de la chaîne réelle. Aucune restauration n'y est montrée.

## Figure 1.2 — Bloc résiduel et injection du temps, tels que codés

- Partie : Partie 1
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_1_2.png`
- Source : src/partie_c/version_a/unet.py, classes EmbeddingTemporel et BlocResidual
- Note : Schéma fidèle au forward lu dans le code.

## Figure 1.3 — U-Net conditionnel réellement implémenté

- Partie : Partie 1
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_1_3.png`
- Source : src/partie_c/version_a/unet.py, classe UNetConditionnel
- Note : Graphe lu dans le forward. Formes de lot reprises du contrôle CPU décrit dans le rapport.

## Figure 1.4 — Attention spatiale au goulot uniquement

- Partie : Partie 1
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_1_4.png`
- Source : src/partie_c/version_a/unet.py, classe AttentionSpatiale
- Note : Instanciation du 15 décembre 2026 : 1 module AttentionSpatiale.

## Figure 1.5 — Les trois formulations sur le même U-Net

- Partie : Partie 1
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_1_5.png`
- Source : src/partie_c/version_a/diffusion.py, version_b/diffusion.py, version_c/diffusion.py et losses.py
- Note : Schéma de formulation, sans score de test.

## Figure 2.1 — Extrait du catalogue et des séries retenues

- Partie : Partie 2
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_2_1.png`
- Source : F:\MedRestore_Gen\data\raw\catalogue_series.csv
- Note : Décompte relu : 698 séries, 99 selectionnee=oui, 99 thorax pleine dose.

## Figure 2.2 — Récupération TCIA et clôture du journal

- Partie : Partie 2
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_2_2.png`
- Source : F:/MedRestore_Gen/outputs/logs/journal.txt
- Note : Lignes du 1er et du 2 décembre 2026 relues dans le journal.

## Figure 2.3 — Arborescence DICOM d'un patient à plat et d'un patient en sous-dossier

- Partie : Partie 2
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_2_3.png`
- Source : F:/MedRestore_Gen/data/raw/C219 et data/raw/C295
- Note : C219 : 345 fichiers. C295/dicom : 304 fichiers. Total DICOM du rapport de vérification : 32073.

## Figure 2.4 — Sidecar de métadonnées, exemple C219

- Partie : Partie 2
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_2_4.png`
- Source : F:/MedRestore_Gen/data/processed/C219.meta.json
- Note : Champs relus dans le sidecar. URL non reproduite.

## Figure 2.5 — Contrôle de la conversion HU sur une coupe

- Partie : Partie 2
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_2_5.png`
- Source : F:/MedRestore_Gen/data/processed/C219.meta.json
- Note : Pente 1, intercept −1024, écart pydicom 0, lus dans le sidecar.

## Figure 2.6 — Effet visuel de la fenêtre [−1000, 1000] UH

- Partie : Partie 2
- Type : graphique
- Statut : généré
- Fichier : `figures/fig_2_6.png`
- Source : outputs/figures/C219_histogramme_hu.png et data/processed/C219.npy
- Note : Histogramme existant et coupe NPY réelle. Fenêtre de projet, pas un windowing radiologique interactif.

## Figure 2.7 — Échelle normalisée [0, 1]

- Partie : Partie 2
- Type : graphique
- Statut : généré
- Fichier : `figures/fig_2_7.png`
- Source : F:\MedRestore_Gen\data\processed\C219.npy
- Note : C219 relu voxel à voxel : min 0.00000000, max 1.00000000, forme (344, 256, 256).

## Figure 2.8 — Avant et après le passage 512 vers 256, figure de contrôle qualité

- Partie : Partie 2
- Type : illustration
- Statut : généré
- Fichier : `figures/fig_2_8.png`
- Source : outputs/figures/C219_avant_apres.png et data/processed/C219.npy
- Note : Planche existante plus zoom du 256 stocké, index 172, fenêtre [136:208, 58:130].

## Figure 2.9 — Volume NPY et contrôle d'en-tête

- Partie : Partie 2
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_2_9.png`
- Source : F:/MedRestore_Gen/data/processed/C219.npy
- Note : En-tête : dtype <f4, shape (344, 256, 256).

## Figure 2.10 — Planche de cohorte des volumes normalisés

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_10.png`
- Source : F:/MedRestore_Gen/outputs/figures/cohorte_volumes_normalises.png
- Note : Planche de contrôle de la partie A, reprise telle quelle. Aucun modèle.

## Figure 2.11 — Schéma de la partition par patient

- Partie : Partie 2
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_2_11.png`
- Source : F:/MedRestore_Gen/data/splits/protocole.json
- Note : Effectifs lus dans protocole.json : 69 / 15 / 15, graine 42.

## Figure 2.12 — Chaîne Radon, Poisson, logarithme et FBP

- Partie : Partie 2
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_2_12.png`
- Source : F:/MedRestore_Gen/medrestore/generer_paires.py
- Note : Pipeline codé. N0 n'est pas une dose en mGy.

## Figure 2.13 — Coupes CLEAN, dose 25 % et dose 10 %

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_13.png`
- Source : F:\MedRestore_Gen\outputs\partie_b\figures\01_comparaison_doses.png
- Note : Planche existante. Simulation, pas une restauration.

## Figure 2.14 — Cartes de différence absolue entre la dose et la coupe nette

- Partie : Partie 2
- Type : graphique
- Statut : disponible
- Fichier : `figures/fig_2_14.png`
- Source : outputs/partie_b/figures/03_cartes_erreurs.png et analyse_visuelle/04_absolute_difference_maps.png
- Note : Deux planches existantes assemblées. Aucune nouvelle mesure.

## Figure 2.15 — Histogrammes d'intensités CLEAN et doses

- Partie : Partie 2
- Type : graphique
- Statut : disponible
- Fichier : `figures/fig_2_15.png`
- Source : F:\MedRestore_Gen\outputs\partie_b\figures\02_histogrammes_intensites.png
- Note : Histogrammes de la partie B, échelle normalisée du projet.

## Figure 2.16 — Distributions de PSNR et de SSIM de la simulation

- Partie : Partie 2
- Type : graphique
- Statut : disponible
- Fichier : `figures/fig_2_16.png`
- Source : outputs/partie_b/figures/04_distribution_psnr.png et 05_distribution_ssim.png
- Note : Planches existantes. Dose contre net.

## Figure 2.17 — Boîtes à moustaches du PSNR et de la SSIM de la simulation

- Partie : Partie 2
- Type : graphique
- Statut : disponible
- Fichier : `figures/fig_2_17.png`
- Source : outputs/partie_b/figures/06_boxplot_psnr.png et 07_boxplot_ssim.png
- Note : Planches existantes assemblées.

## Figure 2.18 — Planche de synthèse de la partie B

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_18.png`
- Source : F:\MedRestore_Gen\outputs\partie_b\figures\08_synthese_partie_b.png
- Note : Synthèse du bruit simulé. Aucun checkpoint.

## Figure 2.19 — Sinogrammes et reconstructions du prototype C219, index 172

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_19.png`
- Source : F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172
- Note : Six figures du prototype assemblées. Aucune nouvelle simulation.

## Figure 2.20 — Coupes d'air de C158 dans la fenêtre du projet

- Partie : Partie 2
- Type : illustration
- Statut : généré
- Fichier : `figures/fig_2_20.png`
- Source : F:\MedRestore_Gen\data\processed\C158.npy
- Note : Statistiques recalculées en lecture seule. 0: min 0.000000 max 0.000000 σ 0; 1: min 0.000000 max 0.000000 σ 0; 2: min 0.000000 max 0.000000 σ 0; 3: min 0.000000 max 0.000000 σ 0; 4: min 0.000000 max 0.000000 σ 0; 5: min 0.000000 max 0.001000 σ 1.89196e-05; 6: min 0.000000 max 0.023883 σ 0.000971127

## Figure 2.21 — Planche des dix coupes 512, 256 et remontée

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_21.png`
- Source : F:\MedRestore_Gen\outputs\comparaison_resolution\planche_comparative.png
- Note : Planche existante. Sept train, trois validation, aucun test.

## Figure 2.22 — Cartes d'erreur de résolution et histogramme groupé

- Partie : Partie 2
- Type : graphique
- Statut : disponible
- Fichier : `figures/fig_2_22.png`
- Source : F:\MedRestore_Gen\outputs\comparaison_resolution\carte_erreur.png
- Note : Carte existante. Erreur de résolution, pas de restauration.

## Figure 2.23 — Coupe à plus faible SSIM, C280, noyau B50f

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_23.png`
- Source : F:\MedRestore_Gen\outputs\comparaison_resolution\comparaison_07.png
- Note : Planche existante. SSIM 0,5358 sur la résolution, pas sur un modèle.

## Figure 2.24 — Coupe à plus forte SSIM, C180, noyau STANDARD

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_24.png`
- Source : F:\MedRestore_Gen\outputs\comparaison_resolution\comparaison_02.png
- Note : Planche existante. SSIM 0,9054 sur la résolution.

## Figure 2.25 — Sommets et trachée, C098

- Partie : Partie 2
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_2_25.png`
- Source : F:\MedRestore_Gen\outputs\comparaison_resolution\comparaison_05.png
- Note : Planche existante. Noyau CHST.

## Figure 3.1 — Environnement local sans CUDA

- Partie : Partie 3
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_3_1.png`
- Source : Interpréteur local et outputs/partie_c/audit_environnement.md
- Note : Python, torch, CUDA et disque F: mesurés le 15 décembre 2026. RAM du 11 décembre citée comme archive.

## Figure 3.2 — Checkpoint de fumée de la version A

- Partie : Partie 3
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_3_2.png`
- Source : F:\MedRestore_Gen\outputs\partie_c\version_a\checkpoints\meilleur.pt
- Note : Métadonnées relues. state_dict non affiché.

## Figure 3.3 — Courbe d'entraînement de la version A

- Partie : Partie 3
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_3_3.png`
- Source : Recherche du 15 décembre 2026 : pas de CSV d'historique A.
- Note : Courbe non dessinée, historique absent.

## Figure 3.4 — Préparation du noyau Kaggle

- Partie : Partie 3
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_3_4.png`
- Source : F:/MedRestore_Gen/outputs/cloud_preparation/kernel_kaggle/kernel-metadata.json
- Note : GPU vrai, TPU faux, machine NvidiaTeslaT4, jeu medrestore-va-train-val.

## Figure 3.5 — Session Colab : capture d'environnement à produire

- Partie : Partie 3
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_3_5.png`
- Source : notebooks/MedRestore_Version_A_Colab.ipynb, B et C. Sorties absentes.
- Note : Capture Colab non fabriquée.

## Figure 3.6 — Checkpoint d'entraînement de la version B

- Partie : Partie 3
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_3_6.png`
- Source : F:\MedRestore_Gen\outputs\cloud\version_b\checkpoints\meilleur.pt
- Note : Métadonnées relues dans meilleur.pt. state_dict non affiché.

## Figure 3.7 — Courbes d'entraînement de la version B

- Partie : Partie 3
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_3_7.png`
- Source : Fichiers attendus et absents sous outputs/cloud/version_b.
- Note : Courbe non inventée à partir du seul scalaire.

## Figure 3.8 — Choix de lambda sur la grille de validation

- Partie : Partie 3
- Type : graphique
- Statut : généré
- Fichier : `figures/fig_3_8.png`
- Source : F:\MedRestore_Gen\outputs\cloud\version_c\calibration_lambda\grille.csv
- Note : Seul λ = 0,01 a r < 1. Réseau non entraîné. Aucun score de test.

## Figure 3.9 — Courbes d'entraînement de la version C

- Partie : Partie 3
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_3_9.png`
- Source : outputs/cloud/version_c : pas de meilleur.pt, pas d'historique.
- Note : Entraînement C non vérifié. Courbe non tracée.

## Figure 3.10 — Journal de session qui aurait entraîné la version C

- Partie : Partie 3
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_3_10.png`
- Source : Dossier inspecté : outputs/cloud/version_c.
- Note : Journal absent. Aucune séance n'est inventée.

## Figure 4.1 — Rappel visuel de la ligne de base, avant réseau

- Partie : Partie 4
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_4_1.png`
- Source : outputs/partie_b/figures/01_comparaison_doses.png et 03_cartes_erreurs.png
- Note : Planches de simulation reprises. Aucun checkpoint appliqué.

## Figure 4.2 — Planche de fumée : nette, bruitée, restaurée

- Partie : Partie 4
- Type : illustration
- Statut : disponible
- Fichier : `figures/fig_4_2.png`
- Source : F:\MedRestore_Gen\outputs\partie_c\version_a\figures\fumee_clean_bruitee_restauree.png
- Note : Image insérée telle quelle. Le titre interne du PNG dit C001 ; smoke_test.json indique le lot C002.

## Figure 4.3 — Restauration version B : nette, bruitée, restaurée, carte d'erreur

- Partie : Partie 4
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_4_3.png`
- Source : Sortie prévue absente : outputs/cloud/version_b/evaluation_test.
- Note : Restauration B non produite.

## Figure 4.4 — Zooms des structures fines après restauration

- Partie : Partie 4
- Type : illustration
- Statut : généré
- Fichier : `figures/fig_4_4.png`
- Source : outputs/comparaison_resolution/comparaison_02.png, comparaison_05.png, comparaison_07.png
- Note : Volet résolution repris. Volet restauration absent : aucun x̂ simulé.

## Figure 4.5 — Identité y contre restauration

- Partie : Partie 4
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_4_5.png`
- Source : Protocole : src/partie_c/version_b/evaluer.py. Résultats absents.
- Note : Comparaison non mesurée. Aucune barre inventée.

## Figure 4.6 — Métriques de contours sur un modèle entraîné

- Partie : Partie 4
- Type : relevé
- Statut : généré
- Fichier : `figures/fig_4_6.png`
- Source : F:\MedRestore_Gen\outputs\cloud\version_c\logs\tests_corrections_cpu.json
- Note : d_officiel null. erreur_contours CPU = 0,9372093081474304, contrôle de fonction.

## Figure 4.7 — Temps d'inférence

- Partie : Partie 4
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_4_7.png`
- Source : src/partie_c/version_c/metrics.py. Aucun JSON de temps.
- Note : Temps non mesuré.

## Figure 5.1 — Échelle du résidu devant le bruit de diffusion

- Partie : Partie 5
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_5_1.png`
- Source : outputs/partie_b/rapport_metriques.json et diffusion.py
- Note : RMSE dose 25 % = 0.07600237, dose 10 % = 0.10947494. Calendrier calculé, pas appris.

## Figure 5.2 — Lecture conjointe demandée : nombre et zoom

- Partie : Partie 5
- Type : placeholder
- Statut : indisponible
- Fichier : `figures/fig_5_2.png`
- Source : Volet modèle absent. Lecture de résolution : rapport_comparaison.md.
- Note : Lecture conjointe impossible sans restauration de test.

## Figure 6.1 — Feuille de route jusqu'à une comparaison publiable

- Partie : Partie 6
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_6_1.png`
- Source : Rapport, partie 6, et AUDIT_COMPLET_MEDRESTORE_GEN.md, sections 11.1 à 11.6
- Note : Seuls le code et la présence du checkpoint B sont marqués. Le reste est à faire.

## Figure 7.1 — Synthèse visuelle de l'état du projet

- Partie : Partie 7
- Type : schéma
- Statut : généré
- Fichier : `figures/fig_7_1.png`
- Source : Tableau 7.1 du rapport et audit du 15 décembre 2026
- Note : Les couleurs suivent le tableau 7.1, pas un avancement souhaité.
