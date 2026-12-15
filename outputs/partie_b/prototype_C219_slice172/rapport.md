# Prototype bruit — C219, index 172

UTC : 2026-12-02T21:01:16.932012+00:00
Périmètre : une coupe. Pas de cohorte, pas d'entraînement.

## Chemins réels avant la simulation

- cwd : `F:\MedRestore_Gen`
- Exécutable Python : `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe`
- L'interpréteur est installé sous C:\Users\info\AppData\Local\Programs\Python. Il n'est pas sur F:.
- TEMP : `F:\MedRestore_Gen\outputs\logs\tmp`
- TMP : `F:\MedRestore_Gen\outputs\logs\tmp`
- TMPDIR : `F:\MedRestore_Gen\outputs\logs\tmp`
- MPLCONFIGDIR : `F:\MedRestore_Gen\outputs\logs\cache`
- PYTHONPYCACHEPREFIX : `F:\MedRestore_Gen\outputs\logs\cache`
- PIP_CACHE_DIR : `F:\MedRestore_Gen\outputs\logs\cache`
- XDG_CACHE_HOME : `F:\MedRestore_Gen\outputs\logs\cache`
- Script : `F:\MedRestore_Gen\medrestore\simuler_bruit.py`
- Config : `F:\MedRestore_Gen\config\bruit.json`
- Sorties : `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172`
- Espace libre F: : 52156657664 octets
- Espace libre C: : 260661248 octets
- Espace libre F: après écriture des sorties : 52154544128 octets
- Espace libre C: après écriture des sorties : 259547136 octets

## Géométrie

Espacement après redimensionnement, lu dans la meta de C219 pour index_dans_npy=172 : ligne 1.40625 mm, colonne 1.40625 mm. Écart 0 mm, tolérance 0.0001 mm. Les deux axes sont compatibles, le calcul continue. Le pas utilisé est 0.140625 cm. L'index CSV donne les mêmes espacements.

## Décision circle

Règle : circle=True seulement si les quatre coins 8×8 ont un maximum de x inférieur ou égal à 0.05 et si la fraction des pixels hors du cercle inscrit au-dessus de ce seuil est inférieure ou égale à 0.01. Ce seuil vaut −900 HU, encore dans l'air de la fenêtre. Sinon circle=False, et aucun masque n'est appliqué : skimage suppose l'extérieur nul quand circle=True, et un masque effacerait le signal avant radon.

| coin | min | max | moyenne |
| --- | --- | --- | --- |
| haut_gauche | 0 | 0.0224374998361 | 0.00738816624289 |
| haut_droit | 0 | 0.0210781246424 | 0.0058320138196 |
| bas_gauche | 0 | 0.612460970879 | 0.169745449515 |
| bas_droit | 0 | 0.614093720913 | 0.103224364731 |

Pixels hors cercle : 14105. Maximum 0.646296858788, moyenne 0.0860604864115, percentile 95 0.506350016594, fraction au-dessus du seuil 0.260475008862.

Décision : circle=false. Masque circulaire appliqué : false. Les coins du bas dépassent le seuil (maximum 0.614093720913). La fraction de l'extérieur au-dessus du seuil est 0.260475008862, supérieure au plafond 0.01. Le champ n'est pas nul hors du cercle inscrit.

## Modèle

Approximation, pas une calibration. mu_eau = 0.20 cm-1 est imposé, non estimé sur cette coupe.

- HU = x * 2000 - 1000, où x est la coupe stockée, déjà fenêtrée dans [-1000, 1000] puis normalisée.
- mu_rel = max(HU / 1000 + 1, 0)
- f = mu_rel * mu_eau * pas_cm
- theta = linspace(0, 180, 360, endpoint=False), en degrés. Premier angle 0, dernier 179.5.
- radon(f, preserve_range=True, circle=false)
- iradon rampe, output_size=256, interpolation=linear, même circle, preserve_range=True
- Retour : mu_rel clippé à une valeur positive ou nulle, HU, fenêtre [-1000, 1000], puis (HU + 1000) / 2000 clippé dans [0, 1].
- PSNR et SSIM : data_range=1 sur cette image normalisée. RMSE = racine de l'erreur quadratique moyenne sur la même échelle. rmse_hu = RMSE * 2000, le même écart exprimé en HU de la fenêtre.
- N0 de référence = 27000, réglage initial, non validé. Dose 25 : N0=6750, dose_code=25. Dose 10 : N0=2700, dose_code=10.
- Générateur : default_rng(SeedSequence([42, 219, 172, dose_code])).
- Avant le plancher : part de comptes égaux à 0, et statistiques de lambda et des comptes.
- p_bruité = -log(maximum(comptes, 1) / N0), logarithme népérien.

