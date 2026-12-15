# Bilan generation Partie B

Constat UTC : 2026-12-06T19:46:19.006Z
Generation : **EN COURS**
**Partie B non terminee** (8/99 patients avec deux npy finaux). Les controles de lecture (shape, dtype, min/max, NaN, Inf) ne sont pas faits : 99/99 n'est pas atteint.

Historique : le PID 5804 (commande identique, demarre 2026-12-06 15:39:51, parent cmd 12184) etait vivant jusqu'au releve 17:07:48 UTC, patient C115 en cours. Il a disparu avant 17:13:43 UTC, en meme temps que le cmd 12184, sans Traceback ni LANCEUR_FIN dans generation.log. Le journal Systeme Windows a 17:11:39-17:12:09 UTC indique un echec d'ecriture differee NTFS sur dose10\C115.npy.part, un volume F: a reparer, et une reinitialisation du peripherique USB (UASPStor). Cette surveillance n'a pas tue 5804. Une seule relance a ete faite a 17:17:57 UTC : PID 23224, meme commande, parent cmd 8640, via lancer_complet.cmd, journal en ajout. Au demarrage de cette relance, C219, C180, C267 et C027 ont ete journalises PATIENT_REPRISE, sans PATIENT_ECRITURE. Les mtime de C219 sont restes 2026-12-06T12:28:15.826Z et 2026-12-06T12:28:15.830Z. Les .part orphelins de C115 ont ete supprimes par ce processus, pas a la main. Aucun second processus en parallele. generer_paires.py, la Partie A, les splits, les sources, le pilote et le prototype n'ont pas ete modifies. Aucune migration. F: au moment de la relance : HealthStatus Warning, OperationalStatus Full Repair Needed, fsutil : volume non integre. La relance a quand meme ete faite une fois, comme demande apres un arret avec des patients valides.
Second arret : le PID 23224 etait vivant au releve 2026-12-06T18:48:35.826Z (CPU 3968,547 s, C224 en cours, 7 npy finaux par dose) et absent au releve 2026-12-06T18:52:36.114Z. Le cmd parent 8640 etait absent. generation.log n'a ni Traceback ni LANCEUR_FIN pour cet arret ; derniere ligne PATIENT_ECRITURE C224. Journal Systeme Windows 2026-12-06T18:50:44Z : ecriture differee NTFS echouee sur dose10\C224.npy.part, erreurs de pagination sur \Device\Harddisk1\DR6, journal de transactions F: non vide. fsutil : volume non integre. HealthStatus Warning, OperationalStatus Full Repair Needed. Le processus n'a pas ete tue. Reprise unique de cet arret : 2026-12-06 18:56:01 UTC, PID 24128, parent cmd 8808, meme commande, journal en ajout. Cette reprise a journalise PATIENT_REPRISE pour C219, C180, C267, C027, C115, C098 et C002, sans PATIENT_ECRITURE pour ces patients. Mtime C219 inchanges : 90 177 664 octets, 2026-12-06T12:28:15.826Z et 2026-12-06T12:28:15.830Z. Les .part de C224 ont ete supprimes par PID 24128. Un seul python. Si ce PID s'arrete immediatement, aucune autre relance.

## Processus

- PID 24128 : **arrete** au moment de ce releve. Ce script ne relance pas Python.
- Aucune relance n'a ete faite par le script de surveillance.

## Dernier releve

- UTC : 2026-12-06T19:46:19.006Z
- Patients avec deux npy finaux : **8/99**.
- Fichiers npy finaux : dose25 = 8, dose10 = 8.
- Fichiers .part : dose25 = 1, dose10 = 1.
- Patient en cours (noms des .part) : C050.
  - `C050.npy.part` : 103 284 864 octets, mtime 2026-12-06T19:23:51.246Z.
  - `C050.npy.part` : 103 284 864 octets, mtime 2026-12-06T19:23:51.249Z.
- Dernier patient marque termine dans etat_generation.json : C224.
- etat_generation.json : statut=en_cours, patients_termines=8, coupes_terminees=2520, coupes_attendues=32073, fichiers_dose25=8, fichiers_dose10=8, generation_complete_cohorte=False, utc=2026-12-06T19:23:51.223721+00:00, mtime fichier=2026-12-06T19:23:51.226Z.
- Les coupes_terminees du fichier d'etat comptent les patients deja clos. Elles n'incluent pas les coupes du patient encore en .part.
- Derniere ligne de generation.log (6 906 octets, mtime 2026-12-06T19:44:18.100Z) :

```
LANCEUR_FIN code=-1073741818 06/12/2026 19:44:18,10
```

## C219 non recalcule

