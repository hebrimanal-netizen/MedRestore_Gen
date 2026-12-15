# -*- coding: utf-8 -*-
"""Partie 2 — données, pipeline, simulation, comparaison 512/256."""


def rediger_partie_2(r) -> None:
    r.h(1, "Partie 2 — Démarche de préparation des données")

    r.h(2, "2.1 Jeu de données")
    r.h(3, "2.1.1 Nom, source officielle et lien")
    r.p(
        "La collection utilisée est LDCT-and-Projection-data, nom exact enregistré dans medrestore/donnees_partition.py sous la constante COLLECTION_LDCT. La citation demandée par le code, et non une mesure sur les pixels, est : McCollough, C. et al. (2020). Low Dose CT Image and Projection Data (LDCT-and-Projection-data). The Cancer Imaging Archive. https://doi.org/10.7937/9npb-2637. La page de collection citée dans le même fichier est https://www.cancerimagingarchive.net/collection/ldct-and-projection-data/. L'API publique utilisée pour le catalogue est https://services.cancerimagingarchive.net/nbia-api/services/v1."
    )
    r.p(
        "La collection TCIA contient aussi des projections, des séries faible dose et des séries abdominales. Le dépôt n'a retenu que les séries dont la description est Full Dose Images et dont la région examinée est CHEST. LIDC-IDRI est un repli codé, appelé seulement si le thorax LDCT est inaccessible. Le journal du 1er décembre 2026 note trois contrôles LIDC sans téléchargement, avec telecharge=False. Aucun dossier LIDC-IDRI n'est dans data/raw. Les pixels de ce projet viennent donc de LDCT-and-Projection-data, séries thorax pleine dose."
    )
    r.p(
        "L'accès aux séries de la tête, préfixe de patient N, n'a pas été obtenu. Le code documente une demande dbGaP qui ne peut pas être déposée par un étudiant seul, et il ne présente pas ces images comme disponibles. Aucune série tête n'a été comptée parmi les DICOM présents."
    )

    r.h(3, "2.1.2 Données disponibles et données retenues")
    r.p(
        "Le catalogue data/raw/catalogue_series.csv, relu pendant l'audit, encodage UTF-8 avec BOM, contient 698 lignes de séries et 200 PatientID distincts. Le champ selectionnee vaut oui pour 99 séries et non pour 599. La somme des ImageCount des 99 séries retenues vaut 32 073. Ces 99 descriptions sont Full Dose Images et ces 99 BodyPartExamined sont CHEST."
    )
    r.table(
        "2.1",
        "Motifs du catalogue complet, toutes séries, pas seulement les retenues",
        ["Motif", "Séries"],
        [
            ["projection", "398"],
            ["faible_dose", "100"],
            ["thorax_pleine_dose", "99"],
            ["foie_pleine_dose", "100"],
            ["autre", "1"],
        ],
        "Source : audit du 15 décembre 2026, lecture de catalogue_series.csv. Seules les 99 séries thorax pleine dose sont matérialisées en DICOM.",
    )
    r.p(
        "Sur le disque, data/raw contient 99 dossiers patients et 32 073 fichiers .dcm, nombre égal à la somme des ImageCount et au champ coupes_dicom_valides de outputs/rapports/rapport_verification.json, horodaté 2026-12-02T07:15:12+00:00. Soixante-quinze patients ont leurs DICOM à plat, vingt-quatre les ont dans un sous-dossier dicom. data/processed contient 99 volumes .npy et 99 sidecars .meta.json. Aucun patient du split n'est sans NPY, et aucun NPY n'est hors split. Les 101 autres PatientID du catalogue n'ont pas de dossier dans data/raw. data/tmp_zip était vide au moment de l'audit. Le journal du 2026-12-01T23:12:27+00:00 indique : « Catalogue LDCT : 698 séries, 99 thorax pleine dose. » La clôture du 2026-12-02T07:15:12+00:00 indique : « Livrables écrits. Statut terminee. Validés 99/99. Échecs aucun. »"
    )
    r.fig(
        "2.1",
        "Extrait du catalogue et des séries retenues",
        "Capture du tableau catalogue montrant une ligne Full Dose Images CHEST selectionnee = oui, et le décompte 99 / 698. Ne pas inclure de clé d'API.",
        "Le catalogue liste 698 séries. Le projet n'apprend que sur 99 séries thorax pleine dose.",
        "F:/MedRestore_Gen/data/raw/catalogue_series.csv",
        "Partie 2",
    )

    r.h(3, "2.1.3 Caractéristiques d'image")
    r.p(
        "Les 32 073 lignes de outputs/rapports/index_coupes.csv ont une origine 512 × 512. Aucune autre taille native n'apparaît dans cet index. Les 99 en-têtes NPY, lus sans charger les pixels, sont little-endian float32, forme (N, 256, 256), ordre C, et la taille fichier égale l'en-tête plus N × 256 × 256 × 4. N va de 229 à 396. La somme des N vaut 32 073. L'empreinte de recette écrite dans le code est v1-hu-fenetre-1000-1000-norm-256."
    )
    r.p(
        "Un contrôle voxel de l'audit, en mmap, a parcouru quatre volumes entiers, pas les 99. C219 (train), C158 (train, plus tard hors paires), C001 (validation) et C012 (test) ont tous un minimum 0, un maximum 1, des valeurs finies et une fraction hors [0, 1] égale à 0. Les moyennes de ces quatre volumes sont respectivement 0,2651804983615875, 0,23462927341461182, 0,24571456015110016 et 0,21071170270442963. Ce n'est pas une statistique de cohorte. Le rapport du 2 décembre 2026 déclare un contrôle d'en-tête, pas une relecture de tous les voxels."
    )
    r.p(
        "Exemple de sidecar, C219.meta.json : partition train, 344 coupes, dtype float32, HU min −1024, HU max 1709, HU moyenne −471,49693574461827, fraction sous la fenêtre 0,10673726991165516, fraction au-dessus 0,0010625151700751727, constructeur Siemens Healthcare, noyau B50f, origine 512 × 512, syntaxe de transfert 1.2.840.10008.1.2.1, ZIP supprimé et brut conservé. L'empreinte SHA-256 du NPY C219 vaut 933fdadccf3450a081a74d0d697748f49da2a67f6037110f9974b9f341b0b22b. La pente et l'intercept lus sont 1,0 et −1024,0, et l'écart maximal avec la conversion pydicom est 0,0 sur cet exemple. L'intercept −1024 n'est pas imposé par défaut : une pente ou un intercept absent entraîne un refus."
    )

    r.h(2, "2.2 Pipeline réel, étape par étape")
    r.p(
        "Le script principal est medrestore/donnees_partition.py. Le notebook notebooks/01_donnees_et_partition.ipynb contient un appel sans sortie d'exécution enregistrée. Le vérificateur est medrestore/verifier_partie_a.py. Chaque étape ci-dessous indique pourquoi elle existe, ce qu'elle fait, les fichiers qu'elle touche, les paramètres, et le résultat constaté. Un cadre vide suit chaque étape."
    )

    r.h(3, "2.2.1 Récupération")
    r.p(
        "Le catalogue est interrogé par l'API NBIA, puis les séries thorax pleine dose sont téléchargées. Le but est de figer une cohorte locale, indépendante d'un nouvel appel réseau au moment de l'entraînement. Le résultat vérifié est 32 073 DICOM, égaux aux ImageCount des 99 séries retenues. Les ZIP déjà décrits dans les métadonnées sont marqués supprimés ; l'exemple C219 a zip_supprime vrai et brut_conserve vrai."
    )
    r.fig(
        "2.2",
        "Récupération TCIA et clôture du journal",
        "Capture du journal montrant le 2026-12-01T23:12:27Z « 698 séries, 99 thorax pleine dose » et le 2026-12-02T07:15:12Z « Validés 99/99 ».",
        "La récupération est close le 2 décembre 2026. LIDC n'a pas été téléchargé.",
        "F:/MedRestore_Gen/outputs/logs/journal.txt et outputs/rapports/rapport_verification.json",
        "Partie 2",
    )

    r.h(3, "2.2.2 Organisation DICOM")
    r.p(
        "Chaque patient retenu occupe data/raw/<ID>/*.dcm ou data/raw/<ID>/dicom/*.dcm. Le double rangement, 75 à plat et 24 en sous-dossier, est un constat de disque, pas deux protocoles d'acquisition. L'index des coupes pointe vers le chemin réel. Pour C295, le sidecar n'avait pas de fichier_dicom dans certaines lignes ; la comparaison du 15 décembre 2026 a retrouvé la coupe par SOP Instance UID : data/raw/C295/dicom/00000144.dcm."
    )
    r.fig(
        "2.3",
        "Arborescence DICOM d'un patient à plat et d'un patient en sous-dossier",
        "Deux captures d'explorateur : data/raw/C219 avec des .dcm à la racine du patient, et data/raw/C295/dicom. Masquer tout secret.",
        "Les deux dispositions sont lues par le pipeline. Le compte total reste 32 073 fichiers.",
        "F:/MedRestore_Gen/data/raw/C219 et F:/MedRestore_Gen/data/raw/C295/dicom",
        "Partie 2",
    )

    r.h(3, "2.2.3 Métadonnées")
    r.p(
        "Pour chaque coupe retenue, l'index et le sidecar conservent l'identifiant patient, la partition, le SOP Instance UID, le numéro d'instance, la position z, les espacements avant et après redimensionnement, la pente, l'intercept, la taille d'origine et le chemin. Le but est de pouvoir réouvrir le DICOM qui a produit un voxel du NPY. L'index complet a 32 073 lignes de coupes, réparties en train 22 407, validation 4 850 et test 4 816."
    )
    r.fig(
        "2.4",
        "Sidecar de métadonnées, exemple C219",
        "Capture des champs patient_id, partition, noyau B50f, lignes 512, pente 1, intercept −1024, sha256_npy, et d'une ligne d'index avec position_z_mm.",
        "Les métadonnées décrivent la recette. Elles ne sont pas une mesure de qualité diagnostique.",
        "F:/MedRestore_Gen/data/processed/C219.meta.json et outputs/rapports/index_coupes.csv",
        "Partie 2",
    )

    r.h(3, "2.2.4 Conversion en unités Hounsfield")
    r.p(
        "La conversion est lue, pas inventée. Une pente ou un intercept manquant arrête le patient. Sur C219, l'écart maximal avec la LUT pydicom est nul."
    )
    r.eq("2.1", "HU = valeur_stockée × RescaleSlope + RescaleIntercept", "donnees_partition.py, fonction hu_par_formule. L'intercept n'est pas forcé à −1024 s'il est présent et différent.")
    r.fig(
        "2.5",
        "Contrôle de la conversion HU sur une coupe",
        "Capture montrant RescaleSlope, RescaleIntercept et, si disponible, l'écart pydicom du sidecar. Exemple attendu : C219, pente 1, intercept −1024, écart 0.",
        "La formule est celle du fichier DICOM. Elle précède la fenêtre.",
        "F:/MedRestore_Gen/data/processed/C219.meta.json",
        "Partie 2",
    )

    r.h(3, "2.2.5 Fenêtrage")
    r.p(
        "La fenêtre est fixe. Elle n'est pas recalculée au minimum et au maximum de la coupe. Le but est de placer l'air, le poumon, le médiastin et l'os trabéculaire dans une échelle commune, et d'écrêter le métal et l'os très dense qui satureraient la dynamique. BORNE_HU_MIN = −1000 et BORNE_HU_MAX = 1000. Sur C219, environ 10,7 % des voxels HU sont sous la fenêtre et environ 0,11 % sont au-dessus : ces fractions sont celles du sidecar de ce seul patient."
    )
    r.eq("2.2", "HU_w = clip(HU, −1000, 1000)", "Le contraste déjà hors fenêtre est absent des deux images de toute comparaison ultérieure, y compris l'étude 512 contre 256.")
    r.fig(
        "2.6",
        "Effet visuel de la fenêtre [−1000, 1000] UH",
        "Insérer, pour un patient, l'histogramme HU avant fenêtre et l'image après fenêtre. Les figures de contrôle déjà produites sont les histogrammes outputs/figures/*_histogramme_hu.png.",
        "La fenêtre est un choix de projet, identique pour les 99 patients. Elle n'est pas un windowing radiologique interactif.",
        "F:/MedRestore_Gen/outputs/figures, motif *_histogramme_hu.png (99 fichiers comptés par l'audit).",
        "Partie 2",
    )

    r.h(3, "2.2.6 Normalisation")
    r.p(
        "La normalisation ramène la fenêtre sur [0, 1]. Un écart de 0,01 dans cette échelle vaut 20 UH de fenêtre. Un écart de 1 vaut 2000 UH, soit toute la largeur de la fenêtre. Cette conversion est utilisée plus loin pour lire le MAE de 0,0223 comme 44,6 UH de fenêtre. Elle ne restaure pas le contraste écrêté hors [−1000, 1000]."
    )
    r.eq("2.3", "x = (HU_w + 1000) / 2000", "donnees_partition.py, normaliser_fenetre. Les NPY stockent x, pas les UH bruts.")
    r.fig(
        "2.7",
        "Échelle normalisée [0, 1]",
        "Capture d'une coupe NPY affichée avec vmin = 0 et vmax = 1, et de son minimum et maximum lus sur l'en-tête ou sur un volume contrôlé.",
        "Les quatre volumes relus voxel à voxel tiennent dans [0, 1]. Cela ne prouve pas le même contrôle sur les 99 volumes.",
        "data/processed/*.npy. Exemple contrôlé : C219.npy, min 0, max 1.",
        "Partie 2",
    )

    r.h(3, "2.2.7 Redimensionnement 512 vers 256")
    r.p(
        "Le redimensionnement est bilinéaire, Pillow, mode flottant F, sans passage en 8 bits, puis un clip [0, 1] pour le fichier 256. TAILLE_IMAGE = 256. Le sidecar C219 indique déjà que ce passage perd de l'information spatiale. Le pixel dans le plan est doublé : sur les dix coupes de l'étude du 15 décembre 2026, l'espacement natif va de 0,662109 mm à 0,775391 mm, et l'espacement après redimensionnement de 1,324218 mm à 1,550782 mm. L'épaisseur de coupe, 1,25 mm ou 1,50 mm selon le patient, n'est pas modifiée. La quantification de cette perte est l'objet de la section 2.4. Elle n'est pas répétée ici comme un score de débruitage."
    )
    r.fig(
        "2.8",
        "Avant et après le passage 512 vers 256, figure de contrôle qualité",
        "Insérer une planche *_avant_apres.png déjà produite, par exemple pour C219, plus un zoom. L'étude dédiée du 15 décembre 2026 a ses propres planches dans outputs/comparaison_resolution.",
        "Le 256 stocké est le résultat du bilinéaire. Remonter ce 256 en 512 ne restitue pas le 512 de départ.",
        "F:/MedRestore_Gen/outputs/figures, motif *_avant_apres.png (99 fichiers).",
        "Partie 2",
    )

    r.h(3, "2.2.8 Écriture NPY")
    r.p(
        "Chaque patient produit data/processed/<ID>.npy en float32 de forme (N, 256, 256) et un sidecar JSON. Le but est de fournir au chargeur un tableau déjà fenêtré, sans relire 32 073 DICOM à chaque époque. Le résultat d'en-tête est 99 fichiers conformes, somme des coupes 32 073. Les minima et maxima HU de toute la cohorte n'ont pas été réagrégés le 15 décembre 2026."
    )
    r.fig(
        "2.9",
        "Volume NPY et contrôle d'en-tête",
        "Capture d'un en-tête NPY : dtype <f4, shape (N, 256, 256). Exemple C219 : (344, 256, 256).",
        "L'en-tête certifie la forme et le type. Le contrôle voxel intégral de l'audit porte sur quatre volumes.",
        "F:/MedRestore_Gen/data/processed",
        "Partie 2",
    )

    r.h(3, "2.2.9 Contrôle qualité visuel")
    r.p(
        "outputs/figures contient 199 PNG : 99 avant/après, 99 histogrammes HU et une planche cohorte_volumes_normalises.png. Ces figures décrivent le prétraitement. Elles ne décrivent pas un débruitage par réseau. Le rapport du 2 décembre 2026 pointe la planche de cohorte."
    )
    r.fig(
        "2.10",
        "Planche de cohorte des volumes normalisés",
        "Insérer cohorte_volumes_normalises.png, affichage gris figé, une coupe par patient ou la planche telle qu'elle a été écrite.",
        "Contrôle visuel de la Partie A. Aucun modèle n'est appliqué.",
        "F:/MedRestore_Gen/outputs/figures/cohorte_volumes_normalises.png",
        "Partie 2",
    )

    r.h(3, "2.2.10 Partition par patient")
    r.p(
        "La partition est figée le 2026-12-01T20:44:43+00:00, graine GRAINE_PARTITION = 42, proportions visées 0,70, 0,15 et 0,15. L'unité est le patient. Des coupes voisines d'un même examen sont fortement corrélées ; les répartir entre l'apprentissage et le test ferait mesurer une mémoire du patient plutôt qu'une généralisation. Le journal du 1er décembre 2026 indique que la partition existante a été conservée, pas retirée. Les intersections recalculées pendant l'audit sont vides. L'union est les 99 identifiants qui ont un NPY."
    )
    r.table(
        "2.2",
        "Effectifs de la partition patient",
        ["Split", "Visé", "Fichier", "Effectif relu"],
        [
            ["train", "0,70", "data/splits/train.txt", "69"],
            ["validation", "0,15", "data/splits/validation.txt", "15"],
            ["test", "0,15", "data/splits/test.txt", "15"],
        ],
        "Source : data/splits/protocole.json. Les listes intégrales sont en annexe.",
    )
    r.p(
        "Test : C012, C166, C227, C031, C213, C257, C042, C067, C100, C111, C121, C290, C009, C049, C245. Validation : C001, C293, C174, C272, C162, C261, C095, C218, C249, C232, C189, C102, C099, C258, C295. C158 est dans le train de la Partie A. Il est retiré plus tard des paires. Ce n'est pas une fuite vers le test."
    )
    r.fig(
        "2.11",
        "Schéma de la partition par patient",
        "Trois boîtes disjointes 69 / 15 / 15, graine 42, date 2026-12-01T20:44:43Z. Une flèche secondaire montre C158 encore dans le train de la Partie A, puis hors des NPY de paires.",
        "Aucune coupe d'un patient de test n'entre dans l'apprentissage. Le manifeste d'entraînement cite le fichier test.txt comme métadonnée, sans y joindre les volumes de test.",
        "F:/MedRestore_Gen/data/splits/protocole.json",
        "Partie 2",
    )
    r.table(
        "2.3",
        "Opérations de prétraitement et statut au 15 décembre 2026",
        ["Étape", "Paramètres", "Résultat", "Statut"],
        [
            ["Catalogue", "698 séries", "99 thorax pleine dose", "Vérifié"],
            ["DICOM", "API NBIA", "32 073 fichiers", "Vérifié"],
            ["HU", "pente et intercept lus", "refus si absents ; écart 0 sur C219", "Vérifié sur le code et C219"],
            ["Fenêtre", "[−1000, 1000]", "échelle commune", "Vérifié dans le code"],
            ["Normalisation", "(HU_w + 1000) / 2000", "float32 [0, 1] sur 4 volumes", "Vérifié partiellement"],
            ["512 vers 256", "Pillow bilinéaire", "99 × (N, 256, 256)", "Vérifié ; perte mesurée section 2.4"],
            ["Figures QC", "199 PNG", "prétraitement seul", "Vérifié par comptage"],
            ["Split", "graine 42, patient", "69 / 15 / 15, intersections vides", "Vérifié"],
            ["LIDC pixels", "repli", "aucun dossier", "Non commencé"],
        ],
    )

    r.h(2, "2.3 Simulation de bruit")
    r.h(3, "2.3.1 Pourquoi simuler")
    r.p(
        "La collection contient des séries faible dose, cataloguées et non retenues comme cibles d'apprentissage. Elles ne forment pas, dans ce dépôt, des paires spatialement appariées aux coupes pleine dose conservées. La partie B construit donc y à partir de x. Le résultat est une faible dose simulée. Il ne faut pas le lire comme une cohorte LDCT clinique appariée. Le générateur de production est medrestore/generer_paires.py. Le prototype d'une seule coupe, C219 index 172, est medrestore/simuler_bruit.py. Les formules de production ci-dessous sont celles de generer_paires.py."
    )

    r.h(3, "2.3.2 Équations de production")
    r.p(
        "On revient d'abord de l'échelle normalisée vers la fenêtre, puis vers un coefficient relatif à l'eau. MU_EAU = 0,20 cm⁻¹ est commenté comme valeur ronde imposée, pas une calibration. Le pas en centimètres est l'espacement après redimensionnement."
    )
    r.eq("2.4", "HU = 2000 x − 1000", "Inverse de l'équation 2.3, dans la fenêtre déjà appliquée.")
    r.eq("2.5", "μ_rel = max(HU / 1000 + 1, 0)", "L'eau vaut 1. L'air au plancher de la fenêtre vaut 0.")
    r.eq("2.6", "f = μ_rel × 0,20 cm⁻¹ × Δ_cm", "f est la contribution du pixel à l'intégrale. Δ_cm = espacement_ligne_après_mm / 10.")
    r.p(
        "La transformée de Radon utilise 360 angles : theta = linspace(0, 180, 360, endpoint=False), en degrés. Le premier angle vaut 0 et le dernier vaut 179,5. circle reste False. preserve_range reste True. Le masque circulaire n'est pas appliqué : le prototype explique que la fraction extérieure au cercle dépassait le seuil sur la coupe de réglage."
    )
    r.eq("2.7", "p = Radon(f, θ)    ,    θ_k = k × 0,5°, k = 0 … 359", "skimage.transform.radon. La grille est contrôlée par une assertion dans theta_radon.")
    r.eq("2.8", "λ = N₀ exp(−p)    ;    comptes ∼ Poisson(λ)    ;    p̃ = −ln( max(comptes, 1) / N₀ )", "N₀ vaut 6750 ou 2700. Le plancher à 1 compte évite le logarithme de zéro et n'est appliqué qu'après le décompte des zéros.")
    r.p(
        "La graine est SeedSequence([42, entier du patient, index, code de dose]). L'entier du patient est le nombre après le préfixe C, par exemple C219 donne 219. Ce n'est pas le hash() de Python. Deux appels avec les mêmes entiers redonnent le même tableau. La graine dépend du code de dose, donc les deux doses ne partagent pas le même tirage."
    )
    r.p(
        "La reconstruction est iradon, filtre ramp, output_size 256, interpolation linéaire, circle False, preserve_range True. L'image revient ensuite par l'inverse de l'échelle, la fenêtre [−1000, 1000] et le clip [0, 1]. Un dépassement après clip arrête la génération. Avant d'ajouter le bruit, un contrôle d'aller-retour sans bruit peut arrêter la coupe : écart-type minimal, corrélation centrée, écart absolu moyen, fraction de UH hors [−1500, 3000]. Ces seuils sont des garde-fous de simulation. Ils ne sont pas des seuils cliniques. C'est ce contrôle qui a arrêté C158."
    )
    r.fig(
        "2.12",
        "Chaîne Radon, Poisson, logarithme et FBP",
        "Schéma : x normalisé → HU → μ_rel → intégrale f → sinogramme 360 angles → Poisson selon N0 → log avec plancher 1 → FBP rampe 256 → fenêtre et clip [0, 1] → y. Deux branches N0 = 6750 et N0 = 2700. Indiquer circle = False et la graine [42, id, index, dose].",
        "Pipeline de medrestore/generer_paires.py. N0 n'est pas une dose en mGy.",
        "F:/MedRestore_Gen/medrestore/generer_paires.py, fonctions vers_integrale, theta_radon, simuler_poisson, reconstruire, simuler_coupe.",
        "Partie 2",
    )

    r.h(3, "2.3.3 Deux stocks de paires")
    r.p(
        "La génération de volumes complets s'est arrêtée à 34 patients, tous dans le train. Le fichier etat_generation.json, horodaté 2026-12-08T08:34:45Z, porte patients_termines = 34, patients_attendus = 99, generation_complete_cohorte = false. Les 64 patients restants, hors C158 et hors ces 34, ont reçu 100 coupes par dose dans echantillon_100. Les indices sont unique(round(linspace(0, N−1, 100))). Le journal de cet échantillon va du 2026-12-10T19:28:42Z au 2026-12-11T00:21:07Z, durée 17 545,01 s. Les deux stocks ont une intersection d'identifiants vide. Le code de l'échantillon écrit qu'il n'écrit pas dans paires/y."
    )
    r.table(
        "2.4",
        "Stocks de paires, formes relues par l'audit",
        ["Stock", "Chemin", "Patients", "Coupes par dose"],
        [
            ["Complet dose 25 et 10", "outputs/partie_b/paires/y", "34", "11 011"],
            ["Échantillon dose 25 et 10", "outputs/partie_b/echantillon_100/y", "64", "6 400"],
            ["Total retenu", "bilan_global_dataset.csv", "98", "17 411"],
        ],
        "34 822 images simulées au total. C158 est absent des quatre dossiers. Des fichiers C157.npy.part de 128 octets restent à côté des volumes finaux et ne sont pas comptés.",
    )
    r.p(
        "Répartition : 34 complets en train, 34 échantillons en train, 15 échantillons en validation, 15 échantillons en test. Les patients d'apprentissage effectifs sont 68, soit les 69 du train moins C158. Validation et test ne contiennent que des échantillons de 100 coupes, pas des volumes complets. manifeste_selection.csv a 6 400 lignes acceptées, 34 lignes volume_complet_conserve et 1 ligne exclu_en_attente. manifeste_paires.csv a 12 800 lignes. paires/index.csv a 11 011 lignes, avec N0_dose25 = 6750 et N0_dose10 = 2700."
    )
    r.p(
        "Le manifeste d'envoi train et validation, outputs/cloud_preparation/manifeste_train_validation.csv, a 256 lignes : 83 patients × 3 rôles (clean, dose25, dose10) et 7 métadonnées. L'intersection des volumes avec test.txt est vide. Le fichier test.txt est néanmoins listé parmi les métadonnées. L'archive temp/medrestore_train_val.zip pèse 15 394 863 775 octets, horodatage 12 décembre 2026, et n'a pas été rouverte par l'audit. L'archive du test scellé, outputs/cloud_preparation/envoi_test_scelle/medrestore_va_test_scelle.zip, pèse 2 048 930 396 octets, horodatage 14 décembre 2026, et n'a pas été extraite. Le manifeste scellé annonce 45 volumes, 15 patients, trois rôles."
    )

    r.h(3, "2.3.4 Lignes de base : dose contre net, avant tout réseau")
    r.p(
        "Les métriques suivantes comparent y à x sur les 17 411 coupes alignées de chaque dose. data_range = 1. Le RMSE est dans l'échelle normalisée. Source : outputs/partie_b/rapport_metriques.json et metriques_par_coupe.csv, 34 822 lignes de données. Le passage a duré 879,937 s. Le rapport déclare 0 voxel hors [0, 1] pour clean, dose25 et dose10. L'audit n'a pas refait ce passage sur les 34 822 images ; il a relu quatre fichiers, dont les doses de C219 et de C009, tous dans [0, 1]."
    )
    r.table(
        "2.5",
        "Ligne de base cohorte, dose simulée contre coupe nette, n = 17 411 par dose",
        ["Dose", "PSNR moy.", "PSNR méd.", "PSNR σ", "SSIM moy.", "RMSE moy."],
        [
            ["25 %, N0 = 6750", "23,28326837", "23,87195897", "3,89959447", "0,415144", "0,07600237"],
            ["10 %, N0 = 2700", "19,92669837", "20,09254408", "3,54524624", "0,28894648", "0,10947494"],
        ],
        "RMSE dose 25 : médiane 0,06403273, min 0,00519297, max 0,20566962. RMSE dose 10 : médiane 0,0989402, min 0,00808287, max 0,22767224. SSIM dose 25 de 0,09651658 à 0,917485. SSIM dose 10 de 0,07118647 à 0,81674934. PSNR dose 25 de 13,73659716 à 45,69168793.",
    )
    r.table(
        "2.6",
        "Même ligne de base par split, toujours dose contre net",
        ["Split", "n", "PSNR 25", "PSNR 10", "SSIM 25", "SSIM 10", "RMSE 25", "RMSE 10"],
        [
            ["train", "14411", "23,25913887", "19,94677022", "0,4151198", "0,28973099", "0,07656839", "0,10942562"],
            ["validation", "1500", "23,7774129", "20,18418374", "0,43405622", "0,30051838", "0,07016251", "0,1055583"],
            ["test", "1500", "23,02094401", "19,476376", "0,39646434", "0,26983755", "0,07640429", "0,11386547"],
        ],
        "Les moyennes du test sont la ligne de base à battre par un futur débruiteur sur ces 1 500 coupes 256 × 256. Elles ne sont pas des scores de version A, B ou C. Un PSNR de patch 128 ne se soustrait pas directement à ces chiffres.",
    )
    r.p(
        "Un test de Wilcoxon bilatéral est calculé sur les moyennes par patient, dose 25 contre dose 10, sans correction de multiplicité, et non coupe par coupe. La statistique vaut 0,0 pour le PSNR, la SSIM et le RMSE, sur le global (98 patients, p = 8,33039747348591×10⁻¹⁸), le complet (34, p = 1,1641532182693481×10⁻¹⁰), l'échantillon (64, p = 3,5254980732707397×10⁻¹²), le train (68, p = 7,64105456650688×10⁻¹³), la validation et le test (15 patients chacun, p = 6,103515625×10⁻⁵). La différence moyenne de PSNR par patient, dose 25 moins dose 10, vaut 3,4256811 sur le global. La statistique 0 signifie que, sur ces moyennes patient, la dose 25 % est au moins aussi bonne que la dose 10 % pour chaque patient du test de rangs tel qu'il a été calculé. Le fichier ne contient pas la liste des signes patient par patient."
    )
    r.table(
        "2.7",
        "Prototype d'une coupe, C219 index 172, à ne pas confondre avec la cohorte",
        ["Cas", "N0", "PSNR", "SSIM", "RMSE"],
        [
            ["sans bruit", "—", "35,5557634322", "0,963883226953", "0,0166806061555"],
            ["dose 25 %", "6750", "25,305788438", "0,547476670011", "0,054288842"],
            ["dose 10 %", "2700", "21,7677981762", "0,398298111381", "0,0815849574168"],
        ],
        "Source : outputs/partie_b/prototype_C219_slice172/metriques.csv. Le RMSE en UH de fenêtre de cette coupe à la dose 25 vaut 108,577684, soit le RMSE normalisé multiplié par 2000.",
    )

    r.h(3, "2.3.5 Figures de la simulation")
    r.p(
        "Les figures de outputs/partie_b/figures sont au nombre de 8 : comparaison de doses, histogrammes, cartes d'erreur, distributions et boîtes de PSNR et de SSIM, synthèse. Huit figures du 8 décembre 2026 portent sur C219 index 172. Six figures sont dans le pilote, onze dans le dossier du prototype. Ce ne sont pas des sorties de réseau. Les cadres suivants réservent leur place dans le mémoire ; les fichiers sources existent."
    )
    r.fig(
        "2.13",
        "Coupes CLEAN, dose 25 % et dose 10 %",
        "Insérer la planche 01_comparaison_doses.png : même coupe, trois niveaux, échelle grise [0, 1].",
        "La dose 10 % est plus bruitée que la dose 25 % sur les métriques de cohorte. L'image reste une simulation.",
        "F:/MedRestore_Gen/outputs/partie_b/figures/01_comparaison_doses.png",
        "Partie 2",
    )
    r.fig(
        "2.14",
        "Cartes de différence absolue entre la dose et la coupe nette",
        "Insérer 03_cartes_erreurs.png et, si la planche d'analyse visuelle est retenue, 04_absolute_difference_maps.png.",
        "La carte montre le résidu de simulation |y − x|, avant tout réseau. Elle n'est pas une carte d'erreur de restauration.",
        "F:/MedRestore_Gen/outputs/partie_b/figures/03_cartes_erreurs.png",
        "Partie 2",
    )
    r.fig(
        "2.15",
        "Histogrammes d'intensités CLEAN et doses",
        "Insérer 02_histogrammes_intensites.png.",
        "Histogrammes de la partie B. Échelle normalisée du projet.",
        "F:/MedRestore_Gen/outputs/partie_b/figures/02_histogrammes_intensites.png",
        "Partie 2",
    )
    r.fig(
        "2.16",
        "Distributions de PSNR et de SSIM de la simulation",
        "Insérer 04_distribution_psnr.png et 05_distribution_ssim.png.",
        "Distributions dose contre net, 17 411 coupes par dose. Ce ne sont pas des distributions de modèles.",
        "F:/MedRestore_Gen/outputs/partie_b/figures/04_distribution_psnr.png et 05_distribution_ssim.png",
        "Partie 2",
    )
    r.fig(
        "2.17",
        "Boîtes à moustaches du PSNR et de la SSIM de la simulation",
        "Insérer 06_boxplot_psnr.png et 07_boxplot_ssim.png.",
        "Même périmètre que le tableau 2.5.",
        "F:/MedRestore_Gen/outputs/partie_b/figures/06_boxplot_psnr.png et 07_boxplot_ssim.png",
        "Partie 2",
    )
    r.fig(
        "2.18",
        "Planche de synthèse de la partie B",
        "Insérer 08_synthese_partie_b.png.",
        "Synthèse visuelle du bruit simulé. Aucun checkpoint n'y est appliqué.",
        "F:/MedRestore_Gen/outputs/partie_b/figures/08_synthese_partie_b.png",
        "Partie 2",
    )
    r.fig(
        "2.19",
        "Sinogrammes et reconstructions du prototype C219, index 172",
        "Insérer une ou deux figures du dossier figures_analyse_bruit_20261208 ou du prototype : sinogramme sans bruit, sinogrammes bruités, FBP.",
        "Périmètre d'une coupe. Les PSNR 35,56, 25,31 et 21,77 dB de cette coupe ne remplacent pas les moyennes de cohorte.",
        "F:/MedRestore_Gen/outputs/partie_b/figures_analyse_bruit_20261208 et outputs/partie_b/prototype_C219_slice172",
        "Partie 2",
    )

    r.h(3, "2.3.6 Patient C158")
    r.p(
        "C158 est dans train.txt. Il est absent des quatre dossiers de paires et du bilan de 98 patients. Le statut écrit est EXCLU_EN_ATTENTE, motif : exclu par l'option d'exclusion, en attente de décision scientifique. L'anomalie est décrite dans outputs/partie_b/paires/rapports/anomalie_C158.md. L'audit a relu les coupes 0 à 6 du NPY net : les indices 0 à 4 sont exactement nuls, écart-type 0, fraction de zéros 1. L'indice 5 a un maximum 0,0010000000474974513. L'indice 6 a un maximum 0,02388281375169754. Dans la fenêtre du projet, ces premières coupes sont de l'air. La FBP sans bruit est alors constante et la corrélation centrée n'est pas définie. Le contrôle n'a pas été désactivé. Aucune décision de réinclusion ou d'exclusion définitive n'est enregistrée au-delà de ce statut. Le même phénomène n'a pas été quantifié sur les 98 autres patients dans l'audit."
    )
    r.fig(
        "2.20",
        "Coupes d'air de C158 dans la fenêtre du projet",
        "Afficher les coupes 0 à 6 de data/processed/C158.npy, avec min, max et écart-type. Les cinq premières sont uniformément nulles.",
        "C158 reste dans le split train de la Partie A et hors des paires. Le jeu d'apprentissage effectif compte 98 patients tant que ce statut demeure.",
        "F:/MedRestore_Gen/data/processed/C158.npy et outputs/partie_b/paires/rapports/anomalie_C158.md",
        "Partie 2",
    )

    r.h(2, "2.4 Comparaison 512 × 512 et 256 × 256")
    r.h(3, "2.4.1 Question posée et ce qu'elle n'est pas")
    r.p(
        "Le 15 décembre 2026, dix coupes thoraciques pleine dose déjà sur le disque ont été comparées avant et après le redimensionnement du projet. Aucun téléchargement, aucun réentraînement et aucun débruitage n'ont été lancés. Il n'existe pas de volume 512 précalculé : data/processed est déjà en 256. Le 512 utilisé est relu depuis le DICOM, fenêtré comme le projet, et arrêté avant le redimensionnement. Le contrôle d'appariement est chiffré : sur les dix coupes, ce 512 redescendu en 256 avec le même bilinéaire coïncide avec le NPY stocké, écart maximal 0. La version de Pillow qui a créé les NPY n'a pas été retrouvée dans les journaux. Pillow 12.3.0, sur la machine de cette exécution, reproduit les dix coupes stockées avec un écart maximal de 0."
    )
    r.p(
        "Tout le calcul oppose le 512 fenêtré au 256 stocké remonté en 512 par le même appel Pillow, taille 512, sans clip supplémentaire. Sur ces dix coupes, la remontée est restée dans [0, 1]. Ce n'est pas l'inverse mathématique du sous-échantillonnage : un filtre bilinéaire de facteur 2 supprime des fréquences que la remontée ne recrée pas. data_range vaut 1 pour le PSNR et la SSIM. La SSIM de scikit-image 0.26.0 est appelée avec win_size = 7 et gaussian_weights = False. Les versions de l'exécution sont Python 3.11.9, NumPy 2.4.6, Pillow 12.3.0, pydicom 3.0.2, scikit-image 0.26.0 et SciPy 1.17.1. La commande de reproduction est le script outputs/comparaison_resolution/generer_comparaison.py, avec TEMP, TMP et MPLCONFIGDIR vers F:/MedRestore_Gen/temp."
    )
    r.p(
        "Cette section mesure le résidu du redimensionnement dans la fenêtre du projet. Elle ne mesure pas un score diagnostique. Elle ne mesure pas un score de débruitage. Aucun modèle n'a été exécuté. Les métriques qu'un réseau calculera plus tard contre la cible 256 ne voient pas l'information retirée ici, en amont de la simulation de dose et de l'entraînement."
    )

    r.h(3, "2.4.2 Échantillon")
    r.p(
        "Sept patients d'entraînement et trois de validation. Aucun patient du test scellé. La position dans la pile est une fraction fixe de l'index. Une recherche de ±20 coupes était prévue si la cible contenait trop peu de tissu ; les dix cibles ont été gardées telles quelles. L'ordre suit z croissant, des bases (C219, C001) au thorax moyen puis au thorax supérieur (C098, C295). Les patients cités pour les zooms de structures fines sont C180, C098 et C280 ; ils font partie des dix."
    )
    r.table(
        "2.8",
        "Dix coupes de la comparaison 512 contre 256, valeurs du rapport et du CSV",
        ["#", "Patient", "Split", "Index", "Pixel mm", "MAE", "RMSE", "PSNR", "SSIM"],
        [
            ["01", "C219", "train", "69 / 344", "0,703", "0,0309", "0,0424", "27,44", "0,5993"],
            ["02", "C180", "train", "121 / 347", "0,775", "0,0123", "0,0232", "32,69", "0,9054"],
            ["03", "C145", "train", "158 / 316", "0,662", "0,0143", "0,0267", "31,46", "0,8921"],
            ["04", "C002", "train", "181 / 280", "0,742", "0,0249", "0,0383", "28,34", "0,7061"],
            ["05", "C098", "train", "238 / 299", "0,775", "0,0136", "0,0255", "31,87", "0,8828"],
            ["06", "C246", "train", "152 / 363", "0,742", "0,0284", "0,0426", "27,42", "0,6715"],
            ["07", "C280", "train", "213 / 369", "0,742", "0,0379", "0,0508", "25,88", "0,5358"],
            ["08", "C001", "val", "94 / 314", "0,736", "0,0125", "0,0240", "32,38", "0,9011"],
            ["09", "C218", "val", "196 / 357", "0,742", "0,0240", "0,0387", "28,24", "0,7317"],
            ["10", "C295", "val", "217 / 303", "0,664", "0,0242", "0,0373", "28,57", "0,7366"],
        ],
        "Les index sont index_dans_npy sur n_coupes du CSV. Le tableau du rapport écrit parfois le dénominateur N−1, cohérent avec la fraction d'index. Les décimales affichées suivent rapport_comparaison.md ; les valeurs à huit décimales sont dans metriques_comparaison.csv. Noyaux lus dans ce rapport : B50f pour C219, C002, C246, C280, C218, C295 ; STANDARD pour C180, C145, C001 ; CHST pour C098. Le sidecar C219 confirme B50f.",
    )

    r.h(3, "2.4.3 Nombres exacts, vérifiés dans le JSON")
    r.p(
        "Le résumé de mesures_comparaison.json donne les moyennes suivantes, qui confirment les arrondis du rapport de comparaison. MAE moyenne 0,022302503800699237, arrondie 0,0223, soit 44,60500760139847 UH de fenêtre, arrondies 44,6. RMSE moyenne 0,03495431273223609, arrondie 0,0350, soit 69,90862546447218 UH de fenêtre. PSNR moyen des dix coupes 29,4302530264547 dB, arrondi 29,43 dB. PSNR calculé sur la MSE moyenne, champ psnr_groupe_db, 28,851226236074794 dB, arrondi 28,85 dB. SSIM moyenne 0,7562551219261209, arrondie 0,756. Minimum de SSIM 0,5358094112713728 sur C280, arrondi 0,536. Maximum de SSIM 0,9054324669588255 sur C180, arrondi 0,905."
    )
    r.p(
        "La médiane de l'écart absolu, moyenne des dix abs_p50 du CSV, vaut 0,014034762, arrondie 0,0140 dans le rapport, soit 28 UH de fenêtre. Le maximum absolu parmi les dix coupes vaut 0,8334482461214066, sur C218, arrondi 0,83. C'est un pire pixel, pas l'erreur typique. C280 atteint 0,8263069987297058. La moyenne des maxima vaut 0,5172347784042358."
    )
    r.p(
        "Les fractions de pixels ont été confirmées en moyennant les dix lignes du CSV. La fraction au-dessus de 0,01 vaut 0,5743, soit 57,4 % (20 UH de fenêtre). La fraction au-dessus de 0,025 vaut 0,2929, soit 29,3 % (50 UH). La fraction au-dessus de 0,05 vaut 0,1165, soit 11,6 % (100 UH). Ces pourcentages du rapport de comparaison sont donc ceux des fichiers. Le MAE hors air, pixels du 512 strictement supérieurs à 0,02 soit un UH fenêtré supérieur à −960, moyenne 0,026056962311750746. Le MAE sur le quartile de gradient le plus élevé, hors air, moyenne 0,04432571637654372, arrondi 0,0443, soit environ 89 UH de fenêtre. Sur le reste de ces pixels, 0,01996724268989379, arrondi 0,0200, soit environ 40 UH. Le MAE dans la fenêtre de zoom 128 × 128 moyenne 0,03135710361756239."
    )
    r.table(
        "2.9",
        "Résumé vérifié de la comparaison 512 contre 256, dix coupes",
        ["Grandeur", "Valeur fichier", "Lecture"],
        [
            ["MAE", "0,02230250", "44,6 UH de fenêtre"],
            ["Médiane abs. moyenne", "0,01403476", "28 UH de fenêtre"],
            ["RMSE", "0,03495431", "69,9 UH de fenêtre"],
            ["PSNR moyen", "29,43025 dB", "moyenne des dix PSNR"],
            ["PSNR groupé", "28,85123 dB", "à partir de la MSE moyenne"],
            ["SSIM", "0,75626", "de 0,5358 (C280) à 0,9054 (C180)"],
            ["|écart| max", "0,83345", "pire pixel, coupe C218"],
            ["Pixels > 0,01 / 0,025 / 0,05", "57,4 % / 29,3 % / 11,6 %", "moyenne des dix fractions"],
            ["Pixel natif", "0,662 à 0,775 mm", "après resize 1,324 à 1,551 mm"],
        ],
        "Source : outputs/comparaison_resolution/mesures_comparaison.json, champ resume, et metriques_comparaison.csv. Plafond d'affichage des cartes : percentile 99 groupé 0,13629385828971863.",
    )
    r.p(
        "Les forts gradients portent l'écart : bords osseux, plèvre, parois bronchiques, vaisseaux périphériques. Les plages homogènes restent plus proches. Dans le poumon texturé, la carte montre aussi un mouchetis, parce que le bilinéaire lisse le bruit de reconstruction en même temps que les fins marquages. Ces deux parts ne sont pas séparées par un estimateur supplémentaire. Les grands contours restent visibles à 256 : paroi, médiastin, cœur, trachée, bronches principales, côtes et rachis, plus flous. Les branches périphériques perdent du contraste. Une structure d'un à deux pixels natifs est moyennée avec ses voisins. Cette comparaison ne compte pas les vaisseaux disparus et ne donne pas une sensibilité de détection."
    )
    r.p(
        "Les quatre SSIM les plus basses sont des coupes Siemens de noyau B50f, noyau net. Les trois coupes GE STANDARD sont les trois SSIM les plus hautes. L'anatomie change en même temps que le noyau : ce n'est pas une comparaison de noyaux à anatomie fixée. C'est cohérent avec le fait qu'un noyau net contient plus de hautes fréquences, bruit compris, pour le bilinéaire à moyenner. Une SSIM de 0,90 sur C180 et C001 coexiste avec des vaisseaux fins visiblement adoucis dans le zoom. La ressemblance d'ensemble ne veut pas dire que les images sont interchangeables."
    )
    r.fig(
        "2.21",
        "Planche des dix coupes 512, 256 et remontée",
        "Insérer planche_comparative.png. Ordre C219, C180, C145, C002, C098, C246, C280, C001, C218, C295. Échelle grise [0, 1].",
        "Sept train, trois validation, aucun test. Le 256 affiché en plus proche voisin montre la grille de pixels.",
        "F:/MedRestore_Gen/outputs/comparaison_resolution/planche_comparative.png",
        "Partie 2",
    )
    r.fig(
        "2.22",
        "Cartes d'erreur de résolution et histogramme groupé",
        "Insérer carte_erreur.png. Échelle commune bornée au percentile 99 groupé 0,1363. Histogramme en échelle logarithmique.",
        "L'histogramme est dominé par les petits écarts et a une queue jusqu'au plafond d'affichage. Les maxima réels vont de 0,33 à 0,83.",
        "F:/MedRestore_Gen/outputs/comparaison_resolution/carte_erreur.png",
        "Partie 2",
    )
    r.fig(
        "2.23",
        "Coupe à plus faible SSIM, C280, noyau B50f",
        "Insérer comparaison_07.png : 512, 256 plus proche voisin, 256 remonté, carte, zoom. SSIM 0,5358, MAE 0,0379, PSNR 25,88 dB.",
        "Le zoom 512 sépare des branches fines. Le 256 les élargit. La carte est lumineuse dans presque tout le poumon.",
        "F:/MedRestore_Gen/outputs/comparaison_resolution/comparaison_07.png",
        "Partie 2",
    )
    r.fig(
        "2.24",
        "Coupe à plus forte SSIM, C180, noyau STANDARD",
        "Insérer comparaison_02.png. SSIM 0,9054, MAE 0,0123, PSNR 32,69 dB. Zoom dans le poumon près du médiastin.",
        "Le dessin général est conservé. Les vaisseaux fins du zoom restent présents et moins nets.",
        "F:/MedRestore_Gen/outputs/comparaison_resolution/comparaison_02.png",
        "Partie 2",
    )
    r.fig(
        "2.25",
        "Sommets et trachée, C098",
        "Insérer comparaison_05.png. SSIM 0,8828, MAE 0,0136, PSNR 31,87 dB, noyau CHST, pixel natif 0,775 mm.",
        "La trachée et la paroi restent lisibles. Le zoom du sommet montre des marquages ponctuels moins séparés à 256.",
        "F:/MedRestore_Gen/outputs/comparaison_resolution/comparaison_05.png",
        "Partie 2",
    )
    r.p(
        "Les limites de cette étude sont écrites dans le rapport de comparaison et reprises ici. L'échantillon compte 10 coupes et 10 patients sur 99, choix déterministe le long de z, pas un tirage aléatoire, pas la cohorte entière. Le test scellé n'est pas utilisé. Le clip de fenêtre est antérieur au resize, donc le contraste perdu par la fenêtre n'est pas mesuré. L'épaisseur selon z n'entre pas dans la comparaison. Le zoom du 256 natif prend le bloc de coordonnée entière divisée par 2 ; la phase exacte des échantillons Pillow peut différer d'une fraction de pixel, tandis que les métriques portent sur les matrices complètes. C295 a été apparié par SOP Instance UID."
    )
    r.p(
        "Conséquence pour la suite du projet. Le 256 est la résolution de travail déjà figée. L'écart mesuré est assez grand pour interdire de traiter cette matrice comme la matrice native. Les organes et les contours principaux restent exploitables pour un débruitage défini sur cette grille. Les petites structures sont sous-représentées. Toute conclusion sur la qualité d'un débruiteur devra dire contre quelle cible elle est calculée : la coupe 256, qui a déjà perdu l'information quantifiée ici."
    )
    r.page_break()
