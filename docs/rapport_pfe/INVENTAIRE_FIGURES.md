# Inventaire des figures — MedRestore Gen

Date du rapport : 15 décembre 2026.
Document : `F:/MedRestore_Gen/docs/rapport_pfe/Rapport_PFE_MedRestore_Gen.docx`.

Tous les cadres du Word sont vides. Aucune image n'a été inventée.
La colonne source donne le chemin connu lorsqu'un fichier du dépôt peut être inséré, ou indique qu'il faut dessiner le schéma à partir du code.

Nombre de figures : 51.
Nombre de tableaux : 25.
Nombre d'équations numérotées : 21.

## Figures

### Figure 1.1 — Architecture générale de MedRestore Gen

- Partie : Partie 1
- Titre : Architecture générale de MedRestore Gen
- Description de ce qu'il faut insérer : Schéma en cinq blocs horizontaux : (1) DICOM TCIA 512×512 pleine dose thorax ; (2) HU, fenêtre [−1000, 1000], normalisation, bilinéaire vers 256, NPY float32, split patient graine 42 ; (3) Radon 360 angles, Poisson N0 = 6750 et 2700, log plancher 1, FBP rampe, clip [0, 1], stocks complet et échantillon ; (4) patchs 128×128, U-Net 2 canaux vers 1 canal, diffusion A ou résiduelle B/C ; (5) checkpoint choisi sur validation, test scellé non ouvert. Flèches uniquement dans ce sens. Indiquer C158 hors des paires.
- Légende provisoire : Chaîne réelle du dépôt au 15 décembre 2026. La faible dose est simulée. Le test n'alimente pas l'apprentissage.
- Source : À dessiner d'après medrestore/donnees_partition.py, medrestore/generer_paires.py, src/partie_c/version_*/dataset.py. Aucun schéma général n'est déjà enregistré dans outputs/.

### Figure 1.2 — Bloc résiduel et injection du temps, tels que codés

- Partie : Partie 1
- Titre : Bloc résiduel et injection du temps, tels que codés
- Description de ce qu'il faut insérer : Boîte BlocResidual : GroupNorm, SiLU, Conv 3×3, addition du vecteur temps projeté, GroupNorm, SiLU, Conv 3×3, somme avec le raccourci Identity ou Conv 1×1. À côté, EmbeddingTemporel : sinus et cosinus de dimension 128, puis MLP vers 512.
- Légende provisoire : Schéma fidèle à BlocResidual et EmbeddingTemporel. Initialisation Kaiming normale sur les convolutions (non-linéarité relu dans l'appel d'init) et Xavier uniforme sur les linéaires. Aucun poids préentraîné n'est chargé.
- Source : src/partie_c/version_a/unet.py, lignes des classes EmbeddingTemporel et BlocResidual. Les fichiers model.py de B et de C recopient les mêmes classes.

### Figure 1.3 — U-Net conditionnel réellement implémenté

- Partie : Partie 1
- Titre : U-Net conditionnel réellement implémenté
- Description de ce qu'il faut insérer : Diagramme encodeur-décodeur avec les formes mesurées au contrôle CPU, lot 2 : entrée concat (2, 2, 128, 128) ; conv d'entrée (2, 32, 128, 128) ; deux résiduels 32 ; down (2, 32, 64, 64) ; deux résiduels 64 ; down (2, 64, 32, 32) ; deux résiduels 128 ; down (2, 128, 16, 16) ; deux résiduels 128 ; goulot résiduel, attention, résiduel, toujours (2, 128, 16, 16). Décodeur : deux résiduels 128 à 16 avec sauts ; nearest ×2 et conv vers (2, 128, 32, 32) ; deux résiduels 128 ; nearest ×2 et conv vers (2, 128, 64, 64) ; deux résiduels 64 ; nearest ×2 et conv vers (2, 64, 128, 128) ; deux résiduels 32 ; GroupNorm, SiLU, conv vers (2, 1, 128, 128). Flèches de saut depuis chaque bloc résiduel d'encodeur, dans l'ordre inverse, concaténées avant le bloc décodeur correspondant.
- Légende provisoire : Formes obtenues le 15 décembre 2026 par un passage avant sur tenseurs nuls, version A. B et C ont le même graphe de modules. Les sauts sont des concaténations de canaux, pas des additions.
- Source : Contrôle CPU décrit dans le texte, sources unet.py et model.py. Aucun fichier PNG de ce schéma n'existe encore.

### Figure 1.4 — Attention spatiale au goulot uniquement

