# Échantillon 100 coupes par patient

Ce dossier n'est pas un volume complet et ne remplace pas `outputs/partie_b/paires/y`.

Formule, par patient, sur les indices originaux de la Partie A (0 .. N-1) :

    indices = np.unique(np.round(np.linspace(0, N-1, 100)).astype(np.int64))

`np.unique` retire les doublons. S'il reste moins de 100 indices, aucun indice n'est ajouté.

`manifeste_selection.csv` conserve l'indice original. Il n'est pas renuméroté.
Pour un patient restant, `nombre_selectionne` est le nombre d'indices distincts de ce patient (100 attendu), pas un quota global.

Les fichiers `y/dose25/{patient}.npy` et `y/dose10/{patient}.npy`, quand ils existent, sont float32 de forme (K, 256, 256).
K est le nombre de coupes acceptées par `controler_sans_bruit`, dans l'ordre croissant des indices originaux.
K n'est pas N, et K peut être inférieur à 100. La ligne k (origine 0) correspond au k-ième indice original accepté, listé dans le manifeste. Ce n'est pas l'indice original lui-même.

Les 34 patients déjà complets dans `paires/y` ont le statut `volume_complet_conserve` : aucun npy n'est écrit ici pour eux.
C158 a le statut `exclu_en_attente` : rien n'est généré.
`en_attente` signifie que le contrôle sans bruit n'a pas encore été exécuté. Ce n'est pas une acceptation.

Deux doses : dose25 N0=6750 (code 25) et dose10 N0=2700 (code 10).
Graine : SeedSequence([42, patient_int, indice_original, dose_code]).
