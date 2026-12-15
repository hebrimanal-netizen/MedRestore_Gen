# Suivi parallele Partie B

Surveillance en lecture seule, demarree le 2026-12-06T20:47:12.6939006Z.
Moniteur PowerShell PID 6664. Ce processus ne genere pas de volumes : il lit l'etat et ajoute des passages ici.
Le parent 10016 et ses workers ne sont pas relances, pas modifies, pas arretes.
Dernier passage = etat reel. Ne pas lire un passage ancien comme l'etat courant.
La generation n'est declaree terminee que si une section « Controles de lecture » conclut que les controles passent.

## Passage 1 — 2026-12-06T20:47:12.7438738Z

- Parent PID 10016 : vivant. CPU cumul 0,5 s. RAM processus 32350208 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 12959744 octets.
- Worker PID 372 : vivant. CPU cumul 692,3 s. Occupation recente : n/d. RAM processus 255746048 octets. Compteur brut IOReadBytesPersec 83926947.
- Worker PID 9132 : vivant. CPU cumul 694,0 s. Occupation recente : n/d. RAM processus 240254976 octets. Compteur brut IOReadBytesPersec 84009725.
- RAM libre : 2677657600 octets.
- C: libre : 9677664256 octets. F: libre : 52378324992 octets.
- .npy finaux dose25 : 8. dose10 : 8. Patients avec les deux : 8/99.
- .part dose25 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C182.npy.part 71827584 2026-12-06T20:31:29.9069185Z
- .part dose10 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C182.npy.part 71827584 2026-12-06T20:31:29.9069185Z
- Verrous : C050.lock=9132 ; C182.lock=372
- Mtime et taille des 8 proteges : inchanges (controle 2026-12-06T20:47:12.7438738Z).
- Journal parallele : 3847 octets, mtime 2026-12-06T20:31:30.9250472Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T20:31:29.890440+00:00 PATIENT_DEBUT C050 N=394 pid=9132
  2026-12-06T20:31:29.906918+00:00 PART_NON_FINI C050.npy.part octets=128 recalcul integral, un .part n'est pas un volume fini
  2026-12-06T20:31:29.906918+00:00 PATIENT_DEBUT C182 N=274 pid=372
  2026-12-06T20:31:29.906918+00:00 PART_NON_FINI C050.npy.part octets=128 recalcul integral, un .part n'est pas un volume fini
  2026-12-06T20:31:29.906918+00:00 PATIENT_ECRITURE C182 doses=[25, 10] octets=143663104 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PATIENT_ECRITURE C050 doses=[25, 10] octets=206577664 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose25\C050.npy.part
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose10\C050.npy.part
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 8, dernier C224, utc 2026-12-06T20:31:29.856278+00:00, complet False.
- Debit recent : pas de fenetre precedente.
- Lecture integrale du journal impossible : Exception lors de l'appel de « ReadLines » avec « 1 » argument(s) : « Le processus ne peut pas accéder au fichier 'F:\MedRestore_Gen\outputs\partie_b\paires\logs\generation_parallele.log', car il est en cours d'utilisation par un autre processus. »
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=aucun ; dernier PATIENT_FIN=aucun ; dernier PARENT_OK=aucun ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

Moniteur PID 6664 arrete volontairement a 2026-12-06T20:49:23.1879436Z : la lecture integrale du journal echouait (fichier tenu ouvert par le superviseur). Relance du meme lecteur. PID de generation non touches.

## Passage 2 — 2026-12-06T20:49:23.8207783Z

- Parent PID 10016 : vivant. CPU cumul 0,5 s. RAM processus 32350208 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 12959744 octets.
- Worker PID 372 : vivant. CPU cumul 795,6 s. Occupation recente : n/d. RAM processus 274042880 octets. Compteur brut IOReadBytesPersec 92577699.
- Worker PID 9132 : vivant. CPU cumul 799,1 s. Occupation recente : n/d. RAM processus 257974272 octets. Compteur brut IOReadBytesPersec 92660477.
- RAM libre : 2644066304 octets.
- C: libre : 9678446592 octets. F: libre : 52378316800 octets.
- .npy finaux dose25 : 8. dose10 : 8. Patients avec les deux : 8/99.
- .part dose25 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C182.npy.part 71827584 2026-12-06T20:31:29.9069185Z
- .part dose10 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C182.npy.part 71827584 2026-12-06T20:31:29.9069185Z
- Verrous : C050.lock=9132 ; C182.lock=372
- Mtime et taille des 8 proteges : inchanges (controle 2026-12-06T20:49:23.8207783Z).
- Journal parallele : 3847 octets, mtime 2026-12-06T20:31:30.9250472Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T20:31:29.890440+00:00 PATIENT_DEBUT C050 N=394 pid=9132
  2026-12-06T20:31:29.906918+00:00 PART_NON_FINI C050.npy.part octets=128 recalcul integral, un .part n'est pas un volume fini
  2026-12-06T20:31:29.906918+00:00 PATIENT_DEBUT C182 N=274 pid=372
  2026-12-06T20:31:29.906918+00:00 PART_NON_FINI C050.npy.part octets=128 recalcul integral, un .part n'est pas un volume fini
  2026-12-06T20:31:29.906918+00:00 PATIENT_ECRITURE C182 doses=[25, 10] octets=143663104 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PATIENT_ECRITURE C050 doses=[25, 10] octets=206577664 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose25\C050.npy.part
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose10\C050.npy.part
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 8, dernier C224, utc 2026-12-06T20:31:29.856278+00:00, complet False.
- Debit recent : pas de fenetre precedente.
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C182 ; dernier PATIENT_FIN=aucun ; dernier PARENT_OK=aucun ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 3 — 2026-12-06T20:53:38.5240522Z

- Parent PID 10016 : vivant. CPU cumul 0,6 s. RAM processus 35278848 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 12959744 octets.
- Worker PID 372 : vivant. CPU cumul 974,7 s. Occupation recente : 70,1 % d'un coeur sur 255 s. RAM processus 142618624 octets. Compteur brut IOReadBytesPersec 107007218.
- Worker PID 9132 : vivant. CPU cumul 981,3 s. Occupation recente : 71,2 % d'un coeur sur 255 s. RAM processus 286019584 octets. Compteur brut IOReadBytesPersec 107078397.
- RAM libre : 2945859584 octets.
- C: libre : 9674702848 octets. F: libre : 52258164736 octets.
- .npy finaux dose25 : 9. dose10 : 9. Patients avec les deux : 9/99.
- .part dose25 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- .part dose10 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- Verrous : C050.lock=9132 ; C238.lock=372
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 4291 octets, mtime 2026-12-06T20:52:09.9456377Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T20:31:29.906918+00:00 PATIENT_ECRITURE C182 doses=[25, 10] octets=143663104 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PATIENT_ECRITURE C050 doses=[25, 10] octets=206577664 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose25\C050.npy.part
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose10\C050.npy.part
  2026-12-06T20:52:09.778954+00:00 PATIENT_FIN C182 N=274
  2026-12-06T20:52:09.929143+00:00 PARENT_OK C182 ecrit 9/99
  2026-12-06T20:52:09.945637+00:00 PATIENT_DEBUT C238 N=229 pid=372
  2026-12-06T20:52:09.945637+00:00 PATIENT_ECRITURE C238 doses=[25, 10] octets=120070144 F_LIBRE=52378234880
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 9, dernier C182, utc 2026-12-06T20:52:09.912150+00:00, complet False.
- Debit recent : 1 555,4 coupes/h estimees sur 255 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 110,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C238 ; dernier PATIENT_FIN=C182 ; dernier PARENT_OK=C182 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 4 — 2026-12-06T20:57:41.0798136Z

- Parent PID 10016 : vivant. CPU cumul 0,6 s. RAM processus 35278848 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 12959744 octets.
- Worker PID 372 : vivant. CPU cumul 1 133,7 s. Occupation recente : 65,3 % d'un coeur sur 243 s. RAM processus 170708992 octets. Compteur brut IOReadBytesPersec 121425138.
- Worker PID 9132 : vivant. CPU cumul 1 145,5 s. Occupation recente : 67,4 % d'un coeur sur 243 s. RAM processus 314884096 octets. Compteur brut IOReadBytesPersec 121496317.
- RAM libre : 3130572800 octets.
- C: libre : 9674137600 octets. F: libre : 52258160640 octets.
- .npy finaux dose25 : 9. dose10 : 9. Patients avec les deux : 9/99.
- .part dose25 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- .part dose10 : C050.npy.part 103284864 2026-12-06T20:31:30.9250472Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- Verrous : C050.lock=9132 ; C238.lock=372
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 4291 octets, mtime 2026-12-06T20:52:09.9456377Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T20:31:29.906918+00:00 PATIENT_ECRITURE C182 doses=[25, 10] octets=143663104 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PATIENT_ECRITURE C050 doses=[25, 10] octets=206577664 F_LIBRE=52728586240
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose25\C050.npy.part
  2026-12-06T20:31:30.925047+00:00 PART_ORPHELIN_SUPPRIME F:\MedRestore_Gen\outputs\partie_b\paires\y\dose10\C050.npy.part
  2026-12-06T20:52:09.778954+00:00 PATIENT_FIN C182 N=274
  2026-12-06T20:52:09.929143+00:00 PARENT_OK C182 ecrit 9/99
  2026-12-06T20:52:09.945637+00:00 PATIENT_DEBUT C238 N=229 pid=372
  2026-12-06T20:52:09.945637+00:00 PATIENT_ECRITURE C238 doses=[25, 10] octets=120070144 F_LIBRE=52378234880
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 9, dernier C182, utc 2026-12-06T20:52:09.912150+00:00, complet False.
- Debit recent : 1 632,6 coupes/h estimees sur 243 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 110,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C238 ; dernier PATIENT_FIN=C182 ; dernier PARENT_OK=C182 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 5 — 2026-12-06T21:01:43.4854109Z

- Parent PID 10016 : vivant. CPU cumul 0,7 s. RAM processus 36274176 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 12959744 octets.
- Worker PID 372 : vivant. CPU cumul 1 306,3 s. Occupation recente : 70,9 % d'un coeur sur 242 s. RAM processus 171913216 octets. Compteur brut IOReadBytesPersec 135580914.
- Worker PID 9132 : vivant. CPU cumul 1 318,0 s. Occupation recente : 70,9 % d'un coeur sur 242 s. RAM processus 135921664 octets. Compteur brut IOReadBytesPersec 135733278.
- RAM libre : 3284221952 octets.
- C: libre : 9676054528 octets. F: libre : 52099186688 octets.
- .npy finaux dose25 : 10. dose10 : 10. Patients avec les deux : 10/99.
- .part dose25 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- .part dose10 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- Verrous : C030.lock=9132 ; C238.lock=372
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 4739 octets, mtime 2026-12-06T21:01:03.2531021Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T20:52:09.778954+00:00 PATIENT_FIN C182 N=274
  2026-12-06T20:52:09.929143+00:00 PARENT_OK C182 ecrit 9/99
  2026-12-06T20:52:09.945637+00:00 PATIENT_DEBUT C238 N=229 pid=372
  2026-12-06T20:52:09.945637+00:00 PATIENT_ECRITURE C238 doses=[25, 10] octets=120070144 F_LIBRE=52378234880
  2026-12-06T21:01:03.085238+00:00 PATIENT_FIN C050 N=394
  2026-12-06T21:01:03.237480+00:00 PARENT_OK C050 ecrit 10/99
  2026-12-06T21:01:03.253102+00:00 PATIENT_DEBUT C030 N=303 pid=9132
  2026-12-06T21:01:03.253102+00:00 PATIENT_ECRITURE C030 doses=[25, 10] octets=158867456 F_LIBRE=52258054144
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 10, dernier C050, utc 2026-12-06T21:01:03.221839+00:00, complet False.
- Debit recent : 1 608,5 coupes/h estimees sur 242 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 108,3 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C030 ; dernier PATIENT_FIN=C050 ; dernier PARENT_OK=C050 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 6 — 2026-12-06T21:05:45.9343687Z

