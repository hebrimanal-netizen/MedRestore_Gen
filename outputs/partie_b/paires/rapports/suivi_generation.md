# Suivi génération Partie B

Constat UTC : 2026-12-06T15:51:56Z

Le processus déjà lancé n'a pas été relancé. Les 32 073 coupes ne sont pas terminées.

- PID : 5804, vivant. Commande : `"C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe" -u "F:\MedRestore_Gen\medrestore\generer_paires.py" --complet --je-confirme-les-32073-coupes`. Démarrage UTC : 2026-12-06T15:39:51Z.
- Patients terminés : 1 / 99 (C219, `PATIENT_OK C219 1/99`). `etat_generation.json` (mtime 2026-12-06T15:40:02Z) : `statut=en_cours`, `patients_termines=1`, `coupes_terminees=344`, `coupes_attendues=32073`, `generation_complete_cohorte=false`.
- Patient en cours : C180. Dernière ligne du journal : `PATIENT_ECRITURE C180 doses=[25, 10] octets=181936128 F_LIBRE=53810995200`. Pas de `PATIENT_FIN` pour C180. Deux fichiers `.part` : `y\dose25\C180.npy.part` et `y\dose10\C180.npy.part`, 90 964 096 octets chacun, mtime 2026-12-06T15:40:02Z (taille et mtime inchangés entre 15:50:47 et 15:51:17 UTC).
- Progression : CPU 482 s à 2026-12-06T15:50:47Z, puis 499,484375 s à 2026-12-06T15:51:17Z (+17,484375 s de CPU en 30,19 s). Mémoire de travail 221 319 168 puis 241 070 080 octets. À 2026-12-06T15:51:56Z le PID est toujours vivant, CPU 525,75 s.
- Npy définitifs : 1 dans `y\dose25`, 1 dans `y\dose10`. Fichiers `.part` : 2.
- C219 non réécrit : `y\dose25\C219.npy` 90 177 664 octets, mtime 2026-12-06T12:28:15.8262085Z ; `y\dose10\C219.npy` 90 177 664 octets, mtime 2026-12-06T12:28:15.8302069Z. Identiques au relevé de référence 2026-12-06 12:28:15 UTC. Le journal de ce lancement contient `PATIENT_REPRISE C219 volumes valides, non recalculés`.
- Espace libre à 2026-12-06T15:51:56Z : C: 154 234 880 octets ; F: 53 629 050 880 octets.
- Journal : `outputs\partie_b\paires\logs\generation.log`, 2 990 octets, mtime 2026-12-06T15:40:02.1333313Z. Aucune ligne nouvelle depuis `PATIENT_ECRITURE C180`.