- Partie : Partie 1
- Titre : Attention spatiale au goulot uniquement
- Description de ce qu'il faut insérer : Une seule boîte AttentionSpatiale branchée entre milieu1 et milieu2, à 128 canaux et 16×16. Montrer GroupNorm, conv 1×1 vers 3×128, reshape, softmax(QKᵀ/√128), projection 1×1, résidu. Indiquer explicitement qu'aucun autre niveau n'a d'attention.
- Légende provisoire : Emplacement lu dans le forward : après le premier bloc de goulot, avant le second. Activée parce que attention_au_goulot est true.
- Source : src/partie_c/version_a/unet.py, classe AttentionSpatiale. Contrôle CPU : le module attention émet (2, 128, 16, 16).

### Figure 1.5 — Les trois formulations sur le même U-Net

- Partie : Partie 1
- Titre : Les trois formulations sur le même U-Net
- Description de ce qu'il faut insérer : Trois colonnes. Colonne A : x₀ bruité en x_t, réseau εθ(x_t, y, t), reconstruction de x̂₀, perte MSE(ε). Colonne B : r₀ = x − y bruité en r_t, réseau εθ(r_t, y, t), r̂₀ clipé [−1, 1], x̂ = clip(y + r̂₀). Colonne C : identique à B, perte L_diff + 0,01 L_Sobel, et mention du clip suspendu pendant le seul backward. Un cartouche commun rappelle 5 908 321 paramètres et T = 1000.
- Légende provisoire : Schéma de formulation. Il ne contient pas de scores de test. λ = 0,01 est le choix de validation sur réseau non entraîné.
- Source : src/partie_c/version_a/diffusion.py, version_b/diffusion.py, version_c/diffusion.py et version_c/losses.py.

### Figure 2.1 — Extrait du catalogue et des séries retenues

- Partie : Partie 2
- Titre : Extrait du catalogue et des séries retenues
- Description de ce qu'il faut insérer : Capture du tableau catalogue montrant une ligne Full Dose Images CHEST selectionnee = oui, et le décompte 99 / 698. Ne pas inclure de clé d'API.
- Légende provisoire : Le catalogue liste 698 séries. Le projet n'apprend que sur 99 séries thorax pleine dose.
- Source : F:/MedRestore_Gen/data/raw/catalogue_series.csv

### Figure 2.2 — Récupération TCIA et clôture du journal

- Partie : Partie 2
- Titre : Récupération TCIA et clôture du journal
- Description de ce qu'il faut insérer : Capture du journal montrant le 2026-12-01T23:12:27Z « 698 séries, 99 thorax pleine dose » et le 2026-12-02T07:15:12Z « Validés 99/99 ».
- Légende provisoire : La récupération est close le 2 décembre 2026. LIDC n'a pas été téléchargé.
- Source : F:/MedRestore_Gen/outputs/logs/journal.txt et outputs/rapports/rapport_verification.json

### Figure 2.3 — Arborescence DICOM d'un patient à plat et d'un patient en sous-dossier

- Partie : Partie 2
- Titre : Arborescence DICOM d'un patient à plat et d'un patient en sous-dossier
- Description de ce qu'il faut insérer : Deux captures d'explorateur : data/raw/C219 avec des .dcm à la racine du patient, et data/raw/C295/dicom. Masquer tout secret.
- Légende provisoire : Les deux dispositions sont lues par le pipeline. Le compte total reste 32 073 fichiers.
- Source : F:/MedRestore_Gen/data/raw/C219 et F:/MedRestore_Gen/data/raw/C295/dicom

### Figure 2.4 — Sidecar de métadonnées, exemple C219

- Partie : Partie 2
- Titre : Sidecar de métadonnées, exemple C219
- Description de ce qu'il faut insérer : Capture des champs patient_id, partition, noyau B50f, lignes 512, pente 1, intercept −1024, sha256_npy, et d'une ligne d'index avec position_z_mm.
- Légende provisoire : Les métadonnées décrivent la recette. Elles ne sont pas une mesure de qualité diagnostique.
- Source : F:/MedRestore_Gen/data/processed/C219.meta.json et outputs/rapports/index_coupes.csv

### Figure 2.5 — Contrôle de la conversion HU sur une coupe

- Partie : Partie 2
- Titre : Contrôle de la conversion HU sur une coupe
- Description de ce qu'il faut insérer : Capture montrant RescaleSlope, RescaleIntercept et, si disponible, l'écart pydicom du sidecar. Exemple attendu : C219, pente 1, intercept −1024, écart 0.
- Légende provisoire : La formule est celle du fichier DICOM. Elle précède la fenêtre.
- Source : F:/MedRestore_Gen/data/processed/C219.meta.json

### Figure 2.6 — Effet visuel de la fenêtre [−1000, 1000] UH