- dose25\C219.npy : 90 177 664 octets, mtime 2026-12-06T12:28:15.826Z.
- dose10\C219.npy : 90 177 664 octets, mtime 2026-12-06T12:28:15.830Z.
- Taille et mtime identiques au volume deja valide (90 177 664 octets, 2026-12-06 12:28:15 UTC). C219 n'a pas ete recalcule par le processus en cours.
- Le lancement courant (dernier LANCEUR_DEBUT) contient PATIENT_REPRISE C219 volumes valides, non recalcules.
- Le lancement courant ne contient pas PATIENT_ECRITURE C219.

## Espace disque

- C: taille 247 857 147 904 octets, libre **9 466 470 400** octets.
- F: taille 255 387 680 768 octets, libre **52 522 348 544** octets.
- F: libre reste au-dessus de 10 000 000 000 octets (ecart : 42 522 348 544 octets).
- Ecart depuis le releve precedent : C: 1 403 600 896 octets, F: 0 octets.
- C: est passe sous 10 000 000 000 octets entre les releves 2026-12-06T18:04:27.075Z (10 177 429 504 octets libres) et 2026-12-06T18:08:27.363Z (9 081 225 216 octets libres). Win32_PageFileUsage mesure ensuite : C:\pagefile.sys alloue 18 022 Mo, usage courante 1 646 Mo. Un releve anterieur, vers 17:14 UTC, indiquait 16 981 Mo alloues. Le processus n'a pas ete tue. Le seuil de 10 Go demande porte sur F:.

## Releves (8 derniers)

| UTC | PID vivant | CPU s | npy25 | npy10 | part | C: libre | F: libre | etat patients | patient .part |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-06T19:18:16.643Z | 1 | 865,016 | 7 | 7 | 1+1 | 7 125 995 520 | 52 729 040 896 | 7 | C224 |
| 2026-12-06T19:22:17.070Z | 1 | 1016,031 | 7 | 7 | 1+1 | 8 070 266 880 | 52 729 040 896 | 7 | C224 |
| 2026-12-06T19:26:17.682Z | 1 | 1190,188 | 8 | 8 | 1+1 | 8 071 667 712 | 52 522 360 832 | 8 | C050 |
| 2026-12-06T19:30:17.904Z | 1 | 1348,266 | 8 | 8 | 1+1 | 8 070 934 528 | 52 522 360 832 | 8 | C050 |
| 2026-12-06T19:34:18.162Z | 1 | 1521,031 | 8 | 8 | 1+1 | 8 068 595 712 | 52 522 360 832 | 8 | C050 |
| 2026-12-06T19:38:18.425Z | 1 | 1698,797 | 8 | 8 | 1+1 | 8 067 891 200 | 52 522 348 544 | 8 | C050 |
| 2026-12-06T19:42:18.718Z | 1 | 1849,547 | 8 | 8 | 1+1 | 8 062 869 504 | 52 522 348 544 | 8 | C050 |
| 2026-12-06T19:46:19.006Z | 0 |  | 8 | 8 | 1+1 | 9 466 470 400 | 52 522 348 544 | 8 | C050 |

Le journal de ces releves est `rapports\surveillance_pid5804.tsv`. Intervalle vise : 240 s.

## Erreurs et lancements anterieurs

Extrait du journal, sans reinterpretation :

