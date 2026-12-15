# Diagnostic du stockage F: — incident du 2026-12-07

Rédigé le 2026-12-07 entre 08:33 et 10:00 UTC (fuseau de la machine : Morocco Standard Time, décalage actuel +00:00, donc heure locale = UTC). Session **non administrateur**.

**Aucune réparation, aucune suppression, aucun déplacement, aucune génération, aucun worker, aucun DDPM/U-Net n'a été lancé.** Pas de chkdsk (ni /f, ni /r, ni /scan), pas de démontage, pas de repair-volume, pas de modification powercfg, pilote, firmware ou partition. F:\MANAL et VirtualBox n'ont pas été touchés.

## 1. Résumé

- **Volume F:** : NTFS, **non intègre** (dirty bit posé), `Get-Volume` : HealthStatus **Warning**, OperationalStatus **Full Repair Needed**. La partition Recovery du même disque (0,51 Go) est dans le même état. Ce n'est pas nouveau : F: est remonté « sale » à chaque reconnexion depuis le 2026-11-30 (48 événements Ntfs 98 sur F: en 7 jours).
- **Disque 1** (F:) = boîtier USB **Realtek RTL9210B-CG** (pont NVMe/SATA vers USB), 256 060 514 304 octets. Windows le dit « Healthy », mais derrière ce pont l'état ne veut pas dire grand-chose. **SMART n'a pas pu être lu** : accès refusé sans droits admin, classes WMI « non prises en charge », smartctl non installé.
- **Cause la plus probable** : **instabilité du lien USB entre la machine et le boîtier RTL9210B** (alimentation, UAS, lien SuperSpeed). En 7 jours, il y a eu **69 départs et 70 retours** du disque, contre 13 démarrages. **44 de ces départs n'ont aucune veille ni aucun démarrage à proximité.** On compte aussi 7 réinitialisations UAS (UASPStor 129), et le lien tourne actuellement en **USB 2.0 / BOT**. L'incident de 08:06 a été **déclenché par la veille moderne (fermeture du capot)** : le disque disparaît 1,2 s après l'entrée en veille. L'incohérence NTFS est une **conséquence** de ces coupures, pas leur cause. Une défaillance du SSD lui-même reste possible mais n'est pas étayée : aucune erreur de média (pas de disk 7, pas de cluster défectueux relocalisé), et la lecture complète des données s'est faite sans erreur.
- **Les 28 volumes finaux (14 patients) sont tous OK** : taille et mtime identiques à la référence, shape (N,256,256), float32, en-tête de 128 octets, taille = N×262144+128, 0 NaN, 0 Inf, min 0,0, max 1,0. SHA-256 dans le manifeste. Aucune erreur d'E/S pendant la lecture.
- **Sauvegarde** : aucun autre support physique que le NVMe interne (C: et D:, disque 0). Seuls les **petits fichiers** (66 fichiers, 4,43 Mo) ont été copiés dans `C:\MedRestore_Backup_20261207`, avec 66/66 SHA-256 vérifiés. **Les 2,29 Go de .npy ne sont PAS sauvegardés** : ils n'existent que sur F:.
- **C268** : les deux `.part` font 128 octets, soit l'en-tête NPY seul (shape (370,256,256), `<f4`), sans aucune donnée de coupe. Le verrou contient `6520\r\n` et le PID 6520 est mort. C268 est **invalide** et devra être recalculé intégralement (N=370).

## 2. Volume F: et support

### 2.1 fsutil (lecture)

- `fsutil dirty query F:` : « Le volume F: n'est pas intègre » (au début et à la fin du diagnostic).
- `fsutil fsinfo volumeinfo F:` : NTFS, numéro de série 0x5876df18, lecture/écriture, journal USN, transactions, etc.
- `fsutil fsinfo ntfsinfo F:` : NTFS 3.1, LFS 1.1, 237,8 Go, clusters de 4 Ko, secteur logique 512 / physique 4096, 50,5 Go de clusters libres (dont 2,5 Go réservés pour la réserve de stockage), MFT valide 1,34 Go, RM ID 81E03DD5-6D8D-11ED-BF3E-E0D4CC13124E.

### 2.2 Volumes, partitions, disques

| Disque | Modèle | Bus | Partitions / volumes | Health | Op. status |
|---|---|---|---|---|---|
| 0 | SK hynix PC801 HFS256GEJ9X101N (NVMe interne), FW HPS1 | NVMe | EFI 0,1 Go, MSR, **C:** 230,83 Go (**7,38 Go libres**), **D:** 6,78 Go (0,33 Go libres), Recovery 0,74 Go | Healthy | Online |
| 1 | **Realtek RTL9210B-CG**, FW 1.00 (firmware du pont), n° de série 0000000000000000 | **USB** | EFI 0,1 Go, MSR, **F:** 237,85 Go (48,02 Go libres), Recovery 0,51 Go | Healthy | Online |