- Parent PID 10016 : vivant. CPU cumul 0,7 s. RAM processus 21704704 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7565312 octets.
- Worker PID 372 : vivant. CPU cumul 1 491,0 s. Occupation recente : 76,0 % d'un coeur sur 242 s. RAM processus 154480640 octets. Compteur brut IOReadBytesPersec 150260978.
- Worker PID 9132 : vivant. CPU cumul 1 502,4 s. Occupation recente : 75,8 % d'un coeur sur 242 s. RAM processus 85127168 octets. Compteur brut IOReadBytesPersec 150413342.
- RAM libre : 3411550208 octets.
- C: libre : 9672204288 octets. F: libre : 52099178496 octets.
- .npy finaux dose25 : 10. dose10 : 10. Patients avec les deux : 10/99.
- .part dose25 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- .part dose10 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C238.npy.part 60031104 2026-12-06T20:52:09.9456377Z
- Verrous : C030.lock=9132 ; C238.lock=372
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 4739 octets, mtime 2026-12-06T21:01:03.2531021Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T20:52:09.778954+00:00 PATIENT_FIN C182 N=274
  2026-12-06T20:52:09.929143+00:00 PARENT_OK C182 ecrit 9/99
  2026-12-06T20:52:09.945637+00:00 PATIENT_DEBUT C238 N=229 pid=372
  2026-12-06T20:52:09.945637+00:00 PATIENT_ECRITURE C238 doses=[25, 10] octets=120070144 F_LIBRE=52378234880
  2026-12-06T21:01:03.085238+00:00 PATIENT_FIN C050 N=394
  2026-12-06T21:01:03.237480+00:00 PARENT_OK C050 ecrit 10/99
  2026-12-06T21:01:03.253102+00:00 PATIENT_DEBUT C030 N=303 pid=9132
  2026-12-06T21:01:03.253102+00:00 PATIENT_ECRITURE C030 doses=[25, 10] octets=158867456 F_LIBRE=52258054144
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 10, dernier C050, utc 2026-12-06T21:01:03.221839+00:00, complet False.
- Debit recent : 1 663,0 coupes/h estimees sur 242 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 112,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C030 ; dernier PATIENT_FIN=C050 ; dernier PARENT_OK=C050 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 7 — 2026-12-06T21:10:00.4946296Z

- Parent PID 10016 : vivant. CPU cumul 0,7 s. RAM processus 22355968 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7565312 octets.
- Worker PID 372 : vivant. CPU cumul 1 667,3 s. Occupation recente : 69,0 % d'un coeur sur 255 s. RAM processus 77832192 octets. Compteur brut IOReadBytesPersec 163985231.
- Worker PID 9132 : vivant. CPU cumul 1 679,5 s. Occupation recente : 69,3 % d'un coeur sur 255 s. RAM processus 113897472 octets. Compteur brut IOReadBytesPersec 164306974.
- RAM libre : 3290107904 octets.
- C: libre : 9671598080 octets. F: libre : 51933954048 octets.
- .npy finaux dose25 : 11. dose10 : 11. Patients avec les deux : 11/99.
- .part dose25 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9066226Z
- .part dose10 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9116283Z
- Verrous : C030.lock=9132 ; C160.lock=372
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 5185 octets, mtime 2026-12-06T21:09:24.9026258Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:01:03.085238+00:00 PATIENT_FIN C050 N=394
  2026-12-06T21:01:03.237480+00:00 PARENT_OK C050 ecrit 10/99
  2026-12-06T21:01:03.253102+00:00 PATIENT_DEBUT C030 N=303 pid=9132
  2026-12-06T21:01:03.253102+00:00 PATIENT_ECRITURE C030 doses=[25, 10] octets=158867456 F_LIBRE=52258054144
  2026-12-06T21:09:24.653662+00:00 PATIENT_FIN C238 N=229
  2026-12-06T21:09:24.866131+00:00 PARENT_OK C238 ecrit 11/99
  2026-12-06T21:09:24.896745+00:00 PATIENT_DEBUT C160 N=315 pid=372
  2026-12-06T21:09:24.900619+00:00 PATIENT_ECRITURE C160 doses=[25, 10] octets=165158912 F_LIBRE=52099112960
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 11, dernier C238, utc 2026-12-06T21:09:24.830936+00:00, complet False.
- Debit recent : 1 504,1 coupes/h estimees sur 255 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 106,4 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C160 ; dernier PATIENT_FIN=C238 ; dernier PARENT_OK=C238 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 8 — 2026-12-06T21:14:03.1104878Z

- Parent PID 10016 : vivant. CPU cumul 0,7 s. RAM processus 20656128 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7417856 octets.
- Worker PID 372 : vivant. CPU cumul 1 846,9 s. Occupation recente : 73,7 % d'un coeur sur 243 s. RAM processus 84692992 octets. Compteur brut IOReadBytesPersec 178403151.
- Worker PID 9132 : vivant. CPU cumul 1 859,3 s. Occupation recente : 73,8 % d'un coeur sur 243 s. RAM processus 140812288 octets. Compteur brut IOReadBytesPersec 178462750.
- RAM libre : 3342266368 octets.
- C: libre : 9671372800 octets. F: libre : 51933954048 octets.
- .npy finaux dose25 : 11. dose10 : 11. Patients avec les deux : 11/99.
- .part dose25 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9066226Z
- .part dose10 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9116283Z
- Verrous : C030.lock=9132 ; C160.lock=372
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 5185 octets, mtime 2026-12-06T21:09:24.9026258Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:01:03.085238+00:00 PATIENT_FIN C050 N=394
  2026-12-06T21:01:03.237480+00:00 PARENT_OK C050 ecrit 10/99
  2026-12-06T21:01:03.253102+00:00 PATIENT_DEBUT C030 N=303 pid=9132
  2026-12-06T21:01:03.253102+00:00 PATIENT_ECRITURE C030 doses=[25, 10] octets=158867456 F_LIBRE=52258054144
  2026-12-06T21:09:24.653662+00:00 PATIENT_FIN C238 N=229
  2026-12-06T21:09:24.866131+00:00 PARENT_OK C238 ecrit 11/99
  2026-12-06T21:09:24.896745+00:00 PATIENT_DEBUT C160 N=315 pid=372
  2026-12-06T21:09:24.900619+00:00 PATIENT_ECRITURE C160 doses=[25, 10] octets=165158912 F_LIBRE=52099112960
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 11, dernier C238, utc 2026-12-06T21:09:24.830936+00:00, complet False.
- Debit recent : 1 602,5 coupes/h estimees sur 243 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 108,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C160 ; dernier PATIENT_FIN=C238 ; dernier PARENT_OK=C238 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 9 — 2026-12-06T21:18:05.4544729Z

- Parent PID 10016 : vivant. CPU cumul 0,7 s. RAM processus 20586496 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7270400 octets.
- Worker PID 372 : vivant. CPU cumul 2 026,4 s. Occupation recente : 73,9 % d'un coeur sur 242 s. RAM processus 109723648 octets. Compteur brut IOReadBytesPersec 192558927.
- Worker PID 9132 : vivant. CPU cumul 2 039,7 s. Occupation recente : 74,3 % d'un coeur sur 242 s. RAM processus 160317440 octets. Compteur brut IOReadBytesPersec 192880670.
- RAM libre : 3356962816 octets.
- C: libre : 9671647232 octets. F: libre : 51933949952 octets.
- .npy finaux dose25 : 11. dose10 : 11. Patients avec les deux : 11/99.
- .part dose25 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9066226Z
- .part dose10 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9116283Z
- Verrous : C030.lock=9132 ; C160.lock=372
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 5185 octets, mtime 2026-12-06T21:09:24.9026258Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:01:03.085238+00:00 PATIENT_FIN C050 N=394
  2026-12-06T21:01:03.237480+00:00 PARENT_OK C050 ecrit 10/99
  2026-12-06T21:01:03.253102+00:00 PATIENT_DEBUT C030 N=303 pid=9132
  2026-12-06T21:01:03.253102+00:00 PATIENT_ECRITURE C030 doses=[25, 10] octets=158867456 F_LIBRE=52258054144
  2026-12-06T21:09:24.653662+00:00 PATIENT_FIN C238 N=229
  2026-12-06T21:09:24.866131+00:00 PARENT_OK C238 ecrit 11/99
  2026-12-06T21:09:24.896745+00:00 PATIENT_DEBUT C160 N=315 pid=372
  2026-12-06T21:09:24.900619+00:00 PATIENT_ECRITURE C160 doses=[25, 10] octets=165158912 F_LIBRE=52099112960
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 11, dernier C238, utc 2026-12-06T21:09:24.830936+00:00, complet False.
- Debit recent : 1 619,2 coupes/h estimees sur 242 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 109,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C160 ; dernier PATIENT_FIN=C238 ; dernier PARENT_OK=C238 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 10 — 2026-12-06T21:22:07.9972558Z

- Parent PID 10016 : vivant. CPU cumul 0,7 s. RAM processus 19603456 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7229440 octets.
- Worker PID 372 : vivant. CPU cumul 2 237,7 s. Occupation recente : 86,9 % d'un coeur sur 243 s. RAM processus 137539584 octets. Compteur brut IOReadBytesPersec 207763279.
- Worker PID 9132 : vivant. CPU cumul 2 249,9 s. Occupation recente : 86,4 % d'un coeur sur 243 s. RAM processus 197324800 octets. Compteur brut IOReadBytesPersec 207822878.
- RAM libre : 3242844160 octets.
- C: libre : 9683808256 octets. F: libre : 51933949952 octets.
- .npy finaux dose25 : 11. dose10 : 11. Patients avec les deux : 11/99.
- .part dose25 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9066226Z
- .part dose10 : C030.npy.part 79429760 2026-12-06T21:01:03.2687301Z ; C160.npy.part 82575488 2026-12-06T21:09:24.9116283Z
- Verrous : C030.lock=9132 ; C160.lock=372
- Mtime et taille des 8 proteges : inchanges (controle 2026-12-06T21:22:07.9972558Z).
- Journal parallele : 5185 octets, mtime 2026-12-06T21:09:24.9026258Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:01:03.085238+00:00 PATIENT_FIN C050 N=394
  2026-12-06T21:01:03.237480+00:00 PARENT_OK C050 ecrit 10/99
  2026-12-06T21:01:03.253102+00:00 PATIENT_DEBUT C030 N=303 pid=9132
  2026-12-06T21:01:03.253102+00:00 PATIENT_ECRITURE C030 doses=[25, 10] octets=158867456 F_LIBRE=52258054144
  2026-12-06T21:09:24.653662+00:00 PATIENT_FIN C238 N=229
  2026-12-06T21:09:24.866131+00:00 PARENT_OK C238 ecrit 11/99
  2026-12-06T21:09:24.896745+00:00 PATIENT_DEBUT C160 N=315 pid=372
  2026-12-06T21:09:24.900619+00:00 PATIENT_ECRITURE C160 doses=[25, 10] octets=165158912 F_LIBRE=52099112960
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 11, dernier C238, utc 2026-12-06T21:09:24.830936+00:00, complet False.
- Debit recent : 1 706,9 coupes/h estimees sur 243 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 115,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C160 ; dernier PATIENT_FIN=C238 ; dernier PARENT_OK=C238 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 11 — 2026-12-06T21:26:22.0926995Z