- Partie : Partie 2
- Titre : Effet visuel de la fenêtre [−1000, 1000] UH
- Description de ce qu'il faut insérer : Insérer, pour un patient, l'histogramme HU avant fenêtre et l'image après fenêtre. Les figures de contrôle déjà produites sont les histogrammes outputs/figures/*_histogramme_hu.png.
- Légende provisoire : La fenêtre est un choix de projet, identique pour les 99 patients. Elle n'est pas un windowing radiologique interactif.
- Source : F:/MedRestore_Gen/outputs/figures, motif *_histogramme_hu.png (99 fichiers comptés par l'audit).

### Figure 2.7 — Échelle normalisée [0, 1]

- Partie : Partie 2
- Titre : Échelle normalisée [0, 1]
- Description de ce qu'il faut insérer : Capture d'une coupe NPY affichée avec vmin = 0 et vmax = 1, et de son minimum et maximum lus sur l'en-tête ou sur un volume contrôlé.
- Légende provisoire : Les quatre volumes relus voxel à voxel tiennent dans [0, 1]. Cela ne prouve pas le même contrôle sur les 99 volumes.
- Source : data/processed/*.npy. Exemple contrôlé : C219.npy, min 0, max 1.

### Figure 2.8 — Avant et après le passage 512 vers 256, figure de contrôle qualité

- Partie : Partie 2
- Titre : Avant et après le passage 512 vers 256, figure de contrôle qualité
- Description de ce qu'il faut insérer : Insérer une planche *_avant_apres.png déjà produite, par exemple pour C219, plus un zoom. L'étude dédiée du 15 décembre 2026 a ses propres planches dans outputs/comparaison_resolution.
- Légende provisoire : Le 256 stocké est le résultat du bilinéaire. Remonter ce 256 en 512 ne restitue pas le 512 de départ.
- Source : F:/MedRestore_Gen/outputs/figures, motif *_avant_apres.png (99 fichiers).

### Figure 2.9 — Volume NPY et contrôle d'en-tête

- Partie : Partie 2
- Titre : Volume NPY et contrôle d'en-tête
- Description de ce qu'il faut insérer : Capture d'un en-tête NPY : dtype <f4, shape (N, 256, 256). Exemple C219 : (344, 256, 256).
- Légende provisoire : L'en-tête certifie la forme et le type. Le contrôle voxel intégral de l'audit porte sur quatre volumes.
- Source : F:/MedRestore_Gen/data/processed

### Figure 2.10 — Planche de cohorte des volumes normalisés

- Partie : Partie 2
- Titre : Planche de cohorte des volumes normalisés
- Description de ce qu'il faut insérer : Insérer cohorte_volumes_normalises.png, affichage gris figé, une coupe par patient ou la planche telle qu'elle a été écrite.
- Légende provisoire : Contrôle visuel de la Partie A. Aucun modèle n'est appliqué.
- Source : F:/MedRestore_Gen/outputs/figures/cohorte_volumes_normalises.png

### Figure 2.11 — Schéma de la partition par patient

- Partie : Partie 2
- Titre : Schéma de la partition par patient
- Description de ce qu'il faut insérer : Trois boîtes disjointes 69 / 15 / 15, graine 42, date 2026-12-01T20:44:43Z. Une flèche secondaire montre C158 encore dans le train de la Partie A, puis hors des NPY de paires.
- Légende provisoire : Aucune coupe d'un patient de test n'entre dans l'apprentissage. Le manifeste d'entraînement cite le fichier test.txt comme métadonnée, sans y joindre les volumes de test.
- Source : F:/MedRestore_Gen/data/splits/protocole.json

### Figure 2.12 — Chaîne Radon, Poisson, logarithme et FBP

- Partie : Partie 2
- Titre : Chaîne Radon, Poisson, logarithme et FBP
- Description de ce qu'il faut insérer : Schéma : x normalisé → HU → μ_rel → intégrale f → sinogramme 360 angles → Poisson selon N0 → log avec plancher 1 → FBP rampe 256 → fenêtre et clip [0, 1] → y. Deux branches N0 = 6750 et N0 = 2700. Indiquer circle = False et la graine [42, id, index, dose].
- Légende provisoire : Pipeline de medrestore/generer_paires.py. N0 n'est pas une dose en mGy.
- Source : F:/MedRestore_Gen/medrestore/generer_paires.py, fonctions vers_integrale, theta_radon, simuler_poisson, reconstruire, simuler_coupe.

### Figure 2.13 — Coupes CLEAN, dose 25 % et dose 10 %

- Partie : Partie 2
- Titre : Coupes CLEAN, dose 25 % et dose 10 %
- Description de ce qu'il faut insérer : Insérer la planche 01_comparaison_doses.png : même coupe, trois niveaux, échelle grise [0, 1].
- Légende provisoire : La dose 10 % est plus bruitée que la dose 25 % sur les métriques de cohorte. L'image reste une simulation.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures/01_comparaison_doses.png

### Figure 2.14 — Cartes de différence absolue entre la dose et la coupe nette

- Partie : Partie 2
- Titre : Cartes de différence absolue entre la dose et la coupe nette
- Description de ce qu'il faut insérer : Insérer 03_cartes_erreurs.png et, si la planche d'analyse visuelle est retenue, 04_absolute_difference_maps.png.
- Légende provisoire : La carte montre le résidu de simulation |y − x|, avant tout réseau. Elle n'est pas une carte d'erreur de restauration.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures/03_cartes_erreurs.png

### Figure 2.15 — Histogrammes d'intensités CLEAN et doses

- Partie : Partie 2
- Titre : Histogrammes d'intensités CLEAN et doses
- Description de ce qu'il faut insérer : Insérer 02_histogrammes_intensites.png.
- Légende provisoire : Histogrammes de la partie B. Échelle normalisée du projet.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures/02_histogrammes_intensites.png

### Figure 2.16 — Distributions de PSNR et de SSIM de la simulation

- Partie : Partie 2
- Titre : Distributions de PSNR et de SSIM de la simulation
- Description de ce qu'il faut insérer : Insérer 04_distribution_psnr.png et 05_distribution_ssim.png.
- Légende provisoire : Distributions dose contre net, 17 411 coupes par dose. Ce ne sont pas des distributions de modèles.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures/04_distribution_psnr.png et 05_distribution_ssim.png

### Figure 2.17 — Boîtes à moustaches du PSNR et de la SSIM de la simulation

- Partie : Partie 2
- Titre : Boîtes à moustaches du PSNR et de la SSIM de la simulation
- Description de ce qu'il faut insérer : Insérer 06_boxplot_psnr.png et 07_boxplot_ssim.png.
- Légende provisoire : Même périmètre que le tableau 2.5.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures/06_boxplot_psnr.png et 07_boxplot_ssim.png

### Figure 2.18 — Planche de synthèse de la partie B

- Partie : Partie 2
- Titre : Planche de synthèse de la partie B
- Description de ce qu'il faut insérer : Insérer 08_synthese_partie_b.png.
- Légende provisoire : Synthèse visuelle du bruit simulé. Aucun checkpoint n'y est appliqué.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures/08_synthese_partie_b.png

### Figure 2.19 — Sinogrammes et reconstructions du prototype C219, index 172

- Partie : Partie 2
- Titre : Sinogrammes et reconstructions du prototype C219, index 172
- Description de ce qu'il faut insérer : Insérer une ou deux figures du dossier figures_analyse_bruit_20261208 ou du prototype : sinogramme sans bruit, sinogrammes bruités, FBP.
- Légende provisoire : Périmètre d'une coupe. Les PSNR 35,56, 25,31 et 21,77 dB de cette coupe ne remplacent pas les moyennes de cohorte.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures_analyse_bruit_20261208 et outputs/partie_b/prototype_C219_slice172

### Figure 2.20 — Coupes d'air de C158 dans la fenêtre du projet

- Partie : Partie 2
- Titre : Coupes d'air de C158 dans la fenêtre du projet
- Description de ce qu'il faut insérer : Afficher les coupes 0 à 6 de data/processed/C158.npy, avec min, max et écart-type. Les cinq premières sont uniformément nulles.
- Légende provisoire : C158 reste dans le split train de la Partie A et hors des paires. Le jeu d'apprentissage effectif compte 98 patients tant que ce statut demeure.
- Source : F:/MedRestore_Gen/data/processed/C158.npy et outputs/partie_b/paires/rapports/anomalie_C158.md

### Figure 2.21 — Planche des dix coupes 512, 256 et remontée

- Partie : Partie 2
- Titre : Planche des dix coupes 512, 256 et remontée
- Description de ce qu'il faut insérer : Insérer planche_comparative.png. Ordre C219, C180, C145, C002, C098, C246, C280, C001, C218, C295. Échelle grise [0, 1].
- Légende provisoire : Sept train, trois validation, aucun test. Le 256 affiché en plus proche voisin montre la grille de pixels.
- Source : F:/MedRestore_Gen/outputs/comparaison_resolution/planche_comparative.png

### Figure 2.22 — Cartes d'erreur de résolution et histogramme groupé

- Partie : Partie 2
- Titre : Cartes d'erreur de résolution et histogramme groupé
- Description de ce qu'il faut insérer : Insérer carte_erreur.png. Échelle commune bornée au percentile 99 groupé 0,1363. Histogramme en échelle logarithmique.
- Légende provisoire : L'histogramme est dominé par les petits écarts et a une queue jusqu'au plafond d'affichage. Les maxima réels vont de 0,33 à 0,83.
- Source : F:/MedRestore_Gen/outputs/comparaison_resolution/carte_erreur.png

### Figure 2.23 — Coupe à plus faible SSIM, C280, noyau B50f

- Partie : Partie 2
- Titre : Coupe à plus faible SSIM, C280, noyau B50f
- Description de ce qu'il faut insérer : Insérer comparaison_07.png : 512, 256 plus proche voisin, 256 remonté, carte, zoom. SSIM 0,5358, MAE 0,0379, PSNR 25,88 dB.
- Légende provisoire : Le zoom 512 sépare des branches fines. Le 256 les élargit. La carte est lumineuse dans presque tout le poumon.
- Source : F:/MedRestore_Gen/outputs/comparaison_resolution/comparaison_07.png

### Figure 2.24 — Coupe à plus forte SSIM, C180, noyau STANDARD

- Partie : Partie 2
- Titre : Coupe à plus forte SSIM, C180, noyau STANDARD
- Description de ce qu'il faut insérer : Insérer comparaison_02.png. SSIM 0,9054, MAE 0,0123, PSNR 32,69 dB. Zoom dans le poumon près du médiastin.
- Légende provisoire : Le dessin général est conservé. Les vaisseaux fins du zoom restent présents et moins nets.
- Source : F:/MedRestore_Gen/outputs/comparaison_resolution/comparaison_02.png

### Figure 2.25 — Sommets et trachée, C098

- Partie : Partie 2
- Titre : Sommets et trachée, C098
- Description de ce qu'il faut insérer : Insérer comparaison_05.png. SSIM 0,8828, MAE 0,0136, PSNR 31,87 dB, noyau CHST, pixel natif 0,775 mm.
- Légende provisoire : La trachée et la paroi restent lisibles. Le zoom du sommet montre des marquages ponctuels moins séparés à 256.
- Source : F:/MedRestore_Gen/outputs/comparaison_resolution/comparaison_05.png

### Figure 3.1 — Environnement local sans CUDA

- Partie : Partie 3
- Titre : Environnement local sans CUDA
- Description de ce qu'il faut insérer : Capture de python --version, torch.__version__, torch.cuda.is_available() et de l'espace libre sur F:. Ne pas photographier de secrets.
- Légende provisoire : Poste d'audit et de développement. Les poids B n'ont pas été optimisés ici.
- Source : AUDIT_COMPLET_MEDRESTORE_GEN.md, section 1.6, et outputs/partie_c/audit_environnement.md pour la RAM du 11 décembre.

### Figure 3.2 — Checkpoint de fumée de la version A

- Partie : Partie 3
- Titre : Checkpoint de fumée de la version A
- Description de ce qu'il faut insérer : Capture des clés du meilleur.pt local : epoque 0, pas_global 4, batch embarqué 1, precision_mixte false. Ne pas afficher les poids.
- Légende provisoire : Ce fichier porte le nom meilleur.pt et reste un artefact de fumée. Il ne doit pas être repris comme initialisation.
- Source : F:/MedRestore_Gen/outputs/partie_c/version_a/checkpoints/meilleur.pt

### Figure 3.3 — Courbe d'entraînement de la version A

- Partie : Partie 3
- Titre : Courbe d'entraînement de la version A
- Description de ce qu'il faut insérer : Emplacement réservé à une courbe d'époque. Aucun historique_validation.csv de la version A n'existe sur F:.
- Légende provisoire : L'absence de courbe est le résultat du contrôle de fichiers. Elle ne sera pas dessinée à partir des trois pas de fumée.
- Source : Recherche du 15 décembre 2026 : outputs/cloud/version_a absent, aucun CSV d'historique A.

### Figure 3.4 — Préparation du noyau Kaggle

- Partie : Partie 3
- Titre : Préparation du noyau Kaggle
- Description de ce qu'il faut insérer : Capture de kernel-metadata.json : GPU vrai, TPU faux, machine NvidiaTeslaT4, jeu medrestore-va-train-val. Masquer tout jeton.
- Légende provisoire : Il s'agit d'une demande de configuration. Elle n'atteste pas qu'une époque a été calculée sur Kaggle.
- Source : F:/MedRestore_Gen/outputs/cloud_preparation/kernel_kaggle/kernel-metadata.json

### Figure 3.5 — Session Colab : capture d'environnement à produire

- Partie : Partie 3
- Titre : Session Colab : capture d'environnement à produire
- Description de ce qu'il faut insérer : Lorsque une session aura tourné, insérer la capture GPU, la version de torch et le début du journal, sans jeton. Au 15 décembre 2026 les notebooks n'ont pas de sortie sauvée.
- Légende provisoire : Cadre réservé. Le checkpoint B prouve un CUDA 2.14.1, pas l'identité de la session Colab.
- Source : notebooks/MedRestore_Version_A_Colab.ipynb, MedRestore_Version_B_Colab.ipynb, MedRestore_Version_C_Colab.ipynb. Sorties d'exécution absentes.

### Figure 3.6 — Checkpoint d'entraînement de la version B

- Partie : Partie 3
- Titre : Checkpoint d'entraînement de la version B
- Description de ce qu'il faut insérer : Capture des métadonnées : époque 9, pas 64854, perte 0,003254693758066196, torch 2.14.1+cu130, SHA. Ne pas dérouler le state_dict.
- Légende provisoire : Poids présents, journal d'époques absent. La perte est une MSE sur ε, pas un PSNR.
- Source : F:/MedRestore_Gen/outputs/cloud/version_b/checkpoints/meilleur.pt

### Figure 3.7 — Courbes d'entraînement de la version B

- Partie : Partie 3
- Titre : Courbes d'entraînement de la version B
- Description de ce qu'il faut insérer : Emplacement réservé aux courbes de perte_toutes, et aux PSNR de suivi s'ils existent dans un CSV rapatrié. Ne pas tracer une courbe inventée à partir du seul scalaire 0,00325.
- Légende provisoire : Le CSV qui justifierait le choix du checkpoint est la pièce manquante de l'évaluateur.
- Source : Fichiers attendus et absents : outputs/cloud/version_b/historique_validation.csv et historique_train.csv.

### Figure 3.8 — Choix de lambda sur la grille de validation

- Partie : Partie 3
- Titre : Choix de lambda sur la grille de validation
- Description de ce qu'il faut insérer : Insérer un graphique de r(λ) avec le seuil 1 et le seul point admissible λ = 0,01. Les quatre lignes sont dans grille.csv.
- Légende provisoire : Réseau non entraîné. Le critère a été écrit avant les mesures. Le test n'a pas servi.
- Source : F:/MedRestore_Gen/outputs/cloud/version_c/calibration_lambda/grille.csv et justification.md

### Figure 3.9 — Courbes d'entraînement de la version C

- Partie : Partie 3
- Titre : Courbes d'entraînement de la version C
- Description de ce qu'il faut insérer : Emplacement réservé. Ne pas tracer les nombres de l'encadré précédent. Ils ne sont pas sur F:.
- Légende provisoire : Tant que meilleur.pt et les CSV ne sont pas rapatriés avec leur SHA, la version C entraînée est absente de ce disque.
- Source : Recherche du 15 décembre 2026 dans outputs/cloud/version_c : pas de meilleur.pt, pas d'historique.

### Figure 3.10 — Journal de session qui aurait entraîné la version C

- Partie : Partie 3
- Titre : Journal de session qui aurait entraîné la version C
- Description de ce qu'il faut insérer : Emplacement réservé à un journal Colab ou Drive daté, avec le pas global, l'époque et les trois composantes de perte. Aucune copie locale de ce journal n'a été trouvée.
- Légende provisoire : Sans ce journal, l'annonce reste non vérifiable.
- Source : Dossier inspecté : F:/MedRestore_Gen/outputs/cloud/version_c. Aucun export Drive local supplémentaire identifié.

### Figure 4.1 — Rappel visuel de la ligne de base, avant réseau

- Partie : Partie 4
- Titre : Rappel visuel de la ligne de base, avant réseau
- Description de ce qu'il faut insérer : Renvoyer aux planches 01 à 08 de outputs/partie_b/figures. Dans le mémoire imprimé, répéter ici la comparaison CLEAN / dose 25 / dose 10 et une carte |y − x|.
- Légende provisoire : Témoin y. Les PSNR 23,28 dB et 19,93 dB sont des moyennes de cohorte, pas des scores de modèle.
- Source : F:/MedRestore_Gen/outputs/partie_b/figures et rapport_metriques.json

### Figure 4.2 — Planche de fumée : nette, bruitée, restaurée

- Partie : Partie 4
- Titre : Planche de fumée : nette, bruitée, restaurée
- Description de ce qu'il faut insérer : Insérer fumee_clean_bruitee_restauree.png telle quelle, avec la mention époque 0 et les PSNR du smoke_test.json.
- Légende provisoire : Réseau presque non entraîné, CPU, une coupe de travail 128 × 128. Patient du lot : C002, indice 0, groupe complet.
- Source : F:/MedRestore_Gen/outputs/partie_c/version_a/figures/fumee_clean_bruitee_restauree.png

### Figure 4.3 — Restauration version B : nette, bruitée, restaurée, carte d'erreur

- Partie : Partie 4
- Titre : Restauration version B : nette, bruitée, restaurée, carte d'erreur
- Description de ce qu'il faut insérer : Quadruplet à produire par evaluer.py après coup : x, y, x̂, |x̂ − x|, pour la coupe médiane de chaque patient de test, deux doses, patch central 128, DDIM 50. Ne pas coller la fumée de A à la place.
- Légende provisoire : Cadre vide parce que evaluation_test n'existe pas. Le checkpoint B est présent et n'a pas été échantillonné pour ce rapport.
- Source : Sortie prévue : F:/MedRestore_Gen/outputs/cloud/version_b/evaluation_test. Dossier absent.

### Figure 4.4 — Zooms des structures fines après restauration

- Partie : Partie 4
- Titre : Zooms des structures fines après restauration
- Description de ce qu'il faut insérer : Même patients que l'étude de résolution, C180, C098 et C280, si l'évaluateur les atteint, plus un patient de test. Montrer le 256 net, le y simulé et le x̂. Aujourd'hui seul le volet résolution existe.
- Légende provisoire : Le zoom de résolution montre ce que le 256 a déjà perdu. Un zoom de restauration devra être lu contre cette limite.
- Source : Figures de résolution : outputs/comparaison_resolution/comparaison_02.png, comparaison_05.png, comparaison_07.png. Volet restauration : absent.

### Figure 4.5 — Tableau graphique réservé : identité y contre restauration

- Partie : Partie 4
- Titre : Tableau graphique réservé : identité y contre restauration
- Description de ce qu'il faut insérer : Barres ou boîtes, deux doses, trois colonnes quand elles existeront : y, version A entraînée, version B. Laisser la colonne C vide tant que ses poids ne sont pas vérifiés. Ne pas y placer 24,03 ni 18,98.
- Légende provisoire : Le témoin y sur les mêmes patchs est indispensable. La ligne de base 256 × 256 du test n'est pas ce témoin.
- Source : Aucun CSV metriques_test. Protocole : src/partie_c/version_b/evaluer.py.

### Figure 4.6 — Métriques de contours sur un modèle entraîné

- Partie : Partie 4
- Titre : Métriques de contours sur un modèle entraîné
- Description de ce qu'il faut insérer : Carte |S(x̂) − S(x)| et, si d est un jour fixé et justifié, le taux de faux contours. Aujourd'hui, montrer seulement que d_officiel est null.
- Légende provisoire : Le test CPU 0,937 est un contrôle de fonction, pas une erreur de cohorte.
- Source : src/partie_c/version_c/metrics.py et outputs/cloud/version_c/logs/tests_corrections_cpu.json

### Figure 4.7 — Temps d'inférence

- Partie : Partie 4
- Titre : Temps d'inférence
- Description de ce qu'il faut insérer : Histogramme des secondes par coupe, GPU nommé, DDIM 50, patch 128, deux doses. Case vide.
- Légende provisoire : La fonction mesurer_temps_inference existe. Elle n'a pas été appliquée au checkpoint B.
- Source : src/partie_c/version_c/metrics.py, fonction mesurer_temps_inference. Aucun JSON de temps de test.

### Figure 5.1 — Échelle du résidu devant le bruit de diffusion

- Partie : Partie 5
- Titre : Échelle du résidu devant le bruit de diffusion
- Description de ce qu'il faut insérer : Schéma : barre [0, 1] pour x, barre d'amplitude typique 0,08 à 0,11 pour |r0|, et bruit ε d'écart-type 1. Montrer que le calendrier est partagé. Aucun score de test sur la figure.
- Légende provisoire : Hypothèse de formulation issue de l'audit, section 6.3. Elle demande l'expérience : à perte ε égale, comparer le PSNR de x̂ et le PSNR de y.
- Source : Échelles : rapport_metriques.json pour les RMSE de dose ; diffusion.py pour le calendrier ; checkpoint B pour la perte ε.

### Figure 5.2 — Lecture conjointe demandée : nombre et zoom

- Partie : Partie 5
- Titre : Lecture conjointe demandée : nombre et zoom
- Description de ce qu'il faut insérer : Pour une future planche de test : PSNR et SSIM du patch, et un zoom 64 × 64 sur un vaisseau ou une bronche, avec x, y et x̂. Case vide.
- Légende provisoire : La SSIM de C180 rappelle qu'un score élevé n'empêche pas un détail adouci. La figure de restauration n'existe pas encore.
- Source : Modèle de lecture : rapport_comparaison.md, section sur C180 et C280. Volet modèle : absent.

### Figure 6.1 — Feuille de route jusqu'à une comparaison publiable

- Partie : Partie 6
- Titre : Feuille de route jusqu'à une comparaison publiable
- Description de ce qu'il faut insérer : Frise : CSV de B, perte de validation recalculée si besoin, évaluation test de B contre y, décision C158, puis seulement A et C sur le même protocole, recalibration de λ sur validation.
- Légende provisoire : Ordre recommandé le 15 décembre 2026. Aucune case n'est cochée comme faite au-delà du code et du checkpoint B.
- Source : AUDIT_COMPLET_MEDRESTORE_GEN.md, sections 11.1 à 11.6.

### Figure 7.1 — Synthèse visuelle de l'état du projet

- Partie : Partie 7
- Titre : Synthèse visuelle de l'état du projet
- Description de ce qu'il faut insérer : Tableau ou frise à insérer en soutenance : cases vertes pour les données et la ligne de base, case orange pour le checkpoint B sans courbe, cases vides pour les scores de test et pour C entraînée.
- Légende provisoire : État au 15 décembre 2026. Les couleurs devront suivre le tableau 7.1, pas un souhait d'avancement.
- Source : Le présent rapport, partie 7, et AUDIT_COMPLET_MEDRESTORE_GEN.md, section 12.

## Tableaux

- Tableau 0.1. Légende des statuts utilisés dans le rapport
- Tableau 0.2. Abréviations et symboles employés
- Tableau 1.1. Rôle des dossiers principaux, relu dans l'audit du 15 décembre 2026
- Tableau 1.2. Hyperparamètres d'architecture communs aux YAML A, B et C
- Tableau 1.3. Formes observées au passage avant CPU, lot 2, entrée 128 × 128, tenseurs nuls
- Tableau 1.4. Différences mathématiques A, B et C, lues dans le code
- Tableau 2.1. Motifs du catalogue complet, toutes séries, pas seulement les retenues
- Tableau 2.2. Effectifs de la partition patient
- Tableau 2.3. Opérations de prétraitement et statut au 15 décembre 2026
- Tableau 2.4. Stocks de paires, formes relues par l'audit
- Tableau 2.5. Ligne de base cohorte, dose simulée contre coupe nette, n = 17 411 par dose
- Tableau 2.6. Même ligne de base par split, toujours dose contre net
- Tableau 2.7. Prototype d'une coupe, C219 index 172, à ne pas confondre avec la cohorte
- Tableau 2.8. Dix coupes de la comparaison 512 contre 256, valeurs du rapport et du CSV
- Tableau 2.9. Résumé vérifié de la comparaison 512 contre 256, dix coupes
- Tableau 3.1. Ce que chaque environnement a réellement laissé sur F: au 15 décembre 2026
- Tableau 3.2. Checkpoints locaux de la version A, fumée d'époque 0
- Tableau 3.3. Métadonnées vérifiées de meilleur.pt, version B
- Tableau 3.4. Grille de λ sur réseau non entraîné, validation, patient C001, 8 patchs
- Tableau 3.5. Chronologie vérifiée par les horodatages du dépôt
- Tableau 4.1. Ce qui reste à mesurer avant de publier un score de restauration
- Tableau 6.1. Limites actives au 15 décembre 2026
- Tableau 6.2. Améliorations réalistes, dans l'ordre utile
- Tableau 7.1. Tableau d'avancement à la date du rapport
- Tableau A.1. SHA-256 relus, à conserver lors des prochains transferts

## Équations

- (1.1) e(t) = MLP( sin(t · ω), cos(t · ω) )    avec    dim(e) = 512
- (1.2) h₁ = Conv₃(SiLU(GN(x))) + Linear(SiLU(e))    ;    sortie = Conv₃(SiLU(GN(h₁))) + Raccourci(x)
- (1.3) Attention(x) = x + Conv₁( softmax(Q Kᵀ / √C) V )
- (1.4) β_t = linspace(10⁻⁴, 0,02, T = 1000)    ;    α_t = 1 − β_t    ;    ᾱ_t = ∏ α_s
- (1.5) x_t = √(ᾱ_t) · x₀ + √(1 − ᾱ_t) · ε
- (1.6) L_A = MSE( εθ(x_t, y, t), ε )
- (1.7) x̂₀ = clip_[0,1]( (x_t − √(1 − ᾱ_t) εθ) / √(ᾱ_t) )
- (1.8) r₀ = x − y
- (1.9) r_t = √(ᾱ_t) · r₀ + √(1 − ᾱ_t) · ε
- (1.10) L_B = MSE( εθ(r_t, y, t), ε )
- (1.11) r̂₀ = clip_[−1, 1]( (r_t − √(1 − ᾱ_t) εθ) / √(ᾱ_t) )    ;    x̂ = clip_[0, 1](y + r̂₀)
- (1.12) L_C = L_diff + λ · L_contour    ;    L_contour = moyenne | S(x̂) − S(x) |
- (2.1) HU = valeur_stockée × RescaleSlope + RescaleIntercept
- (2.2) HU_w = clip(HU, −1000, 1000)
- (2.3) x = (HU_w + 1000) / 2000
- (2.4) HU = 2000 x − 1000
- (2.5) μ_rel = max(HU / 1000 + 1, 0)
- (2.6) f = μ_rel × 0,20 cm⁻¹ × Δ_cm
- (2.7) p = Radon(f, θ)    ,    θ_k = k × 0,5°, k = 0 … 359
- (2.8) λ = N₀ exp(−p)    ;    comptes ∼ Poisson(λ)    ;    p̃ = −ln( max(comptes, 1) / N₀ )
- (4.1) MSE = moyenne (a − b)²    ;    RMSE = √MSE    ;    PSNR = 10 log10(1 / MSE)
