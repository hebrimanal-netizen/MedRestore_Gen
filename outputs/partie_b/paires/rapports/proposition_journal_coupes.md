# Proposition non appliquée — journal toutes les 20 coupes

Rédigé le 2026-12-06 vers 13:07 UTC. Ce fichier est nouveau. `medrestore/generer_paires.py` n'a pas été modifié. Le PID 25804 n'a pas été arrêté ni relancé.

Emplacement : `generer_un_patient`, boucle `for index in range(meta["n"])`, juste après l'affectation `parties[dose_code][index] = image` (ligne 1623) et avant `del coupe, produit` (ligne 1624).

```diff
             for dose_code in manquantes:
                 image = en_float32(produit["doses"][dose_code]["image"])
                 parties[dose_code][index] = image
+            if (index + 1) % 20 == 0:
+                journal(f"PATIENT_COUPE {patient} {index + 1}/{meta['n']}")
             del coupe, produit
```

Pour un patient de 344 coupes, les lignes seraient `PATIENT_COUPE C219 20/344`, puis 40, 60, …, 340. La fin de patient reste la ligne déjà présente `PATIENT_FIN {patient} N={N}`.