- Volume F: : `Warning` / `Full Repair Needed`. Le volume Recovery sans lettre du disque 1 (`{3825d765-d9c3-4d11-a6e4-25318ce70183}`, 0,51 Go) : `Warning` / `Full Repair Needed`. C:, D: et le Recovery du disque 0 : `Healthy` / `OK`.
- `Get-PhysicalDisk` : disque 1, MediaType **SSD**, BusType USB, Healthy/OK.
- `Win32_DiskDrive` : `\\.\PHYSICALDRIVE1`, « Realtek RTL9210B-CG USB Device », Status OK, InterfaceType USB, PNPDeviceID `USBSTOR\DISK&VEN_REALTEK&PROD_RTL9210B-CG&REV_1.00\012345678965&0`.
- Le pont masque le modèle réel du SSD. La capacité (256 060 514 304 octets, identique au PC801 interne) et la disposition GPT (EFI, MSR, données, Recovery) laissent penser à un SSD NVMe de 256 Go qui a été un disque système Windows. C'est une hypothèse, non vérifiée.

### 2.3 SMART et compteurs de fiabilité

- `Get-StorageReliabilityCounter` : **refusé** (« L'accès à une ressource CIM n'était pas disponible pour le client »), pour les deux disques. Il faut une session administrateur.
- `root\wmi MSStorageDriver_FailurePredictStatus` / `...FailurePredictData` : « **Non pris en charge** ».
- `smartctl` : **non installé**, rien n'a été installé. L'installation de **smartmontools** serait utile. Il faudrait alors lancer, en administrateur et en lecture : `smartctl --scan`, puis `smartctl -a -d sntrealtek /dev/sdX` (SSD NVMe derrière un RTL9210) ou `smartctl -a -d sat /dev/sdX` (SSD SATA M.2). On y lirait température, Percentage Used, Media and Data Integrity Errors, Unsafe Shutdowns et Power On Hours.
- **Conclusion SMART : inconnue.** La santé intrinsèque du SSD n'est donc pas démontrée.

### 2.4 Correspondance des noms de périphérique

- Toutes les erreurs `disk` des 7 derniers jours portent sur **`\Device\Harddisk1\DRn`**, avec n = 1 à 21. C'est le **disque 1, le boîtier RTL9210B**. Le suffixe DRn augmente à chaque ré-énumération : DR9 est l'instance montée depuis 08:06:26 aujourd'hui. Aucune erreur `disk` ne mentionne Harddisk0.
- Les messages disk 153 citent « disque 1 ».
- Les `\Device\HarddiskVolumeN` de F: changent à chaque remontage : 16, 20, 24, 28, 32, puis **36** aujourd'hui. Le Recovery du disque 1 est devenu HarddiskVolume37.

## 3. USB, contrôleur, pilote, alimentation (lecture seule)

### 3.1 Nœuds PnP du boîtier

| Présent | Classe | Nom | Service | Emplacement |
|---|---|---|---|---|
| **Oui** | USB | `USB\VID_0BDA&PID_9210\012345678965` (stockage de masse USB) | **USBSTOR (BOT)** | `Port_#0004.Hub_#0002`, chemin `PCI(1400)#USBROOT(0)#USB(4)`, ACPI `XHCI\RHUB\`**`HS04`** (contrôleur Intel USB 3.20 xHCI, PCI 14.0) |
| Oui | DiskDrive | `USBSTOR\DISK&VEN_REALTEK&PROD_RTL9210B-CG...` | disk | arrivée 2026-12-07 08:06:26 |
| Non (fantôme) | SCSIAdapter | `USB\VID_0BDA&PID_9210\MSFT30012345678965` (UAS) | **UASPStor** | `Port_#0004.Hub_#0001`, `PCI(0D00)` ACPI `TXHC\RHUB\`**`SS03`** (xHCI Type-C/USB4 Thunderbolt) ; dernière arrivée 2026-12-06 17:11:39, retrait 17:12:06 |
| Non (fantôme) | DiskDrive | `SCSI\DISK&VEN_REALTEK&PROD_RTL9210B-CG\...` | disk | idem |

Status OK, Problem CM_PROB_NONE pour les nœuds présents. Pilotes Microsoft d'origine 10.0.22621.5415.

**Point important :** l'instance actuelle est sur le port **HS04**, c'est-à-dire les lignes **USB 2.0 High-Speed**, avec le pilote BOT USBSTOR. L'instance UAS fonctionnait sur un port **SuperSpeed** (SS03) du contrôleur Type-C/USB4. Le débit mesuré pendant la lecture des 28 fichiers, environ **40 Mo/s** (2,29 Go en 57 s), est typique d'un lien USB 2.0. Les journaux montrent une alternance UAS / BOT : 42 départs UAS et 27 départs BOT en 7 jours. Cette rétrogradation SuperSpeed → USB 2.0 indique un lien SuperSpeed qui échoue ou se renégocie (câble, connecteur, alimentation du boîtier), à moins que le boîtier ait été rebranché sur un autre port ou via un autre câble. Le diagnostic ne permet pas de distinguer ces cas.

