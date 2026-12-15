# -*- coding: utf-8 -*-
"""Partie 3 — environnements et expériences, sans fusion des provenances."""


def rediger_partie_3(r) -> None:
    r.h(1, "Partie 3 — Expérimentations et implémentation")

    r.h(2, "3.1 Règle de provenance")
    r.p(
        "Trois lieux existent dans le dépôt : la machine locale Windows, une préparation Kaggle, et des notebooks Colab. Un poids n'est attribué à un lieu que si un fichier le dit. Le checkpoint de fumée de la version A embarque batch 1 et precision_mixte false : c'est le YAML local, pas le YAML Colab. Le checkpoint B embarque torch 2.14.1+cu130 et une clé cuda_rng : il a été enregistré sur une machine CUDA, qui n'est pas le PyTorch CPU local 2.13.0+cpu. Le nom de cette carte n'est pas dans le fichier. Les notebooks Colab n'ont aucune sortie d'exécution enregistrée. Leur exigence d'une T4 n'est donc pas la preuve que la T4 a produit le checkpoint. Aucun journal Kaggle de fin d'entraînement n'a été trouvé sous outputs. Les trois récits restent séparés."
    )
    r.table(
        "3.1",
        "Ce que chaque environnement a réellement laissé sur F: au 15 décembre 2026",
        ["Lieu", "Preuve sur le disque", "Entraînement complet"],
        [
            ["Local CPU", "Fumée A, tests CPU B et C, calibration λ, étude 512", "Aucun"],
            ["CUDA non nommé", "meilleur.pt de B, torch 2.14.1+cu130", "9 époques dans le meilleur fichier"],
            ["Colab, notebooks", "ipynb sans execution_count", "Aucune sortie sauvée"],
            ["Kaggle, préparation", "kernel-metadata.json, T4 demandée", "Aucun log de run rapatrié"],
        ],
    )

    r.h(2, "3.2 Expérience locale")
    r.h(3, "3.2.1 Machine et bibliothèques")
    r.p(
        "Le contrôle d'environnement de l'audit, le 15 décembre 2026, a mesuré Windows 10.0.22631, Python 3.11.9, PyTorch 2.13.0+cpu, torch.cuda.is_available() faux, torch.version.cuda vide, NumPy 2.4.6, pydicom 3.0.2, scikit-image 0.26.0, SciPy 1.17.1, PyYAML 6.0.3, Pillow 12.3.0 et Matplotlib 3.11.2. requirements.txt ne fixe que NumPy, pydicom, Pillow et Matplotlib. PyTorch n'y figure pas. requirements-cloud.txt l'exclut aussi : il s'installe à part, comme l'écrit docs/CLOUD_GPU_SETUP.md. Le 11 décembre 2026, outputs/partie_c/audit_environnement.md indiquait environ 15,65 Gio de RAM et 39,64 Gio libres. La RAM n'a pas été remesurée le 15 décembre. Le disque F: ce jour-là totalisait 255 387 680 768 octets, dont 22 412 181 504 octets libres, soit environ 20,87 Gio. nvidia-smi n'a pas été relancé pendant l'audit ; l'indicateur utilisé est l'absence de CUDA dans cet interpréteur."
    )
    r.fig(
        "3.1",
        "Environnement local sans CUDA",
        "Capture de python --version, torch.__version__, torch.cuda.is_available() et de l'espace libre sur F:. Ne pas photographier de secrets.",
        "Poste d'audit et de développement. Les poids B n'ont pas été optimisés ici.",
        "AUDIT_COMPLET_MEDRESTORE_GEN.md, section 1.6, et outputs/partie_c/audit_environnement.md pour la RAM du 11 décembre.",
        "Partie 3",
    )
    r.p(
        "Le document CLOUD_GPU_SETUP.md décrit un poste sans GPU NVIDIA et interdit de reprendre les checkpoints de fumée de A. Il ne connaît pas le checkpoint B du 15 décembre, qui lui est postérieur. Lancer l'entraînement complet de A sur ce CPU est explicitement déconseillé par ce document. Le script scripts/cloud/lancer_version_a.sh s'arrête sans CUDA et ne bascule pas sur le CPU."
    )

    r.h(3, "3.2.2 Fumée de la version A, 11 décembre 2026")
    r.p(
        "Le YAML local configs/version_a.yaml fixe graine 42, appareil auto, batch 1, workers 0, 20 époques, patience 8, AdamW, taux 10⁻⁴, weight decay 0,01, clip de gradient 1,0, précision mixte false, T = 1000, bêta de 10⁻⁴ à 0,02, patch 128, dossier outputs/partie_c/version_a. L'entraînement complet exige le drapeau --entrainement-complet. Le fichier smoke_test.json, écrit le 11 décembre 2026 à 23:39, porte entrainement_complet false, appareil cpu, cuda false."
    )
    r.p(
        "Le chargeur de cette fumée a vu 17 411 coupes indexées, 14 411 en train, 1 500 en validation, 68 patients train, 15 validation, 15 test non chargés. Le lot exemple est le patient C002, indice 0, groupe complet, forme (1, 128, 128). Les trois pertes de pas sont 1,621748685836792, 1,415692925453186 et 1,2650136947631836. Les pertes de validation de cette fumée sont 1,1862579584121704 en dose 25, 1,1991620063781738 en dose 10 et 1,1927099823951721 toutes doses. Un DDPM court de 8 pas a donné PSNR 7,2022435026104334, SSIM 0,005751150067186689, RMSE 0,4364030957221985, en 2,86133990000053 s. Un DDIM de 4 pas sur un calendrier T = 1000 a donné PSNR 7,558416916051305, SSIM 0,00366514092647624, RMSE 0,41886991262435913, en 1,5567990999988979 s. Ces durées et ces scores décrivent un réseau de fumée sur une image 128 × 128. Ils ne sont pas une performance de débruitage."
    )
    r.table(
        "3.2",
        "Checkpoints locaux de la version A, fumée d'époque 0",
        ["Fichier", "Époque", "Pas", "meilleure_perte", "SHA-256"],
        [
            ["meilleur.pt", "0", "4", "0,2650136947631836", "CD6A1FE2…BED7CB32"],
            ["dernier.pt", "0", "3", "1,2650136947631836", "93DF5CAA…9FD6FB93"],
        ],
        "SHA complets dans l'annexe. suivant.pt égale meilleur.pt et meilleur_precedent.pt égale dernier.pt. Taille 71 163 105 octets. Horodatages 11 décembre 2026, 23:39. La perte 0,265 est min(pertes de fumée) − 1, mécanisme de la sauvegarde de test dans train.py. Ces fichiers n'ont pas les champs schema et formulation que le chargeur actuel écrit. Il les traite comme une fumée antérieure.",
    )
    r.fig(
        "3.2",
        "Checkpoint de fumée de la version A",
        "Capture des clés du meilleur.pt local : epoque 0, pas_global 4, batch embarqué 1, precision_mixte false. Ne pas afficher les poids.",
        "Ce fichier porte le nom meilleur.pt et reste un artefact de fumée. Il ne doit pas être repris comme initialisation.",
        "F:/MedRestore_Gen/outputs/partie_c/version_a/checkpoints/meilleur.pt",
        "Partie 3",
    )
    r.fig(
        "3.3",
        "Courbe d'entraînement de la version A",
        "Emplacement réservé à une courbe d'époque. Aucun historique_validation.csv de la version A n'existe sur F:.",
        "L'absence de courbe est le résultat du contrôle de fichiers. Elle ne sera pas dessinée à partir des trois pas de fumée.",
        "Recherche du 15 décembre 2026 : outputs/cloud/version_a absent, aucun CSV d'historique A.",
        "Partie 3",
    )
    r.p(
        "Un autre essai, outputs/cloud_preparation/essai_technique/dernier.pt, horodaté le 12 décembre 2026, 71 168 930 octets, porte marque essai_technique, formulation version_a_epsilon, époque 0, pas global 1, perte 1,9030694961547852, torch 2.13.0+cpu. test_technique.json confirme entrainement_complet false et cuda_disponible false. C'est un essai technique local, distinct de la fumée du 11 décembre et distinct d'un entraînement Colab."
    )

    r.h(3, "3.2.3 Tests CPU des versions B et C")
    r.p(
        "Le 14 décembre 2026, outputs/cloud/version_b/logs/tests_cpu.json porte entrainement_lance false. Sur un lot de 4, la perte contre ε vaut 1,5852149724960327. La MSE de la prédiction contre r0, déclarée non utilisée, vaut 0,6163443326950073. Le drapeau perte_egale_mse_residu est faux. L'erreur maximale de y + r0 et de reconstruire vaut 5,960464477539063×10⁻⁸. Le nombre de paramètres contrôlé est 5 908 321. Les mêmes extrêmes d'ᾱ que la version A y sont recopiés."
    )
    r.p(
        "Le 15 décembre 2026, les tests de corrections de C, outputs/cloud/version_c/logs/tests_corrections_cpu.json, portent entrainement_lance false, test_ouvert false et tous_reussis true. La précision sur CPU est désactivée. Le Sobel est en torch.float32. Une erreur de contours de ce test unitaire vaut 0,9372093081474304, avec un taux synthétique 1,0 lorsque d est fourni au test, et d_officiel null. Ce nombre n'identifie ni un patient ni un modèle entraîné. Un backward de validation sur quatre patchs du patient C001, réseau non entraîné, λ = 0,01, a donné L_diff = 1,61407470703125, L_contour = 71,42510223388672 et L = 2,3283257484436035, avec 228 gradients finis. Quatre-vingt-dix fichiers A et B comparés, et 396 éléments de jeu, sont restés inchangés en SHA-256 et en date pendant ces corrections. L'évaluateur refuse de démarrer sans le drapeau --evaluation-finale."
    )

    r.h(2, "3.3 Préparation Kaggle")
    r.p(
        "docs/CLOUD_GPU_SETUP.md décrit un chemin Kaggle à quota GPU gratuit : enable_gpu vrai, enable_tpu faux, pas de forme A100. Le script scripts/cloud/envoyer_kaggle.py ne contacte Kaggle que si secrets/kaggle.json existe. Ce fichier est présent, 66 octets, horodaté le 12 décembre 2026 à 08:20. Son contenu n'a pas été lu, et aucun secret n'est recopié ici. Le même document d'installation dit qu'aucun compte n'est configuré sur la machine ; le fichier de clé existait déjà la veille du rapport Colab du 13 décembre qui affirmait l'absence de clé. Comme le JSON n'a pas été ouvert, le dépôt ne tranche pas entre un fichier invalide et une phrase de rapport devenue inexacte."
    )
    r.p(
        "Le métadonnées de noyau outputs/cloud_preparation/kernel_kaggle/kernel-metadata.json demandent l'identifiant hebrimanal/medrestore-va-train, un notebook privé, un GPU, pas de TPU, la forme NvidiaTeslaT4, et le jeu hebrimanal/medrestore-va-train-val. Le premier paquet prévu contient les volumes train et validation. Le second contient le test, qui ne doit être lié qu'après meilleur.pt. L'archive train+validation pèse 15 394 863 775 octets. Le document GPU signale qu'un volume d'environ 15,39 Go est trop juste pour un quota Drive gratuit de 15 Go, phrase écrite pour Colab autant que pour le transfert. Aucun fichier de métriques, de courbe ou de checkpoint portant la mention d'un run Kaggle terminé n'a été trouvé dans outputs le 15 décembre 2026."
    )
    r.fig(
        "3.4",
        "Préparation du noyau Kaggle",
        "Capture de kernel-metadata.json : GPU vrai, TPU faux, machine NvidiaTeslaT4, jeu medrestore-va-train-val. Masquer tout jeton.",
        "Il s'agit d'une demande de configuration. Elle n'atteste pas qu'une époque a été calculée sur Kaggle.",
        "F:/MedRestore_Gen/outputs/cloud_preparation/kernel_kaggle/kernel-metadata.json",
        "Partie 3",
    )

    r.h(2, "3.4 Notebooks Colab")
    r.p(
        "Les notebooks présents sont MedRestore_Version_A_Colab.ipynb, MedRestore_Version_A_Colab_FIXED.ipynb, MedRestore_Version_B_Colab.ipynb, MedRestore_Version_C_Colab.ipynb, ainsi que des notebooks de parties A et B sans sorties utilisées comme preuve d'entraînement. L'audit compte 17 cellules de code pour le notebook A, 16 pour le notebook A corrigé, et 19 pour le notebook B, toutes sans execution_count. Le rapport outputs/partie_c/version_a/rapport_entrainement_colab.md, du 13 décembre 2026, écrit : époques réalisées aucune, meilleur.pt d'entraînement absent, test non évalué, aucune session Colab ouverte depuis la machine. Aucun fichier plus récent ne contredit ce rapport pour la version A. Le correctif documenté retire importlib.reload(torch) à cause d'un conflit Triton. Ce correctif est dans les sources et dans le rapport ; les notebooks n'en gardent pas de trace d'exécution."
    )
    r.p(
        "Les YAML Colab et cloud de A, configs/version_a_colab.yaml et version_a_cloud.yaml, gardent la science du YAML local : graine 42, patch 128, 20 époques, patience 8, AdamW à 10⁻⁴, weight decay 0,01, clip de gradient 1, T = 1000, bêta de 10⁻⁴ à 0,02, clip_x0 vrai. Ils passent l'appareil à cuda, le batch à 4 et la précision mixte à true en mode auto. Le cloud demande 4 workers ; Colab demande 0 workers, commentaire du fichier : peu de mémoire partagée. Le dossier de sortie prévu est outputs/cloud/version_a, qui est absent. Le commentaire des YAML dit que le lot, les workers et la précision ne changent pas la science, et que le YAML seul ne lance rien."
    )
    r.fig(
        "3.5",
        "Session Colab : capture d'environnement à produire",
        "Lorsque une session aura tourné, insérer la capture GPU, la version de torch et le début du journal, sans jeton. Au 15 décembre 2026 les notebooks n'ont pas de sortie sauvée.",
        "Cadre réservé. Le checkpoint B prouve un CUDA 2.14.1, pas l'identité de la session Colab.",
        "notebooks/MedRestore_Version_A_Colab.ipynb, MedRestore_Version_B_Colab.ipynb, MedRestore_Version_C_Colab.ipynb. Sorties d'exécution absentes.",
        "Partie 3",
    )

    r.h(2, "3.5 Version B entraînée hors de la machine locale")
    r.p(
        "configs/version_b.yaml reprend l'architecture et le calendrier de A, avec batch 4, workers 0, 20 époques, patience 8, AdamW, taux 10⁻⁴, weight decay 0,01, clip de gradient 1, précision mixte true, mode auto, bf16_materiel_seulement true, cudnn_benchmark false, sauter_lots_reprise true, pas de journal 20, réserve 8 Gio, sauvegarde horaire 3600 s, DDIM de figures 50 pas, dossier outputs/cloud/version_b. Le drapeau bf16 existe pour qu'un T4 ne prenne pas un BF16 émulé lorsque is_bf16_supported() répond vrai. Sur CPU la précision mixte est coupée. En auto, le BF16 n'est pris que s'il est matériel ; sinon le code prend FP16 et un GradScaler. Le scaler n'est pas créé pour le BF16."
    )
    r.p(
        "L'apprentissage utilise des patchs aléatoires 128 × 128. La validation utilise des patchs centrés, marge // 2, donc origine (64, 64) sur une coupe 256. Le critère de meilleur.pt est la perte de validation perte_toutes, MSE sur ε, sur 32 lots, pas le PSNR. Le PSNR et le RMSE de suivi porteraient sur 4 patchs centrés par dose, DDIM 50 pas, et seraient écrits dans historique_validation.csv. Le SSIM n'est pas dans ce suivi. Il n'apparaît que dans evaluer.py, qui n'a pas été exécuté. Les deux doses alternent : l'index pair et impair du chargeur choisissent dose25 puis dose10."
    )
    r.p(
        "Le fichier outputs/cloud/version_b/checkpoints/meilleur.pt pèse 71 201 061 octets, horodatage local 2026-12-15 04:29:09. Son SHA-256, relu par l'audit et exigé par evaluer.py, est 41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5. Le chargement en lecture seule sur CPU a réussi pour les métadonnées et le state_dict. Cela ne garantit pas une reprise numérique identique entre PyTorch 2.13 CPU et 2.14 CUDA. Aucune reprise n'a été lancée."
    )
    r.table(
        "3.3",
        "Métadonnées vérifiées de meilleur.pt, version B",
        ["Champ", "Valeur"],
        [
            ["schema / formulation / marque", "1 / version_b_epsilon_residuel / entrainement"],
            ["époque / pas global", "9 / 64854"],
            ["lots faits dans l'époque", "0, sauvegarde de fin d'époque"],
            ["graine", "42"],
            ["meilleure_perte", "0,003254693758066196, perte sur ε"],
            ["sans_progres", "0"],
            ["cible", "epsilon ; r0 = x − y ; x_hat = y + r_hat_0"],
            ["torch", "2.14.1+cu130"],
            ["scaler et cuda_rng", "présents"],
            ["paramètres / tenseurs", "5 908 321 / 228"],
            ["AdamW", "lr 0,0001, weight decay 0,01, betas 0,9 et 0,999"],
            ["pas Adam", "64832 sur les 228 états"],
            ["empreinte", "7108c3bdf83991f9b9770dec47ae2a3b2d2683adce11052f05db7670cda199d6"],
        ],
        "dernier.pt, meilleur_precedent.pt, historique_validation.csv, historique_train.csv et le dossier evaluation_test sont absents. Aucun PNG sous outputs/cloud/version_b.",
    )
    r.fig(
        "3.6",
        "Checkpoint d'entraînement de la version B",
        "Capture des métadonnées : époque 9, pas 64854, perte 0,003254693758066196, torch 2.14.1+cu130, SHA. Ne pas dérouler le state_dict.",
        "Poids présents, journal d'époques absent. La perte est une MSE sur ε, pas un PSNR.",
        "F:/MedRestore_Gen/outputs/cloud/version_b/checkpoints/meilleur.pt",
        "Partie 3",
    )
    r.fig(
        "3.7",
        "Courbes d'entraînement de la version B",
        "Emplacement réservé aux courbes de perte_toutes, et aux PSNR de suivi s'ils existent dans un CSV rapatrié. Ne pas tracer une courbe inventée à partir du seul scalaire 0,00325.",
        "Le CSV qui justifierait le choix du checkpoint est la pièce manquante de l'évaluateur.",
        "Fichiers attendus et absents : outputs/cloud/version_b/historique_validation.csv et historique_train.csv.",
        "Partie 3",
    )
    r.p(
        "La cohérence arithmétique du pas 64 854 est la suivante. Le train effectif a 14 411 coupes. Le chargeur double les doses : 28 822 exemples. Batch 4, drop_last non activé : 7 205 lots de 4 et 1 lot de 2, soit 7 206 lots par époque. 7 206 × 9 = 64 854. Le pas global tombe donc sur 9 époques complètes du chargeur actuel. C'est un contrôle avec le code et l'index. Ce n'est pas un journal. Le pas Adam vaut 64 832, soit 22 de moins. Le code incrémente pas_global après le pas d'apprentissage, et GradScaler peut sauter le pas d'optimiseur si le gradient n'est pas fini. La présence du scaler va dans le sens d'un run FP16, puisque le BF16 ne construit pas de scaler. La cause des 22 pas n'est pas journalisée. L'hypothèse GradScaler est compatible avec le code ; elle n'est pas démontrée."
    )
    r.p(
        "sans_progres = 0 signifie que l'époque 9 améliorait la meilleure perte au moment de cette sauvegarde. La patience est 8. Rien dans le fichier ne dit que l'arrêt précoce s'est déclenché. Rien ne dit non plus que les époques 10 à 20 ont eu lieu : sans dernier.pt, une suite dont l'époque 9 serait restée la meilleure est indiscernable d'un arrêt après l'époque 9. Les deux lectures restent ouvertes. Le document de méthode B, daté du 14 décembre 2026 à 09:30, et le LISEZMOI du dossier checkpoints, daté du 14 décembre à 09:16, disent encore qu'aucun entraînement B n'avait été lancé. Ces phrases sont antérieures au checkpoint de 04:29 le 15 décembre. Le checkpoint est la source la plus récente pour l'existence des poids. Le nom du GPU reste absent."
    )

    r.h(2, "3.6 Version C : code, λ, et annonce non vérifiable")
    r.p(
        "configs/version_c.yaml reprend le calendrier et l'optimisation de B : graine 42, batch 4, workers 0, 20 époques, patience 8, AdamW 10⁻⁴, weight decay 0,01, clip de gradient 1, précision mixte, bf16 matériel seulement, T = 1000, clip du résidu, borne 1, dossier outputs/cloud/version_c. Les champs propres à C sont formulation version_c_epsilon_residuel_contours, cible epsilon, λ = 0,01, méthode sobel. Le YAML rappelle que l'entraînement n'est pas lancé par le fichier seul. Le LISEZMOI du dossier checkpoints, relu le 15 décembre 2026, dit qu'aucun modèle n'a encore été entraîné et que dernier.pt et meilleur.pt n'apparaîtront qu'après --entrainement-complet. Le dossier outputs/cloud/version_c ne contient pas ces poids. Il contient les journaux CPU et la calibration de λ."
    )
    r.table(
        "3.4",
        "Grille de λ sur réseau non entraîné, validation, patient C001, 8 patchs",
        ["λ", "L", "λ L_contour", "r", "Admissible"],
        [
            ["0,01", "2,526055336", "0,930574570", "0,583256558", "oui"],
            ["0,05", "6,248353958", "4,652872849", "2,916282789", "non"],
            ["0,1", "10,901226997", "9,305745697", "5,832565578", "non"],
            ["0,2", "20,206972122", "18,611491394", "11,665131156", "non"],
        ],
        "L_diff commune 1,5954806804656982. L_contour commune 93,05745697021484. Normes de gradient non clipées : 10,61, 14,92, 20,97, 33,76. Pas t figés : 542, 67, 876, 414, 26, 335, 620, 924. Source : grille.csv. Un contrôle DDIM 50 pas, 4 patchs, graine 42, réseau non entraîné, indépendant de λ : RMSE 0,38684090971946716, PSNR 8,25114111175974. Ce n'est pas une qualité de restauration.",
    )
    r.fig(
        "3.8",
        "Choix de lambda sur la grille de validation",
        "Insérer un graphique de r(λ) avec le seuil 1 et le seul point admissible λ = 0,01. Les quatre lignes sont dans grille.csv.",
        "Réseau non entraîné. Le critère a été écrit avant les mesures. Le test n'a pas servi.",
        "F:/MedRestore_Gen/outputs/cloud/version_c/calibration_lambda/grille.csv et justification.md",
        "Partie 3",
    )
    r.encadre(
        "Annoncé par l'utilisatrice / non vérifiable sur F:",
        "Une série de nombres a été proposée pour un entraînement Colab de la version C : 20 époques, pas global 146213, perte d'entraînement finale 0,0083150498, perte de validation finale 0,0080833318, validation diffusion 0,0059711820, validation contours 0,2112149913, meilleure validation 0,0071941511 à l'époque 14, λ = 0,01. Une recherche sur le dépôt des chaînes 0.008315, 146213 comme pas d'entraînement, 0.008083, 0.007194, 0.211214 et 0.005971 ne retrouve pas ces valeurs dans un checkpoint, un CSV d'historique ou un journal. outputs/cloud/version_c/checkpoints ne contient qu'un LISEZMOI qui dit qu'aucun modèle n'a été entraîné. Ces nombres ne sont pas des résultats de ce rapport. Seul λ = 0,01 est, lui, vérifié dans le YAML et dans la grille, avec le sens précisé plus haut : choix sur réseau non entraîné. Le pas 146213 est arithmétiquement plausible pour 20 époques de 7206 lots (7206 × 20 = 144120) plus un reliquat, mais cette compatibilité de calcul ne crée pas un journal.",
    )
    r.fig(
        "3.9",
        "Courbes d'entraînement de la version C",
        "Emplacement réservé. Ne pas tracer les nombres de l'encadré précédent. Ils ne sont pas sur F:.",
        "Tant que meilleur.pt et les CSV ne sont pas rapatriés avec leur SHA, la version C entraînée est absente de ce disque.",
        "Recherche du 15 décembre 2026 dans outputs/cloud/version_c : pas de meilleur.pt, pas d'historique.",
        "Partie 3",
    )
    r.fig(
        "3.10",
        "Journal de session qui aurait entraîné la version C",
        "Emplacement réservé à un journal Colab ou Drive daté, avec le pas global, l'époque et les trois composantes de perte. Aucune copie locale de ce journal n'a été trouvée.",
        "Sans ce journal, l'annonce reste non vérifiable.",
        "Dossier inspecté : F:/MedRestore_Gen/outputs/cloud/version_c. Aucun export Drive local supplémentaire identifié.",
        "Partie 3",
    )

    r.h(2, "3.7 Pourquoi la progression va de A vers B puis vers C")
    r.p(
        "A établit le calendrier, le U-Net, la perte sur ε et le verrou du test. B pose la question scientifique suivante : puisque y contient déjà l'anatomie, le réseau peut-il n'apprendre que la correction r0 = x − y, à capacité égale. C pose la question d'après : une pénalité de contours, différentiable et sans paramètre nouveau, réduit-elle le lissage des interfaces que la seule MSE sur ε n'interdit pas. L'ordre est donc une ablation écrite dans le code. Il n'est pas un classement expérimental. Pour qu'il le devienne, il faut le même crop, le même nombre de pas DDIM, les deux doses, et la comparaison à l'identité y, après choix du checkpoint sur la validation seule."
    )
    r.p(
        "L'état au 15 décembre 2026 interrompt cette ablation au milieu. A est spécifiée et fumée. B a des poids d'époque 9 sans courbe et sans test. C a le terme de perte et le λ, sans poids d'entraînement vérifiables. Enchaîner un nouvel entraînement de C avant d'avoir lu B contre l'identité ajouterait un troisième modèle sans référence d'image. C'est la recommandation déjà écrite dans l'audit ; elle n'a pas été exécutée par le présent rapport, qui ne lance aucun entraînement."
    )

    r.h(2, "3.8 Chronologie des artefacts")
    r.table(
        "3.5",
        "Chronologie vérifiée par les horodatages du dépôt",
        ["Moment", "Fait"],
        [
            ["2026-12-01 20:44 UTC", "Partition graine 42"],
            ["2026-12-01 au 02", "99 volumes, 32 073 coupes"],
            ["2026-12-02", "Prototype C219 index 172, N0 non validé dosimétriquement"],
            ["2026-12-07", "Note d'anomalie C158"],
            ["2026-12-08 08:34 UTC", "34 volumes complets, cohorte non finie"],
            ["2026-12-10 au 11", "Échantillon 64 × 100 × 2 doses"],
            ["2026-12-11 02:40", "Métriques dose contre net"],
            ["2026-12-11 23:39", "Fumée version A"],
            ["2026-12-12", "Essai technique A, archive train+val, kaggle.json présent"],
            ["2026-12-13", "Rapport Colab A : entraînement non lancé"],
            ["2026-12-14 matin", "Méthode B : texte « non entraînée », tests CPU"],
            ["2026-12-14 19:58", "ZIP du test scellé"],
            ["2026-12-15 04:29", "meilleur.pt version B, époque 9"],
            ["2026-12-15 04:26–04:32", "Calibration λ et tests CPU de C"],
            ["2026-12-15", "Comparaison 512 contre 256, dix coupes"],
        ],
        "Les heures UTC sont celles des fichiers quand ils les portent. Les heures locales sont celles de l'explorateur, comme dans l'audit. Aucune date de projet antérieure au 1er décembre 2026 n'a été trouvée dans les fichiers inspectés.",
    )
    r.page_break()
