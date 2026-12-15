# Rapport de validation des fichiers — Partie B

Produit automatiquement par `construire_livrables.py` le **2026-12-07T11:51:30Z** (UTC). Lecture seule. Génération en cours tant que le bilan l'indique : ce rapport ne déclare pas la cohorte complète.

## 1. Contrôle rapide des en-têtes (tous les `.npy` finaux présents)

Pour chaque `y\dose25\<patient>.npy` et `y\dose10\<patient>.npy` (jamais les `.part`) : magic NPY, shape `(N, 256, 256)` avec N = `coupes_enregistrees` de la méta Partie A, dtype `<f4`, ordre C, offset 128, taille = N·262 144 + 128 octets. Les pixels ne sont pas lus dans ce mode. La colonne « manifeste » compare taille et mtime au manifeste SHA-256 du 2026-12-07.

Résultat : **32 / 32 en-têtes OK**.

| Patient | Dose | Statut | Shape | dtype | Offset | Taille | Taille attendue | Contrôle | Manifeste | mtime UTC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C219 | dose25 | terminé | 344x256x256 | <f4 | 128 | 90177664 | 90177664 | OK | identique (taille+mtime) | 2026-12-06T12:28:15.8262085Z |
| C219 | dose10 | terminé | 344x256x256 | <f4 | 128 | 90177664 | 90177664 | OK | identique (taille+mtime) | 2026-12-06T12:28:15.8302069Z |
| C180 | dose25 | terminé | 347x256x256 | <f4 | 128 | 90964096 | 90964096 | OK | identique (taille+mtime) | 2026-12-06T15:40:02.1353319Z |
| C180 | dose10 | terminé | 347x256x256 | <f4 | 128 | 90964096 | 90964096 | OK | identique (taille+mtime) | 2026-12-06T15:40:02.1393320Z |
| C267 | dose25 | terminé | 333x256x256 | <f4 | 128 | 87294080 | 87294080 | OK | identique (taille+mtime) | 2026-12-06T16:06:50.2057960Z |
| C267 | dose10 | terminé | 333x256x256 | <f4 | 128 | 87294080 | 87294080 | OK | identique (taille+mtime) | 2026-12-06T16:06:50.2087965Z |
| C027 | dose25 | terminé | 298x256x256 | <f4 | 128 | 78119040 | 78119040 | OK | identique (taille+mtime) | 2026-12-06T16:33:58.2232872Z |
| C027 | dose10 | terminé | 298x256x256 | <f4 | 128 | 78119040 | 78119040 | OK | identique (taille+mtime) | 2026-12-06T16:33:58.2232872Z |
| C115 | dose25 | terminé | 287x256x256 | <f4 | 128 | 75235456 | 75235456 | OK | identique (taille+mtime) | 2026-12-06T17:18:27.6158973Z |
| C115 | dose10 | terminé | 287x256x256 | <f4 | 128 | 75235456 | 75235456 | OK | identique (taille+mtime) | 2026-12-06T17:18:27.6287576Z |
| C098 | dose25 | terminé | 299x256x256 | <f4 | 128 | 78381184 | 78381184 | OK | identique (taille+mtime) | 2026-12-06T17:41:08.9899129Z |
| C098 | dose10 | terminé | 299x256x256 | <f4 | 128 | 78381184 | 78381184 | OK | identique (taille+mtime) | 2026-12-06T17:41:08.9899129Z |
| C002 | dose25 | terminé | 280x256x256 | <f4 | 128 | 73400448 | 73400448 | OK | identique (taille+mtime) | 2026-12-06T18:03:24.6711975Z |
| C002 | dose10 | terminé | 280x256x256 | <f4 | 128 | 73400448 | 73400448 | OK | identique (taille+mtime) | 2026-12-06T18:03:24.6711975Z |
| C224 | dose25 | terminé | 332x256x256 | <f4 | 128 | 87031936 | 87031936 | OK | identique (taille+mtime) | 2026-12-06T18:57:10.9724770Z |
| C224 | dose10 | terminé | 332x256x256 | <f4 | 128 | 87031936 | 87031936 | OK | identique (taille+mtime) | 2026-12-06T18:57:10.9759624Z |
| C050 | dose25 | terminé | 394x256x256 | <f4 | 128 | 103284864 | 103284864 | OK | identique (taille+mtime) | 2026-12-06T20:31:30.9250472Z |
| C050 | dose10 | terminé | 394x256x256 | <f4 | 128 | 103284864 | 103284864 | OK | identique (taille+mtime) | 2026-12-06T20:31:30.9250472Z |
| C182 | dose25 | terminé | 274x256x256 | <f4 | 128 | 71827584 | 71827584 | OK | identique (taille+mtime) | 2026-12-06T20:31:29.9069185Z |
| C182 | dose10 | terminé | 274x256x256 | <f4 | 128 | 71827584 | 71827584 | OK | identique (taille+mtime) | 2026-12-06T20:31:29.9069185Z |
| C238 | dose25 | terminé | 229x256x256 | <f4 | 128 | 60031104 | 60031104 | OK | identique (taille+mtime) | 2026-12-06T20:52:09.9456377Z |
| C238 | dose10 | terminé | 229x256x256 | <f4 | 128 | 60031104 | 60031104 | OK | identique (taille+mtime) | 2026-12-06T20:52:09.9456377Z |
| C030 | dose25 | terminé | 303x256x256 | <f4 | 128 | 79429760 | 79429760 | OK | identique (taille+mtime) | 2026-12-06T21:01:03.2687301Z |
| C030 | dose10 | terminé | 303x256x256 | <f4 | 128 | 79429760 | 79429760 | OK | identique (taille+mtime) | 2026-12-06T21:01:03.2687301Z |
| C160 | dose25 | terminé | 315x256x256 | <f4 | 128 | 82575488 | 82575488 | OK | identique (taille+mtime) | 2026-12-06T21:09:24.9066226Z |
| C160 | dose10 | terminé | 315x256x256 | <f4 | 128 | 82575488 | 82575488 | OK | identique (taille+mtime) | 2026-12-06T21:09:24.9116283Z |
| C266 | dose25 | terminé | 331x256x256 | <f4 | 128 | 86769792 | 86769792 | OK | identique (taille+mtime) | 2026-12-06T21:23:46.9360743Z |
| C266 | dose10 | terminé | 331x256x256 | <f4 | 128 | 86769792 | 86769792 | OK | identique (taille+mtime) | 2026-12-06T21:23:46.9360743Z |
| C268 | dose25 | terminé | 370x256x256 | <f4 | 128 | 96993408 | 96993408 | OK | hors manifeste | 2026-12-07T10:44:20.0723734Z |
| C268 | dose10 | terminé | 370x256x256 | <f4 | 128 | 96993408 | 96993408 | OK | hors manifeste | 2026-12-07T10:44:20.0879994Z |
| C155 | dose25 | terminé | 274x256x256 | <f4 | 128 | 71827584 | 71827584 | OK | hors manifeste | 2026-12-07T11:13:42.1610145Z |
| C155 | dose10 | terminé | 274x256x256 | <f4 | 128 | 71827584 | 71827584 | OK | hors manifeste | 2026-12-07T11:13:42.1610145Z |