### 3.2 Réglages d'alimentation (lus, non modifiés)

Plan actif : Utilisation normale (381b4222-…).

- `LIDACTION` (fermeture du capot) : AC = **1 (Mettre en veille)**, DC = **1 (Mettre en veille)**. Ce réglage n'a pas été modifié, et c'est lui qui a déclenché l'incident.
- `STANDBYIDLE` AC/DC = 0, `HIBERNATEIDLE` AC/DC = 0 (anti-veille appliqué précédemment).
- Suspension sélective USB (48e6b7a6…) : AC = **Activée**, DC = **Activée**.
- Hub Selective Suspend Timeout : 50 ms (AC/DC).
- USB 3 Link Power Management : **Moderate power savings** (AC/DC).
- « Arrêter le disque dur après » (DISKIDLE) : **30 s** (AC/DC).
- `MSPower_DeviceEnable` (« autoriser l'ordinateur à éteindre ce périphérique ») : **True** pour `USB\VID_0BDA&PID_9210\012345678965`, pour les deux hubs racine USB 3.0 et pour les deux contrôleurs xHCI.
- Registre `Device Parameters` des deux instances : `DeviceSelectiveSuspended = 1`. Hubs racine : `HardResetCount = 0`.
- `powercfg /a` : seule la veille moderne S0 est disponible ; S3 et la veille prolongée ne le sont pas.
- Batterie : 97 %, sur secteur. Kernel-Power 105 : brèves pertes du secteur à 08:24:42 → 08:25:11 et 09:07:34 → 09:08:03 (environ 30 s chacune). Débranchement manuel ou chargeur mal enfiché : à vérifier.

## 4. Journaux d'événements

### 4.1 Compteurs sur 7 jours (journal System, du 2026-11-30 au 2026-12-07)

| Source / ID | Nombre | Commentaire |
|---|---|---|
| disk 51 (erreur pendant une opération de pagination) | **483** | toutes sur Harddisk1 ; pics : 130 sur DR7 le 12-02, 68 sur DR6 le 12-06 à 18:50 |
| disk 11 (erreur du contrôleur) | **41** | toutes sur Harddisk1, dont **7 depuis l'incident** (voir 4.3) |
| disk 153 (E/S retentée) | **27** | « disque 1 » |
| disk 7 (bloc défectueux), 15, 52, 154, 157 | **0** | aucun bloc défectueux ni retrait surprise annoncé par disk |
| UASPStor 129 (réinitialisation au périphérique) | **7** | 12-01 09:16:34 ; 12-03 08:20:54, 08:23:05, 11:03:53, 11:06:05, 11:23:07 ; 12-06 17:11:56 |
| Microsoft-Windows-Ntfs 98 | 157 | **48 sur F:** et environ 59 sur les autres partitions du disque 1 (« doit être mis hors connexion… CHKDSK /F ») ; le reste = « volume sain » pour C:/D:/EFI au démarrage |
| Ntfs 50 (échec d'écriture différée) | **21** | `.npy.part` (7), `$Mft` (4), `$UsnJrnl:$J` (2), `logs\generation.log` (1), … |
| Microsoft-Windows-Ntfs 140 (vidage du journal de transactions impossible) | 16 | F:, « un périphérique qui n'existe pas a été spécifié » |
| Microsoft-Windows-Ntfs 7 (écriture endommagée détectée) | 60 | surtout sur le Recovery du disque 1, une fois `$LogFile` de F: |
| Ntfs/Operational 305 (montage de F: impossible) | 2 | 12-01 09:16:45, 12-02 07:55:52 |
| Ntfs/Operational 141 (disque saturé) | 296 sur **C:**, 12 sur D: | C: plein du 11-30 au 12-06 |
| Ntfs/Operational 147 / 149 (E/S > 30 s) | 5 / 5 | sur C:, avec 0 cluster défectueux relocalisé |
| Popup « Mémoire virtuelle minimale insuffisante » | 8 | 12-01 00:37 ; 12-02 14:44, 22:17 ; 12-03 06:26, 08:39, 12:00 ; 12-04 19:59 ; 12-06 11:57 |
| Kernel-Power 41 (redémarrage inattendu) | 2 | 12-01 09:08:55, 12-03 06:57:25 |
| Kernel-Power 506 / 507 (veille moderne) | 89 / 85 | |
| Kernel-PnP 225/400/410/420/430 sur le boîtier | 0 | le journal Kernel-PnP/Configuration ne trace que des installations ; une seule entrée 420 en 7 jours (clé Kingston retirée le 12-04) |
| Journaux USB (USBHUB3 Analytic), StorageSpaces/Diagnostic | — | désactivé / vide |

**Partition/Diagnostic 1006 (boîtier RTL9210B)** : **139 événements**, soit **69 départs** (capacité 0) et **70 arrivées**. Le NVMe interne en compte 13, un par démarrage. Pour les 69 départs :
- 17 sont à ±2 min d'une entrée ou sortie de veille moderne ;
- 9 sont à ±5 min d'un démarrage ou d'un arrêt ;
- **44 n'ont ni veille ni démarrage à proximité**. Exemples : 12-06 12:15:22, 17:11:39, 18:50:44, 19:43:56, tous sur **secteur** (AcOnline = true depuis 11:51:36) et sans veille.

Liste complète : `diagnostic_evenements\usb_rtl9210_arrivees_departs_7j.csv` dans la sauvegarde, et `F:\MedRestore_Gen\temp\`.

### 4.2 Crashs précédents (0xC0000006) et C: plein

| Crash | Événement voisin | Interprétation |
|---|---|---|
| 2026-12-03 12:09:51, python, ntdll, 0xc0000006 | aucun départ USB ; popup « mémoire virtuelle insuffisante » à 12:00:52 | pression mémoire / fichier d'échange sur C: plein |
| **2026-12-06 12:15:31**, python, VCRUNTIME140, 0xc0000006 | **départ du boîtier 12:15:22** (UAS), retour en BOT à 12:15:24, Ntfs 98/7 puis Ntfs 50 sur le `.part` à 12:15 | **coupure USB de F:** (pages du memmap illisibles) |
| 2026-12-06 13:19:57, `LANCEUR_FIN code=1` | pas d'erreur sur F: ; crashs StorSvc, copilot et StorageSense à 13:19:52–13:20:46 ; C: plein (124 Mo libres selon diagnostic_espace_disque.md) | **pas un 0xC0000006** : `ArrayMemoryError` (5,62 Mio) dans `iradon`, donc mémoire / C: plein |
| **2026-12-06 19:44:13**, python (PID 24128, mono), VCRUNTIME140, 0xc0000006 | **départ du boîtier 19:43:56**, retour 19:43:58, Ntfs 98/7, Ntfs 50 à 19:44 | **coupure USB de F:** |
| **2026-12-07 08:06:29**, worker PID 6520, 0xc0000006 / 0xC000026E | **départ 08:06:22.577**, juste après la veille capot | **coupure USB de F:** |

D'autres coupures du 6/12 ont eu lieu pendant la génération sans crash : 17:11:39 (réinitialisation UAS, Ntfs 50 et 140, 4 popups d'écriture différée) et 18:50:44 (68 × disk 51 sur DR6, Ntfs 50 et 140).

### 4.3 Chronologie de l'incident du 2026-12-07 (UTC)

| Heure | Événement |
|---|---|
| 06:59:22.413 | `PATIENT_DEBUT C268 N=370 pid=6520` ; 06:59:22.430 `PATIENT_ECRITURE C268 doses=[25, 10] octets=193994752` |
| 07:04:36 | passage sur **batterie** (Kernel-Power 105, AcOnline = false) |
| **08:06:21.390** | Kernel-Power 506 : **veille moderne, motif Lid** |
| **08:06:22.577** | Partition/Diagnostic 1006 : **départ du disque RTL9210B** (capacité 0) |
| 08:06:26.533 | Partition/Diagnostic 1006 : **retour** (nouvelle instance, BOT, HS04) |
| 08:06:26.953 | Ntfs 98 : F: (HarddiskVolume36) « doit être mis hors connexion… CHKDSK /F » |
| 08:06:27.070–.071 | Ntfs 7 (écriture endommagée) et Ntfs 98 sur le Recovery du disque 1 (HarddiskVolume37) |
| 08:06:29 | crash du worker PID 6520 (0xc0000006) |
| 08:07:08.981 | disk 11 sur Harddisk1\DR9 |
| 08:07:09.960 / 08:07:10.362 | Ntfs 50 : échec d'écriture différée sur `y\dose25\C268.npy.part` puis `y\dose10\C268.npy.part` (et popups 26) |
| 08:07:19.120 | disk 11 sur DR9 |
| 08:08:39.948 | secteur rebranché (105) ; 08:08:40 sortie de veille (507) ; 08:08:42.198 sortie de veille, motif Lid |
| 08:08:42.471 | disk 11 sur DR9 |
| 08:09:02.930 | `PARENT_ERREUR un worker s'est arrêté pendant un patient` (parent 13388) |
| 08:12:59, 08:29:46, 08:31:55, **08:58:53** | disk 11 sur DR9 (erreurs isolées, **sans nouveau départ du disque**) |
| 09:41:14–09:42:12 | lecture complète des 28 volumes (ce diagnostic) : **aucune nouvelle erreur** disk, Ntfs ou USB |

Depuis 08:06:26, aucun nouveau départ ou retour, aucune réinitialisation UAS, aucune erreur disk 51 ou 153. Il y a seulement 7 erreurs isolées « erreur du contrôleur » (disk 11) sur l'instance actuelle.

## 5. Conclusion sur la cause

| Hypothèse | Probabilité estimée | Preuves |
|---|---|---|
| **Lien USB / boîtier RTL9210B (pont, alimentation du SSD, UAS, gestion d'énergie)** | **élevée, ≈ 75 %** (cause primaire). Câble/port et boîtier ne sont **pas séparables** sans essai croisé : à peu près 35 % pour le câble ou le port, 40 % pour le boîtier ou son pont | 69 départs/retours en 7 jours, dont 44 sans veille ni démarrage, sur secteur ; 7 « reset to device » UAS ; 41 « erreur du contrôleur » et 27 E/S retentées sans aucun bloc défectueux ; alternance UAS ↔ BOT et rétrogradation actuelle en **USB 2.0 (HS04, ≈ 40 Mo/s)** ; départ 1,2 s après la veille capot (le RTL9210B est connu pour mal gérer suspension, LPM et UAS ; le port Type-C/USB4 coupe ou renégocie le lien en veille moderne) ; suspension sélective USB activée, LPM USB3 modérée, `DISKIDLE` 30 s, « autoriser à éteindre » = True |
| Facteur déclenchant : **veille moderne au capot** (LIDACTION = veille), machine sur batterie | quasi certain pour l'incident de 08:06 | Kernel-Power 506 « Lid » à 08:06:21.390, départ à 08:06:22.577 ; 17 des 69 départs sur 7 jours sont associés à une veille |
| **Système de fichiers NTFS** | certain comme **conséquence**, faible (< 5 %) comme cause primaire | les erreurs NTFS (98, 50, 140, 7, 305) apparaissent **après** chaque départ USB ; elles reflètent des écritures différées perdues (`$Mft`, `$UsnJrnl`, `.part`) et le bit dirty. L'incohérence est réelle et justifie un `chkdsk /scan` |
| **SSD lui-même** | **faible à modérée, ≈ 10–15 %**, **non exclue** | aucun disk 7, aucun cluster défectueux relocalisé, lecture complète de 2,29 Go sans erreur. Mais **SMART inaccessible**, et une surchauffe ou un pic de courant du SSD NVMe dans le boîtier peut aussi provoquer des resets du pont |
| C: plein / mémoire | cause des crashs du 12-03 12:09 et du 12-06 13:19, **pas** des 0xC0000006 de 12:15, 19:44 et 08:06 | 296 « disque saturé » sur C:, 8 alertes de mémoire virtuelle, `ArrayMemoryError` à 13:19 ; aucun départ USB à ces instants |

## 6. Lisibilité des 28 volumes finaux

Script en lecture seule `outils\verifier_28_npy.py` (dans la sauvegarde). Pour chaque fichier : `os.stat`, comparaison taille/mtime avec `mtime_14_avant_reprise_20261207.csv` (précision 100 ns), `np.load(mmap_mode='r')` pour la shape, le dtype et l'offset (mmap refermé aussitôt), puis **une seule passe** de lecture par blocs de 16 Mio qui sert à la fois au SHA-256 et aux statistiques (NaN, Inf, min, max, valeurs hors [0,1]). Le script prévoit un arrêt immédiat de la lecture d'un fichier en cas d'erreur d'E/S, sans nouvel essai, et un arrêt global après 3 fichiers en erreur. Ces garde-fous n'ont pas servi.

**Résultat : 28/28 OK, 2 289 044 992 octets lus en 58 s, aucune erreur d'E/S.**

| Patient | N | Taille (octets) | SHA-256 dose25 | SHA-256 dose10 |
|---|---|---|---|---|
| C002 | 280 | 73 400 448 | 48F088A1D3D87D90… | 60075BDED702EDD7… |
| C027 | 298 | 78 119 040 | 9DE4118CFCA2140B… | B31F7D0DFC72E6B1… |
| C030 | 303 | 79 429 760 | 97501CAE54DC24B1… | 3DA16CABC979A301… |
| C050 | 394 | 103 284 864 | 39C9859E988771F8… | BC0F12C124BA1ABC… |
| C098 | 299 | 78 381 184 | 8E8818C252ED4CF9… | 8C3B0D1B5B2BB5F4… |
| C115 | 287 | 75 235 456 | 9070D81F5FF73903… | 11BA959F40CB70B4… |
| C160 | 315 | 82 575 488 | 0F283F56564F2C2B… | C99F78354634EDE8… |
| C180 | 347 | 90 964 096 | 7005AE844F50753C… | 041B7DA551FAB4E6… |
| C182 | 274 | 71 827 584 | 34ECEE1F0DFA44CF… | 452B9B43A806D78F… |
| C219 | 344 | 90 177 664 | 739A7F6DDC84F05D… | 074F95B522D87048… |
| C224 | 332 | 87 031 936 | D9A0E75BC499D0E1… | FBA0313C5A115CAF… |
| C238 | 229 | 60 031 104 | 29E270E80F64FA89… | 265CCF8C1DBCE220… |
| C266 | 331 | 86 769 792 | CBA05D98ADA5A625… | 7F8382CD49346B7D… |
| C267 | 333 | 87 294 080 | 5D6D871506C39547… | 609C32F5F649E34C… |

Pour les 28 fichiers : shape (N,256,256), dtype `<f4`, offset 128, taille = N×262144+128, mtime identique à la référence, nan = 0, inf = 0, hors [0,1] = 0, min = 0,0, max = 1,0. Taille et mtime inchangés après la lecture.

Empreintes complètes : `F:\MedRestore_Gen\outputs\partie_b\paires\rapports\manifeste_28_npy_20261207.csv` et `C:\MedRestore_Backup_20261207\verification\manifeste_28_npy_20261207.csv`.

Effet de bord à signaler : la mise à jour de l'heure de dernier accès est **activée** (`DisableLastAccess = 2`, géré par le système). La lecture a donc pu mettre à jour le **LastAccessTime** des fichiers lus. Contenu, taille et mtime n'ont pas changé.

## 7. Sauvegarde

- **Supports disponibles** : disque 0, le NVMe interne (C: avec 7,38 Go libres, D: avec 0,33 Go libres), et disque 1, le boîtier USB (F: et sa partition Recovery). **Aucun autre support physique** n'est branché : pas de clé, pas de second disque. D: est sur le même disque physique que C:. Une copie sur une autre partition du disque 1 ne serait pas une sauvegarde.
- **Copié** dans `C:\MedRestore_Backup_20261207` par `outils\sauvegarder_petits_fichiers.py` : sources ouvertes en lecture seule, écriture avec `fsync`, mtime conservé, puis relecture de la copie et comparaison SHA-256. **66 fichiers, 4 432 321 octets, 66/66 SHA-256 identiques.** Manifeste : `manifeste_sauvegarde_petits_fichiers.csv`.
  - `paires\rapports\` (24 fichiers, dont `mtime_14_avant_reprise_20261207.csv`), `paires\logs\` (8), `paires\etats_patients\` (14), `paires\verrous\C268.lock`, `paires\index.csv`, `paires\bilan_patients.csv`, `paires\etat_generation.json`.
  - `paires\y\dose25\C268.npy.part` et `paires\y\dose10\C268.npy.part` (128 octets chacun, à titre de preuve).
  - `medrestore\*.py` (6 fichiers ; `generer_paires.py` = 3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB, conforme à l'attendu ; `generer_paires_parallele.py` = 6D9428BC88C7C17EE1B99DF7CE7F651FE71F4ED0999981006AF86A14ACC3128C).
  - `notebooks\` (2 fichiers, 2,48 Mo), `data\splits\` (4 fichiers).
  - `diagnostic_evenements\` (exports des événements de ce diagnostic).
  - Plus : `verification\manifeste_28_npy_20261207.csv`, `verification\etat_C268_20261207.json`, `outils\*.py` et une copie de ce rapport.
- **Non copié : les 28 .npy (2,29 Go).** C: n'a que 7,38 Go libres et porte un fichier d'échange de 19,9 Go dont l'engagement est à 85 %. C: a été saturé 296 fois cette semaine et 8 alertes de mémoire virtuelle ont été émises. Ajouter 2,29 Go ramènerait C: à environ 5,1 Go et augmenterait le risque de nouveaux `ArrayMemoryError` ou 0xC0000006. **Proposition (non exécutée)** : copier les 28 .npy sur un **support externe distinct** (clé ou disque USB d'au moins 4 Go, sur un autre port que le boîtier, ou stockage cloud), puis vérifier chaque SHA-256 contre `manifeste_28_npy_20261207.csv`. Ne copier sur C: qu'en dernier recours, avec l'accord explicite de l'utilisateur, après avoir libéré de l'espace, et en supprimant la copie dès qu'une sauvegarde externe existe.
- **Les 14 patients terminés n'existent donc aujourd'hui qu'en un seul exemplaire, sur F:.**

## 8. État de C268 (relevé sans modification)

| Fichier | Taille (os.stat) | mtime = ctime (UTC) | Attributs | Contenu |
|---|---|---|---|---|
| `y\dose25\C268.npy.part` | 128 | 2026-12-07T06:59:22.4303143Z | Archive (0x20) | NPY v1.0, shape (370,256,256), `<f4`, C-order, offset 128, **0 octet de données** ; SHA-256 69FB8E95…CEE293 |
| `y\dose10\C268.npy.part` | 128 | 2026-12-07T06:59:22.4303143Z | Archive | identique (même SHA-256) |
| `verrous\C268.lock` | 6 | 2026-12-07T06:59:22.4135877Z | Archive | `6520\r\n` ; PID 6520 : **absent** |

Taille attendue d'un volume complet : 370 × 262144 + 128 = 96 993 408 octets. Les deux `.part` ne contiennent que l'en-tête. L'extension du fichier et les coupes écrites via memmap ont été perdues : Ntfs 50 à 08:07:09–10, écriture différée échouée sur ces deux fichiers. **C268 est incomplet et invalide. Il devra être recalculé intégralement (N=370) lors de la reprise.** Rien n'a été supprimé.

## 9. Comportement du code face au verrou et aux .part

Lecture seule de `medrestore\generer_paires_parallele.py` :

- **Verrou** (`prendre_verrou`, `_verrou_perime`, `_pid_vivant`) : création atomique `O_CREAT|O_EXCL`. Si `C268.lock` existe, le code lit le PID (6520). Si `OpenProcess` échoue, ou si le processus n'a pas le code STILL_ACTIVE (259), le verrou est jugé périmé et **supprimé automatiquement** (`chemin.unlink()`), puis recréé avec le nouveau PID. Si un processus vivant a entre-temps reçu le PID 6520, le code s'arrête : `STOP verrou déjà tenu, aucune écriture : C268`.
- **.part** (`calculer_un_patient`) : C268 n'est pas dans `HUIT`, et ses volumes finaux n'existent pas. Le code journalise `PART_NON_FINI ... recalcul integral`, puis, avant d'écrire, `PART_ORPHELIN_SUPPRIME` et **supprime automatiquement** chaque `.part` (`part.unlink()`). Il recrée ensuite des memmaps neufs (370,256,256) et calcule toutes les coupes depuis l'index 0. À la fin, `os.replace(.part → .npy)` puis `volume_y_valide`. En cas d'exception, les `.part` non finis sont supprimés.
- Conséquence : **relancer le script revient à accepter la suppression du verrou orphelin et des deux `.part` de C268.** Cela ne doit se faire qu'avec l'accord explicite de l'utilisateur (voir 11 c).
- Patients protégés `HUIT` = C002, C027, C098, C115, C180, C219, C224, C267 : jamais recalculés. Si un de leurs volumes ne passe pas `volume_y_valide`, le worker s'arrête sans écrire. Les 6 autres terminés (C030, C050, C160, C182, C238, C266) sont ignorés s'ils sont valides, mais **seraient recalculés et écrasés** s'ils devenaient invalides.
- `--exclure C158` : accepté (C158 n'est pas protégé et n'a pas de volumes finaux), marqué `EXCLU_EN_ATTENTE`. Les autres contrôles sont inchangés : 99 patients, 32 073 coupes, splits, seuil de 10 Go sur F:, refus si un autre `generer_paires*.py` tourne.
- `--workers` ne peut valoir que 1 ou 2. Le script ne contrôle pas lui-même la RAM libre.

## 10. RAM actuelle (vers 09:00 UTC)

- RAM physique 15,65 Go, **libre ≈ 2,06–2,18 Go**.
- Engagement **32,3 Go / 37,7 Go (85 %)** ; fichier d'échange `C:\pagefile.sys` alloué 19 930 Mo, utilisé 2 152 Mo.
- Gros consommateurs (mémoire privée) : **chrome** (41 processus, ≈ 6,9 Go), **oracle** (≈ 5,0 Go), **node** (13 processus, ≈ 2,8 Go, Cursor), **u629780** (≈ 2,4 Go, processus non identifié), **Cursor** (≈ 1,6 Go), explorer (0,75 Go), mysqld (0,6 Go), python / Jupyter (0,57 Go, noyaux anaconda ouverts), WINWORD (0,5 Go), sqlservr (0,45 Go).
- Aucun processus `generer_paires*.py` en cours.
- Avec le seuil de 2,5 Go par worker supplémentaire, **un second worker n'est pas justifié aujourd'hui** (2,1 Go libres). Même un seul worker serait sous tension.

## 11. Recommandations (NON exécutées)

**(a) Ordre des opérations sur F:**
1. Sauvegarder d'abord les 28 .npy sur un support externe distinct, avec vérification SHA-256 contre `manifeste_28_npy_20261207.csv`. Les petits fichiers sont déjà sur C:.
2. Ensuite seulement, en administrateur : `chkdsk F: /scan` (analyse en ligne, sans démontage ni réparation). **Présenter les résultats à l'utilisateur avant toute décision** sur `chkdsk F: /f` (qui démonte le volume et peut déplacer des fichiers orphelins dans `found.000`) ou `/spotfix`. Ne pas lancer `/r` sur un lien instable.
3. Si possible, faire ces opérations sur un lien stabilisé (point b), secteur branché, capot ouvert.

**(b) Stabilisation matérielle :**
- Brancher le boîtier **directement** sur un port de la machine, sans hub ni adaptateur, avec un **câble court de bonne qualité** (USB-C 10 Gb/s certifié). Essayer un autre port et un autre câble, puis vérifier dans le Gestionnaire de périphériques que le disque redevient « UAS (USB Attached SCSI) » sur un port SuperSpeed et non USBSTOR sur HS04. Le débit doit nettement dépasser 40 Mo/s.
- En administrateur, avec accord explicite :
  - désactiver la suspension sélective USB : `powercfg /setacvalueindex SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0`, idem `/setdcvalueindex`, puis `powercfg /setactive SCHEME_CURRENT` ;
  - mettre le LPM USB3 sur Off (`d4e98f31-…` = 0) ;
  - mettre `DISKIDLE` à 0 ;
  - **mettre l'action du capot sur « Ne rien faire »** : `powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0` et `/setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0`, puis `/setactive` ;
  - décocher « Autoriser l'ordinateur à éteindre ce périphérique » pour le boîtier et les hubs racine.
- **Rester sur secteur** pendant toute génération (une veille sur batterie a déclenché l'incident) ; vérifier la tenue du chargeur, deux pertes d'environ 30 s ce matin.
- Surveiller la température du SSD (boîtier ventilé, pas sous un capot fermé) ; installer smartmontools pour lire SMART (§ 2.3).
- Si les départs ou les erreurs disk 11/51/153 persistent après tout cela : **remplacer le boîtier** (pont différent, par exemple ASMedia ASM2362 ou JMS583 alimenté), puis tester le SSD dans un autre boîtier. Si SMART montre des erreurs de média ou une usure élevée, **remplacer le SSD**. Une mise à jour du firmware RTL9210B est une option à étudier, non faite ici et non recommandée sans sauvegarde externe.

**(c) Plan de reprise ultérieure (après a et b, avec accord explicite) :**
- Préserver les 14 patients terminés : manifeste SHA-256 de référence, et revérification SHA-256 avant et après reprise.
- Reprendre les **84 patients restants** : 99 − 14 − C158, C268 inclus.
- **C158** en exclusion temporaire via `--exclure C158`, contrôles inchangés.
- **C268 recalculé depuis le début.** Le code supprimera automatiquement `verrous\C268.lock` (PID 6520 mort) et les deux `C268.npy.part` de 128 octets. **Cette suppression demande l'accord explicite préalable de l'utilisateur.** Alternative, sur décision de l'utilisateur : archiver ces trois fichiers hors de `paires\` avant la relance (des copies existent déjà dans la sauvegarde C:).
- **Workers** : `--workers 1` tant que la RAM libre est sous 2,5 Go + marge ; `--workers 2` seulement si la RAM libre dépasse 5 Go (environ 2,5 Go pour le worker supplémentaire, plus le premier) **et** si l'engagement reste sous environ 75 %. Fermer d'abord Chrome, Oracle, MySQL, SQL Server, les noyaux Jupyter inutiles et le processus u629780 s'il n'est pas nécessaire. Garder C: au-dessus de quelques Go libres pour le fichier d'échange.
- F: : 48 Go libres, environ 14,5 Go encore à écrire, donc au-dessus du seuil de 10 Go.
- Commande indicative, **à ne lancer qu'après accord** : `python F:\MedRestore_Gen\medrestore\generer_paires_parallele.py --workers 1 --je-confirme-le-parallele --exclure C158`, secteur branché, capot ouvert, LIDACTION = 0.

## 12. Fichiers créés par ce diagnostic (aucun fichier existant modifié)

- Sur F: (nouveaux fichiers) :
  - `outputs\partie_b\paires\rapports\diagnostic_stockage_F_20261207.md` (ce rapport) ;
  - `outputs\partie_b\paires\rapports\manifeste_28_npy_20261207.csv` ;
  - `outputs\partie_b\paires\rapports\etat_C268_20261207.json` ;
  - `F:\MedRestore_Gen\temp\events_system_7j.csv` et `F:\MedRestore_Gen\temp\usb_rtl9210_arrivees_departs_7j.csv`.
- Sur C: : `C:\MedRestore_Backup_20261207\` (sauvegarde, outils, manifestes, copie de ce rapport).
