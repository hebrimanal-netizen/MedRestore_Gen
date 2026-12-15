# Diagnostic VirtualBox (lecture seule)

Date du relevé : 2026-12-06.  
Périmètre mesuré : `C:\Users\info\VirtualBox VMs`.  
Registre lu : `C:\Users\info\.VirtualBox\VirtualBox.xml` (4 869 octets, VirtualBox 7.2.2 r170484).  
Tailles : métadonnées de fichiers uniquement (`Length`). Aucun octet interne de `.vdi` n’a été lu. Aucun fichier n’a été écrit sur `C:`.

Processus : aucun processus dont le nom commence par `VBox` ou `VirtualBox` n’était en cours. Aucun processus n’a été arrêté.

Dossier par défaut des machines (`SystemProperties`) : `C:\Users\info\VirtualBox VMs`.

## 1. Liste des VM

Deux dossiers de machines sont présents sous `C:\Users\info\VirtualBox VMs`.

| Dossier sur C: | Nom dans le `.vbox` | UUID du `.vbox` | Enregistrée dans `VirtualBox.xml` |
| --- | --- | --- | --- |
| `CentOS_7.9.2009_VBG_LinuxVMImages.COM` | CentOS_7.9.2009_VBG_LinuxVMImages.COM | `{f311ebca-8c32-41c0-929a-c9a51064d8a4}` | Oui. Chemin enregistré : `C:\Users\info\VirtualBox VMs\CentOS_7.9.2009_VBG_LinuxVMImages.COM\CentOS_7.9.2009_VBG_LinuxVMImages.COM.vbox` |
| `cloudera-quickstart-vm-5.12.0-0-virtualbox` | cloudera-quickstart-vm-5.12.0-0-virtualbox | `{ca8a8aec-fe50-43cd-94ff-ea90405bf77c}` | Non. Cet UUID est absent du registre. |

Le registre `MachineRegistry` contient quatre entrées. Deux ne correspondent pas aux dossiers ci-dessus :

| UUID | Chemin enregistré | Présence du `.vbox` |
| --- | --- | --- |
| `{f311ebca-8c32-41c0-929a-c9a51064d8a4}` | `C:\Users\info\VirtualBox VMs\CentOS_7.9.2009_VBG_LinuxVMImages.COM\CentOS_7.9.2009_VBG_LinuxVMImages.COM.vbox` | Présent (5 747 octets) |
| `{f4cd4ffb-ca67-42c0-a2a4-4fe0f4b1f68f}` | `C:\Users\info\VirtualBox VMs\ubuntu client\ubuntu client.vbox` | Absent. Le dossier `ubuntu client` est absent. |
| `{5cf843bc-5115-49d4-9fb6-e6065606cb62}` | `C:\Users\info\VirtualBox VMs\ubuntu server\ubuntu server.vbox` | Absent. Le dossier `ubuntu server` est absent. |
| `{79c30bcc-1338-43bc-9840-9025a8ac0960}` | `F:\MANAL\cloudera-quickstart-vm-5.12.0-0-virtualbox\cloudera-quickstart-vm-5.12.0-0-virtualbox.vbox` | Présent (9 871 octets). Machine distincte de la copie sur `C:` (UUID et disque différents). |

`GUI/LastItemSelected` pointe vers `{79c30bcc-1338-43bc-9840-9025a8ac0960}` (la machine Cloudera de `F:\MANAL`).

### État lu dans les `.vbox` (dossiers de `C:`)

Aucun des deux `.vbox` ne contient d’attribut `state` ni d’élément `SavedState`. Aucun fichier `.sav` n’est présent. Le dossier `Snapshots` déclaré (`snapshotFolder="Snapshots"`) n’existe pas sur le disque. Aucun élément `<Snapshot>`.

**CentOS_7.9.2009_VBG_LinuxVMImages.COM**

- OSType : `RedHat_64`
- `lastStateChange` : `2025-11-20T07:36:50Z`
- `GUI/LastCloseAction` : `PowerOff` (identique dans le `.vbox-prev`, dont `lastStateChange` est `2025-11-19T11:41:13Z`)
- Pas d’attribut `aborted`
- Lecture : machine éteinte (PowerOff), pas en état saved

