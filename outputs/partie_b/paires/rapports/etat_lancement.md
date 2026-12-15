statut: en_cours

# État du lancement — Partie B

Constat : 2026-12-06, processus vivant. Ne pas le tuer.

## Agents précédents

- 2381afb8 (4 décembre) : transcript arrêté pendant le diagnostic disque et la lecture de `generer_paires.py`. Aucun lancement dans ce transcript.
- 1f445bf2 (6 décembre, 11:56 UTC) : erreur interne au premier audit. Aucun lancement dans ce transcript.
- Sur disque, un lancement a tout de même eu lieu à 12:13:16 (PID 24992, documenté ici auparavant). Il est mort à 12:15:34, code `-1073741818` (`0xC0000006`). Journal Windows : `python.exe`, module `VCRUNTIME140.dll`, exception `c0000006` (page illisible). Patients terminés : 0/99. Les `.part` de C219 n'étaient pas des NPY valides.

## Processus actuel

- PID Python : 25804
- Parent : cmd.exe 18160, `C:\Windows\System32\cmd.exe /d /c F:\MedRestore_Gen\outputs\partie_b\paires\logs\lancer_complet.cmd`
- Commande : `"C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe" -u "F:\MedRestore_Gen\medrestore\generer_paires.py" --complet --je-confirme-les-32073-coupes`
- Démarrage : 2026-12-06T12:28:11Z
- CPU observé en hausse (environ 303 s) et mémoire de travail environ 195 Mo, plus de trois minutes après le délai qui avait tué le PID 24992.

## Progression

- Patients terminés : 0 / 99
- Coupes terminées : 0 / 32073
- En cours : C219, N=344, split train, schéma lignes_index
- NPY finaux dose25 : 0. NPY finaux dose10 : 0
- Fichiers réels : `y\dose25\C219.npy.part` et `y\dose10\C219.npy.part`, 90177664 octets chacun (en-tête NPY + volume float32)
- Dernière ligne de `logs\generation.log` : `PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose10\C219.npy.part`
- Comparaison C219 index 172 : pas encore exécutée. Le script la fait après l'écriture du patient et s'arrête si les chaînes PSNR diffèrent du CSV.

## Espace (octets libres)

- Audit de reprise : C: 249638912 ; F: 51416367104
- Lu au démarrage par le script : C: 252280832 ; F: 51596722176
- Après preuve du processus : C: 247484416 ; F: 51416363008

## Intégrité

Les 15 fichiers échantillonnés (Partie A, splits, prototype, pilote, `simuler_bruit.py`) ont les mêmes tailles et dates qu'avant ce lancement (`INTEGRITE_CHANGES=0`). Le pilote n'a pas été relancé.

Reprise si ce processus meurt : `F:\MedRestore_Gen\outputs\partie_b\paires\logs\lancer_complet.cmd`
