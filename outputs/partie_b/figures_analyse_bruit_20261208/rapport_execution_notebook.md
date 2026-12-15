# Rapport d'exécution — analyse du bruit, une coupe

UTC de fin : 2026-12-08T09:54:10.949967+00:00
Exécutable : `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe`
Répertoire : `F:\MedRestore_Gen`

## Coupe

- Patient : C219
- Index : 172
- Partition lue : train (fichier `data/splits/train.txt` et méta)
- Volume x : `data/processed/C219.npy`, forme d'en-tête (344, 256, 256), dtype <f4
- Coupe lue : (256, 256), float32, min 0.0, max 0.9886327981948853
- Espacement après resize : 1.40625 mm × 1.40625 mm
- pas_cm : 0.140625
- Constantes appelées : mu_eau = 0.2, N0_reference = 27000, circle = False
- Graines : dose 25 [42, 219, 172, 25], dose 10 [42, 219, 172, 10]

## Métriques calculées par simuler_coupe

Fidélité à la référence sur l'échelle [0, 1], `data_range=1`. Pas une validation diagnostique.

- sans_bruit : PSNR 35.5557634322 dB, SSIM 0.963883226953, RMSE 0.0166806061555, RMSE_HU 33.361212311. Chaîne PSNR du prototype : 35.5557634322. Égalité au format du générateur : True.
- dose_25 : PSNR 25.305788438 dB, SSIM 0.547476670011, RMSE 0.054288842, RMSE_HU 108.577684. Chaîne PSNR du prototype : 25.305788438. Égalité au format du générateur : True.
  Volume y dose25, coupe 172 : identique au cast float32 (np.array_equal), écart absolu max 0.0, pixels différents 0.
- dose_10 : PSNR 21.7677981762 dB, SSIM 0.398298111381, RMSE 0.0815849574168, RMSE_HU 163.169914834. Chaîne PSNR du prototype : 21.7677981762. Égalité au format du générateur : True.
  Volume y dose10, coupe 172 : identique au cast float32 (np.array_equal), écart absolu max 0.0, pixels différents 0.

CSV : `outputs/partie_b/figures_analyse_bruit_20261208/metriques_C219_172.csv`

Les trois PSNR du prototype désignent, dans `metriques.csv`, la colonne `psnr` des lignes `sans_bruit`, `dose_25` et `dose_10`.

Écart maximal entre la reconstruction des sinogrammes recalculés et l'image renvoyée par `simuler_coupe` : dose 25 = 0.0, dose 10 = 0.0.

## Volumes y déjà écrits

Lecture memmap de la seule coupe 172. Les fichiers ne sont pas réécrits.

## Patients validés et démonstration

Relevé cité pour 08:34 UTC le 2026-12-08 : 34 patients sur 98 admissibles. Ce notebook ne ré-audite pas les 98 et ne charge pas ces volumes.

Au début de l'exécution : 34 fichiers `.npy` dans `y/dose25`, 34 dans `y/dose10`.
À la fin : 34 et 34.
Patients présents dans les deux dossiers, noms de fichiers finaux seulement : 34.

C002, C023, C027, C030, C050, C098, C107, C113, C115, C125, C130, C135, C140, C141, C150, C155, C160, C170, C180, C182, C186, C193, C203, C219, C221, C224, C234, C238, C246, C266, C267, C268, C280, C296

La démonstration reste C219, index 172, une coupe. Elle ne représente pas l'ensemble de ces patients. C219 fait partie de cette liste.

C157 : aucun `C157.npy` final dans ces deux dossiers. Fichiers `.part` vus par leur nom et non ouverts : dose25 ['C157.npy.part'], dose10 ['C157.npy.part'].
C158 : aucun `C158.npy` final. Patient exclu (coupes d'air, contrôle scientifique, EXCLU_EN_ATTENTE), non chargé.

Changements de taille ou de mtime des `.npy` finaux pendant ce notebook, dose25 : aucun.
Dose10 : aucun.
Un changement sur un patient autre que la lecture de C219 serait le fait d'un processus extérieur : ce notebook n'ouvre les autres patients que pour leur nom et leur mtime.

## Intégrité

mtime et taille inchangés pour `data/processed/C219.npy`, `y/dose25/C219.npy`, `y/dose10/C219.npy`, `medrestore/generer_paires.py` et `medrestore/generer_paires_parallele.py` : True.

Aucun script `generer_paires*.py` n'a été lancé. `main()` n'a pas été appelée. Aucun DDPM n'a été lancé.

## Erreurs

Aucune erreur d'exécution n'a interrompu les cellules jusqu'à ce rapport.
