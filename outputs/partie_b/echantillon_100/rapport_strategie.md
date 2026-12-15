# Stratégie — échantillon 100 coupes par patient

Mesure du manifeste : 2026-12-09T08:26:58Z. Mesure disque corrigée : 2026-12-09T08:40:47Z.
La génération de volumes n'est pas lancée. Le dataset n'est pas terminé.

## Formule

`indices = np.unique(np.round(np.linspace(0, N-1, 100)).astype(np.int64))`

Un patient, ses propres coupes. 64 patients × 100 indices = 6 400 coupes candidates avant contrôle qualité.
Ce n'est pas 100 coupes au total pour les 64. Les indices du manifeste sont les indices originaux de la Partie A.
`np.unique` retire les doublons et n'ajoute rien. Pour ces 64 patients (N de 257 à 396), la formule a produit 100 indices distincts pour chacun. La relecture du CSV confirme 0 écart avec la formule.

## Doses

dose25, N0 = 6750, dose_code = 25. dose10, N0 = 2700, dose_code = 10.
Protocole importé de `medrestore/generer_paires.py` (radon 360, Poisson, FBP rampe, clip [0, 1] float32). SHA256 du fichier source inchangé : `3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB`.

## Patients non régénérés

Les 34 patients qui ont déjà les deux npy finaux dans `paires/y` sont `volume_complet_conserve`. Aucun fichier échantillon pour eux. Leurs 68 npy n'ont pas été modifiés.
C158 est `exclu_en_attente` (`EXCLU_EN_ATTENTE`). Rien n'est généré.
Les `.part` de C157 dans `paires/y` (128 octets, dose25 et dose10) sont toujours là. Ils ne sont pas des volumes finaux.

## Effectif relu sur le disque

- Patients restants : 64
- Patients avec exactement 100 indices : 64
- Coupes sélectionnées : 6400 / 6400
- Acceptées : 0
- Rejetées : 0
- Doses écrites : 0
- N restant minimum : 257 (C019, indices 0 à 256)
- N restant maximum : 396
- Premier patient incomplet, ordre d'identifiant : C001
- Aucun dossier `y/` d'échantillon

`statut_controle = en_attente` signifie que `controler_sans_bruit` n'a pas été exécuté. Ce n'est pas une acceptation.
K, plus tard, sera le nombre de coupes acceptées. K n'est pas N et n'est pas un volume complet.

## État de F: — instable, volumes non écrits

- HealthStatus : Warning
- OperationalStatus : Full Repair Needed
- GUID de F: : `\\?\Volume{0f3c6c99-adbb-48d8-b91b-1c95a2256e9d}\`
- Libre au manifeste : 47 984 074 752 octets
- BatteryStatus : 2 (secteur)
- RAM libre à 08:26:58Z : 2 489 225 216 octets (au-dessus de 1,6 Gio)
- RAM libre à 08:40Z : 1 266 900 992 octets (en dessous de 1,6 Gio)

Incidents de la liste dans les 30 minutes précédant 08:41Z, sur le disque USB (disque 1) :

- UASPStor 129 à 2026-12-09T08:40:11Z : réinitialisation `\Device\RaidPort9`
- disk 51 à 2026-12-09T08:40:33Z : erreur de pagination sur `\Device\Harddisk1\DR12` (49 événements disk 11/51/153/157 sur 30 minutes)
- NTFS 7 à 2026-12-09T08:40:47Z : écriture endommagée de `\$LogFile` sur le volume `{3825d765-d9c3-4d11-a6e4-25318ce70183}` (volume sans lettre, pas F:)
- Partition 1006 : aucun

Le premier journal (08:26:58Z) disait « aucun incident » parce que la mesure PowerShell s'arrêtait avant la requête d'événements. Cette phrase est fausse. Les événements NTFS 7 de 08:09Z existaient déjà, et de nouveaux événements USB/NTFS sont arrivés à 08:40Z.

## Génération

Non lancée. Pas de PID. Un seul worker n'a pas été démarré.
Les portes qui échouent : événements de la liste depuis moins de 30 minutes, F: Warning / Full Repair Needed, RAM libre redescendue sous 1,6 Gio.
Le manifeste de sélection, le bilan et l'en-tête de `manifeste_paires.csv` sont écrits. Aucun volume de bruit.