- Parent PID 10016 : vivant. CPU cumul 0,8 s. RAM processus 20803584 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7233536 octets.
- Worker PID 372 : vivant. CPU cumul 2 422,4 s. Occupation recente : 72,4 % d'un coeur sur 254 s. RAM processus 183132160 octets. Compteur brut IOReadBytesPersec 221919055.
- Worker PID 9132 : vivant. CPU cumul 2 431,4 s. Occupation recente : 71,2 % d'un coeur sur 254 s. RAM processus 66740224 octets. Compteur brut IOReadBytesPersec 222347890.
- RAM libre : 3304701952 octets.
- C: libre : 9683156992 octets. F: libre : 51760316416 octets.
- .npy finaux dose25 : 12. dose10 : 12. Patients avec les deux : 12/99.
- .part dose25 : C160.npy.part 82575488 2026-12-06T21:09:24.9066226Z ; C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- .part dose10 : C160.npy.part 82575488 2026-12-06T21:09:24.9116283Z ; C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- Verrous : C160.lock=372 ; C266.lock=9132
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 5633 octets, mtime 2026-12-06T21:23:46.9204481Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:09:24.653662+00:00 PATIENT_FIN C238 N=229
  2026-12-06T21:09:24.866131+00:00 PARENT_OK C238 ecrit 11/99
  2026-12-06T21:09:24.896745+00:00 PATIENT_DEBUT C160 N=315 pid=372
  2026-12-06T21:09:24.900619+00:00 PATIENT_ECRITURE C160 doses=[25, 10] octets=165158912 F_LIBRE=52099112960
  2026-12-06T21:23:46.763772+00:00 PATIENT_FIN C030 N=303
  2026-12-06T21:23:46.888766+00:00 PARENT_OK C030 ecrit 12/99
  2026-12-06T21:23:46.920448+00:00 PATIENT_DEBUT C266 N=331 pid=9132
  2026-12-06T21:23:46.920448+00:00 PATIENT_ECRITURE C266 doses=[25, 10] octets=173547520 F_LIBRE=51933863936
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 12, dernier C030, utc 2026-12-06T21:23:46.873148+00:00, complet False.
- Debit recent : 1 550,1 coupes/h estimees sur 254 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 109,4 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C266 ; dernier PATIENT_FIN=C030 ; dernier PARENT_OK=C030 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 12 — 2026-12-06T21:30:24.5433132Z

- Parent PID 10016 : vivant. CPU cumul 0,8 s. RAM processus 19554304 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7233536 octets.
- Worker PID 372 : vivant. CPU cumul 2 586,9 s. Occupation recente : 67,6 % d'un coeur sur 242 s. RAM processus 197537792 octets. Compteur brut IOReadBytesPersec 236599119.
- Worker PID 9132 : vivant. CPU cumul 2 596,7 s. Occupation recente : 68,0 % d'un coeur sur 242 s. RAM processus 114569216 octets. Compteur brut IOReadBytesPersec 236765810.
- RAM libre : 3233996800 octets.
- C: libre : 9683333120 octets. F: libre : 51760312320 octets.
- .npy finaux dose25 : 12. dose10 : 12. Patients avec les deux : 12/99.
- .part dose25 : C160.npy.part 82575488 2026-12-06T21:09:24.9066226Z ; C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- .part dose10 : C160.npy.part 82575488 2026-12-06T21:09:24.9116283Z ; C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- Verrous : C160.lock=372 ; C266.lock=9132
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 5633 octets, mtime 2026-12-06T21:23:46.9204481Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:09:24.653662+00:00 PATIENT_FIN C238 N=229
  2026-12-06T21:09:24.866131+00:00 PARENT_OK C238 ecrit 11/99
  2026-12-06T21:09:24.896745+00:00 PATIENT_DEBUT C160 N=315 pid=372
  2026-12-06T21:09:24.900619+00:00 PATIENT_ECRITURE C160 doses=[25, 10] octets=165158912 F_LIBRE=52099112960
  2026-12-06T21:23:46.763772+00:00 PATIENT_FIN C030 N=303
  2026-12-06T21:23:46.888766+00:00 PARENT_OK C030 ecrit 12/99
  2026-12-06T21:23:46.920448+00:00 PATIENT_DEBUT C266 N=331 pid=9132
  2026-12-06T21:23:46.920448+00:00 PATIENT_ECRITURE C266 doses=[25, 10] octets=173547520 F_LIBRE=51933863936
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 12, dernier C030, utc 2026-12-06T21:23:46.873148+00:00, complet False.
- Debit recent : 1 648,2 coupes/h estimees sur 242 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 111,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C266 ; dernier PATIENT_FIN=C030 ; dernier PARENT_OK=C030 ; SUPERVISEUR_FIN=aucun.
- Etat : en cours. Pas termine.

## Passage 13 — 2026-12-06T21:34:26.9462742Z

- Parent PID 10016 : vivant. CPU cumul 0,8 s. RAM processus 19820544 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7270400 octets.
- Worker PID 372 : vivant. CPU cumul 2 689,3 s. Occupation recente : 42,0 % d'un coeur sur 242 s. RAM processus 40964096 octets. Compteur brut IOReadBytesPersec 245134332.
- Worker PID 9132 : vivant. CPU cumul 2 772,0 s. Occupation recente : 72,0 % d'un coeur sur 242 s. RAM processus 122949632 octets. Compteur brut IOReadBytesPersec 250397298.
- RAM libre : 3112574976 octets.
- C: libre : 9685569536 octets. F: libre : 51760230400 octets.
- .npy finaux dose25 : 13. dose10 : 13. Patients avec les deux : 13/99.
- .part dose25 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- .part dose10 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- Verrous : C266.lock=9132
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 6635 octets, mtime 2026-12-06T21:32:48.2394338Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:23:46.888766+00:00 PARENT_OK C030 ecrit 12/99
  2026-12-06T21:23:46.920448+00:00 PATIENT_DEBUT C266 N=331 pid=9132
  2026-12-06T21:23:46.920448+00:00 PATIENT_ECRITURE C266 doses=[25, 10] octets=173547520 F_LIBRE=51933863936
  2026-12-06T21:32:44.720044+00:00 PATIENT_FIN C160 N=315
  2026-12-06T21:32:44.944769+00:00 PARENT_OK C160 ecrit 13/99
  2026-12-06T21:32:44.960426+00:00 PATIENT_DEBUT C158 N=363 pid=372
  2026-12-06T21:32:44.976040+00:00 PATIENT_ECRITURE C158 doses=[25, 10] octets=190324736 F_LIBRE=51760230400
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 13, dernier C160, utc 2026-12-06T21:32:44.921975+00:00, complet False.
- Debit recent : 1 241,0 coupes/h estimees sur 242 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 83,6 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C158 ; dernier PATIENT_FIN=C160 ; dernier PARENT_OK=C160 ; SUPERVISEUR_FIN=aucun.
- PARENT_ERREUR :
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
  PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- Etat : en cours. Pas termine.

## Passage 14 — 2026-12-06T21:38:29.1516507Z

- Parent PID 10016 : vivant. CPU cumul 0,8 s. RAM processus 19759104 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7258112 octets.
- Worker PID 372 : vivant. CPU cumul 2 689,3 s. Occupation recente : 0,0 % d'un coeur sur 242 s. RAM processus 40742912 octets. Compteur brut IOReadBytesPersec 245134332.
- Worker PID 9132 : vivant. CPU cumul 2 943,0 s. Occupation recente : 70,5 % d'un coeur sur 242 s. RAM processus 147435520 octets. Compteur brut IOReadBytesPersec 262980210.
- RAM libre : 3136737280 octets.
- C: libre : 9684914176 octets. F: libre : 51760226304 octets.
- .npy finaux dose25 : 13. dose10 : 13. Patients avec les deux : 13/99.
- .part dose25 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- .part dose10 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- Verrous : C266.lock=9132
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 6635 octets, mtime 2026-12-06T21:32:48.2394338Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:23:46.888766+00:00 PARENT_OK C030 ecrit 12/99
  2026-12-06T21:23:46.920448+00:00 PATIENT_DEBUT C266 N=331 pid=9132
  2026-12-06T21:23:46.920448+00:00 PATIENT_ECRITURE C266 doses=[25, 10] octets=173547520 F_LIBRE=51933863936
  2026-12-06T21:32:44.720044+00:00 PATIENT_FIN C160 N=315
  2026-12-06T21:32:44.944769+00:00 PARENT_OK C160 ecrit 13/99
  2026-12-06T21:32:44.960426+00:00 PATIENT_DEBUT C158 N=363 pid=372
  2026-12-06T21:32:44.976040+00:00 PATIENT_ECRITURE C158 doses=[25, 10] octets=190324736 F_LIBRE=51760230400
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 13, dernier C160, utc 2026-12-06T21:32:44.921975+00:00, complet False.
- Debit recent : 713,4 coupes/h estimees sur 242 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 48,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C158 ; dernier PATIENT_FIN=C160 ; dernier PARENT_OK=C160 ; SUPERVISEUR_FIN=aucun.
- PARENT_ERREUR :
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
  PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- Etat : en cours. Pas termine.

## Passage 15 — 2026-12-06T21:42:43.5723321Z

- Parent PID 10016 : vivant. CPU cumul 0,8 s. RAM processus 19759104 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7258112 octets.
- Worker PID 372 : vivant. CPU cumul 2 689,3 s. Occupation recente : 0,0 % d'un coeur sur 254 s. RAM processus 40742912 octets. Compteur brut IOReadBytesPersec 245134332.
- Worker PID 9132 : vivant. CPU cumul 3 104,2 s. Occupation recente : 63,2 % d'un coeur sur 254 s. RAM processus 171626496 octets. Compteur brut IOReadBytesPersec 274776690.
- RAM libre : 2944282624 octets.
- C: libre : 9860648960 octets. F: libre : 51760222208 octets.
- .npy finaux dose25 : 13. dose10 : 13. Patients avec les deux : 13/99.
- .part dose25 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- .part dose10 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- Verrous : C266.lock=9132
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 6635 octets, mtime 2026-12-06T21:32:48.2394338Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:23:46.888766+00:00 PARENT_OK C030 ecrit 12/99
  2026-12-06T21:23:46.920448+00:00 PATIENT_DEBUT C266 N=331 pid=9132
  2026-12-06T21:23:46.920448+00:00 PATIENT_ECRITURE C266 doses=[25, 10] octets=173547520 F_LIBRE=51933863936
  2026-12-06T21:32:44.720044+00:00 PATIENT_FIN C160 N=315
  2026-12-06T21:32:44.944769+00:00 PARENT_OK C160 ecrit 13/99
  2026-12-06T21:32:44.960426+00:00 PATIENT_DEBUT C158 N=363 pid=372
  2026-12-06T21:32:44.976040+00:00 PATIENT_ECRITURE C158 doses=[25, 10] octets=190324736 F_LIBRE=51760230400
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 13, dernier C160, utc 2026-12-06T21:32:44.921975+00:00, complet False.
- Debit recent : 636,7 coupes/h estimees sur 254 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 45,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C158 ; dernier PATIENT_FIN=C160 ; dernier PARENT_OK=C160 ; SUPERVISEUR_FIN=aucun.
- PARENT_ERREUR :
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
  PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- Etat : en cours. Pas termine.