**cloudera-quickstart-vm-5.12.0-0-virtualbox (copie de `C:`)**

- OSType : `RedHat_64`
- `lastStateChange` : `2026-03-25T09:24:24Z`
- `GUI/LastCloseAction` : `PowerOff`
- Attribut `aborted="true"` sur le `.vbox` courant. Le `.vbox-prev` (même horodatage) n’a pas cet attribut.
- Lecture : dernière session interrompue (aborted), pas en état saved

## 2. Taille de chacune

| Dossier | Fichiers | Taille totale (octets) |
| --- | ---: | ---: |
| `C:\Users\info\VirtualBox VMs\CentOS_7.9.2009_VBG_LinuxVMImages.COM` | 7 | 5 961 327 503 |
| `C:\Users\info\VirtualBox VMs\cloudera-quickstart-vm-5.12.0-0-virtualbox` | 8 | 9 879 357 764 |
| **Total des deux dossiers** | **15** | **15 840 685 267** |

## 3. Fichiers associés

### CentOS_7.9.2009_VBG_LinuxVMImages.COM

| Catégorie | Fichier | Octets | Dernière écriture |
| --- | --- | ---: | --- |
| `.vdi` | `CentOS_7.9.2009_VBG_LinuxVMImages.COM-disk001.vdi` | 5 960 105 984 | 2025-11-20 07:36:39 |
| `.vbox` | `CentOS_7.9.2009_VBG_LinuxVMImages.COM.vbox` | 5 747 | 2025-11-20 07:36:50 |
| `.vbox-prev` | `CentOS_7.9.2009_VBG_LinuxVMImages.COM.vbox-prev` | 6 302 | 2025-11-19 11:42:01 |
| snapshots | dossier `Snapshots` absent, aucun fichier | 0 | — |
| logs | `Logs\VBox.log` | 229 515 | 2025-11-20 07:36:52 |
| logs | `Logs\VBox.log.1` | 228 417 | 2025-11-19 08:23:52 |
| logs | `Logs\VBox.log.2` | 234 088 | 2025-11-12 20:55:20 |
| logs | `Logs\VBoxHardening.log` | 517 450 | 2025-11-20 07:36:52 |
| autres | aucun | 0 | — |

Sous-totaux CentOS : disque 5 960 105 984 ; `.vbox` 5 747 ; `.vbox-prev` 6 302 ; logs 1 209 470 ; snapshots 0 ; autres 0.

Dépendances lues dans le `.vbox` :

- Un disque attaché, type `Normal` (pas un disque différentiel) : UUID `{4b3188da-2bf3-4dca-b771-742a6ef44d54}`, fichier `CentOS_7.9.2009_VBG_LinuxVMImages.COM-disk001.vdi`, contrôleur SATA port 0.
- Lecteur DVD IDE port 1, sans image.
- Aucun instantané, aucun clone lié, aucun dossier partagé, aucune autre machine référencée.
- Réseau : carte 0 pontée sur `Intel(R) Wi-Fi 6E AX211 160MHz`. RAM 2 048 Mo. Ceci est de la configuration, pas un fichier supplémentaire.

### cloudera-quickstart-vm-5.12.0-0-virtualbox (copie de `C:`)

| Catégorie | Fichier | Octets | Dernière écriture |
| --- | --- | ---: | --- |
| `.vdi` | `cloudera-quickstart-vm-5.12.0-0-virtualbox-disk1.vdi` | 9 878 634 496 | 2026-03-11 12:06:38 |
| `.vbox` | `cloudera-quickstart-vm-5.12.0-0-virtualbox.vbox` | 8 482 | 2026-03-25 09:24:24 |
| `.vbox-prev` | `cloudera-quickstart-vm-5.12.0-0-virtualbox.vbox-prev` | 8 467 | 2026-03-25 09:24:24 |
| snapshots | dossier `Snapshots` absent, aucun fichier | 0 | — |
| logs | `Logs\VBox.log` | 58 135 | 2026-03-25 09:24:24 |
| logs | `Logs\VBox.log.1` | 58 135 | 2026-03-18 09:40:07 |
| logs | `Logs\VBox.log.2` | 58 135 | 2026-03-17 12:43:57 |
| logs | `Logs\VBox.log.3` | 58 135 | 2026-03-17 12:43:23 |
| logs | `Logs\VBoxHardening.log` | 473 779 | 2026-03-25 09:24:24 |
| autres | aucun | 0 | — |

