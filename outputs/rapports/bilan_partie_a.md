# Bilan partie A — données et partition

Passe disque : 2026-12-02T07:15:12+00:00
Statut : terminee

Ce bilan remplace les rapports du 2026-12-01 vers 23:12, qui annonçaient 0 volume à cause d'un KeyError.
Contrôle de cette passe : nombre de fichiers .dcm contre ImageCount, et en-tête .npy (float32, forme N×256×256, taille de fichier égale à l'en-tête). Les voxels des volumes déjà écrits n'ont pas été relus.

- Patients thorax Full Dose Images : 99
- Patients validés : 99
- Patients non récupérables : 0
- Patients restants : 0
- Coupes DICOM des validés : 32073
- Coupes annoncées par les en-têtes .npy : 32073
- Index : `F:\MedRestore_Gen\outputs\rapports\index_coupes.csv` (32073 lignes, ok=True)
- Figure : `F:\MedRestore_Gen\outputs\figures\cohorte_volumes_normalises.png`
- Espace libre F: : 52187414528 octets
- Partition conservée : graine 42, 69/15/15, aucun nouveau tirage.
- Parties B, C et D non lancées. Pas de bruit, pas de paires, pas de U-Net, pas de DDPM.

## Patients validés

C001, C002, C004, C009, C012, C016, C019, C021, C023, C027, C030, C031, C037, C042, C049, C050, C052, C067, C070, C072, C074, C077, C078, C081, C092, C095, C098, C099, C100, C102, C107, C111, C113, C115, C120, C121, C124, C125, C126, C128, C129, C130, C135, C137, C140, C141, C145, C150, C151, C155, C157, C158, C160, C162, C166, C169, C170, C174, C175, C179, C180, C181, C182, C186, C189, C190, C193, C202, C203, C213, C217, C218, C219, C221, C224, C227, C231, C232, C234, C238, C241, C245, C246, C249, C252, C255, C257, C258, C261, C266, C267, C268, C272, C280, C290, C293, C295, C296, C299

## Non récupérables

- aucun

## Contrôles

- catalogue_99 : ok
- dicom_egal_imagecount_valides : ok
- npy_entete_float32_256_taille : ok
- partition_69_15_15_graine_42_sans_intersection : ok
- index_egal_coupes_entete : ok
- figure_cohorte : ok
- bcd_non_lances : ok
- 99_valides : ok
