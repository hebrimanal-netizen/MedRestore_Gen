# -*- coding: utf-8 -*-
"""Partie 1 — thématique, physique, objectifs et architecture réelle."""


def rediger_partie_1(r) -> None:
    r.h(1, "Partie 1 — Thématique et architecture")

    r.h(2, "1.1 Thématique")
    r.p(
        "La thématique du projet est la restauration d'images de tomodensitométrie thoracique lorsque le nombre de photons diminue. En pratique clinique, réduire la dose diminue l'exposition du patient et dégrade le rapport signal à bruit des projections. Le dépôt MedRestore Gen aborde cette question comme un problème d'apprentissage supervisé sur paires, à partir d'acquisitions pleine dose déjà reconstruites. Le nom opérationnel du travail, lu dans l'organisation du dépôt et dans l'audit du 15 décembre 2026, est MedRestore Gen. Aucun fichier de page de garde institutionnelle n'était présent à la racine au moment de cet audit ; le présent rapport tient lieu de document de synthèse pour la soutenance."
    )
    r.p(
        "Le cadre scientifique retenu est celui des modèles génératifs de diffusion conditionnels, déclinés en trois formulations appelées versions A, B et C. Elles partagent une capacité de réseau identique. Elles diffèrent par la grandeur diffusée et, pour C seulement, par la fonction de perte. Cette progression est écrite dans le code de src/partie_c et dans les fichiers YAML de configs. Elle constitue le fil conducteur des parties 3 à 5."
    )

    r.h(2, "1.2 Énoncé du problème")
    r.p(
        "Les coupes téléchargées sont des reconstructions axiales pleine dose du thorax. Le dépôt ne contient pas de paires cliniques basse dose appariées aux mêmes coupes et aux mêmes instants. La grandeur observée par le réseau, notée y, est donc produite par une chaîne de simulation appliquée à la coupe nette x. Le problème d'apprentissage s'écrit : estimer x à partir de y, pour deux niveaux de dose simulée, 25 % et 10 % d'un photon count de référence imposé."
    )
    r.p(
        "L'objectif principal, tel qu'il est codé, est d'apprendre ce débruiteur conditionnel sur des patchs de 128 × 128 extraits de coupes de 256 × 256 déjà normalisées dans [0, 1]. L'image de travail n'est pas la matrice DICOM native de 512 × 512. Cette distinction est mesurée dans la partie 2.4 et conditionne l'interprétation de toute métrique ultérieure."
    )
    r.p(
        "Deux doses sont codées de façon entière. La référence imposée vaut N0,ref = 27 000. La dose 25 % utilise N0 = 27 000 × 25 // 100 = 6 750. La dose 10 % utilise N0 = 2 700. Ces entiers sont dans medrestore/generer_paires.py, dans medrestore/simuler_bruit.py et dans outputs/partie_b/rapport_metriques.json. Le fichier config/bruit.json porte, pour le prototype d'une coupe, le champ n0_statut égal à initial_non_valide. N0 est un paramètre de simulation imposé. Il n'est pas une calibration dosimétrique validée dans ce dépôt, et il n'est pas une dose absorbée en milligray."
    )

    r.h(2, "1.3 Physique du scanner, dose et bruit")
    r.p(
        "Une coupe tomodensitométrique est une estimation de l'atténuation des rayons X dans le plan axial. L'échelle de Hounsfield fixe conventionnellement l'eau à 0 UH et l'air à environ −1000 UH. Les coefficients d'atténuation linéaires sont ramenés à celui de l'eau. Le nombre de photons détectés suit, dans le modèle utilisé ici, une loi de Poisson dont l'espérance décroît exponentiellement avec l'intégrale d'atténuation le long du rayon. Lorsque cette espérance baisse, la variance relative augmente : le bruit de projection est plus fort à faible dose, et la rétroprojection filtrée le répartit dans l'image sous forme d'un bruit spatialement corrélé, plus visible dans les régions atténuantes."
    )
    r.p(
        "La chaîne codée ne repart pas des projections brutes du constructeur. Elle repart de l'image déjà reconstruite, fenêtrée et réduite. Elle reconstruit une intégrale approchée, calcule un sinogramme par transformée de Radon, y ajoute un bruit de Poisson, repasse au logarithme, puis reconstruit par FBP à filtre rampe. Ce modèle capture le mécanisme photonique de premier ordre et le lissage de la rampe. Il laisse de côté le durcissement de faisceau, le bruit électronique, la forme exacte du filtre de reconstruction du constructeur, le courant du tube et le bow-tie. La partie 2.3 donne les équations exactement telles qu'elles sont écrites."
    )
    r.p(
        "Les méthodes classiques de débruitage — filtres linéaires, diffusion anisotrope, moyennes non locales, régularisation sur le sinogramme — réduisent la variance au prix d'un compromis explicite avec les contours. Sur des structures d'un à deux pixels, ce compromis efface le détail en même temps que le bruit. L'intérêt d'un apprentissage profond est d'estimer une application conditionnelle y ↦ x à partir d'exemples, plutôt que d'imposer un seul filtre pour toute l'image. L'intérêt d'un modèle de diffusion est de décomposer cette estimation en une suite de petits pas de débruitage gaussien, conditionnés par y, au lieu d'une régression directe unique. Le dépôt implémente cette seconde voie. Il n'implémente pas, dans les sources relues, un réseau résiduel de régression directe qui servirait de témoin entraîné."
    )

    r.h(2, "1.4 Motivation du résidu conditionnel et des contours")
    r.p(
        "L'image dégradée y contient déjà l'anatomie visible : paroi, médiastin, os, gros vaisseaux. Demander au réseau de redessiner toute la coupe, comme le fait la version A en diffusant x, lui fait porter à la fois la structure conservée et la correction du bruit. La version B isole la correction. Le résidu observé est r0 = x − y. Le processus de diffusion bruit ce résidu, et le réseau prédit le bruit gaussien ajouté, conditionné par y. La restauration s'écrit x̂ = y + r̂0. Cette formulation est celle de src/partie_c/version_b/diffusion.py et de docs/version_b_methodology.md. Elle reste une hypothèse de modélisation tant qu'une évaluation d'image ne l'a pas comparée à l'identité x̂ = y et à une version A entraînée."
    )
    r.p(
        "La version C conserve cette reconstruction et ajoute une contrainte sur les interfaces. Le débruitage peut lisser les parois bronchiques, la plèvre et les bords osseux tout en améliorant une erreur quadratique globale. La perte de contours compare la magnitude de Sobel de x̂ à celle de x. Sobel est retenu dans losses.py parce qu'il est différentiable, local, peu coûteux en 128 × 128, et sensible aux interfaces. La contrainte n'ajoute aucun paramètre au U-Net. Son poids λ est un hyperparamètre, choisi hors test. La motivation est donc de pénaliser un désaccord de gradient pendant l'apprentissage. Elle ne remplace pas une lecture visuelle des structures fines, et elle ne constitue pas un critère diagnostique."
    )

    r.h(2, "1.5 Objectifs et contributions effectivement réalisées")
    r.p("Les objectifs écrits dans le code et dans les configurations sont les suivants.")
    r.bullets(
        [
            "Constituer une cohorte thorax TCIA, fenêtrée, normalisée et partitionnée par patient.",
            "Construire des paires nettes et bruitées à deux doses, sans mélanger volumes complets et échantillon de 100 coupes.",
            "Version A : DDPM conditionnel qui prédit le bruit ε ajouté à x.",
            "Version B : même calendrier, diffusion du résidu r0 = x − y, restauration x̂ = y + r̂0.",
            "Version C : formulation de B plus une perte de contours de Sobel pondérée par λ.",
            "Choisir le checkpoint sur la perte de validation, et n'ouvrir le test qu'après ce choix.",
        ]
    )
    r.p(
        "Au 15 décembre 2026, les contributions réalisées et vérifiées sont la cohorte, la partition, les paires de 98 patients, les métriques dose contre net, le code des trois versions, le test de fumée de A, les tests CPU de B et de C, le choix documenté de λ = 0,01 sur réseau non entraîné, le checkpoint d'entraînement B d'époque 9, et la comparaison quantitative 512 contre 256 sur dix coupes. L'évaluation finale sur le test scellé, l'entraînement complet de A et l'entraînement de C ne sont pas des contributions attestées par des fichiers de résultats. Le détail figure dans les parties 3, 4 et 7."
    )

    r.h(2, "1.6 Architecture générale du système")
    r.p(
        "Le système se lit comme une chaîne à sens unique, du fichier DICOM jusqu'au checkpoint, avec un verrou sur le test. Les pixels bruts restent dans data/raw. Les volumes normalisés restent dans data/processed. Les images simulées restent dans outputs/partie_b, dans deux stocks qui ne se recouvrent pas. Les chargeurs des versions A, B et C lisent le net dans data/processed et la dose soit dans paires/y, soit dans echantillon_100/y. Le test n'est construit que si l'appel porte l'usage evaluation_finale. Le meilleur checkpoint est choisi sur une perte de validation, pas sur le PSNR du test."
    )
    r.fig(
        "1.1",
        "Architecture générale de MedRestore Gen",
        "Schéma en cinq blocs horizontaux : (1) DICOM TCIA 512×512 pleine dose thorax ; (2) HU, fenêtre [−1000, 1000], normalisation, bilinéaire vers 256, NPY float32, split patient graine 42 ; (3) Radon 360 angles, Poisson N0 = 6750 et 2700, log plancher 1, FBP rampe, clip [0, 1], stocks complet et échantillon ; (4) patchs 128×128, U-Net 2 canaux vers 1 canal, diffusion A ou résiduelle B/C ; (5) checkpoint choisi sur validation, test scellé non ouvert. Flèches uniquement dans ce sens. Indiquer C158 hors des paires.",
        "Chaîne réelle du dépôt au 15 décembre 2026. La faible dose est simulée. Le test n'alimente pas l'apprentissage.",
        "À dessiner d'après medrestore/donnees_partition.py, medrestore/generer_paires.py, src/partie_c/version_*/dataset.py. Aucun schéma général n'est déjà enregistré dans outputs/.",
        "Partie 1",
    )
    r.table(
        "1.1",
        "Rôle des dossiers principaux, relu dans l'audit du 15 décembre 2026",
        ["Chemin", "Rôle vérifié"],
        [
            ["data/raw", "99 dossiers patients et catalogue_series.csv"],
            ["data/processed", "99 volumes NPY et 99 sidecars meta.json"],
            ["data/splits", "train, validation, test, protocole.json, graine 42"],
            ["medrestore", "Extraction DICOM, simulation, génération des paires"],
            ["src/partie_c", "Code séparé des versions A, B et C"],
            ["configs", "YAML A local, A cloud, A Colab, B et C"],
            ["outputs/partie_b", "Paires, métriques de dose, figures de bruit"],
            ["outputs/partie_c/version_a", "Fumée locale de A, pas un entraînement complet"],
            ["outputs/cloud/version_b", "Checkpoint d'entraînement B, sans historique"],
            ["outputs/cloud/version_c", "Calibration de λ et tests CPU, sans poids entraînés"],
            ["outputs/comparaison_resolution", "Étude 512 contre 256 du 15 décembre 2026"],
        ],
        "Il n'existe pas de dossier outputs/cloud/version_a.",
    )

    r.h(2, "1.7 U-Net conditionnel implémenté")
    r.p(
        "Les trois versions n'utilisent pas un U-Net générique copié d'un tutoriel. Le schéma ci-dessous suit les classes UNetConditionnel (version A, unet.py) et UNetResiduelConditionnel (versions B et C, model.py). Les trois classes ont la même géométrie. Un contrôle CPU du 15 décembre 2026, sur des tenseurs nuls de lot 2 et de taille 128, avec PyTorch 2.13.0+cpu, a confirmé 5 908 321 paramètres pour chacune des trois instantiations, une sortie (2, 1, 128, 128) et les formes intermédiaires du tableau 1.3. Ce contrôle ne mesure aucune qualité d'image et n'a chargé aucun poids de checkpoint."
    )
    r.p(
        "L'entrée du réseau est la concaténation, sur la dimension des canaux, de l'état bruité du processus et de la condition y. Cela fait 2 canaux. La première convolution, noyau 3 × 3, padding 1, les porte à 32 canaux, canaux_base. La sortie est 1 canal : la prédiction de ε. Le pas de diffusion t entre par un embedding sinusoïdal de dimension 128, puis par un perceptron à deux couches linéaires de largeur 512, activées par SiLU. Le contrôle CPU a observé un tenseur de temps de forme (2, 512), ce qui correspond à dimension_temps × 4."
    )
    r.eq(
        "1.1",
        "e(t) = MLP( sin(t · ω), cos(t · ω) )    avec    dim(e) = 512",
        "ω est la pulsation du code : exposant = −ln(10000) · k / 64 pour k = 0 … 63. Le MLP est Linear(128, 512), SiLU, Linear(512, 512).",
    )
    r.p(
        "Chaque bloc résiduel enchaîne une normalisation de groupe, une SiLU, une convolution 3 × 3, l'ajout du temps projeté linéairement sur le nombre de canaux de sortie, une seconde normalisation, une SiLU, une seconde convolution 3 × 3, puis un raccourci. Le raccourci est l'identité si le nombre de canaux est inchangé, et une convolution 1 × 1 sinon. Le nombre de groupes de la GroupNorm est le plus grand parmi 8, 4, 2 et 1 qui divise le nombre de canaux. Pour 32, 64 et 128 canaux, ce nombre vaut 8."
    )
    r.eq(
        "1.2",
        "h₁ = Conv₃(SiLU(GN(x))) + Linear(SiLU(e))    ;    sortie = Conv₃(SiLU(GN(h₁))) + Raccourci(x)",
        "L'ajout du temps est diffusé sur toute la carte spatiale. Il n'y a pas d'attention dans les blocs résiduels.",
    )
    r.fig(
        "1.2",
        "Bloc résiduel et injection du temps, tels que codés",
        "Boîte BlocResidual : GroupNorm, SiLU, Conv 3×3, addition du vecteur temps projeté, GroupNorm, SiLU, Conv 3×3, somme avec le raccourci Identity ou Conv 1×1. À côté, EmbeddingTemporel : sinus et cosinus de dimension 128, puis MLP vers 512.",
        "Schéma fidèle à BlocResidual et EmbeddingTemporel. Initialisation Kaiming normale sur les convolutions (non-linéarité relu dans l'appel d'init) et Xavier uniforme sur les linéaires. Aucun poids préentraîné n'est chargé.",
        "src/partie_c/version_a/unet.py, lignes des classes EmbeddingTemporel et BlocResidual. Les fichiers model.py de B et de C recopient les mêmes classes.",
        "Partie 1",
    )
    r.p(
        "L'encodeur parcourt les multiplicateurs [1, 2, 4, 4], donc des largeurs 32, 64, 128 et 128. À chaque niveau, deux blocs résiduels sont empilés. Après les trois premiers niveaux, une convolution 3 × 3 de pas 2 réduit la résolution. Le goulot, à 16 × 16 et 128 canaux, contient un bloc résiduel, une attention spatiale, puis un second bloc résiduel. L'attention n'est placée qu'ici, parce que attention_au_goulot vaut true dans les cinq YAML. Elle calcule des requêtes, clés et valeurs par une convolution 1 × 1 vers 3C canaux, un produit QKᵀ / √C, un softmax, puis une projection 1 × 1 ajoutée en résidu."
    )
    r.eq(
        "1.3",
        "Attention(x) = x + Conv₁( softmax(Q Kᵀ / √C) V )",
        "Q, K et V viennent d'un découpage en trois du tenseur Conv₁×₁(GN(x)). C = 128 au goulot. Résolution spatiale 16 × 16 pour une entrée 128 × 128.",
    )
    r.fig(
        "1.3",
        "U-Net conditionnel réellement implémenté",
        "Diagramme encodeur-décodeur avec les formes mesurées au contrôle CPU, lot 2 : entrée concat (2, 2, 128, 128) ; conv d'entrée (2, 32, 128, 128) ; deux résiduels 32 ; down (2, 32, 64, 64) ; deux résiduels 64 ; down (2, 64, 32, 32) ; deux résiduels 128 ; down (2, 128, 16, 16) ; deux résiduels 128 ; goulot résiduel, attention, résiduel, toujours (2, 128, 16, 16). Décodeur : deux résiduels 128 à 16 avec sauts ; nearest ×2 et conv vers (2, 128, 32, 32) ; deux résiduels 128 ; nearest ×2 et conv vers (2, 128, 64, 64) ; deux résiduels 64 ; nearest ×2 et conv vers (2, 64, 128, 128) ; deux résiduels 32 ; GroupNorm, SiLU, conv vers (2, 1, 128, 128). Flèches de saut depuis chaque bloc résiduel d'encodeur, dans l'ordre inverse, concaténées avant le bloc décodeur correspondant.",
        "Formes obtenues le 15 décembre 2026 par un passage avant sur tenseurs nuls, version A. B et C ont le même graphe de modules. Les sauts sont des concaténations de canaux, pas des additions.",
        "Contrôle CPU décrit dans le texte, sources unet.py et model.py. Aucun fichier PNG de ce schéma n'existe encore.",
        "Partie 1",
    )
    r.p(
        "Le décodeur remonte les multiplicateurs à l'envers, [4, 4, 2, 1]. Pour chacun des deux blocs d'un niveau, le saut le plus récent est concaténé, puis un bloc résiduel ramène la largeur à canaux_base × multiplicateur. Entre les niveaux, l'agrandissement est un nearest-neighbor de facteur 2, suivi d'une convolution 3 × 3 qui conserve le nombre de canaux. Il n'y a pas de convolution transposée. La tête finale est GroupNorm, SiLU, convolution 3 × 3 vers 1 canal. Aucune activation finale de type sigmoid n'est appliquée à ε."
    )
    r.table(
        "1.2",
        "Hyperparamètres d'architecture communs aux YAML A, B et C",
        ["Paramètre", "Valeur"],
        [
            ["canaux_base", "32"],
            ["multiplicateurs", "[1, 2, 4, 4]"],
            ["blocs_residuels par niveau", "2"],
            ["attention_au_goulot", "true, une seule AttentionSpatiale"],
            ["dimension_temps", "128, MLP de sortie 512"],
            ["canaux d'entrée / sortie", "2 / 1"],
            ["taille_image / taille_source", "128 / 256"],
            ["paramètres", "5 908 321, 228 tenseurs dans les checkpoints A et B"],
            ["initialisation", "Kaiming conv, Xavier linéaire, biais à zéro"],
        ],
        "Le nombre de paramètres est dans smoke_test.json pour A, dans tests_cpu.json et dans le checkpoint pour B, et il a été recompté sur les trois classes le 15 décembre 2026.",
    )
    r.table(
        "1.3",
        "Formes observées au passage avant CPU, lot 2, entrée 128 × 128, tenseurs nuls",
        ["Étage", "Forme (N, C, H, W)"],
        [
            ["Concaténation puis conv d'entrée", "(2, 32, 128, 128)"],
            ["Encodeur niveau 32, deux blocs", "(2, 32, 128, 128)"],
            ["Descente", "(2, 32, 64, 64)"],
            ["Encodeur niveau 64, deux blocs", "(2, 64, 64, 64)"],
            ["Descente", "(2, 64, 32, 32)"],
            ["Encodeur niveau 128, deux blocs", "(2, 128, 32, 32)"],
            ["Descente", "(2, 128, 16, 16)"],
            ["Encodeur niveau 128, deux blocs", "(2, 128, 16, 16)"],
            ["Goulot : résiduel, attention, résiduel", "(2, 128, 16, 16)"],
            ["Décodeur 128 à 16, puis nearest et conv", "(2, 128, 32, 32)"],
            ["Décodeur 128 à 32, puis nearest et conv", "(2, 128, 64, 64)"],
            ["Décodeur 64 à 64, puis nearest et conv", "(2, 64, 128, 128)"],
            ["Décodeur 32", "(2, 32, 128, 128)"],
            ["Sortie ε", "(2, 1, 128, 128)"],
            ["Embedding de temps", "(2, 512)"],
        ],
        "Ces formes décrivent le graphe. Elles ne décrivent pas des images de patients.",
    )
    r.fig(
        "1.4",
        "Attention spatiale au goulot uniquement",
        "Une seule boîte AttentionSpatiale branchée entre milieu1 et milieu2, à 128 canaux et 16×16. Montrer GroupNorm, conv 1×1 vers 3×128, reshape, softmax(QKᵀ/√128), projection 1×1, résidu. Indiquer explicitement qu'aucun autre niveau n'a d'attention.",
        "Emplacement lu dans le forward : après le premier bloc de goulot, avant le second. Activée parce que attention_au_goulot est true.",
        "src/partie_c/version_a/unet.py, classe AttentionSpatiale. Contrôle CPU : le module attention émet (2, 128, 16, 16).",
        "Partie 1",
    )

    r.h(2, "1.8 Version A — diffusion de l'image nette")
    r.p(
        "La version A est la référence. Le processus diffuse la coupe nette. Le réseau prédit εθ(xt, y, t). La formulation nommée dans le code actuel est version_a_epsilon. Le calendrier utilisé par les YAML est linéaire. Un calendrier cosinus de Nichol et Dhariwal est codé dans diffusion.py et n'est pas sélectionné."
    )
    r.eq(
        "1.4",
        "β_t = linspace(10⁻⁴, 0,02, T = 1000)    ;    α_t = 1 − β_t    ;    ᾱ_t = ∏ α_s",
        "Valeurs mesurées par verifier_equations et copiées dans smoke_test.json : β₀ = 9,999999747378752×10⁻⁵, β_dernier = 0,019999999552965164, ᾱ₀ = 0,9998999834060669, ᾱ_dernier = 4,0358307160204276×10⁻⁵.",
    )
    r.eq(
        "1.5",
        "x_t = √(ᾱ_t) · x₀ + √(1 − ᾱ_t) · ε",
        "ε est gaussien standard. t est tiré uniformément dans {0, …, T−1}. L'espace YAML est image : x reste dans l'échelle stockée, sans recentrage vers [−1, 1].",
    )
    r.eq(
        "1.6",
        "L_A = MSE( εθ(x_t, y, t), ε )",
        "La prédiction du résidu x − y n'est pas implémentée dans le fichier de diffusion de A.",
    )
    r.eq(
        "1.7",
        "x̂₀ = clip_[0,1]( (x_t − √(1 − ᾱ_t) εθ) / √(ᾱ_t) )",
        "Le clip est actif parce que clip_x0 vaut true et espace vaut image. Le pas inverse DDPM utilise la moyenne postérieure habituelle, plus un bruit gaussien tant que t > 0. L'échantillonnage complet part d'un randn de la forme de y et descend de T−1 à 0.",
    )
    r.p(
        "Le DDIM du code utilise des indices linspace de 0 à T−1, sans bruit supplémentaire. Il sert aux figures et, plus tard, au protocole d'évaluation. Il n'est pas la procédure d'entraînement. Les YAML fixent pas_ddim_figures à 50. Le test de fumée, lui, a utilisé un DDPM court de 8 pas et un DDIM de 4 pas : ces choix sont ceux du fichier smoke_test.json, pas ceux d'une évaluation finale."
    )

    r.h(2, "1.9 Version B — diffusion du résidu")
    r.p(
        "La version B conserve le calendrier, la capacité, l'optimiseur prévu et la cible ε. Elle change la grandeur diffusée. Le résidu est calculé dans le chargeur, après le même patch sur x et sur y : r0 = x − y. Si le chargeur fournit r0, la perte ne relit pas x pour la MSE. Le docstring de model.py précise qu'aucun poids de A n'est chargé."
    )
    r.eq("1.8", "r₀ = x − y", "x est CLEAN, y est la coupe dégradée de la même coupe et de la même dose. r0 est signé. Il n'est pas recentré.")
    r.eq(
        "1.9",
        "r_t = √(ᾱ_t) · r₀ + √(1 − ᾱ_t) · ε",
        "Même ᾱ que la version A. Les extrêmes d'ᾱ sont recopiés dans outputs/cloud/version_b/logs/tests_cpu.json.",
    )
    r.eq("1.10", "L_B = MSE( εθ(r_t, y, t), ε )", "La cible reste ε. Un test CPU du 14 décembre 2026 a vérifié que cette perte n'est pas la MSE contre r0.")
    r.eq(
        "1.11",
        "r̂₀ = clip_[−1, 1]( (r_t − √(1 − ᾱ_t) εθ) / √(ᾱ_t) )    ;    x̂ = clip_[0, 1](y + r̂₀)",
        "clip_r0 et borne_r0 = 1,0 viennent de configs/version_b.yaml. Le clip de r̂0 est appliqué dans le pas inverse et dans le DDIM. Il n'est pas appliqué dans la perte d'entraînement. Le clip de x̂ dans [0, 1] est appliqué à la fin de echantillonner et de echantillonner_ddim.",
    )
    r.p(
        "Le conditionnement reste une concaténation : l'entrée est concat(r_t, y), toujours 2 canaux. y n'est pas ajouté seulement en fin de réseau. La reconstruction par addition est une étape séparée, après l'estimation de r̂0."
    )

    r.h(2, "1.10 Version C — même résidu, perte de contours")
    r.p(
        "La version C reprend la formulation résiduelle de B. Le fichier model.py indique que la contrainte de contours n'ajoute aucun paramètre et qu'aucun poids de A ou de B n'est chargé. La différence mathématique est la perte. Pendant l'apprentissage, r̂0 est reconstruit sans clip, afin de laisser passer le gradient, puis x̂ = y + r̂0 est comparé à x par Sobel, en FP32, hors autocast. À l'échantillonnage, le clip de r̂0 et le clip final de x̂ dans [0, 1] restent ceux de B."
    )
    r.eq(
        "1.12",
        "L_C = L_diff + λ · L_contour    ;    L_contour = moyenne | S(x̂) − S(x) |",
        "S est la magnitude de Sobel, √(Gx² + Gy² + 10⁻¹²), noyaux 3 × 3 classiques. λ = 0,01 dans configs/version_c.yaml. L_diff est la MSE sur ε, calculée en flottant 32.",
    )
    r.p(
        "Le choix de λ est documenté avant les mesures, dans outputs/cloud/version_c/calibration_lambda/critere_avant_mesures.md. Il porte sur la validation, patient C001, 8 patchs, graine 42, pas t figés, réseau non entraîné. Le rapport r = λ L_contour / L_diff devait tomber dans [0,10, 1,00]. Seul λ = 0,01 est admissible, avec r = 0,5832565577857871. Les valeurs 0,05, 0,1 et 0,2 sont hors intervalle parce que L_contour vaut 93,05745697021484 sur ce réseau non entraîné, tandis que L_diff vaut 1,5954806804656982. La note de justification indique qu'une recalibration après un vrai entraînement, toujours sur validation, resterait à faire. Le test n'a pas été ouvert pour ce choix."
    )
    r.p(
        "Les métriques d'évaluation de C prévoient en plus une erreur de contours après clamp de x̂ dans [0, 1], et un taux de faux contours qui refuse de s'exécuter si une tolérance d, en pixels, n'est pas fournie. Aucune valeur officielle de d n'est fixée : tests_corrections_cpu.json porte d_officiel égal à null. Cette absence est un paramètre manquant, pas un résultat égal à zéro."
    )

    r.h(2, "1.11 Ce qui distingue A, B et C, et ce qui ne les distingue pas")
    r.p(
        "A, B et C ont le même U-Net, le même calendrier linéaire, la même cible de réseau ε, le même conditionnement par concaténation de y, et la même taille de patch. A diffuse x et reconstruit x̂ directement, avec un clip dans [0, 1]. B et C diffusent r0 et reconstruisent par addition à y, avec un clip de r̂0 dans [−1, 1] à l'inférence. C ajoute la perte de Sobel et, pendant le backward seulement, suspend le clip de r̂0. Ces différences sont des différences de code. Elles ne sont pas, à elles seules, un classement de qualité d'image."
    )
    r.fig(
        "1.5",
        "Les trois formulations sur le même U-Net",
        "Trois colonnes. Colonne A : x₀ bruité en x_t, réseau εθ(x_t, y, t), reconstruction de x̂₀, perte MSE(ε). Colonne B : r₀ = x − y bruité en r_t, réseau εθ(r_t, y, t), r̂₀ clipé [−1, 1], x̂ = clip(y + r̂₀). Colonne C : identique à B, perte L_diff + 0,01 L_Sobel, et mention du clip suspendu pendant le seul backward. Un cartouche commun rappelle 5 908 321 paramètres et T = 1000.",
        "Schéma de formulation. Il ne contient pas de scores de test. λ = 0,01 est le choix de validation sur réseau non entraîné.",
        "src/partie_c/version_a/diffusion.py, version_b/diffusion.py, version_c/diffusion.py et version_c/losses.py.",
        "Partie 1",
    )
    r.table(
        "1.4",
        "Différences mathématiques A, B et C, lues dans le code",
        ["Sujet", "Version A", "Version B", "Version C"],
        [
            ["Grandeur diffusée", "x", "r0 = x − y", "identique à B"],
            ["Entrée du U-Net", "concat(x_t, y)", "concat(r_t, y)", "concat(r_t, y)"],
            ["Cible du réseau", "ε", "ε", "ε"],
            ["Restauration", "x̂ depuis ε, clip [0, 1]", "x̂ = clip(y + r̂0)", "identique à B à l'inférence"],
            ["Clip du résidu", "sans objet", "[−1, 1] à l'inférence", "inférence oui, perte non"],
            ["Perte", "MSE(ε)", "MSE(ε)", "MSE(ε) + 0,01 · Sobel"],
            ["Paramètres ajoutés", "0", "0", "0"],
            ["Poids hérités", "aucun", "aucun depuis A", "aucun depuis A ni B"],
        ],
    )
    r.p(
        "La partie 5 reprend l'hypothèse, déjà écrite dans l'audit, selon laquelle le même calendrier noie plus tôt un petit résidu qu'une image dans [0, 1]. Cette hypothèse explique pourquoi une perte sur ε peut devenir très faible sans garantir un meilleur PSNR. Elle reste une hypothèse tant que le protocole d'évaluation n'a pas mesuré x̂ contre x et y contre x sur les mêmes patchs."
    )
    r.page_break()