## Passage 16 — 2026-12-06T21:46:45.8258408Z

- Parent PID 10016 : vivant. CPU cumul 0,8 s. RAM processus 19759104 octets. Cmd : C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 2 --je-confirme-le-parallele
- Superviseur PID 23132 : vivant. CPU cumul 0,1 s. RAM processus 7258112 octets.
- Worker PID 372 : vivant. CPU cumul 2 689,3 s. Occupation recente : 0,0 % d'un coeur sur 242 s. RAM processus 40742912 octets. Compteur brut IOReadBytesPersec 245134332.
- Worker PID 9132 : vivant. CPU cumul 3 294,9 s. Occupation recente : 78,5 % d'un coeur sur 242 s. RAM processus 196718592 octets. Compteur brut IOReadBytesPersec 287621746.
- RAM libre : 2963755008 octets.
- C: libre : 9858953216 octets. F: libre : 51760222208 octets.
- .npy finaux dose25 : 13. dose10 : 13. Patients avec les deux : 13/99.
- .part dose25 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- .part dose10 : C266.npy.part 86769792 2026-12-06T21:23:46.9360743Z
- Verrous : C266.lock=9132
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 6635 octets, mtime 2026-12-06T21:32:48.2394338Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:23:46.888766+00:00 PARENT_OK C030 ecrit 12/99
  2026-12-06T21:23:46.920448+00:00 PATIENT_DEBUT C266 N=331 pid=9132
  2026-12-06T21:23:46.920448+00:00 PATIENT_ECRITURE C266 doses=[25, 10] octets=173547520 F_LIBRE=51933863936
  2026-12-06T21:32:44.720044+00:00 PATIENT_FIN C160 N=315
  2026-12-06T21:32:44.944769+00:00 PARENT_OK C160 ecrit 13/99
  2026-12-06T21:32:44.960426+00:00 PATIENT_DEBUT C158 N=363 pid=372
  2026-12-06T21:32:44.976040+00:00 PATIENT_ECRITURE C158 doses=[25, 10] octets=190324736 F_LIBRE=51760230400
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 13, dernier C160, utc 2026-12-06T21:32:44.921975+00:00, complet False.
- Debit recent : 728,2 coupes/h estimees sur 242 s, somme des deux workers si les deux ont un compteur (delta octets lus / 262144 = 49,0 coupes).
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C158 ; dernier PATIENT_FIN=C160 ; dernier PARENT_OK=C160 ; SUPERVISEUR_FIN=aucun.
- PARENT_ERREUR :
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
  PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
- Etat : en cours. Pas termine.

## Passage 17 — 2026-12-06T21:50:47.6422460Z

- Parent PID 10016 : absent.
- Superviseur PID 23132 : absent ou commande differente. Observation seulement.
- Workers enfants du parent : aucun au moment de la lecture.
- RAM libre : 3240157184 octets.
- C: libre : 9858252800 octets. F: libre : 51760128000 octets.
- .npy finaux dose25 : 14. dose10 : 14. Patients avec les deux : 14/99.
- .part : aucun.
- Verrous : aucun.
- Mtime des 8 proteges : pas revu ce passage (intervalle 30 min).
- Journal parallele : 7052 octets, mtime 2026-12-06T21:50:25.9445113Z.
- Dernieres lignes horodatees du journal parallele :
  2026-12-06T21:23:46.920448+00:00 PATIENT_ECRITURE C266 doses=[25, 10] octets=173547520 F_LIBRE=51933863936
  2026-12-06T21:32:44.720044+00:00 PATIENT_FIN C160 N=315
  2026-12-06T21:32:44.944769+00:00 PARENT_OK C160 ecrit 13/99
  2026-12-06T21:32:44.960426+00:00 PATIENT_DEBUT C158 N=363 pid=372
  2026-12-06T21:32:44.976040+00:00 PATIENT_ECRITURE C158 doses=[25, 10] octets=190324736 F_LIBRE=51760230400
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
  2026-12-06T21:50:25.256115+00:00 PATIENT_FIN C266 N=331
  2026-12-06T21:50:25.396750+00:00 PARENT_OK C266 ecrit 14/99
- generation.log : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- etat_generation.json : statut en_cours, patients_termines 14, dernier C266, utc 2026-12-06T21:50:25.381132+00:00, complet False.
- Debit recent : pas de fenetre precedente.
- Journal : PARALLELE_OK=False ; dernier PATIENT_DEBUT=C158 ; dernier PATIENT_FIN=C266 ; dernier PARENT_OK=C266 ; SUPERVISEUR_FIN=1.
- PARENT_ERREUR :
  2026-12-06T21:32:48.239433+00:00 PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan
  PARENT_ERREUR C158 SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan

### Parent arrete avant 99/99

- Heure UTC : 2026-12-06T21:50:47.6422460Z
- Dernier PATIENT_DEBUT : C158
- Dernier PATIENT_FIN : C266
- Dernier PARENT_OK : C266
- SUPERVISEUR_FIN : 1
- Patients avec deux .npy finaux : 14/99
- RAM libre : 3240157184 octets. C: 9858252800 octets. F: 51760128000 octets.
- Le parent n'a pas ete relance. Les .part n'ont pas ete supprimes.
- Controles de lecture de fin de cohorte non faits : la cohorte n'est pas terminee.

## Verification independante — 2026-12-06T22:18:49Z

Lecture seule, apres l'arret. Le parent n'a pas ete relance. Aucun fichier .part n'a ete supprime par la surveillance. Aucun .py modifie. Les 8 proteges et la Partie A n'ont pas ete recalcules.