## Métriques

Sans bruit : PSNR 35.5557634322 dB, SSIM 0.963883226953, RMSE 0.0166806061555 (soit 33.361212311 HU sur la fenêtre).

Dose 25 : PSNR 25.305788438 dB, SSIM 0.547476670011, RMSE 0.054288842 (soit 108.577684 HU sur la fenêtre).

Dose 10 : PSNR 21.7677981762 dB, SSIM 0.398298111381, RMSE 0.0815849574168 (soit 163.169914834 HU sur la fenêtre).

Dose 25, N0=6750 : 0.000765228037955 % de comptes nuls avant plancher (1 / 130680). Lambda min 4.42038219189, max 6750, moyenne 2241.14895952, médiane 495.885633144. Comptes min 0, max 7070, moyenne 2241.2719697, médiane 497.

Dose 10, N0=2700 : 0.0137741046832 % de comptes nuls avant plancher (18 / 130680). Lambda min 1.76815287675, max 2700, moyenne 896.459583809, médiane 198.354253258. Comptes min 0, max 2915, moyenne 896.431213652, médiane 198.

Les phrases ci-dessus utilisent les mêmes chaînes que `metriques.csv`. RMSE est celui de l'échelle [0, 1].

## Copie intégrale de metriques.csv

```csv
cas,dose_code,N0,psnr,ssim,rmse,rmse_hu,correlation,biais_moyen,ecart_absolu_moyen,sinogramme_min,sinogramme_max,fraction_f_negatif,fraction_hu_sup_1000,pct_counts_egal_0,counts_zeros,counts_total,lambda_min,lambda_max,lambda_moyenne,lambda_mediane,lambda_ecart_type,counts_min,counts_max,counts_moyenne,counts_mediane,counts_ecart_type
sans_bruit,,,35.5557634322,0.963883226953,0.0166806061555,33.361212311,0.997460570066,-0.000145221191104,0.00987195224315,0,7.33107162276,0.00189208984375,0,,,,,,,,,,,,,
dose_25,25,6750,25.305788438,0.547476670011,0.054288842,108.577684,0.972342386402,0.00319508997294,0.0404204287208,-0.046317975024,8.81729778387,0.116714477539,0.000244140625,0.000765228037955,1,130680,4.42038219189,6750,2241.14895952,495.885633144,2771.63218145,0,7070,2241.2719697,497,2772.19619158
dose_10,10,2700,21.7677981762,0.398298111381,0.0815849574168,163.169914834,0.939598842599,0.00796342845439,0.059828407068,-0.0766180467922,7.90100705199,0.162033081055,0.000564575195312,0.0137741046832,18,130680,1.76815287675,2700,896.459583809,198.354253258,1108.65287258,0,2915,896.431213652,198,1109.03451753
```

## Anomalies et observations

- Aucun avertissement skimage ou numpy pendant radon, iradon et le tirage de Poisson.
- Le sinogramme sans bruit reste positif ou nul à 1e-6 près (minimum 0).
- Dose 25 : 0.000765228037955 % des comptes sont nuls avant le plancher. Ces rayons sont remplacés par 1 avant le logarithme, donc plafonnés à log(N0).
- Dose 10 : 0.0137741046832 % des comptes sont nuls avant le plancher. Ces rayons sont remplacés par 1 avant le logarithme, donc plafonnés à log(N0).
- sans_bruit : fraction de pixels dont l'intégrale reconstruite est négative avant clip = 0.00189208984375.
- dose_25 : fraction de pixels dont l'intégrale reconstruite est négative avant clip = 0.116714477539.
- dose_25 : fraction de pixels dont le HU dépasse 1000 avant la fenêtre = 0.000244140625.
- dose_10 : fraction de pixels dont l'intégrale reconstruite est négative avant clip = 0.162033081055.
- dose_10 : fraction de pixels dont le HU dépasse 1000 avant la fenêtre = 0.000564575195312.
- N0=27000 n'est pas validé. Les pourcentages de zéros décrivent ce réglage initial, pas une dose clinique mesurée.
- Espace libre C: avant 260661248 octets, après 259547136 octets (écart après − avant = -1114112).

## Contrôles de non-modification

Les fichiers de la partie A et les données lues ont les mêmes taille et mtime_ns qu'avant ce script : True.

## Conclusion

Ce calcul concerne seulement la coupe index 172 du patient C219. L'aller-retour sans bruit mesure l'erreur de l'approximation discrète radon / FBP rampe, pas une performance clinique. Les doses 25 et 10 utilisent un N0 de référence de 27000 qui n'est pas validé. Aucune autre coupe n'a été simulée, et aucun modèle n'a été entraîné.