Sous-totaux copie Cloudera de `C:` : disque 9 878 634 496 ; `.vbox` 8 482 ; `.vbox-prev` 8 467 ; logs 706 319 ; snapshots 0 ; autres 0.

Dépendances lues dans le `.vbox` de `C:` :

- Un disque attaché, type `Normal` : UUID `{3fae5673-9596-45d8-8e6e-693b66b38c9f}`, fichier `cloudera-quickstart-vm-5.12.0-0-virtualbox-disk1.vdi`, contrôleur port 0.
- Lecteur DVD sans image.
- Aucun instantané, aucun clone lié, aucun dossier partagé.
- Cette copie n’est pas la machine enregistrée. La machine enregistrée du même nom est sur `F:\MANAL` (voir risques).

### Références du registre vers des fichiers déjà absents

`MediaRegistry` cite trois disques dont le dossier `ubuntu server` n’existe plus :

| UUID | Chemin enregistré |
| --- | --- |
| `{2cda0f27-a240-453c-aefd-bf5bab13187f}` | `C:/Users/info/VirtualBox VMs/ubuntu server/ubuntu server_2.vdi` |
| `{9cedb422-6c2f-448c-8c2e-e700d2b68345}` | `C:/Users/info/VirtualBox VMs/ubuntu server/ubuntu server_3.vdi` |
| `{03941d4d-a0a9-441f-ab67-9bc3447491ec}` | `C:/Users/info/VirtualBox VMs/ubuntu server/ubuntu server_4.vdi` |

