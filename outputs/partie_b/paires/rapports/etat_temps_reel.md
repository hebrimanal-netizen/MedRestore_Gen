# État en temps réel — génération Partie B

Dernier relevé : **2026-12-08T09:38:44Z**

## Statut : génération ARRÊTÉE (worker mort à 08:36Z, aucune relance)

Relance de 06:33:51Z : parent 15364, worker 320, `--workers 1 --exclure C158`. Les deux processus sont absents. Dernière ligne : `2026-12-08T08:36:15Z PARENT_ERREUR un worker s'est arrêté pendant un patient`.

| Élément | Valeur |
| --- | --- |
| Patients validés | 34/99 au journal, soit 34 sur 98 admissibles. C158 exclu. |
| Dernier validé contenu | **C296** N=329, `PARENT_OK` 34/99 à 08:34:45Z. |
| Patient interrompu | **C157** N=322, écriture depuis 08:34:45Z, pas de `PATIENT_FIN`. Deux `C157.npy.part` de 84 410 496 o laissés en place. |
| Incident | Ntfs 50 à 08:35:51Z sur les deux `.part` de C157. Plus récent : Ntfs 7 à 09:29:12.501Z et Partition 1006 disque 1 à 09:29:12.077Z. Relance refusée à 09:38:44Z (moins de 30 min). |
| Débit | environ 930 à 1 200 coupes/h sur cette relance. |
| Relance | non effectuée après cet arrêt. |