- Processus de generation : absents. Parent python 10016, workers 9132 et 372, superviseur 23132 : plus aucun python.exe. A 22:18:49Z le numero 10016 est reutilise par conhost.exe (parent 12392) ; ce processus n'a pas ete touche.
- Fin du journal `generation_parallele.log` (7052 octets, mtime 2026-12-06T21:50:25.9445113Z) : `PARENT_ERREUR C158` a 21:32:48Z, puis `PATIENT_FIN C266` et `PARENT_OK C266 ecrit 14/99` a 21:50:25Z, puis `SUPERVISEUR_FIN code=1`. Pas de `PARALLELE_OK`.
- Erreur enregistree : `SystemExit: STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan`.
- Dernier patient demarre : C158 (N=363, pid 372, debut 21:32:44Z). Echec environ 4 s plus tard. Aucun `C158.npy` ni `C158.npy.part` (dose25 et dose10) a 22:18:49Z. Aucun verrou.
- Dernier patient enregistre avec succes : C266 (N=331), 14/99. Le worker 9132 a termine C266 apres l'erreur de C158 ; le parent a ensuite quitte.
- Patients avec deux .npy finaux : 14/99. Noms identiques dose25 et dose10 : C002, C027, C030, C050, C098, C115, C160, C180, C182, C219, C224, C238, C266, C267. `etat_generation.json` : statut en_cours, patients_termines 14, coupes_terminees 4366, coupes_attendues 32073, dernier C266, generation_complete_cohorte false.
- `generation.log` : inchange, 6906 octets, mtime 2026-12-06T19:44:18.1007235Z.
- Mtime et taille des 8 proteges (C002, C027, C098, C115, C180, C219, C267, C224), dose25 et dose10 : inchanges par rapport au releve de 20:40Z.
- Espace a 22:18:49Z : RAM libre 3030704128 octets ; C: 9126735872 octets ; F: 51760123904 octets. Au passage de l'arret (21:50:47Z) : RAM 3240157184, C: 9858252800, F: 51760128000. Aucun passage n'a franchi F: sous 12 Go ni la RAM libre sous 400 Mo.
- Debit estime (delta d'octets lus / 262144), deux workers, fenetres d'environ 4 min : de 1504 a 1707 coupes/h entre 20:53Z et 21:26Z. Apres l'erreur C158 (21:32:48Z), un seul worker restait actif : 637 a 728 coupes/h jusqu'a la fin de C266.
- Controles de forme, float32, NaN/Inf et somme des N sur les 99 : non faits. La cohorte n'est pas terminee.

## Reprise du 2026-12-07

Relance effective. Une reprise en cours, **1 worker et non 2** : la RAM libre était sous le seuil de 2,5 Go fixé pour 2 workers. C158 exclu, contrôle scientifique inchangé.

### Vérifications avant lancement (06:37–06:58 UTC)

- Aucun python `generer_paires` ni `generer_paires_parallele` actif. Aucun autre python actif (aucun uvicorn TP_JMETER trouvé parmi les python, rien n'a été tué).
- `paires\verrous\` : vide. Aucun verrou à déplacer, `verrous\_anciens\` non créé.
- Aucun `.part` sous `paires\`. Rien supprimé.
- 14 patients avec deux `.npy` finaux : C002, C027, C030, C050, C098, C115, C160, C180, C182, C219, C224, C238, C266, C267. mtime et taille des 28 fichiers relevés avant la reprise dans `rapports\mtime_14_avant_reprise_20261207.csv`.
- C158 : lu en mmap, lecture seule. Coupes 0 à 4 entièrement à 0 (air). Détail dans `rapports\anomalie_C158.md`.

### Modification de code (seul fichier : `medrestore\generer_paires_parallele.py`)

Copie d'avant : `temp\generer_paires_parallele.avant_20261207.py` (SHA-256 B34E1A8F…FEDBB). Après : SHA-256 6D9428BC…3128C. `generer_paires.py` non modifié (SHA-256 3503451B…7E6FB, identique avant et après). Aucune formule, aucun seuil touché.

- Lignes 265–308, `analyser` : argument `--exclure C158` (liste séparée par des virgules, format `Cnnn`, refus d'un patient protégé). Retourne `(workers, exclus)`.
- Lignes 493–531 : `EXCLUS_EN_ATTENTE`, `ECHECS`, `annoter_etat_non_termines` (le parent ajoute `patients_exclus_en_attente` et `patients_en_echec` à `etat_generation.json`), refus d'enregistrer comme terminé un patient exclu ou en échec dans `enregistrer_parent`, et `echec_patient_isolable`.
- Lignes 555–558, `conduire` : l'échec d'un patient précis (hors espace disque, hors worker mort) est journalisé `PATIENT_ECHEC`, mis dans `patients_en_echec`, jamais compté terminé ; les autres patients continuent. La phase des 8 protégés reste bloquante.
- Lignes 598–603 et 630–651, `main` : le patient exclu doit être dans la cohorte et ne pas avoir déjà deux volumes finaux ; il n'est pas envoyé aux workers ; ligne `EXCLU_EN_ATTENTE` au journal ; en fin de file, statut `incomplet_en_attente`, ligne `PARALLELE_FIN_INCOMPLET`, puis arrêt (pas de `PARALLELE_OK` sans 99/99).
- `py_compile` : OK (pyc dans `temp\pycache`). Essai à blanc de `analyser` : cas valides acceptés, `C219`, `158`, `--exclure` vide, `--workers 3` et absence de confirmation refusés.

### Ressources mesurées

- RAM libre (`FreePhysicalMemory`) : 2,04 Go à 06:4x, puis 2 011 279 360 / 2 043 297 792 / 2 021 732 352 octets à 06:55:18, 06:55:33, 06:55:48 UTC. Sous 2,5 Go : **2 workers refusés**, lancement avec `--workers 1`.
- C: libre : 9 055 514 624 octets avant lancement. F: libre : 51 754 192 896 octets. Reste estimé par le parent : 14 527 143 936 octets, donc F: reste au-dessus de 10 Go + reste.

### Lancement

- 2026-12-07T06:58:16Z, `Start-Process` caché, détaché (la console de lancement 23448 n'existe plus, le parent tourne toujours).
- Commande : `python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 1 --je-confirme-le-parallele --exclure C158`, cwd `F:\MedRestore_Gen`.
- Environnement du seul processus lancé : TEMP/TMP/TMPDIR = `F:\MedRestore_Gen\temp`, MPLCONFIGDIR = `temp\matplotlib`, PYTHONPYCACHEPREFIX = `temp\pycache`, XDG_CACHE_HOME = `temp\cache`, PIP_CACHE_DIR = `temp\pip`, HF_HOME = `temp\hf`, MPLBACKEND = Agg. À noter : `poser_environnement_futur()` (code existant, non modifié) repositionne ensuite dans le processus MPLCONFIGDIR, XDG_CACHE_HOME, PIP_CACHE_DIR et HF_HOME sous `F:\MedRestore_Gen\outputs\logs\tmp` et `outputs\logs\cache`, et vérifie qu'ils sont sur F:. Tout reste sur F:.
- Journal : `logs\generation_parallele.log`, en ajout, écrit par le script (`journal_append`). stdout et stderr du parent : `logs\console_reprise_20261207.out.log` et `.err.log` (fichiers séparés pour ne pas tenir le journal ouvert ; `.err.log` à 0 octet à 07:50Z).

### Processus

| Rôle | PID | Détail |
| --- | --- | --- |
| Parent | 13388 | `generer_paires_parallele.py --workers 1 --je-confirme-le-parallele --exclure C158` |
| Worker | 6520 | enfant `spawn_main(parent_pid=13388)` |

Un seul parent. Pas de superviseur.

### Journal de la reprise

- 06:58:19 `PARALLELE_DEBUT workers=1 reste_octets=14527143936 F_LIBRE=51754053632`
- 06:58:24 → 06:58:57 : `PATIENT_REPRISE … protégé, volumes valides, non recalculé` pour C219, C180, C267, C027, C115, C098, C002, C224.
- 06:58:57 `EXCLU_EN_ATTENTE C158 non lancé, non terminé, non compté`, puis `PARENT_PROTEGES 8`.
- 06:59:02 → 06:59:22 : `PATIENT_REPRISE … volumes valides, non recalculés` puis `PARENT_OK … skip` pour C050, C182, C238, C030, C160, C266 (14/99).
- 06:59:22 `PATIENT_DEBUT C268 N=370 pid=6520` et `PATIENT_ECRITURE C268 doses=[25, 10] octets=193994752`. Verrou `C268.lock = 6520`. Deux `C268.npy.part` de 96 993 408 octets.
- Premier patient repris par le worker 6520 : **C268**. Ni l'un des 14, ni C158.

### Veille et alimentation

- Kernel-Power : changement de source d'alimentation à 07:04:36Z, veille moderne de 07:04:38Z à 07:32:10Z. Le calcul a été suspendu pendant ce temps (3 coupes lues entre ~07:00 et 07:37).
- `Win32_Battery.BatteryStatus = 1` (décharge), 90 %, ~100 min estimées à 07:41Z. **Brancher le secteur et empêcher la veille**, sinon la génération sera de nouveau suspendue.

### Débit mesuré (lectures de 262 144 octets du worker 6520, `ReadTransferCount`)

- 07:37:51.034Z → 07:40:51.345Z (180,31 s) : +5 242 880 octets = 20 coupes, soit 399 coupes/h (9,0 s/coupe).
- 07:40:51.345Z → 07:50:04.084Z (≈553 s) : +18 350 080 octets = 70 coupes, soit ≈456 coupes/h (≈7,9 s/coupe).
- Plus lent que la référence à 1 worker du 2026-12-06 (≈727 coupes/h) : machine sur batterie et RAM libre basse. Pas de cause unique prouvée.

### Contrôles après lancement

- 07:42:47Z : 28/28 fichiers des 14 patients, mtime et taille identiques au relevé d'avant.
- `etat_generation.json` : `patients_termines` 14, `coupes_terminees` 4366, `patients_exclus_en_attente.C158.statut = EXCLU_EN_ATTENTE`, `patients_en_echec` vide. C158 absent de `bilan_patients.csv` et de `index.csv`. Pas de `etats_patients\C158.json`, pas de `C158.npy`.
- 07:50:04Z : parent 13388 et worker 6520 vivants. RAM libre 561 455 104 octets. C: 7 652 761 600 octets. F: 51 559 813 120 octets.
- C: a baissé d'environ 1,4 Go depuis 06:5x. `C:\pagefile.sys` modifié à 07:39:12Z, 21 445 300 224 octets pour une base allouée de 19 930 Mo : le fichier d'échange explique une partie de la baisse. Le reste n'est pas attribué. Le générateur n'écrit rien sur C: (sorties via `exiger_sortie` sous `outputs\partie_b\paires`, TEMP sur F:).
- La cohorte ne peut pas atteindre 99/99 tant que C158 est en attente : fin attendue `PARALLELE_FIN_INCOMPLET 98/99 exclus=['C158']` si aucun autre échec.

## Surveillance du 2026-12-07

### Réglages anti-veille (`powercfg`) et alimentation

- Mode actif (`SCHEME_CURRENT`) : `381b4222-f694-41f0-9685-ff5bb260df2e` (`Utilisation normale` / `SCHEME_BALANCED`), sous-groupe `238c9fa8-0aad-41ed-83f4-97be242c8f20` (`SUB_SLEEP`).
- Valeurs d'origine relevées à 07:59:03Z :
  - `STANDBYIDLE` (`Veille après`) : AC = `0x00000000` (0 s), DC = `0x000000b4` (180 s)
  - `HIBERNATEIDLE` (`Mettre en veille prolongée après`) : AC = `0x00000000` (0 s), DC = `0x7fffffff`
  - `HYBRIDSLEEP` : AC = `0x00000001`, DC = `0x00000001` ; `RTCWAKE` : AC = `0x00000001`, DC = `0x00000000`
- Commandes appliquées à ~08:00Z : `powercfg /change standby-timeout-ac 0`, `standby-timeout-dc 0`, `hibernate-timeout-ac 0`, `hibernate-timeout-dc 0`.
- Vérification après modification : `STANDBYIDLE` AC=`0x00000000` / DC=`0x00000000`, `HIBERNATEIDLE` AC=`0x00000000` / DC=`0x00000000`.
- Alimentation (`Win32_Battery` / `SystemInformation.PowerStatus`) : sur batterie (`BatteryStatus = 1`, `PowerLineStatus = Offline`), 74 % à 07:59Z -> 71 % à 08:02Z (~86 min d'autonomie estimée). Sans secteur, la machine risque une coupure à épuisement batterie même sans veille.

### Vérification initiale (07:59–08:02Z)

- Processus vivants :
  - Parent PID `13388` (`CreationDate` 06:58:17, `WorkingSetSize` 33 361 920 o à 07:59Z -> 27 549 696 o à 08:02Z, CPU cumulé 0,77 s, `ReadTransferCount` 47 989 215 o), cmd : `"C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe" -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 1 --je-confirme-le-parallele --exclure C158`.
  - Worker PID `6520` (`ParentProcessId` 13388, `CreationDate` 06:58:19, `WorkingSetSize` 272 830 464 o à 07:59Z -> 265 089 024 o à 08:02Z, CPU cumulé 1 586,09 s à 07:59Z -> 1 755,47 s à 08:02Z, `ReadTransferCount` 104 026 030 o à 07:59:03Z -> 111 890 350 o à 08:02:28.702Z).
- Patient en cours : `C268` (N=370), verrou `verrous\C268.lock` (=6520), `C268.npy.part` (96 993 408 o dans `dose25` et `dose10`).
- 14 patients déjà terminés (28 fichiers vérifiés contre `mtime_14_avant_reprise_20261207.csv`) : `ALL_28_FILES_EXACT_MATCH=True`. C158 `EXCLU_EN_ATTENTE`.
- Variables `TEMP/TMP` des processus `13388`/`6520` : non inspectables directement dans la RAM d'un processus externe via `Win32_Process` ; selon `poser_environnement_futur()` (`generer_paires_parallele.py`), le parent et le worker fixent `TEMP`/`TMP`/`TMPDIR` = `F:\MedRestore_Gen\temp` et les caches matplotlib/pycache/xdg/pip/hf sous `F:\MedRestore_Gen\outputs\logs\{tmp,cache}` avec contrôle lecteur `F:`. Toutes les sorties et journaux actifs sont sur `F:`.
- Hash SHA-256 `medrestore\generer_paires.py` : `3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB` (conforme à la référence).

### Relevés périodiques (UTC)

- `2026-12-07T08:02:28Z` | PIDs 13388/6520 vivants | finis=14/98 (4366/31710 coupes, C158 exclu) | en_cours=C268 (N=370) | log=10099o (aucune nouvelle ligne depuis PATIENT_ECRITURE C268) | worker ReadTransferCount=111890350o (+7864320o / 205,7s = 30 coupes => ~525,0 coupes/h) | RAM_libre=891,3 Mo (850,1 Mio) | C:_libre=8,00 Go (7,45 Gio) | F:_libre=51,56 Go (48,02 Gio) | Batterie=71% (décharge, ~86 min) | Alerte: batterie en décharge (secteur recommandé)
- `2026-12-07T08:28:03Z` | **ALERTE : PIDs 13388 et 6520 MORTS** | finis=14/98 (4366/31710 coupes, C158 exclu) | en_cours=aucun (`C268.npy.part` tronqués à 128 o dans dose25/dose10, verrou `C268.lock=6520` restant) | log=10190o (`2026-12-07T08:09:02.929926+00:00 PARENT_ERREUR un worker s'est arrêté pendant un patient`) | RAM_libre=1371,6 Mo (1308,0 Mio) | C:_libre=8,00 Go (7,45 Gio) | F:_libre=51,56 Go (48,02 Gio) | Batterie=80% (secteur branché, `BatteryStatus=2`) | Alerte: arrêt parent/worker + volume F: non intègre (`fsutil dirty query F:`)

### Diagnostic de l'arrêt (2026-12-07T08:06–08:09Z) — aucune relance effectuée

- **Chronologie exacte (journaux Windows `System` et `Application`)** :
  - `08:06:21.390Z` (`Microsoft-Windows-Kernel-Power`, ID 506) : entrée en veille moderne, **motif `Lid`** (fermeture du capot, indépendante des délais d'inactivité mis à `0` par `powercfg`).
  - `08:06:26.953Z` (`Microsoft-Windows-Ntfs`, ID 98) : erreur sur `F:` (`\Device\HarddiskVolume36`), disque USB `Realtek RTL9210B-CG` (`Disk 1`, `BusType=USB`, `\Device\Harddisk1\DR9`) : « Volume F: doit être mis hors connexion pour effectuer un Chkdsk complet ». À `08:06:27.070Z` (`Ntfs` ID 7/98), écriture endommagée détectée sur `\Device\HarddiskVolume37`.
  - `08:06:29.455Z` (`Application Error`, ID 1000 & 1005) et `08:06:34.778Z` / `08:08:53.444Z` (`Windows Error Reporting`, ID 1001) : crash du worker Python PID `6520` (`0x1978`) dans `VCRUNTIME140.dll`, code d'exception **`0xc0000006`** (`STATUS_IN_PAGE_ERROR`, erreur d'accès fichier `0xC000026E` sur les `.part` mappés en mémoire).
  - `08:07:08Z–08:07:19Z` (`disk` ID 11, `Ntfs` ID 50) : erreurs contrôleur sur `\Device\Harddisk1\DR9` et échec d'écriture différée sur `\MedRestore_Gen\outputs\partie_b\paires\y\dose25\C268.npy.part` et `dose10\C268.npy.part`.
  - `08:08:39.948Z` (`Kernel-Power` ID 105) : secteur branché ; `08:08:42.198Z` (`Kernel-Power` ID 507) : sortie de veille moderne (`motif : Lid`).
  - `08:09:02.929926Z` (`generation_parallele.log`) : le parent PID `13388` constate la mort du worker 6520 dans `conduire()`, écrit `PARENT_ERREUR un worker s'est arrêté pendant un patient`, lève `SystemExit` et se termine (`console_reprise_20261207.err.log` resté à 0 octet).
  - À noter : de nouvelles erreurs `disk` ID 11 sur `\Device\Harddisk1\DR9` ont aussi été consignées à `08:12:59Z` et `08:29:46Z`, et `fsutil dirty query F:` indique : **`Le volume F: n’est pas intègre`** (bit *dirty* activé).
- **État des fichiers et intégrité après arrêt (contrôle en lecture seule à ~08:30Z)** :
  - Aucun processus `generer_paires*.py` actif (seuls 3 processus Anaconda/Jupyter sans lien sont actifs sur C:).
  - `etat_generation.json` : `statut="en_cours"`, `patients_termines=14`, `coupes_terminees=4366`, `dernier="C266"`, `C158` = `EXCLU_EN_ATTENTE`, `patients_en_echec={}`. `bilan_patients.csv` (15 lignes), `etats_patients\` (14 JSON), `index.csv` (4 367 lignes).
  - Les **28 fichiers des 14 patients terminés** ont des `mtime` et tailles **strictement identiques** à `mtime_14_avant_reprise_20261207.csv` (`ALL_28_FILES_EXACT_MATCH=True`), et leur lecture en `mmap_mode="r"` (en-tête + bornes de coupes) réussit.
  - `data\processed\C268.npy` est lisible (`(370, 256, 256)`, `float32`, coupes finies).
  - `y\dose25\C268.npy.part` et `y\dose10\C268.npy.part` (128 octets chacun, mtime `06:59:22Z`) ainsi que `verrous\C268.lock` (=6520) ont été laissés intacts (aucune suppression, aucune relance).
  - Hash SHA-256 `medrestore\generer_paires.py` inchangé (`3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB`).
- **Action requise avant toute reprise** : vérifier/réparer l'intégrité du volume USB `F:` (`chkdsk F: /scan` puis `chkdsk /f F:` si nécessaire sous contrôle de l'utilisateur), s'assurer que le boîtier USB `Realtek RTL9210B-CG` reste bien alimenté/connecté et éviter la fermeture du capot (`Lid`) pendant l'exécution avant de relancer le générateur.

## Reprise du 2026-12-07 après incident USB

### Phase 1 — Réglages d'alimentation (schéma actif `381b4222-f694-41f0-9685-ff5bb260df2e`, `SCHEME_BALANCED`)

Valeurs d'origine relevées à ~10:15Z (`powercfg /qh SCHEME_CURRENT …`), puis valeurs appliquées et revérifiées à 10:19:52Z. Toutes les commandes ont rendu le code 0 (aucun droit admin requis).

| Paramètre | Origine AC / DC | Appliqué AC / DC |
| --- | --- | --- |
| `SUB_BUTTONS` / `LIDACTION` (fermeture du capot) | 1 / 1 (Mettre en veille) | 0 / 0 (Ne rien faire) |
| USB `48e6b7a6-…-53bb8f07e226` (suspension sélective) | 1 / 1 (Activée) | 0 / 0 (Désactivée) |
| USB `d4e98f31-…-1b38b384c009` (USB 3 Link Power Management) | 2 / 2 (Moderate) | 0 / 0 (Off) |
| `SUB_DISK` / `DISKIDLE` (arrêt du disque) | 0x1e / 0x1e (30 s) | 0 / 0 |
| `SUB_SLEEP` / `STANDBYIDLE` | 0 / 0 (déjà mis à 0 à 08:00Z ; valeur initiale du jour : 0 / 180 s) | 0 / 0 |
| `SUB_SLEEP` / `HIBERNATEIDLE` | 0 / 0 (déjà mis à 0 à 08:00Z ; valeur initiale du jour : 0 / 0x7fffffff) | 0 / 0 |

Commandes : `powercfg /setacvalueindex|/setdcvalueindex SCHEME_CURRENT …` pour LIDACTION et les deux paramètres USB, `powercfg /change disk-timeout-ac 0`, `disk-timeout-dc 0`, `standby-timeout-ac/dc 0`, `hibernate-timeout-ac/dc 0`, puis `powercfg /setactive SCHEME_CURRENT`. Non modifiés (relevés seulement) : ASPM PCIe AC/DC = 2/2, Hub Selective Suspend Timeout = 50 ms, `UNATTENDSLEEP` = 120 s.

Alimentation à 10:19Z : secteur branché (`PowerLineStatus=Online`, `BatteryStatus=2`), batterie 100 %.

### Phase 2 — Porte de stabilité (10:27–10:29Z, lecture seule) : **ÉCHEC, génération NON lancée**

- **Deux déconnexions/reconnexions du boîtier `RTL9210B-CG` (Disk 1) à 10:09 UTC**, postérieures au relevé de 10:08Z (`Microsoft-Windows-Partition/Diagnostic` ID 1006) :
  - 10:09:40.664Z capacité 0, 0 partition (retrait) → 10:09:46.208Z 256 060 514 304 o, 4 partitions (retour) ;
  - 10:09:52.351Z capacité 0 (retrait) → 10:09:56.588Z 256 060 514 304 o (retour).
- `Microsoft-Windows-Ntfs` associés : ID 7 « écriture endommagée » à 10:09:46.323Z et 10:09:56.702Z ; ID 98 (« Chkdsk complet nécessaire ») à 10:09:46.323Z (HarddiskVolume41), 10:09:46.582Z (F:, HarddiskVolume40), 10:09:56.702Z (HarddiskVolume45), 10:09:57.011Z (F:, HarddiskVolume44). Les numéros de volume ont changé (36/37 à 08:06 → 40/41 → 44/45) : ré-énumération complète du disque, deux fois.
- Aucun `disk` 11/51/153/157, `UASPStor` 129, ni Ntfs 50/55/140 depuis 08:58:53Z. Aucun événement `Kernel-PnP/Configuration` après 10:00Z. Cause (geste manuel ou déconnexion spontanée) : non déterminée.
- Ces événements datent de ~18 min au moment du contrôle (< 30 min) : **règle de la porte appliquée, aucun lancement**.
- Autres points du contrôle, tous conformes :
  - Aucun processus `generer_paires*` (seuls 4 python Anaconda/Jupyter sur C:, sans lien, non touchés).
  - F: en ligne (`Get-Disk 1` Online/Healthy ; volume `HealthStatus=Warning`, `OperationalStatus=Full Repair Needed`, `fsutil dirty query F:` : non intègre).
  - 28/28 fichiers des 14 patients : taille et mtime identiques à `mtime_14_avant_reprise_20261207.csv`.
  - SHA-256 `generer_paires.py` = `3503451B…7E6FB` (conforme) ; `generer_paires_parallele.py` = `6D9428BC…3128C` (identique au diagnostic).
  - `etat_generation.json` : `en_cours`, 14 terminés, 4 366 coupes, dernier C266. Dernière ligne du journal : `08:09:02 PARENT_ERREUR`.
  - C268 : `verrous\C268.lock` (6 o, « 6520 ») et deux `C268.npy.part` de 128 o, intacts. PID 6520 absent (non réattribué). Copies présentes dans `C:\MedRestore_Backup_20261207\paires\`. **Rien supprimé.**
  - N(C158) re-vérifié par l'en-tête de `data\processed\C158.npy` : shape (363, 256, 256), taille 95 158 400 o. Admissibles : 32 073 − 363 = 31 710 coupes ; restant 31 710 − 4 366 = 27 344.
  - Ressources à ~10:29Z : RAM libre 1 172 385 792 o / 16 802 689 024 ; C: 6 779 383 808 o ; F: 51 676 168 192 o.

### Relevés (UTC)

- `2026-12-07T10:29:39Z` | aucun générateur (non lancé : porte de stabilité en échec) | finis=14/98 (4 366/31 710 coupes) | en_cours=aucun | USB : 2 déconnexions RTL9210B à 10:09:40 et 10:09:52 + Ntfs 7/98 | RAM_libre=1,17 Go | C:=6,78 Go | F:=51,68 Go | secteur, 100 % | powercfg phase 1 appliqué. Aucun nouvel événement 1006 / disk / Ntfs / UASPStor entre 10:10:00Z et 10:29:39Z. Relance possible au plus tôt à 10:40Z si aucun nouvel événement (nouvelle porte complète requise).

### Phase 2 bis — Nouvelle porte de stabilité à 10:41:51Z : **OK**

- Fenêtre 10:11:51Z → 10:41:51Z : 0 événement Partition 1006 ; 0 `disk` 11/51/153/157, 0 `Ntfs` 7/50/55/98/140, 0 `UASPStor` 129 ; 0 événement Kernel-Power de veille / changement de source depuis 10:28Z. Dernier 1006 : 10:09:56.588Z (> 30 min).
- Aucun processus `generer_paires*`. Disk 1 `RTL9210B-CG` Online/Healthy. PID 6520 absent.
- 28/28 fichiers : taille + mtime conformes à la référence. SHA-256 `generer_paires.py` = `3503451B…7E6FB` (conforme), `generer_paires_parallele.py` = `6D9428BC…3128C`.
- RAM libre 3 782 361 088 o ; C: 6 536 040 448 o ; F: 51 655 106 560 o ; secteur (`BatteryStatus=2`), 100 %.

### Phase 3 — Lancement (2026-12-07T10:43:14Z)

- `Start-Process` caché, détaché, cwd `F:\MedRestore_Gen` : `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe -u F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 1 --je-confirme-le-parallele --exclure C158`.
- Environnement posé avant lancement : TEMP/TMP/TMPDIR/MPLCONFIGDIR = `F:\MedRestore_Gen\temp`, PYTHONPYCACHEPREFIX = `temp\pycache`, XDG_CACHE_HOME = `temp\cache`, PIP_CACHE_DIR = `temp\pip`, HF_HOME = `temp\hf`, MPLBACKEND = Agg (le script repositionne ensuite MPLCONFIGDIR et les caches sous `outputs\logs\{tmp,cache}`, sur F:).
- Console : `logs\console_reprise_20261207_104314Z.out.log` et `.err.log` (`.err.log` à 0 octet à 10:44:52Z).

| Rôle | PID | Détail |
| --- | --- | --- |
| Parent | 6320 | créé 10:43:14.628Z, `generer_paires_parallele.py --workers 1 --je-confirme-le-parallele --exclure C158` |
| Worker | 9144 | créé 10:43:17.465Z, `spawn_main(parent_pid=6320, pipe_handle=676)` |

Journal `logs\generation_parallele.log` :

- 10:43:17.434 `PARALLELE_DEBUT workers=1 reste_octets=14527143936 F_LIBRE=51655041024`
- 10:43:21 → 10:43:54 : `PATIENT_REPRISE … protégé, volumes valides, non recalculé` pour C219, C180, C267, C027, C115, C098, C002, C224.
- 10:43:55.136 `EXCLU_EN_ATTENTE C158 non lancé, non terminé, non compté` ; 10:43:55.145 `PARENT_PROTEGES 8`.
- 10:44:00 → 10:44:20 : `PATIENT_REPRISE … volumes valides, non recalculés` + `PARENT_OK … skip` pour C050, C182, C238, C030, C160, C266 (14/99). **Aucun des 14 recalculé.**
- 10:44:20.056 `PATIENT_DEBUT C268 N=370 pid=9144`, deux `PART_NON_FINI C268.npy.part octets=128`, `PATIENT_ECRITURE C268 doses=[25, 10] octets=193994752 F_LIBRE=51654967296`.
- 10:44:20.072 `PART_ORPHELIN_SUPPRIME` `y\dose25\C268.npy.part` et `y\dose10\C268.npy.part` (suppression faite par le générateur, autorisée). Le verrou orphelin `C268.lock` (« 6520 », PID mort) a été retiré par `prendre_verrou` (verrou périmé) et recréé : `C268.lock = 9144` (mtime 10:44:20.057Z). Nouveaux `.part` préalloués à 96 993 408 o (taille finale, ne prouve pas l'avancement). Aucune autre suppression.

### Surveillance après lancement (échantillon chaque minute, 10:45:16Z → 10:57:25Z, puis relevé à 11:04:18Z)

`ReadTransferCount` du worker 9144 (262 144 o lus par coupe) : 36 395 824 o à 10:45:16.531Z → 77 552 432 o à 10:57:25.926Z → 101 145 392 o à 11:04:18.355Z. Deltas par minute : 3 407 872 ou 3 670 016 o (13 ou 14 coupes/min). Aucun processus mort, aucun événement 1006 / disk / Ntfs / UASPStor / veille Kernel-Power depuis 10:43:00Z (contrôle à 11:04:46Z). Working set du worker : 138 Mo à 10:45Z → 285 Mo à 11:04Z ; pic mesuré (`PeakWorkingSetSize`) 280 076 Kio ≈ 287 Mo. RAM libre min sur la période : 2 589 708 288 o (10:56:25Z).

### Relevés après lancement (UTC)

- `2026-12-07T11:04:18Z` | parent 6320 / worker 9144 vivants (1 worker) | finis=14/98 (4 366/31 710 coupes) | en_cours=C268 (N=370), ~259 coupes calculées (~70 %, estimation : 7 coupes avant 10:44:52Z + 253 lectures de 262 144 o) | traitées ≈ 4 625/31 710 | débit : 785,6 coupes/h sur 10:57:25→11:04:18 (90 coupes / 412,4 s), 778,8 coupes/h sur 10:45:16→11:04:18 (247 coupes / 1 141,8 s) | ETA fin C268 ≈ 11:13Z | log : dernière ligne `PART_ORPHELIN_SUPPRIME` 10:44:20 (silence normal jusqu'à `PATIENT_FIN`) | `.err.log` 0 o | 28/28 conformes | RAM_libre=2,63 Go | C:=6,49 Go | F:=51,45 Go | secteur, 100 % | USB/NTFS : aucun événement depuis 10:43Z | LIDACTION AC/DC = 0/0 | Phase 4 : non (21 min de fonctionnement < 30 min ; RAM libre 2,59–2,63 Go < seuil 0,29 + 2,5 = 2,79 Go).
- `2026-12-07T11:22:08Z` | parent 6320 / worker 9144 vivants (1 worker) | **finis=15/98** (nouveau : C268) | **4 736/31 710 coupes** terminées | en_cours=C155 (N=274), ~120 coupes (~44 %) | traitées ≈ 4 856/31 710 | débit C268 intégral : 370 coupes de 10:44:20.057 à 11:13:41.826 (1 761,8 s) = **756,1 coupes/h** (4,76 s/coupe) ; C155 : ~853 coupes/h (11:13:42→11:22:08) ; depuis le lancement 10:43:14 : ~756 coupes/h (490 coupes / 2 334 s) | ETA fin C155 ≈ 11:33Z | RAM_libre=2,52 Go (min 1,55 Go à 11:13:57Z sur les 10 dernières min) | **C:=3,26 Go (min 2,66 Go à 11:12–11:19Z, ALERTE < 3 Go)** | F:=51,31 Go | secteur, 100 % | USB/NTFS : 0 événement depuis 10:43Z | Phase 4 : non.

### Achèvement et validation de C268 (cycle 11:05–11:22Z)

- Journal : `11:13:41.826 PATIENT_FIN C268 N=370`, `11:13:42.113 PARENT_OK C268 ecrit 15/99`, `11:13:42.146 PATIENT_DEBUT C155 N=274 pid=9144`, `11:13:42.161 PATIENT_ECRITURE C155 doses=[25, 10] octets=143663104 F_LIBRE=51454152704`. Aucune ligne d'erreur. `.err.log` console : 0 octet.
- `y\dose25\C268.npy` et `y\dose10\C268.npy` : 96 993 408 octets chacun (= 370 × 262 144 + 128) ; aucun `C268*.part` résiduel ; verrou `C268.lock` relâché. mtime des deux fichiers = 10:44:20Z (instant de création du `.part`, conservé par `os.replace` ; l'écriture se fait par memmap).
- Vérification lecture seule complète (script `temp\verifier_C268_lecture_seule.py`, priorité BelowNormal, blocs de 16 coupes, mmap, 6 s) : en-tête `(370, 256, 256)`, `<f4`, C-order, offset 128 ; **les 370 coupes lues** dans chaque dose : 0 NaN/Inf, min 0,000000, max 1,000000, valeurs dans [0, 1].
- `etat_generation.json` : `en_cours`, 15 terminés, 4 736 coupes, dernier C268, `patients_en_echec` vide. `bilan_patients.csv` : 16 lignes (ligne C268, train, 370). `index.csv` : 4 737 lignes.
- 28/28 fichiers des 14 patients précédents : taille et mtime identiques à la référence.
- Nouveau patient : **C155** (N = 274), `verrous\C155.lock` = 9144 (11:13:42Z), deux `C155.npy.part` préalloués à 71 827 584 o (= 274 × 262 144 + 128).
- `construire_livrables.py` (mode rapide, BelowNormal, 8,3 s) à 11:22:40Z : terminés 15/98, en cours 1, en attente 82, exclus 1, échecs 0, coupes 4 736/31 710. `index_patients_coupes.csv`, `bilan_patients_statut.md`, `etat_livrables.json`, `rapport_validation_fichiers.md`, `rapport_scientifique_partie_b.md` réécrits dans `livrables\`.

### Alerte C: < 3 Go (11:11–11:19Z) — aucune action destructive

- C: : 6,49 Go (11:04Z) → 4,84 Go (11:07Z) → 3,75 Go (11:11:22Z) → 2,68 Go (11:11:53Z) → 2,66 Go (11:18:59Z) → 3,26 Go (11:22Z).
- Cause : croissance de `C:\pagefile.sys` à 26 582 224 896 o (mtime 11:11:38Z), taille allouée 22 766 Mo à 11:07Z puis 24 835 Mo à 11:19Z (21 445 Mo à 07:39Z). Les Temp de C: n'expliquent rien (≈ 2,7 Mo modifiés depuis 10:00Z). Mémoire engagée à 11:19Z : 6,54 Go libres sur 42,84 Go.
- Processus apparus pendant ce cycle, hors générateur, **non touchés** : `llama-server.exe` PID 21776 (Ollama, parent `ollama.exe serve` PID 5940, créé 11:07:44Z, ~1,2 Go privés) ; `python.exe` PID 20132 `-m pytest tests/ai/test_real_other_documents.py` (créé 11:17:22Z, parent powershell 27012 ← node 13928, ~1,9 Go privés). Ce ne sont pas des générateurs.
- Risque : si C: se remplit, le fichier d'échange ne peut plus croître ; une allocation du worker pourrait alors échouer (patient en échec ou arrêt). Fermer le modèle Ollama et/ou attendre la fin du pytest libérerait la mémoire engagée.

### Évaluation phase 4 à 11:22Z : **non, 1 worker conservé**

- (a) 0 déconnexion / erreur disque depuis 10:43Z : **oui**.
- (b) RAM libre ≥ 2,80 Go soutenue 10 min : **non** (1,55 à 2,80 Go entre 11:12 et 11:22Z ; pic worker 322 532 Kio ≈ 330 Mo, seuil ≈ 2,83 Go).
- (c) C: ≥ 6,0 Go : **non** (2,66 à 3,26 Go).
- Worker 9144 laissé en marche, aucun processus touché.

### Achèvement et validation de C155 (cycle 11:24–11:36Z)

- Journal : `11:34:07.101 PATIENT_FIN C155 N=274`, `11:34:07.367 PARENT_OK C155 ecrit 16/99`, `11:34:07.385 PATIENT_DEBUT C130 N=379 pid=9144`, `PATIENT_ECRITURE C130 doses=[25, 10] octets=198713344 F_LIBRE=51310407680`. Aucune erreur ; `.err.log` 0 octet.
- `y\dose25\C155.npy` et `y\dose10\C155.npy` : 71 827 584 o chacun (= 274 × 262 144 + 128), aucun `C155*.part`, verrou relâché. Validation lecture seule (`temp\verifier_volume_lecture_seule.py C155 274`, BelowNormal, blocs de 16, 1 s) : `(274, 256, 256)`, `<f4`, offset 128 ; 274 coupes lues par dose : 0 NaN/Inf, min 0, max 1.
- 30/30 fichiers précédents (28 de la référence + `C268` dose25 10:44:20.0723734Z / dose10 10:44:20.0879994Z, 96 993 408 o) : taille et mtime intacts. 16 `.npy` finaux par dose.
- `etat_generation.json` : 16 terminés, 5 010 coupes, dernier C155, aucun échec.
- 17e patient : **C130** (N = 379), `verrous\C130.lock` = 9144 (11:34:07Z), deux `C130.npy.part` préalloués à 99 352 704 o (= 379 × 262 144 + 128).
- Processus tiers : `pytest` PID 20132 terminé (absent à 11:34Z) ; `llama-server` PID 21776 (Ollama) toujours actif, ~1,19 Go de working set. Non touchés.
- `pagefile.sys` : 25 903 190 016 o (mtime 11:32:21Z), alloué 24 703 Mo (contre 26,58 Go au pic de 11:11Z).
- Événements Partition 1006 / disk / Ntfs / UASPStor / veille Kernel-Power : 0 depuis 10:43Z (et donc 0 depuis 11:22Z).
- `construire_livrables.py` (rapide, BelowNormal, 2,1 s) à 11:36:35Z : 16/98 terminés, 1 en cours, 81 en attente, 1 exclu, 0 échec, 5 010/31 710 coupes.

Phase 4 à 11:34Z : **non, 1 worker conservé, processus non interrompu**. (a) 0 événement : oui. (b) RAM libre ≥ 2,80 Go sur 10 min : non (min 2,01 Go à 11:29:05Z ; ≥ 3,3 Go seulement depuis 11:30:36Z). (c) C: ≥ 6,0 Go : non (3,34 Go).

- `2026-12-07T11:35:49Z` | parent 6320 / worker 9144 vivants (1 worker) | **finis=16/98** (nouveau : C155) | **5 010/31 710 coupes** | en_cours=C130 (N=379), ~30 coupes (~8 %) | traitées ≈ 5 040/31 710 | débit C155 intégral : 274 coupes de 11:13:42.146 à 11:34:07.101 (1 225,0 s) = **805,3 coupes/h** ; C268 + C155 (644 coupes, 10:44:20→11:34:07) = 776,2 coupes/h | ETA fin C130 ≈ 12:02Z | RAM_libre=3,61 Go (min 2,01 Go sur 10 min) | C:=3,34 Go | F:=51,11 Go | secteur, 100 % | USB/NTFS : 0 | Phase 4 : non.

### ARRÊT du générateur à 11:45Z — secteur débranché puis déconnexions USB (aucune relance)

- Chronologie (journaux Windows) :
  - `11:44:27.657Z` Kernel-Power 105 : **`AcOnline=false`** (secteur débranché ; passage sur batterie). Événements `igcc` / `HotKeyServiceUWP` « PowerEvent » à 11:44:27–28Z.
  - `11:44:59.370Z` Partition 1006 `RTL9210B-CG` capacité 0 (retrait) → `11:45:00.818Z` retour ; `11:45:02.192Z` retrait → `11:45:03.452Z` retour ; `11:45:03.970Z` retrait → `11:45:06.341Z` retour (**3 déconnexions/reconnexions en 7 s**).
  - `11:45:01.221Z` / `11:45:01.328Z` Ntfs 98 (F:, HarddiskVolume48 / 49) et Ntfs 7 (écriture endommagée).
  - `11:45:03.908Z → 11:45:03.948Z` : rafale de `disk` 51 « erreur … sur \Device\Harddisk1\DR13 lors d'une opération de pagination » (pages mappées des `.part` de C130) ; Ntfs 137 (gestionnaire de transactions) à 11:45:03.911Z.
  - `11:45:07.727Z` / `11:45:07.785Z` Ntfs 98 (F:, HarddiskVolume56 / 57) et Ntfs 7.
  - Aucun événement `Application Error` / WER (1000/1001/1005) enregistré pour python après 11:44Z ; codes de sortie non récupérables (processus disparus).
- Processus : parent 6320 et worker 9144 vivants à 11:44:57.770Z (`ReadTransferCount` worker 249 724 961 o), **tous deux absents à 11:45:19.210Z**. Aucune ligne au journal après `11:34:07 PATIENT_ECRITURE C130` (pas de `PARENT_ERREUR` : F: indisponible au moment où le parent aurait écrit). `console_reprise_20261207_104314Z.err.log` et `.out.log` : 0 octet.
- Ralentissement visible juste après le débranchement : 4 coupes entre 11:44:16 et 11:44:36Z, 3 entre 11:44:36 et 11:44:57Z.
- C130 (N = 379) perdu en cours : ~180 coupes calculées (≈ 48 %, `ReadTransferCount` de ~203,06 Mo à 249,72 Mo). Restent `y\dose25\C130.npy.part` et `y\dose10\C130.npy.part` (99 352 704 o, préalloués, non valides) et `verrous\C130.lock` = 9144 (PID mort). **Rien supprimé** ; la prochaine relance les traitera (`PART_ORPHELIN_SUPPRIME`, verrou périmé).
- Intégrité contrôlée à 11:50:43Z (lecture seule) : 32/32 fichiers des 16 patients terminés avec taille + mtime conformes et en-têtes NPY `<f4` `(N, 256, 256)` lisibles ; 16 `.npy` finaux par dose ; `etat_generation.json` `en_cours`, 16 terminés, 5 010 coupes, dernier C155, C158 exclu, aucun échec ; `bilan_patients.csv` 17 lignes, `index.csv` 5 011 lignes, 16 `etats_patients\*.json`. SHA-256 `generer_paires.py` conforme. `fsutil dirty query F:` : non intègre (inchangé).
- État à 11:50Z : machine **sur batterie** (`PowerLineStatus=Offline`, `BatteryStatus=1`, 96 %) ; Disk 1 Online/Healthy, volume F: `Full Repair Needed` ; RAM libre 4,06 Go ; C: 6,23 Go ; F: 51,11 Go.
- Phase 4 : la bascule à 2 workers prévue à la fin de C130 n'a pas eu lieu (C130 non terminé). Aucun processus tiers touché.
- `construire_livrables.py` (rapide, 6,4 s) à 11:51:30Z : 16/98 terminés, 0 en cours, 82 en attente, 1 exclu, 0 échec, 5 010/31 710 coupes.
- **Aucune relance** (consigne : parent mort → consigner, ne pas relancer). Conditions minimales avant toute relance : secteur rebranché et stable, puis nouvelle porte de stabilité complète (aucun événement USB/NTFS/disk depuis 30 min, soit pas avant ~12:15Z si plus rien ne se produit).

- `2026-12-07T11:50:43Z` | **ALERTE : PIDs 6320 et 9144 MORTS (11:44:57–11:45:19Z)** | finis=16/98 (5 010/31 710 coupes) | en_cours=aucun (C130 interrompu à ~180/379, `.part` + verrou orphelins) | cause : secteur débranché 11:44:27Z puis 3 déconnexions RTL9210B 11:44:59–11:45:06Z, disk 51 / Ntfs 7/98/137 | RAM_libre=4,06 Go | C:=6,23 Go | F:=51,11 Go | batterie 96 %, en décharge | aucune relance.

- `2026-12-07T22:04:45Z` | parent 1980 / worker 18676 vivants (1 worker, AboveNormal, affinité 0xF ; parent Normal 0xFFF) | journal 25/99, dernier contenu validé C203 | en_cours=C280 N=369 (pas 379), deux `.part` de 96 731 264 o depuis 21:59:20Z | RAM_libre=1,56 Go | C:=7,81 Go | F:=46,08 Go, Full Repair Needed | secteur, 100 % | USB/NTFS depuis 21:47Z : 0 | 2 workers : non (patient C280 en cours, RAM < 2,80 Go).
- `2026-12-07T22:19:19Z` | parent 1980 / worker 18676 vivants | toujours C280, pas de PATIENT_FIN | lectures worker 864 259 575 → 917 212 663 o en 874 s = 202 × 262 144, soit 832 coupes/h, ~75 % | RAM_libre=2,63 Go | C:=6,85 Go | F:=46,08 Go | secteur, 100 % | USB/NTFS depuis 22:04Z : 0 | 2 workers : non.
- `2026-12-07T22:38:51Z` | C280 validé : `PATIENT_FIN` 22:23:54Z N=369, `PARENT_OK` 26/99. Deux `.npy` 96 731 264 o, (369,256,256), float32, finis, [0,1], sans `.part`. SHA dose25 `1A252D25…F528`, dose10 `38A81F6F…B794`. Durée 21:59:20→22:23:55 = 1 475 s, **901 coupes/h**. En cours C023 N=283 depuis 22:23:55Z (> 2 min). RAM_libre=1,31 Go | C:=6,83 Go | F:=45,94 Go | secteur, 100 % | USB/NTFS : 0 | 2 workers : non (C023 déjà avancé, RAM < 2,80 Go).
- `2026-12-07T22:40:59Z` | C023 validé après coup : `PATIENT_FIN` N=283, `PARENT_OK` 27/99 à 22:41:00Z. Deux `.npy` 74 186 880 o, (283,256,256), float32, [0,1], sans `.part`. SHA dose25 `129598FA…BA75`, dose10 `6C71E01C…D1C9`. Durée 1 024 s, **995 coupes/h**.
- `2026-12-08T01:28:56Z` | **ARRÊT** : parent 1980 et worker 18676 morts. Dernière ligne journal `22:56:00 PARENT_ERREUR un worker s'est arrêté pendant un patient`, pendant C125 (début 22:41:00Z, N=338, pas de PATIENT_FIN). Événements 22:55:29–22:55:34Z : Partition 1006 disque 1 UserRemovalPolicy false puis true, Ntfs 7 écriture endommagée `\$LogFile`, Ntfs 50 écriture différée perdue sur `dose25\C125.npy.part`. Deux `.part` C125 de 88 604 800 o laissés en place. Rien supprimé, aucune relance.
- `2026-12-08T01:40:29Z` | relance 1 worker, parent 22820, worker 21428. 27 `PATIENT_REPRISE` (16 anciens + 11 nouveaux), `EXCLU_EN_ATTENTE C158`. C125 `PART_NON_FINI` puis recalcul depuis 0.
- `2026-12-08T02:04:39Z` | C125 validé : `PATIENT_FIN` N=338, `PARENT_OK` 28/99 à 02:04:40Z. Deux `.npy` 88 604 800 o, (338,256,256), float32, [0,1], sans `.part`. SHA dose25 `F546BA78…5970`, dose10 `E0CE1214…3100`. Durée 01:42:41→02:04:39 = 1 318 s, **923 coupes/h**.
- `2026-12-08T02:23:48Z` | **ARRÊT** : `PATIENT_ECHEC C234` PermissionError 13, non terminé, non compté. Ntfs 7 à 02:23:47Z et 02:26:54Z, Partition 1006 disque 1 à 02:23:45–02:26:54Z. Aucun fichier C234 laissé. PIDs 22820 et 21428 absents au relevé suivant. Aucune relance.
- `2026-12-08T06:33:51Z` | relance 1 worker, parent 15364, worker 320 (AboveNormal, affinité 0xF). 28 `PATIENT_REPRISE`, `EXCLU_EN_ATTENTE C158`. C234 recalculé depuis 0.
- `2026-12-08T07:00:00Z` à `08:34:44Z` | validés : C234 N=380 (955 coupes/h), C186 N=289, C150 N=331, C140 N=262, C135 N=355, C296 N=329. Journal jusqu'à `PARENT_OK C296 ecrit 34/99`. Deux volumes chacun, SHA dans le CSV.
- `2026-12-08T08:36:15Z` | **ARRÊT** : `PARENT_ERREUR un worker s'est arrêté pendant un patient`, pendant C157 (début 08:34:45Z, N=322, pas de PATIENT_FIN). Ntfs 50 à 08:35:51Z sur les deux `C157.npy.part`. Partition 1006 disque 1 à 08:35:44–08:35:45Z, puis encore Ntfs 7 et Partition 1006 à 09:07:02–09:07:04Z. Deux `.part` de 84 410 496 o laissés. PIDs 15364 et 320 morts. Aucune relance.
- `2026-12-08T09:38:44Z` | pas de relance. Plus récent : Ntfs 7 à 09:29:12.501Z et Partition 1006 disque 1 à 09:29:12.077Z (UserRemovalPolicy true ; false à 09:28:49.904Z). Âge 9 min 32 s, sous 30 min. Aucun générateur. RAM 2,13 Go, secteur, charge 99 %.


