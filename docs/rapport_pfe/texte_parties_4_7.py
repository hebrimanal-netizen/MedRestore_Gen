# -*- coding: utf-8 -*-
"""Parties 4 à 7, bibliographie et annexes."""


def rediger_parties_4_a_7(r) -> None:
    r.h(1, "Partie 4 — Résultats expérimentaux")

    r.h(2, "4.1 Définitions")
    r.p(
        "Toutes les métriques d'image du dépôt qui ont été relues utilisent data_range = 1, c'est-à-dire la largeur de l'échelle normalisée, pas le minimum et le maximum de la coupe. Le PSNR de scikit-image et la formule 10 log10(1 / MSE) sont contrôlés l'un contre l'autre dans le prototype, avec un écart maximal toléré de 10⁻⁶. Le RMSE est la racine de la moyenne des carrés dans cette échelle. Le RMSE en UH de fenêtre, lorsqu'il est écrit, est le RMSE multiplié par 2000. La SSIM est celle de scikit-image. Dans l'étude 512 contre 256, les arguments supplémentaires win_size = 7 et gaussian_weights = False sont fixés. Les évaluateurs A, B et C prévus reprennent PSNR, SSIM et RMSE après clip dans [0, 1]."
    )
    r.eq("4.1", "MSE = moyenne (a − b)²    ;    RMSE = √MSE    ;    PSNR = 10 log10(1 / MSE)", "Si la MSE est nulle, le prototype écrit un PSNR infini. Ce cas n'est pas celui des doses simulées.")
    r.p(
        "L'erreur de contours de la version C est la moyenne de |S(x̂) − S(x)| après clamp dans [0, 1], S magnitude de Sobel en FP32. Le taux de faux contours exige un entier d ≥ 0 : fraction des pixels de contour de la restauration dont le contour de référence le plus proche, au sens de Chebyshev, est à une distance strictement supérieure à d. Le seuil de contour est la médiane de la magnitude de la référence. Aucune valeur de d n'est inventée. La variance multi-échantillons, prévue dans metrics.py, est la variance pixel à pixel de plusieurs reconstructions de la même coupe. Elle est distincte de la variance postérieure d'un pas DDPM. Aucune de ces grandeurs n'a été calculée sur un modèle entraîné."
    )
    r.p(
        "La perte d'optimisation n'entre pas dans ce chapitre comme une qualité d'image. Une MSE de 0,00325 sur ε peut coexister avec une restauration inutile, surtout si la grandeur diffusée est un petit résidu. Le chapitre sépare donc trois familles : la ligne de base y contre x, les sorties de réseaux réellement écrites sur le disque, et la zone réservée à l'évaluation finale."
    )

    r.h(2, "4.2 Ligne de base du bruit simulé")
    r.p(
        "La seule grande table de qualité d'image du dépôt compare la dose simulée à la coupe nette. Elle est rappelée ici parce qu'elle est le témoin obligatoire de toute restauration future. Sur 17 411 coupes, la dose 25 % atteint un PSNR moyen de 23,28326837 dB, une SSIM moyenne de 0,415144 et un RMSE moyen de 0,07600237. La dose 10 % atteint 19,92669837 dB, 0,28894648 et 0,10947494. Sur le test, 1 500 coupes, les PSNR moyens sont 23,02094401 dB et 19,476376 dB. Baisser N0 de 6 750 à 2 700 dégrade ces trois indicateurs dans le sens attendu du modèle de Poisson, et le test de Wilcoxon sur les moyennes patient le confirme avec des statistiques de rang nulles et des p-values très petites, sans correction de multiplicité."
    )
    r.p(
        "Ces chiffres sont des scores de l'observation y. Un débruiteur utile, sur le même périmètre, devrait améliorer x̂ contre x par rapport à y contre x. Le protocole codé le prévoit, patch par patch. Il n'a pas été exécuté. Les figures 2.13 à 2.19 sont les visuels de cette ligne de base. Aucune autre planche de résultats de réseau de la partie B n'existe, parce que la partie B ne contient pas de réseau."
    )
    r.fig(
        "4.1",
        "Rappel visuel de la ligne de base, avant réseau",
        "Renvoyer aux planches 01 à 08 de outputs/partie_b/figures. Dans le mémoire imprimé, répéter ici la comparaison CLEAN / dose 25 / dose 10 et une carte |y − x|.",
        "Témoin y. Les PSNR 23,28 dB et 19,93 dB sont des moyennes de cohorte, pas des scores de modèle.",
        "F:/MedRestore_Gen/outputs/partie_b/figures et rapport_metriques.json",
        "Partie 4",
    )

    r.h(2, "4.3 Sorties de modèles présentes sur le disque")
    r.p(
        "La seule planche de réseau est la fumée de la version A : outputs/partie_c/version_a/figures/fumee_clean_bruitee_restauree.png. Elle accompagne les PSNR 7,20 dB (DDPM à 8 pas) et 7,56 dB (DDIM à 4 pas). Le réseau a vu trois pas d'optimisation locale. Ces images montrent que le code d'échantillonnage produit un tenseur fini de forme (1, 1, 128, 128). Elles ne montrent pas un débruitage appris."
    )
    r.fig(
        "4.2",
        "Planche de fumée : nette, bruitée, restaurée",
        "Insérer fumee_clean_bruitee_restauree.png telle quelle, avec la mention époque 0 et les PSNR du smoke_test.json.",
        "Réseau presque non entraîné, CPU, une coupe de travail 128 × 128. Patient du lot : C002, indice 0, groupe complet.",
        "F:/MedRestore_Gen/outputs/partie_c/version_a/figures/fumee_clean_bruitee_restauree.png",
        "Partie 4",
    )
    r.p(
        "La version B a des poids. Elle n'a aucune image restaurée enregistrée : 0 PNG sous outputs/cloud/version_b. La version C entraînée n'a pas de poids vérifiables et 0 PNG sous outputs/cloud/version_c, en dehors de l'absence déjà constatée par l'audit pour les figures d'évaluation. Le contrôle DDIM de la calibration, PSNR 8,25114111175974 et RMSE 0,38684090971946716 sur 4 patchs de validation, est un contrôle de code sur réseau non entraîné. Il est du même ordre de grandeur que la fumée de A. Il ne classe pas C."
    )
    r.fig(
        "4.3",
        "Restauration version B : nette, bruitée, restaurée, carte d'erreur",
        "Quadruplet à produire par evaluer.py après coup : x, y, x̂, |x̂ − x|, pour la coupe médiane de chaque patient de test, deux doses, patch central 128, DDIM 50. Ne pas coller la fumée de A à la place.",
        "Cadre vide parce que evaluation_test n'existe pas. Le checkpoint B est présent et n'a pas été échantillonné pour ce rapport.",
        "Sortie prévue : F:/MedRestore_Gen/outputs/cloud/version_b/evaluation_test. Dossier absent.",
        "Partie 4",
    )
    r.fig(
        "4.4",
        "Zooms des structures fines après restauration",
        "Même patients que l'étude de résolution, C180, C098 et C280, si l'évaluateur les atteint, plus un patient de test. Montrer le 256 net, le y simulé et le x̂. Aujourd'hui seul le volet résolution existe.",
        "Le zoom de résolution montre ce que le 256 a déjà perdu. Un zoom de restauration devra être lu contre cette limite.",
        "Figures de résolution : outputs/comparaison_resolution/comparaison_02.png, comparaison_05.png, comparaison_07.png. Volet restauration : absent.",
        "Partie 4",
    )

    r.h(2, "4.4 Zone réservée à l'évaluation finale")
    r.p(
        "L'évaluateur de B, src/partie_c/version_b/evaluer.py, refuse de démarrer sans --evaluation-finale, sans CUDA, sans historique_validation.csv, si la perte du checkpoint s'écarte de plus de 10⁻⁴ du minimum de perte_toutes, ou si le SHA, l'époque 9 et le pas 64 854 ne correspondent pas. Il exige les 15 patients de test.txt, des patchs centrés de 128, un DDIM de 50 pas, et il écrit le PSNR, la SSIM et le RMSE de x̂ contre x et de y contre x. Le dossier prévu est outputs/cloud/version_b/evaluation_test. Il n'existe pas. Cette machine n'a pas CUDA dans le PyTorch du dépôt : l'évaluateur refuserait de tourner ici même si le CSV revenait. Le présent rapport ne l'a pas lancé, et ne devait pas modifier les checkpoints."
    )
    r.p(
        "Les PSNR 24,0337 pour A et 18,9774 pour B, parfois cités comme scores de test, sont absents du dépôt en tant que scores de restauration. La recherche de l'audit sur ces chaînes exactes ne renvoie aucune occurrence. Ils ne coïncident pas non plus avec les moyennes de ligne de base du test, 23,02094401 et 19,476376. Des coupes individuelles de la simulation, dans metriques_par_coupe.csv, ont des PSNR de dose contre net voisins de 19 dB ou de 24 dB, parce que c'est l'échelle de cette ligne de base. Ces lignes décrivent y, pas un réseau. Elles ne seront pas relues comme une victoire ou une défaite de A ou de B."
    )
    r.table(
        "4.1",
        "Ce qui reste à mesurer avant de publier un score de restauration",
        ["Mesure", "Périmètre prévu", "État"],
        [
            ["PSNR, SSIM, RMSE de y contre x", "mêmes patchs que x̂", "Absent pour le patch 128 ; présent en 256 pleine coupe"],
            ["PSNR, SSIM, RMSE de x̂ contre x", "test, deux doses, DDIM 50", "Absent pour A, B et C"],
            ["Erreur de contours", "version C, après clamp", "Code prêt, aucun modèle évalué"],
            ["Taux de faux contours", "d entier obligatoire", "d non fixé, fonction refusée sans d"],
            ["Temps d'inférence par coupe", "prévu dans evaluer.py", "Absent sur le test ; fumée A : 2,86 s et 1,56 s"],
            ["Variance multi-échantillons", "au moins deux reconstructions", "Non calculée"],
            ["Historique qui justifie le checkpoint B", "perte_toutes minimale", "CSV absent"],
        ],
        "Les durées de fumée sont des chronométrages CPU d'un DDPM à 8 pas et d'un DDIM à 4 pas, une image 128. Elles ne prédisent pas le temps d'un DDIM à 50 pas sur GPU.",
    )
    r.fig(
        "4.5",
        "Tableau graphique réservé : identité y contre restauration",
        "Barres ou boîtes, deux doses, trois colonnes quand elles existeront : y, version A entraînée, version B. Laisser la colonne C vide tant que ses poids ne sont pas vérifiés. Ne pas y placer 24,03 ni 18,98.",
        "Le témoin y sur les mêmes patchs est indispensable. La ligne de base 256 × 256 du test n'est pas ce témoin.",
        "Aucun CSV metriques_test. Protocole : src/partie_c/version_b/evaluer.py.",
        "Partie 4",
    )
    r.fig(
        "4.6",
        "Métriques de contours sur un modèle entraîné",
        "Carte |S(x̂) − S(x)| et, si d est un jour fixé et justifié, le taux de faux contours. Aujourd'hui, montrer seulement que d_officiel est null.",
        "Le test CPU 0,937 est un contrôle de fonction, pas une erreur de cohorte.",
        "src/partie_c/version_c/metrics.py et outputs/cloud/version_c/logs/tests_corrections_cpu.json",
        "Partie 4",
    )
    r.fig(
        "4.7",
        "Temps d'inférence",
        "Histogramme des secondes par coupe, GPU nommé, DDIM 50, patch 128, deux doses. Case vide.",
        "La fonction mesurer_temps_inference existe. Elle n'a pas été appliquée au checkpoint B.",
        "src/partie_c/version_c/metrics.py, fonction mesurer_temps_inference. Aucun JSON de temps de test.",
        "Partie 4",
    )

    r.h(2, "4.5 Lecture autorisée au 15 décembre 2026")
    r.p(
        "On peut affirmer que la dose simulée à 10 % est plus éloignée de la coupe nette que la dose à 25 %, sur les moyennes de 98 patients et sur le test de rangs écrit. On peut affirmer que le passage 512 vers 256, mesuré à part, coûte en moyenne 0,0223 d'écart absolu et une SSIM de 0,756 sur dix coupes. On peut affirmer qu'un réseau de fumée produit des PSNR d'environ 7 dB. On ne peut pas affirmer qu'une version restaure mieux qu'une autre, ni mieux que l'image bruitée. Le chapitre de résultats s'arrête à cette frontière."
    )

    r.h(1, "Partie 5 — Discussion")

    r.h(2, "5.1 Ce que les doses disent")
    r.p(
        "Le modèle de Poisson fait ce qu'on lui demande : à N0 plus petit, le PSNR moyen baisse d'environ 3,36 dB sur la cohorte (23,283 contre 19,927) et la SSIM moyenne passe de 0,415 à 0,289. L'écart est stable d'un patient à l'autre au sens du Wilcoxon sur les moyennes, statistique 0. Cette régularité est une propriété de la simulation et de la cohorte retenue. Elle ne mesure pas la dose absorbée, puisque N0 est imposé et marqué initial_non_valide dans le prototype. Elle ne mesure pas non plus la difficulté clinique : les séries faible dose réelles du catalogue n'ont pas été appariées."
    )
    r.p(
        "Le bruit reconstruit n'est pas un bruit blanc sur l'image. La FBP à filtre rampe corrèle les erreurs de projection. Les cartes de la partie B le montrent sous forme de structures qui suivent l'anatomie atténuante, pas sous forme d'un grain uniforme. Un réseau qui ne verrait que des patchs peut apprendre ce motif. Il peut aussi le confondre avec des vaisseaux, précisément là où l'étude de résolution montre que le bilinéaire a déjà mélangé bruit de reconstruction et détail. Les deux effets sont superposés dans le 256, et aucun estimateur du dépôt ne les sépare."
    )

    r.h(2, "5.2 Hypothèses sur A et B, au conditionnel")
    r.p(
        "A et B ont la même capacité et le même calendrier. Ils ne diffusent pas la même grandeur. x vit dans [0, 1]. Le RMSE dose contre net, 0,076 à 25 % et 0,109 à 10 %, donne l'échelle typique de r0 = x − y. Devant un bruit standard N(0, I), ce résidu est petit. Le même β, de 10⁻⁴ à 0,02, noie donc r0 plus tôt que x. Sur une grande partie des pas t, r_t ressemble à √(1 − ᾱ) ε. Prédire ε peut alors donner une MSE très faible. La perte 0,003254693758066196 du checkpoint B est de cet ordre, très en dessous du lot CPU non entraîné à 1,585. Retrouver r̂0 demande une division par √ᾱ, qui amplifie l'erreur résiduelle sur ε. Ensuite x̂ = y + r̂0. Si r̂0 est bruité, la somme peut être pire que l'identité x̂ = y. La version A reconstruit l'image elle-même et la ramène dans [0, 1]. Les erreurs ne se propagent pas de la même façon. Ce paragraphe décrit le code et l'échelle des données. Il ne décrit pas un PSNR mesuré."
    )
    r.fig(
        "5.1",
        "Échelle du résidu devant le bruit de diffusion",
        "Schéma : barre [0, 1] pour x, barre d'amplitude typique 0,08 à 0,11 pour |r0|, et bruit ε d'écart-type 1. Montrer que le calendrier est partagé. Aucun score de test sur la figure.",
        "Hypothèse de formulation issue de l'audit, section 6.3. Elle demande l'expérience : à perte ε égale, comparer le PSNR de x̂ et le PSNR de y.",
        "Échelles : rapport_metriques.json pour les RMSE de dose ; diffusion.py pour le calendrier ; checkpoint B pour la perte ε.",
        "Partie 5",
    )
    r.p(
        "Le clip de r̂0 à [−1, 1] est cohérent avec des images dans [0, 1], puisque x − y ne sort pas de cet intervalle si x et y y restent. Il n'enseigne pas à la perte à respecter les contours. C'est précisément le manque que la version C essaie de compenser par Sobel. Comme C n'a pas de modèle entraîné vérifiable, on ne sait pas si λ = 0,01, calibré quand L_contour valait environ 93 sur un réseau non entraîné, reste dans la fenêtre [0,10, 1] une fois que L_contour aura baissé. La note de calibration le dit déjà : une recalibration sur validation resterait à faire. La faire sur le test casserait le verrou que le code a posé."
    )
    r.p(
        "D'autres écarts sont réels et ne sont pas encore des explications de PSNR. L'écart de 22 pas entre pas_global 64 854 et le pas Adam 64 832 est dans le checkpoint. Le GradScaler FP16 peut le produire. Le journal qui le confirmerait est absent. Le fait que x0 ne soit pas envoyé sur le GPU dans le pas d'apprentissage de B est réel et sans effet sur la MSE tant que r0 est fourni. Le test CPU montre deux nombres différents, 1,585 contre ε et 0,616 contre r0. La cible entraînée était bien ε. Il n'y a donc pas, dans le code relu, d'erreur qui ferait apprendre r0 à la place du bruit. L'infériorité éventuelle de B reste une hypothèse de formulation plus un dossier d'entraînement incomplet."
    )

    r.h(2, "5.3 Contours, lissage, et cohérence visuel contre numérique")
    r.p(
        "L'étude 512 contre 256 donne un exemple déjà chiffré de décalage entre un score global et le détail. C180 a une SSIM de 0,905 et un zoom où les vaisseaux fins sont adoucis. C280 a une SSIM de 0,536 et un poumon couvert de branches que le 256 fond dans le fond. Une moyenne de 0,756 ne décrit ni l'une ni l'autre. Le même risque existe pour un débruiteur : un PSNR moyen peut monter parce que les plages homogènes sont plus propres, pendant que la paroi bronchique s'émousse. La perte de Sobel vise ce second terme. Elle compare des magnitudes, pas des détections. Un contour déplacé de deux pixels et un contour effacé ne coûtent pas la même chose pour un lecteur, et la fonction de taux de faux contours, qui utiliserait la distance de Chebyshev, n'a pas de tolérance d officielle. Tant que d n'est pas fixé sur la validation, avant le test, ce taux ne peut pas être publié."
    )
    r.p(
        "Le suivi d'entraînement de B ne calcule pas la SSIM. Le critère de sauvegarde est la perte sur ε, sur 32 lots de validation. Un checkpoint peut donc être « le meilleur » au sens du YAML et être visuellement plus lisse, ou pire que y. C'est pourquoi l'évaluateur prévoit les deux colonnes, x̂ et y, sur les mêmes patchs. Sans ces deux colonnes, une discussion de supériorité n'a pas de pièce."
    )
    r.fig(
        "5.2",
        "Lecture conjointe demandée : nombre et zoom",
        "Pour une future planche de test : PSNR et SSIM du patch, et un zoom 64 × 64 sur un vaisseau ou une bronche, avec x, y et x̂. Case vide.",
        "La SSIM de C180 rappelle qu'un score élevé n'empêche pas un détail adouci. La figure de restauration n'existe pas encore.",
        "Modèle de lecture : rapport_comparaison.md, section sur C180 et C280. Volet modèle : absent.",
        "Partie 5",
    )

    r.h(2, "5.4 Ce que l'on a le droit de conclure")
    r.p(
        "La cohorte, la fenêtre, le split par patient et les paires simulées sont en place, avec une exclusion documentée de C158. Le U-Net conditionnel est implémenté trois fois à l'identique, 5 908 321 paramètres, attention seulement au goulot 16 × 16. Les formulations A, B et C sont distinctes et tracées. Le seul entraînement rapatrié est B, époque 9 sur 20 prévues, perte ε 0,00325, sans courbe. La résolution de travail 256 n'est pas neutre : dix coupes le quantifient. Aucune version n'est supérieure à une autre sur une métrique d'image de test, parce que cette métrique n'a pas été produite. Aucune phrase de ce rapport ne vaut validation clinique."
    )

    r.h(1, "Partie 6 — Avantages, limites et améliorations")

    r.h(2, "6.1 Avantages démontrés")
    r.p("Sont démontrés par des fichiers, et seulement ceux-là.")
    r.bullets(
        [
            "Une cohorte thorax de 99 patients, 32 073 coupes, fenêtre fixe, partition sans intersection de patients, graine 42.",
            "Une simulation reproductible à deux doses, graines déterministes, deux stocks disjoints, 98 patients et 17 411 coupes par dose, métriques de ligne de base et test de Wilcoxon.",
            "Un contrôle qui a refusé C158 au lieu de le faire entrer dans les paires avec des coupes constantes.",
            "Trois codes isolés, tests CPU qui vérifient que B et C apprennent ε et que le Sobel reste en FP32.",
            "Un choix de λ écrit avant les mesures, sur validation, test non ouvert.",
            "Un checkpoint B dont le SHA, l'époque et la perte ont été relus.",
            "Une mesure du coût du 512 vers 256, avec appariement exact au NPY, écart maximal 0 sur la redescente.",
        ]
    )

    r.h(2, "6.2 Avantages attendus, non encore mesurés")
    r.p(
        "Les avantages suivants sont les raisons d'être du modèle. Ils ne sont pas des résultats. Un diffusion conditionnel peut, en principe, utiliser y comme anatomie de départ et réserver la capacité du réseau au bruit. Le résidu peut, en principe, éviter de redessiner l'os et le médiastin. La perte de Sobel peut, en principe, retenir les interfaces qu'une MSE globale sacrifie. Le verrou du test peut, en principe, empêcher le choix du checkpoint de voir les 15 patients scellés. Chacune de ces phrases attend le tableau x̂ contre y. Les présenter comme acquis serait confondre le cahier des charges et l'expérience."
    )

    r.h(2, "6.3 Limites")
    r.table(
        "6.1",
        "Limites actives au 15 décembre 2026",
        ["Limite", "Conséquence pour la lecture"],
        [
            ["Résolution 256", "Pixel 1,32 à 1,55 mm sur les dix coupes ; détails d'un à deux pixels natifs moyennés"],
            ["Bruit simulé", "Radon, Poisson, FBP ; pas une acquisition LDCT appariée ; N0 non calibré en dose"],
            ["Jeu incomplet en volumes", "34 volumes entiers et 64 patients à 100 coupes ; test et validation seulement échantillonnés"],
            ["C158", "EXCLU_EN_ATTENTE ; coupes 0 à 4 nulles ; pas de décision finale"],
            ["Généralisation", "Un seul corpus TCIA thorax ; foie, projections et faible dose catalogués et non appris ; tête non obtenue"],
            ["Métriques", "PSNR et SSIM globaux, fond compris ; pas de détection de structure ; d non fixé"],
            ["Calcul", "Pas de CUDA local ; historique B absent ; écart PyTorch 2.13 CPU contre 2.14 CUDA"],
            ["Structures fines", "Étude de résolution : les forts gradients portent l'erreur ; le bruit et le détail restent mêlés"],
            ["Validation clinique", "Aucune. Le rapport ne qualifie pas un usage diagnostique"],
            ["Entraînements", "A non entraînée ; B arrêtée dans le fichier à l'époque 9 sur 20 ; C non vérifiable"],
        ],
    )
    r.p(
        "Le manifeste d'entraînement liste le nom du fichier test.txt parmi les métadonnées. Il ne liste aucun volume de patient test. Le risque n'est pas une fuite de pixels dans le ZIP de volumes ; c'est une liste d'identifiants présente à côté des données d'apprentissage. L'archive scellée du 14 décembre n'a pas été rouverte : sa conformité au manifeste de 45 volumes reste à contrôler avant usage. Les fichiers partiels C157.npy.part, 128 octets, ne doivent pas être chargés."
    )

    r.h(2, "6.4 Améliorations, classées, et ce qui est déjà fait")
    r.table(
        "6.2",
        "Améliorations réalistes, dans l'ordre utile",
        ["Rang", "Action", "État"],
        [
            ["1", "Rapatrier historique_validation.csv, historique_train.csv et dernier.pt de la session du SHA 41914F51, sans réécrire meilleur.pt", "À faire"],
            ["2", "Vérifier que le minimum de perte_toutes vaut 0,003254693758066196 à 10⁻⁴, époque 9, pas 64854", "À faire ; condition déjà codée"],
            ["3", "Si le CSV est perdu, recalculer la perte ε de B sur la validation seulement, sur GPU, et l'écrire à côté du SHA. Ne pas ouvrir le test pour cela", "À faire"],
            ["4", "Lancer evaluer.py avec --evaluation-finale, DDIM 50, patch central, deux doses, colonnes x̂ et y", "Code écrit, exécution non commencée"],
            ["5", "Trancher C158 : exclusion définitive ou règle pour les coupes d'air", "En attente depuis le 7 décembre 2026"],
            ["6", "Expliquer les 22 pas Adam, ou les laisser non résolus", "Non résolu"],
            ["7", "Recalibrer λ sur validation après un éventuel entraînement C, jamais sur le test", "Critère écrit ; entraînement non vérifié"],
            ["8", "N'entraîner A que lorsque le protocole de B est figé, pour partager crop, doses et pas DDIM", "Non commencé"],
            ["9", "Expérience de formulation sur validation : PSNR de x̂ contre PSNR de y à la perte ε du checkpoint", "Non commencée"],
            ["10", "Journaliser les pas sautés par GradScaler et le nom du GPU", "Correction possible, non appliquée"],
        ],
        "Changer le calendrier ou abandonner le résidu avant les mesures 4 et 9 ajouterait une variante sans référence. L'audit le déconseille. Ce rapport ne modifie pas le code.",
    )
    r.fig(
        "6.1",
        "Feuille de route jusqu'à une comparaison publiable",
        "Frise : CSV de B, perte de validation recalculée si besoin, évaluation test de B contre y, décision C158, puis seulement A et C sur le même protocole, recalibration de λ sur validation.",
        "Ordre recommandé le 15 décembre 2026. Aucune case n'est cochée comme faite au-delà du code et du checkpoint B.",
        "AUDIT_COMPLET_MEDRESTORE_GEN.md, sections 11.1 à 11.6.",
        "Partie 6",
    )
    r.p(
        "Est déjà fait : le code des trois versions, les tests CPU, le choix initial de λ, le checkpoint B, les paires, la ligne de base, l'étude de résolution. Est à faire : tout score de restauration, la courbe de B, la décision C158, l'alignement des documents de méthode sur le checkpoint du 15 décembre. docs/version_b_methodology.md contredit encore le checkpoint en disant qu'aucun entraînement n'avait été lancé. Le présent rapport prend le checkpoint comme source la plus récente et laisse ce document de méthode dans son état du 14 décembre."
    )

    r.h(1, "Partie 7 — Compte rendu d'avancement et conclusion")

    r.h(2, "7.1 État au 15 décembre 2026")
    r.table(
        "7.1",
        "Tableau d'avancement à la date du rapport",
        ["Volet", "Statut", "Pièce"],
        [
            ["Cohorte, fenêtre, split", "Réalisé et vérifié", "99 NPY, 32 073 DICOM, protocole.json"],
            ["Paires 98 patients, deux doses", "Réalisé et vérifié", "17 411 coupes par dose"],
            ["Ligne de base PSNR, SSIM, RMSE", "Réalisé et vérifié", "rapport_metriques.json"],
            ["Comparaison 512 / 256", "Réalisé et vérifié", "mesures_comparaison.json, 10 coupes"],
            ["C158", "En cours", "EXCLU_EN_ATTENTE"],
            ["Version A entraînée", "Non commencée sur ce disque", "fumée époque 0 seulement"],
            ["Version B, poids époque 9", "Présents, journal absent", "SHA 41914F51…"],
            ["Version B, test", "Non commencé", "evaluation_test absent"],
            ["Version C, code et λ", "Réalisé et vérifié", "λ = 0,01 sur réseau non entraîné"],
            ["Version C, 20 époques annoncées", "Non vérifiable sur F:", "aucun meilleur.pt"],
            ["Comparaison A/B/C sur images", "Non commencée", "pas de metriques_test"],
            ["LIDC, foie, projections", "Non commencés comme pixels d'apprentissage", "catalogue et journal"],
        ],
    )
    r.fig(
        "7.1",
        "Synthèse visuelle de l'état du projet",
        "Tableau ou frise à insérer en soutenance : cases vertes pour les données et la ligne de base, case orange pour le checkpoint B sans courbe, cases vides pour les scores de test et pour C entraînée.",
        "État au 15 décembre 2026. Les couleurs devront suivre le tableau 7.1, pas un souhait d'avancement.",
        "Le présent rapport, partie 7, et AUDIT_COMPLET_MEDRESTORE_GEN.md, section 12.",
        "Partie 7",
    )

    r.h(2, "7.2 Travail accompli")
    r.p(
        "En deux semaines de fichiers datés, du 1er au 15 décembre 2026, le projet a fixé une cohorte, une recette Hounsfield, une partition par patient et une simulation à deux doses. Il a quantifié le bruit simulé et, le jour de ce rapport, le prix du redimensionnement. Il a écrit trois formulations de diffusion conditionnelle sur un même U-Net, vérifié leurs équations par des tests CPU, choisi un poids de contours sans regarder le test, et rapatrié un checkpoint CUDA de la version B à l'époque 9. La traçabilité disponible comprend les SHA du NPY C219, des checkpoints de fumée A, et du meilleur.pt de B, recopiés en annexe."
    )

    r.h(2, "7.3 Travail jusqu'au prochain point")
    r.p(
        "La prochaine action concrète est de retrouver le historique de validation de la session qui a produit le SHA 41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5, de vérifier la perte 0,003254693758066196, puis de lancer sur un GPU CUDA l'évaluateur déjà écrit, sans réentraîner et sans modifier ce checkpoint. Si le CSV est perdu, la perte de validation seule sera recalculée et écrite à côté du SHA avant d'ouvrir les 15 patients de test. En parallèle, une décision écrite sur C158 fermera ou maintiendra le périmètre de 98 patients. Les nombres annoncés pour un entraînement C ne seront intégrés au mémoire qu'au moment où un checkpoint et un CSV les porteront. D'ici là, ils restent hors des tableaux de résultats."
    )
    r.p(
        "Le critère de complétion déjà écrit dans l'audit reste le bon : un checkpoint relié à un CSV, un test ouvert une seule fois, des tableaux PSNR, SSIM et RMSE pour l'identité et pour chaque version entraînée, aux deux doses, avec le même crop et le même DDIM, une décision sur C158, et des documents de méthode qui ne contredisent plus les checkpoints. Cet état n'est pas atteint le 15 décembre 2026."
    )

    r.h(2, "7.4 Conclusion")
    r.p(
        "MedRestore Gen est un pipeline complet de données et un trio de formulations de diffusion conditionnelle, dont une seule a des poids d'entraînement sur ce disque, et dont aucune n'a de score de restauration sur le test. La faible dose est simulée. La résolution de travail a perdu, sur dix coupes, un écart absolu moyen de 0,0223 par rapport au 512 fenêtré. La perte sur le bruit gaussien, même à 0,00325, ne prouve pas qu'une image a été restaurée. Le travail utile d'ici la soutenance est de mesurer la version B contre l'image bruitée, sur le protocole déjà codé, puis de ne comparer A et C à B que si leurs artefacts deviennent vérifiables de la même façon."
    )

    r.h(1, "Bibliographie")
    r.p(
        "Les références suivantes situent les opérateurs implémentés. Elles ne sont pas des résultats du dépôt. Lorsqu'un papier propose un score sur un autre jeu, ce score n'est pas repris ici.",
        indent=False,
    )
    r.bullets(
        [
            "Ho, J., Jain, A., et Abbeel, P. (2020). Denoising Diffusion Probabilistic Models. Advances in Neural Information Processing Systems. Le processus direct, la perte sur ε et le pas inverse de la version A suivent cette famille.",
            "Song, J., Meng, C., et Ermon, S. (2021). Denoising Diffusion Implicit Models. International Conference on Learning Representations. Le DDIM du code est l'échantillonnage accéléré, η = 0 dans l'implémentation relue, distinct de l'entraînement.",
            "Nichol, A., et Dhariwal, P. (2021). Improved Denoising Diffusion Probabilistic Models. Le calendrier cosinus est codé et n'est pas celui des YAML, qui fixent le linéaire.",
            "Ronneberger, O., Fischer, P., et Brox, T. (2015). U-Net: Convolutional Networks for Biomedical Image Segmentation. L'encodeur-décodeur à sauts est l'idée reprise. Les canaux, l'attention au goulot et l'injection du temps sont ceux du code, pas ceux de l'article de 2015.",
            "Loshchilov, I., et Hutter, F. (2019). Decoupled Weight Decay Regularization. AdamW est l'optimiseur des YAML, taux 10⁻⁴, weight decay 0,01.",
            "Wu, Y., et He, K. (2018). Group Normalization. International Journal of Computer Vision. Les blocs résiduels utilisent GroupNorm.",
            "McCollough, C., et al. (2020). Low Dose CT Image and Projection Data (LDCT-and-Projection-data). The Cancer Imaging Archive. https://doi.org/10.7937/9npb-2637",
            "The Cancer Imaging Archive. Page de collection LDCT-and-Projection-data. https://www.cancerimagingarchive.net/collection/ldct-and-projection-data/",
            "Sobel, I., et Feldman, G. (1968). A 3×3 isotropic gradient operator for image processing. Présenté à Stanford dans le cadre du Stanford Artificial Intelligence Project. Les noyaux de losses.py sont les noyaux de Sobel 3 × 3 usuels.",
            "Radon, J. (1917). Über die Bestimmung von Funktionen durch ihre Integralwerte längs gewisser Mannigfaltigkeiten. Berichte über die Verhandlungen der Königlich-Sächsischen Gesellschaft der Wissenschaften zu Leipzig. La transformée implémentée est skimage.transform.radon, 360 angles.",
        ]
    )
    r.p(
        "Documents internes cités comme sources de nombres, et non comme littérature : AUDIT_COMPLET_MEDRESTORE_GEN.md du 15 décembre 2026 ; outputs/comparaison_resolution/rapport_comparaison.md, mesures_comparaison.json et metriques_comparaison.csv ; outputs/partie_b/rapport_metriques.json ; outputs/cloud/version_c/calibration_lambda/justification.md ; configs/version_a.yaml, version_b.yaml et version_c.yaml.",
        indent=False,
    )

    r.h(1, "Annexe A — Empreintes")
    r.table(
        "A.1",
        "SHA-256 relus, à conserver lors des prochains transferts",
        ["Objet", "Empreinte"],
        [
            ["C219.npy", "933fdadccf3450a081a74d0d697748f49da2a67f6037110f9974b9f341b0b22b"],
            ["A meilleur.pt, fumée", "CD6A1FE21BA1C8681990A0659F052410C53328B32F33C59666BF581FBED7CB32"],
            ["A dernier.pt, fumée", "93DF5CAAD72410B7C9151765C98B7CA0C38BAD940CC3C2612F7674DA9FD6FB93"],
            ["B meilleur.pt", "41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5"],
            ["Empreinte interne du checkpoint B", "7108c3bdf83991f9b9770dec47ae2a3b2d2683adce11052f05db7670cda199d6"],
        ],
        "Le SHA de B est celui exigé par evaluer.py ligne 41, confirmé par la lecture de l'audit. Les fichiers A suivant.pt et meilleur_precedent.pt dupliquent ces deux empreintes de fumée.",
    )

    r.h(1, "Annexe B — Listes de patients")
    r.p(
        "Test, 15 patients : C012, C166, C227, C031, C213, C257, C042, C067, C100, C111, C121, C290, C009, C049, C245.",
        indent=False,
    )
    r.p(
        "Validation, 15 patients : C001, C293, C174, C272, C162, C261, C095, C218, C249, C232, C189, C102, C099, C258, C295.",
        indent=False,
    )
    r.p(
        "Train, 69 patients : C219, C180, C267, C027, C115, C098, C002, C224, C050, C182, C238, C030, C160, C266, C158, C268, C155, C130, C193, C107, C170, C221, C141, C113, C246, C203, C280, C023, C125, C234, C186, C150, C140, C135, C296, C157, C252, C037, C124, C081, C128, C129, C070, C190, C175, C231, C021, C120, C241, C145, C004, C052, C126, C169, C202, C078, C179, C092, C016, C019, C077, C151, C181, C299, C072, C217, C137, C255, C074.",
        indent=False,
    )
    r.p(
        "C158 est dans cette liste de train et hors des paires. Les 34 volumes complets sont un sous-ensemble du train, disjoint des 64 patients de l'échantillon. La liste patient par patient des 34 complets est dans bilan_global_dataset.csv, colonne groupe.",
        indent=False,
    )

    r.h(1, "Annexe C — Nombres annoncés et laissés hors résultats")
    r.encadre(
        "Rappel : annoncé par l'utilisatrice / non vérifiable sur F:",
        "Version C, série non retrouvée sur le disque : 20 époques ; pas global 146213 ; perte train finale 0,0083150498 ; perte validation finale 0,0080833318 ; validation diffusion 0,0059711820 ; validation contours 0,2112149913 ; meilleure validation 0,0071941511 à l'époque 14 ; λ = 0,01. Seul le dernier élément, λ = 0,01, est vérifié par ailleurs, avec le sens « choix sur réseau non entraîné ». Les pertes annoncées, si elles étaient un jour confirmées, resteraient des pertes d'optimisation, pas des PSNR.",
    )
    r.p(
        "Les chaînes 24.0337 et 18.9774, comme PSNR de test des versions A et B, sont absentes. Elles ne sont pas réécrites dans un tableau.",
        indent=False,
    )


def ajouter_listes(r) -> None:
    r.h(1, "Liste des figures")
    r.p(
        "Chaque entrée correspond à un cadre vide placé dans le corps du rapport, immédiatement après le paragraphe qui l'introduit. Le fichier INVENTAIRE_FIGURES.md reprend le numéro, le titre, la description, la légende provisoire et le chemin source.",
        indent=False,
    )
    for figure in r.figures:
        r.p(
            f"Figure {figure['numero']}. {figure['titre']} — {figure['source']}",
            indent=False,
            size=10,
            before=1,
            after=1,
        )

    r.h(1, "Liste des tableaux")
    for table in r.tables:
        r.p(
            f"Tableau {table['numero']}. {table['titre']}",
            indent=False,
            size=10,
            before=1,
            after=1,
        )