Fichiers `.part` présents (non finaux, ignorés pour les comptes) :

| Patient | Dose | Octets | Statut patient |
| --- | --- | --- | --- |
| C130 | dose25 | 128 | en attente |
| C130 | dose10 | 128 | en attente |

## 2. Vérification complète déjà faite : manifeste SHA-256 du 2026-12-07

Source : `F:\MedRestore_Gen\outputs\partie_b\paires\rapports\manifeste_28_npy_20261207.csv` (recopié, non recalculé). Lecture intégrale des fichiers à l'époque (octets_lus = taille). **28 / 28 OK** dans le manifeste. La dernière colonne indique si taille et mtime actuels sont identiques au manifeste.

| Patient | Dose | Shape | dtype | Taille | min | max | NaN | Inf | Hors [0,1] | Octets lus | SHA-256 | Statut | Inchangé |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C002 | dose10 | 280x256x256 | <f4 | 73400448 | 0.0 | 1.0 | 0 | 0 | 0 | 73400448 | `60075BDED702EDD7AD0945A13A97742482AC8545582EB57A9E36469A64B5A0B4` | OK | oui |
| C002 | dose25 | 280x256x256 | <f4 | 73400448 | 0.0 | 1.0 | 0 | 0 | 0 | 73400448 | `48F088A1D3D87D90A6136E1CB476BFBFFD34EB61A30BD9631E35F90F1D19D979` | OK | oui |
| C027 | dose10 | 298x256x256 | <f4 | 78119040 | 0.0 | 1.0 | 0 | 0 | 0 | 78119040 | `B31F7D0DFC72E6B176389E8155B2E081F85DFDE511B419445F3FE12430811E2A` | OK | oui |
| C027 | dose25 | 298x256x256 | <f4 | 78119040 | 0.0 | 1.0 | 0 | 0 | 0 | 78119040 | `9DE4118CFCA2140BF080280BE692150A36962D4CC45C0EAB868049388B482D50` | OK | oui |
| C030 | dose10 | 303x256x256 | <f4 | 79429760 | 0.0 | 1.0 | 0 | 0 | 0 | 79429760 | `3DA16CABC979A301E5D05918B27803F4DBAD79FF8C1194E608E65AA90F2BB7A9` | OK | oui |
| C030 | dose25 | 303x256x256 | <f4 | 79429760 | 0.0 | 1.0 | 0 | 0 | 0 | 79429760 | `97501CAE54DC24B18B0709684D8C0A10298867AFD3B228B194A266E1AC87BCEF` | OK | oui |
| C050 | dose10 | 394x256x256 | <f4 | 103284864 | 0.0 | 1.0 | 0 | 0 | 0 | 103284864 | `BC0F12C124BA1ABC9DE181D04298D8674B684267CFF209DF60683F785414A0B7` | OK | oui |
| C050 | dose25 | 394x256x256 | <f4 | 103284864 | 0.0 | 1.0 | 0 | 0 | 0 | 103284864 | `39C9859E988771F887E7362D17BA77905A45DD6E862E4B9304F58A87FBF18D98` | OK | oui |
| C098 | dose10 | 299x256x256 | <f4 | 78381184 | 0.0 | 1.0 | 0 | 0 | 0 | 78381184 | `8C3B0D1B5B2BB5F449B040E522C7D3169DC3381B21135E284B9B1B7E305881F7` | OK | oui |
| C098 | dose25 | 299x256x256 | <f4 | 78381184 | 0.0 | 1.0 | 0 | 0 | 0 | 78381184 | `8E8818C252ED4CF9788153F79B562AF33AE601CC82367DF7C5D9458DCF0E19EB` | OK | oui |
| C115 | dose10 | 287x256x256 | <f4 | 75235456 | 0.0 | 1.0 | 0 | 0 | 0 | 75235456 | `11BA959F40CB70B4A2A8530191C351776B4C7C0D44CCB49A34A4081818A81A76` | OK | oui |
| C115 | dose25 | 287x256x256 | <f4 | 75235456 | 0.0 | 1.0 | 0 | 0 | 0 | 75235456 | `9070D81F5FF7390312DA8FFFB051C117D8273148556AAAE969D86EDE4C8CEB1A` | OK | oui |
| C160 | dose10 | 315x256x256 | <f4 | 82575488 | 0.0 | 1.0 | 0 | 0 | 0 | 82575488 | `C99F78354634EDE818E3427C83098C38BE351C074F3BB19CC40074FC5E7BC2D3` | OK | oui |
| C160 | dose25 | 315x256x256 | <f4 | 82575488 | 0.0 | 1.0 | 0 | 0 | 0 | 82575488 | `0F283F56564F2C2B90B45B4B614948729842364B3C1B496E470CF74EC25E4682` | OK | oui |
| C180 | dose10 | 347x256x256 | <f4 | 90964096 | 0.0 | 1.0 | 0 | 0 | 0 | 90964096 | `041B7DA551FAB4E66394DB5011BABC438CCBB25963D5D1AFF3062AC1D818FA81` | OK | oui |
| C180 | dose25 | 347x256x256 | <f4 | 90964096 | 0.0 | 1.0 | 0 | 0 | 0 | 90964096 | `7005AE844F50753CE8CE99B3C9327439BB75853558BB02FF196ABB8321F269AE` | OK | oui |
| C182 | dose10 | 274x256x256 | <f4 | 71827584 | 0.0 | 1.0 | 0 | 0 | 0 | 71827584 | `452B9B43A806D78F74BD94BA3DCB8C6851E4AB61C3C0E2E7B67A6D34358E4CB7` | OK | oui |
| C182 | dose25 | 274x256x256 | <f4 | 71827584 | 0.0 | 1.0 | 0 | 0 | 0 | 71827584 | `34ECEE1F0DFA44CF4051585A70051BEB6A66E20D7D697BCAB8D51E99BCDF21CA` | OK | oui |
| C219 | dose10 | 344x256x256 | <f4 | 90177664 | 0.0 | 1.0 | 0 | 0 | 0 | 90177664 | `074F95B522D8704830508AF2C51591354D694C4EBCCE3CB41C29B855225975B2` | OK | oui |
| C219 | dose25 | 344x256x256 | <f4 | 90177664 | 0.0 | 1.0 | 0 | 0 | 0 | 90177664 | `739A7F6DDC84F05D597F0C5A7DA4EB5583C312370AE9B4D50E5250FC7D21BCA5` | OK | oui |
| C224 | dose10 | 332x256x256 | <f4 | 87031936 | 0.0 | 1.0 | 0 | 0 | 0 | 87031936 | `FBA0313C5A115CAFE457F38288DC914D09F9CAC23D566E9D60A9585794AFE9F5` | OK | oui |
| C224 | dose25 | 332x256x256 | <f4 | 87031936 | 0.0 | 1.0 | 0 | 0 | 0 | 87031936 | `D9A0E75BC499D0E1B47DE95535FF3B3E646575BDDC7AA5EF7210CDA36BBD0626` | OK | oui |
| C238 | dose10 | 229x256x256 | <f4 | 60031104 | 0.0 | 1.0 | 0 | 0 | 0 | 60031104 | `265CCF8C1DBCE220286CF4B11F6804DD100191F584EB59DA12D523B8CADB55D0` | OK | oui |
| C238 | dose25 | 229x256x256 | <f4 | 60031104 | 0.0 | 1.0 | 0 | 0 | 0 | 60031104 | `29E270E80F64FA89D0FFB0825FF3D8E11790CFF9E028DDD5595BAB75B567D091` | OK | oui |
| C266 | dose10 | 331x256x256 | <f4 | 86769792 | 0.0 | 1.0 | 0 | 0 | 0 | 86769792 | `7F8382CD49346B7D2E35536F8A6337533ED0428BD43DE6DCA313338B621FFB47` | OK | oui |
| C266 | dose25 | 331x256x256 | <f4 | 86769792 | 0.0 | 1.0 | 0 | 0 | 0 | 86769792 | `CBA05D98ADA5A62574FD3FD71B0BA8246785CED6860FB65C26DA989228F5A885` | OK | oui |
| C267 | dose10 | 333x256x256 | <f4 | 87294080 | 0.0 | 1.0 | 0 | 0 | 0 | 87294080 | `609C32F5F649E34CCAB65DC151A05939C07B35DE430B37F24DE12CF260204FD3` | OK | oui |
| C267 | dose25 | 333x256x256 | <f4 | 87294080 | 0.0 | 1.0 | 0 | 0 | 0 | 87294080 | `5D6D871506C39547565F82A043E419765E78FE706BF8F80403298D53C1FFE5DE` | OK | oui |

À l'écriture, le générateur contrôle déjà chaque volume (`volume_y_valide` dans `generer_paires.py` : taille, shape, dtype, puis pixels finis dans [0, 1] par blocs de 32 coupes). Les fichiers hors manifeste n'ont pas encore de SHA-256 de référence.

## 3. Vérification intégrale finale (`--complet`)

**Non exécutée.** La vérification intégrale (lecture complète de chaque `.npy` final par blocs de 16 coupes : SHA-256, NaN, Inf, valeurs hors [0, 1], min, max) se lance à la fin de la génération avec :

```powershell
$env:TEMP='F:\MedRestore_Gen\temp'; $env:TMP=$env:TEMP; $env:TMPDIR=$env:TEMP; $env:MPLCONFIGDIR=$env:TEMP
& 'C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe' F:\MedRestore_Gen\outputs\partie_b\livrables\construire_livrables.py --complet
```

Elle relit environ 2 × 8,3 Go sur F: : ne pas la lancer pendant la génération.