`GUI/RecentFolderHD` et `GUI/RecentListHD` citent aussi `C:\Users\info\VirtualBox VMs\ubuntu server\` et les fichiers `ubuntu server_6.vdi`, `ubuntu server_5.vdi`, `ubuntu server-disk001.vdi`, `ubuntu server_2.vdi`, `ubuntu server_1.vdi`. Le dossier parent est absent, donc ces chemins ne sont pas sur le disque. Espace récupérable correspondant : 0 octet.

## 4. Risques

- Aucun processus VirtualBox n’était actif. Les deux dossiers de `C:` peuvent être lus sans verrou de processus observé. CentOS est éteinte. La copie Cloudera de `C:` porte `aborted="true"` : la dernière exécution de cette copie s’est terminée anormalement, et le processus n’est plus là.
- Supprimer le dossier CentOS détruit le seul disque de la machine enregistrée `{f311ebca-8c32-41c0-929a-c9a51064d8a4}`. L’entrée resterait dans `VirtualBox.xml` et pointerait vers un fichier manquant. Il n’y a pas d’instantané à part pour conserver un autre état.
- Supprimer le dossier Cloudera de `C:` détruit une copie non enregistrée (UUID `{ca8a8aec-fe50-43cd-94ff-ea90405bf77c}`, disque `{3fae5673-9596-45d8-8e6e-693b66b38c9f}`). Cela ne retire pas la machine enregistrée.
- La machine enregistrée du même nom est ailleurs et doit rester en place : `F:\MANAL\cloudera-quickstart-vm-5.12.0-0-virtualbox`. UUID `{79c30bcc-1338-43bc-9840-9025a8ac0960}`, disque `{d93ac0a3-71f1-4d4b-bf15-a8a8c3e5772b}`, `lastStateChange` `2026-05-19T20:02:41Z`, `GUI/LastCloseAction` `PowerOff`, pas d’attribut `aborted`, pas de `SavedState`. Taille mesurée du dossier : 16 126 310 689 octets (10 fichiers), dont `cloudera-quickstart-vm-5.12.0-0-virtualbox-disk1.vdi` 10 179 575 808 octets, un `.vmdk` de 5 945 778 176 octets et un `.ovf` de 14 457 octets dans un sous-dossier du même nom, plus logs. Cette arborescence est hors du calcul d’espace récupérable demandé.
- Cette machine de `F:` déclare un dossier partagé `TP_MapRed` vers `C:\Users\info\Downloads\TP_MapRed` (accessible en écriture, montage automatique). Ce chemin hôte n’est pas dans un dossier de VM. Le supprimer ne fait pas partie du gain d’espace des dossiers de VM.
- `ubuntu client` et `ubuntu server` sont encore dans le registre alors que leurs dossiers sont absents. Effacer les dossiers de VM présents ne libère rien pour ces deux entrées. Corriger le registre modifierait `VirtualBox.xml`, ce qui est hors de l’opération décrite ici.
- Les deux disques de `C:` sont de type `Normal`, sans parent. Aucune chaîne d’instantanés ni de clones liés entre eux.
- `C:` est presque plein. `dir` indiquait 127 496 192 octets libres lors du listage CentOS, puis 70 475 776 octets libres lors du listage Cloudera. Ce diagnostic n’a rien écrit sur `C:`.

## 5. Espace récupérable estimé en octets

Hypothèse : suppression uniquement des dossiers de VM sous `C:\Users\info\VirtualBox VMs`. L’installation `C:\Program Files\Oracle\VirtualBox` et le dossier `C:\Users\info\.VirtualBox` restent intacts.

| Élément | Octets | Inclus dans le récupérable |
| --- | ---: | --- |
| Dossier CentOS | 5 961 327 503 | Oui |
| Dossier Cloudera de `C:` | 9 879 357 764 | Oui |
| **Total récupérable** | **15 840 685 267** | |
| `C:\Program Files\Oracle\VirtualBox` (226 fichiers) | 337 523 191 | Non |
| `C:\Users\info\.VirtualBox` (24 fichiers à la racine) | 149 378 492 | Non |
| Machine enregistrée `F:\MANAL\cloudera-quickstart-vm-5.12.0-0-virtualbox` | 16 126 310 689 | Non |
| Dossiers `ubuntu client` et `ubuntu server` | 0 (déjà absents) | Non |

Les plus gros fichiers de `C:\Users\info\.VirtualBox`, conservés avec ce dossier : `VBoxSVC.log.4` 104 858 057 octets, `VBoxSVC.log.10` 20 617 081 octets, `VBoxSVC.log.3` 13 088 240 octets, `VBoxSVC.log.6` 10 559 225 octets, `VirtualBox.xml` 4 869 octets, `VirtualBox.xml-prev` 4 869 octets.

## 6. Recommandation précise des éléments supprimables, sans les supprimer

Après autorisation explicite, les seuls éléments dont la suppression libère l’espace calculé ci-dessus sont ces deux dossiers, chacun en entier (disque, `.vbox`, `.vbox-prev`, `Logs`) :

1. `C:\Users\info\VirtualBox VMs\cloudera-quickstart-vm-5.12.0-0-virtualbox` — 9 879 357 764 octets. Copie non enregistrée, UUID différent de la machine de `F:\MANAL`, aucun instantané. C’est le dossier le plus simple à retirer : la machine enregistrée et son disque restent sur `F:`.
2. `C:\Users\info\VirtualBox VMs\CentOS_7.9.2009_VBG_LinuxVMImages.COM` — 5 961 327 503 octets. Machine enregistrée, éteinte, sans instantané. À supprimer seulement si cette VM CentOS n’est plus utile. Le fichier `VirtualBox.xml` ne doit pas être modifié dans le même geste : l’entrée `{f311ebca-8c32-41c0-929a-c9a51064d8a4}` deviendrait orpheline.

Il n’y a pas de dossier `Snapshots` ni de fichier `.sav` à traiter à part.

À conserver :

- `C:\Program Files\Oracle\VirtualBox` et `C:\Program Files\Oracle\Inventory` (installation Oracle VM VirtualBox).
- `C:\Users\info\.VirtualBox`, en particulier `VirtualBox.xml` et `VirtualBox.xml-prev`.
- `F:\MANAL\cloudera-quickstart-vm-5.12.0-0-virtualbox` (machine enregistrée, disque, `.vmdk`, `.ovf`, logs).
- `C:\Users\info\Downloads\TP_MapRed` (dossier partagé de la machine de `F:`).

Aucune suppression, en attente d'autorisation.
