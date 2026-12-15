# Bilan des patients — génération Partie B

Fichier produit automatiquement par `construire_livrables.py` (lecture seule). Ne pas éditer à la main : relancer le script.

Relevé automatique du **2026-12-07T11:51:30Z** (UTC) par `construire_livrables.py` — état : **génération en cours** (non terminée).
aucun processus generer_paires* actif au moment du relevé.

| Split | Patients | Admissibles | Terminés | En cours | En attente | Exclus | Échecs | Coupes générées | Coupes admissibles | Coupes total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| train | 69 | 68 | 16 | 0 | 52 | 1 | 0 | 5 010 | 22 044 | 22 407 |
| validation | 15 | 15 | 0 | 0 | 15 | 0 | 0 | 0 | 4 850 | 4 850 |
| test | 15 | 15 | 0 | 0 | 15 | 0 | 0 | 0 | 4 816 | 4 816 |
| **total** | 99 | 98 | 16 | 0 | 82 | 1 | 0 | 5 010 | 31 710 | 32 073 |

Patients terminés : **16 / 98 admissibles** (99 dans la cohorte). Coupes générées : **5 010 / 31 710 admissibles** (32 073 au total). Reste : 26 700 coupes.

## Règles de statut

- **terminé** : les deux `.npy` finaux (`y\dose25`, `y\dose10`) existent, leur en-tête est valide (shape `(N, 256, 256)`, `<f4`, offset 128, taille N·262 144 + 128 octets, N lu dans la méta de la Partie A), `etats_patients\<patient>.json` porte `termine=true` et `index.csv` contient N lignes pour ce patient. Les `.part` ne comptent jamais.
- **en cours** : verrou `verrous\<patient>.lock` tenu par un processus Python vivant.
- **en attente** : pas encore traité, ou fichiers `.part` / verrou orphelins (à recalculer).
- **exclu** : listé dans `etat_generation.json` → `patients_exclus_en_attente`.
- **échec** : listé dans `patients_en_echec`, ou `.npy` final présent mais invalide.

Coupes admissibles = somme des N des patients non exclus. Coupes générées = somme des N des patients terminés.

## Patients par statut

- **terminé** (16) :
  - C219 (train, N=344)
  - C180 (train, N=347)
  - C267 (train, N=333)
  - C027 (train, N=298)
  - C115 (train, N=287)
  - C098 (train, N=299)
  - C002 (train, N=280)
  - C224 (train, N=332)
  - C050 (train, N=394)
  - C182 (train, N=274)
  - C238 (train, N=229)
  - C030 (train, N=303)
  - C160 (train, N=315)
  - C266 (train, N=331)
  - C268 (train, N=370)
  - C155 (train, N=274)
- **en attente** (82) : C130, C193, C107, C170, C221, C141, C113, C246, C203, C280, C023, C125, C234, C186, C150, C140, C135, C296, C157, C252, C037, C124, C081, C128, C129, C070, C190, C175, C231, C021, C120, C241, C145, C004, C052, C126, C169, C202, C078, C179, C092, C016, C019, C077, C151, C181, C299, C072, C217, C137, C255, C074, C001, C293, C174, C272, C162, C261, C095, C218, C249, C232, C189, C102, C099, C258, C295, C012, C166, C227, C031, C213, C257, C042, C067, C100, C111, C121, C290, C009, C049, C245
- **exclu** (1) :
  - C158 (train, N=363) — EXCLU_EN_ATTENTE : exclu par --exclure, en attente de décision scientifique

## Estimation du temps restant (indicative)

Débit mesuré le 2026-12-06 (`rapports/lancement_parallele.md`) : environ 727 coupes/h par worker. Pour 26 700 coupes : ≈ 36.7 h avec 1 worker, ≈ 18.4 h avec 2 workers, hors interruptions.

## Contexte machine au relevé

C: libre 6.23 Go ; F: libre 51.28 Go.

État écrit par le générateur (`etat_generation.json`, recopié tel quel) : statut `en_cours`, patients_termines 16, coupes_terminees 5010, utc `2026-12-07T11:34:07.315825+00:00`, generation_complete_cohorte `False`.