```
LANCEUR_DEBUT 06/12/2026 12:13:16,24
PATIENT_DEBUT C219 N=344 split=train schema=lignes_index
PATIENT_ECRITURE C219 doses=[25, 10] octets=180363264 F_LIBRE=51596738560
LANCEUR_FIN code=-1073741818 06/12/2026 12:15:34,95
LANCEUR_DEBUT 06/12/2026 12:28:10,08
PATIENT_DEBUT C219 N=344 split=train schema=lignes_index
PATIENT_ECRITURE C219 doses=[25, 10] octets=180363264 F_LIBRE=51596722176
PATIENT_FIN C219 N=344
PATIENT_OK C219 1/99
PATIENT_DEBUT C180 N=347 split=train schema=lignes_index
PATIENT_ECRITURE C180 doses=[25, 10] octets=181936128 F_LIBRE=51416268800
Traceback (most recent call last):
numpy._core._exceptions._ArrayMemoryError: Unable to allocate 5.62 MiB for an array with shape (1024, 360) and data type complex128
LANCEUR_FIN code=1 06/12/2026 13:19:57,73
LANCEUR_DEBUT 06/12/2026 15:39:50,44
PATIENT_DEBUT C219 N=344 split=train schema=lignes_index
PATIENT_REPRISE C219 volumes valides, non recalculés
PATIENT_OK C219 1/99
PATIENT_DEBUT C180 N=347 split=train schema=lignes_index
PATIENT_ECRITURE C180 doses=[25, 10] octets=181936128 F_LIBRE=53810995200
PATIENT_FIN C180 N=347
PATIENT_OK C180 2/99
PATIENT_DEBUT C267 N=333 split=train schema=lignes_index
PATIENT_ECRITURE C267 doses=[25, 10] octets=174596096 F_LIBRE=53628952576
PATIENT_FIN C267 N=333
PATIENT_OK C267 3/99
PATIENT_DEBUT C027 N=298 split=train schema=lignes_index
PATIENT_ECRITURE C027 doses=[25, 10] octets=156246016 F_LIBRE=53454249984
PATIENT_FIN C027 N=298
PATIENT_OK C027 4/99
PATIENT_DEBUT C115 N=287 split=train schema=lignes_index
PATIENT_ECRITURE C115 doses=[25, 10] octets=150478848 F_LIBRE=53297901568
LANCEUR_DEBUT 06/12/2026 17:17:57,05
PATIENT_DEBUT C219 N=344 split=train schema=lignes_index
PATIENT_REPRISE C219 volumes valides, non recalculés
PATIENT_OK C219 1/99
PATIENT_DEBUT C180 N=347 split=train schema=lignes_index
PATIENT_REPRISE C180 volumes valides, non recalculés
PATIENT_OK C180 2/99
PATIENT_DEBUT C267 N=333 split=train schema=lignes_index
PATIENT_REPRISE C267 volumes valides, non recalculés
PATIENT_OK C267 3/99
PATIENT_DEBUT C027 N=298 split=train schema=lignes_index
PATIENT_REPRISE C027 volumes valides, non recalculés
PATIENT_OK C027 4/99
PATIENT_DEBUT C115 N=287 split=train schema=lignes_index
PATIENT_ECRITURE C115 doses=[25, 10] octets=150478848 F_LIBRE=53206417408
PATIENT_FIN C115 N=287
PATIENT_OK C115 5/99
PATIENT_DEBUT C098 N=299 split=train schema=lignes_index
PATIENT_ECRITURE C098 doses=[25, 10] octets=156770304 F_LIBRE=53206339584
PATIENT_FIN C098 N=299
PATIENT_OK C098 6/99
PATIENT_DEBUT C002 N=280 split=train schema=lignes_index
PATIENT_ECRITURE C002 doses=[25, 10] octets=146808832 F_LIBRE=53049475072
PATIENT_FIN C002 N=280
PATIENT_OK C002 7/99
PATIENT_DEBUT C224 N=332 split=train schema=lignes_index
PATIENT_ECRITURE C224 doses=[25, 10] octets=174071808 F_LIBRE=52902588416
LANCEUR_DEBUT 06/12/2026 18:56:01,22
PATIENT_DEBUT C219 N=344 split=train schema=lignes_index
PATIENT_REPRISE C219 volumes valides, non recalculés
PATIENT_OK C219 1/99
PATIENT_DEBUT C180 N=347 split=train schema=lignes_index
PATIENT_REPRISE C180 volumes valides, non recalculés
PATIENT_OK C180 2/99
PATIENT_DEBUT C267 N=333 split=train schema=lignes_index
PATIENT_REPRISE C267 volumes valides, non recalculés
PATIENT_OK C267 3/99
PATIENT_DEBUT C027 N=298 split=train schema=lignes_index
PATIENT_REPRISE C027 volumes valides, non recalculés
PATIENT_OK C027 4/99
PATIENT_DEBUT C115 N=287 split=train schema=lignes_index
PATIENT_REPRISE C115 volumes valides, non recalculés
PATIENT_OK C115 5/99
PATIENT_DEBUT C098 N=299 split=train schema=lignes_index
PATIENT_REPRISE C098 volumes valides, non recalculés
PATIENT_OK C098 6/99
PATIENT_DEBUT C002 N=280 split=train schema=lignes_index
PATIENT_REPRISE C002 volumes valides, non recalculés
PATIENT_OK C002 7/99
PATIENT_DEBUT C224 N=332 split=train schema=lignes_index
PATIENT_ECRITURE C224 doses=[25, 10] octets=174071808 F_LIBRE=52729040896
PATIENT_FIN C224 N=332
PATIENT_OK C224 8/99
PATIENT_DEBUT C050 N=394 split=train schema=lignes_index
PATIENT_ECRITURE C050 doses=[25, 10] octets=206577664 F_LIBRE=52728938496
LANCEUR_FIN code=-1073741818 06/12/2026 19:44:18,10
```

Le lancement courant (depuis le dernier LANCEUR_DEBUT) ne contient pas Traceback, Error ni STOP.

## Decision

**Partie B non terminee.** Le processus de generation est arrete avant 99/99. Aucune relance automatique.
