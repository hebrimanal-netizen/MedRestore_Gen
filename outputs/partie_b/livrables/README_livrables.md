# Livrables Partie B — MedRestore Gen, Fiche 04

Dossier : `F:\MedRestore_Gen\outputs\partie_b\livrables\`. Tous ces fichiers sont produits en **lecture seule** du reste du projet :
rien n'est écrit ailleurs que dans ce dossier. **La génération est en cours** : les comptes sont ceux du dernier relevé daté.

## Fichiers

| Fichier | Contenu | Produit par |
| --- | --- | --- |
| `construire_livrables.py` | script réexécutable qui reconstruit les livrables depuis l'état réel du disque | — |
| `index_patients_coupes.csv` | une ligne par patient (99) : split, schéma de méta, N attendu, pas_cm, statut (terminé / en cours / en attente / exclu / échec), présence, taille et contrôle d'en-tête des `.npy` dose25/dose10, `.part`, état patient, lignes de `index.csv`, verrou, coupes générées | script (défaut) |
| `bilan_patients_statut.md` | comptes par split et par statut, coupes générées / 31 710 admissibles / 32 073, liste des patients, estimation du temps restant | script (défaut) |
| `rapport_validation_fichiers.md` | contrôle d'en-tête de tous les `.npy` finaux, reprise du manifeste SHA-256 des 28 fichiers, résultat de `--complet` s'il a été lancé | script (défaut) |
| `etat_livrables.json` | résumé machine du dernier relevé | script (défaut) |
| `statistiques_bruit.md` | métriques disponibles avec leur source (prototype, pilote), métriques non disponibles, échantillon léger recalculé, comparaison pilote / génération | script `--statistiques` |
| `statistiques_bruit_echantillon.csv` | détail par coupe et par dose de l'échantillon | script `--statistiques` |
| `statistiques_bruit_agregees.csv` | agrégats par dose et par split | script `--statistiques` |
| `metriques_disponibles_sources.csv` | métriques du prototype et du pilote, recopiées | script `--statistiques` |
| `reproductibilite_pilote_vs_generation.csv` | comparaison octet par octet des coupes du pilote avec les volumes générés | script `--statistiques` |
| `validation_integrale.csv` | SHA-256, NaN, Inf, hors [0, 1], min, max de chaque `.npy` final | script `--complet` (pas encore lancé) |
| `rapport_scientifique_partie_b.md` | rapport : objectif, données, formules, reproductibilité, contrôles, résultats, état, incidents, C158, limites | rédigé ; blocs `<!-- AUTO:… -->` mis à jour par le script |
| `README_livrables.md` | ce fichier | — |

## Régénérer

Dans PowerShell, priorité basse (le script se met aussi lui-même en priorité « inférieure à la normale ») :

```powershell
$env:TEMP='F:\MedRestore_Gen\temp'; $env:TMP=$env:TEMP; $env:TMPDIR=$env:TEMP; $env:MPLCONFIGDIR=$env:TEMP; $env:PYTHONDONTWRITEBYTECODE='1'
$py='C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe'
$s='F:\MedRestore_Gen\outputs\partie_b\livrables\construire_livrables.py'

# Mode rapide (quelques secondes ; lit les 99 méta JSON, environ 28 Mo, et les en-têtes NPY) :
$p = Start-Process $py -ArgumentList $s -PassThru -NoNewWindow -Wait

# Rapide + échantillon de statistiques (au plus 3 coupes par patient terminé, environ 2,3 Mo lus par patient) :
$p = Start-Process $py -ArgumentList $s,'--statistiques' -PassThru -NoNewWindow -Wait

# Vérification intégrale : seulement quand la génération est arrêtée (relit environ 16,6 Go sur F:) :
$p = Start-Process $py -ArgumentList $s,'--complet','--statistiques' -PassThru -NoNewWindow -Wait
```

Le script ne lance ni Radon, ni FBP, ni génération, ni multiprocessing. Il lit `index.csv`, `bilan_patients.csv` et
`etat_generation.json` d'un seul trait pour ne pas gêner leur remplacement atomique par le générateur. Les `.part` ne sont jamais comptés.

## Reste à faire avant la livraison (2026-12-07, 22:00 UTC)

1. Relancer le script juste avant l'envoi (mode rapide, ou `--statistiques` si de nouveaux patients sont terminés) pour dater l'état ; vérifier dans `bilan_patients_statut.md` que la mention « génération en cours » est bien celle attendue.
2. Relire les marqueurs **[À METTRE À JOUR]** de `rapport_scientifique_partie_b.md` (§ 6.3, § 7, § 10).
3. Indiquer dans l'envoi que la génération n'est pas finie : au débit mesuré (≈ 727 coupes/h par worker), les coupes restantes demandent bien plus que le temps disponible d'ici 22:00 UTC (voir l'estimation dans le bilan).
4. Trancher le cas **C158** (options au § 8 du rapport) ; aucune n'est appliquée.
5. Après la génération : `--complet`, sauvegarde externe des `.npy` avec contrôle des SHA-256, `chkdsk F: /scan` (générateur arrêté), statistiques finales sur validation et test.
6. Interface de visualisation : non commencée.
