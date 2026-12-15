# Surveillance en lecture seule du PID 5804. N'arrete pas Python, n'ouvre pas les .npy/.part.
$ErrorActionPreference = 'Continue'
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$PidAttendu = 24128
$CreationAttendue = '2026-12-06 18:56:01'
$SeuilF = [int64]10000000000
$Racine = 'F:\MedRestore_Gen\outputs\partie_b\paires'
$LogGen = Join-Path $Racine 'logs\generation.log'
$EtatGen = Join-Path $Racine 'etat_generation.json'
$Dir25 = Join-Path $Racine 'y\dose25'
$Dir10 = Join-Path $Racine 'y\dose10'
$C219_25 = Join-Path $Dir25 'C219.npy'
$C219_10 = Join-Path $Dir10 'C219.npy'
$Bilan = Join-Path $Racine 'rapports\bilan_final_generation.md'
$Journal = Join-Path $Racine 'rapports\surveillance_pid5804.tsv'
$fr = [System.Globalization.CultureInfo]::GetCultureInfo('fr-FR')
$inv = [System.Globalization.CultureInfo]::InvariantCulture

function Write-Utf8([string]$Path, [string]$Text) {
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [System.IO.File]::WriteAllText($Path, $Text, $utf8)
}

function Add-Utf8Line([string]$Path, [string]$Line) {
    $utf8 = New-Object System.Text.UTF8Encoding $false
    $enc = $utf8.GetPreamble()
    if (-not (Test-Path -LiteralPath $Path)) {
        [System.IO.File]::WriteAllText($Path, '', $utf8)
    }
    [System.IO.File]::AppendAllText($Path, ($Line + "`n"), $utf8)
}

function Read-SharedText([string]$Path) {
    $fs = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
    try {
        $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8, $true)
        return $sr.ReadToEnd()
    } finally {
        if ($sr) { $sr.Dispose() } else { $fs.Dispose() }
    }
}

function Format-Entier([object]$Valeur) {
    if ($null -eq $Valeur -or $Valeur -eq '') { return '' }
    return ([int64]$Valeur).ToString('N0', $fr)
}

function Emit([string]$Message) {
    [Console]::Out.WriteLine($Message)
    [Console]::Out.Flush()
}

if (-not (Test-Path -LiteralPath $Journal)) {
    Add-Utf8Line $Journal 'utc	alive	cpu_s	ws_octets	npy25	npy10	part25	part10	c_free	f_free	log_octets	patient_encours	etat_patients	etat_coupes	etat_statut	c219_25_octets	c219_25_mtime	c219_10_octets	c219_10_mtime	last'
}

while ($true) {
    $mort = $false
    $complet = $false
    $erreurReleve = ''
    try {
        $utc = [DateTime]::UtcNow
        $utcTxt = $utc.ToString('yyyy-MM-ddTHH:mm:ss.fffZ', $inv)
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$PidAttendu" -ErrorAction SilentlyContinue
        $gp = Get-Process -Id $PidAttendu -ErrorAction SilentlyContinue
        $alive = $false
        $cpu = ''
        $ws = ''
        $cmd = ''
        $creation = ''
        $parent = ''
        if ($proc -and $gp) {
            $creation = $proc.CreationDate.ToString('yyyy-MM-dd HH:mm:ss', $inv)
            $cmd = [string]$proc.CommandLine
            $parent = [string]$proc.ParentProcessId
            $attendu = ($cmd -like '*generer_paires.py*') -and ($cmd -like '*--complet*') -and ($cmd -like '*--je-confirme-les-32073-coupes*')
            if ($creation -eq $CreationAttendue -and $attendu) {
                $alive = $true
                $cpu = $gp.CPU.ToString('0.######', $inv)
                $ws = $gp.WorkingSet64.ToString($inv)
            } else {
                $mort = $true
                $erreurReleve = "PID $PidAttendu present mais creation='$creation' ou commande differente."
            }
        } else {
            Start-Sleep -Seconds 5
            $proc2 = Get-CimInstance Win32_Process -Filter "ProcessId=$PidAttendu" -ErrorAction SilentlyContinue
            $gp2 = Get-Process -Id $PidAttendu -ErrorAction SilentlyContinue
            if ($proc2 -and $gp2) {
                $creation = $proc2.CreationDate.ToString('yyyy-MM-dd HH:mm:ss', $inv)
                $cmd = [string]$proc2.CommandLine
                $parent = [string]$proc2.ParentProcessId
                $attendu = ($cmd -like '*generer_paires.py*') -and ($cmd -like '*--complet*') -and ($cmd -like '*--je-confirme-les-32073-coupes*')
                if ($creation -eq $CreationAttendue -and $attendu) {
                    $alive = $true
                    $cpu = $gp2.CPU.ToString('0.######', $inv)
                    $ws = $gp2.WorkingSet64.ToString($inv)
                    $proc = $proc2
                    $gp = $gp2
                } else {
                    $mort = $true
                }
            } else {
                $mort = $true
            }
        }

        $disks = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:' OR DeviceID='F:'"
        $cFree = [int64](($disks | Where-Object { $_.DeviceID -eq 'C:' }).FreeSpace)
        $fFree = [int64](($disks | Where-Object { $_.DeviceID -eq 'F:' }).FreeSpace)
        $cSize = [int64](($disks | Where-Object { $_.DeviceID -eq 'C:' }).Size)
        $fSize = [int64](($disks | Where-Object { $_.DeviceID -eq 'F:' }).Size)

        $npy25 = @(Get-ChildItem -LiteralPath $Dir25 -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq '.npy' })
        $npy10 = @(Get-ChildItem -LiteralPath $Dir10 -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq '.npy' })
        $part25 = @(Get-ChildItem -LiteralPath $Dir25 -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like '*.npy.part' })
        $part10 = @(Get-ChildItem -LiteralPath $Dir10 -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like '*.npy.part' })
        $noms25 = @($npy25 | ForEach-Object { $_.BaseName } | Sort-Object)
        $noms10 = @($npy10 | ForEach-Object { $_.BaseName } | Sort-Object)
        $deux = @($noms25 | Where-Object { $noms10 -contains $_ })

        $i25 = Get-Item -LiteralPath $C219_25
        $i10 = Get-Item -LiteralPath $C219_10
        $m25 = $i25.LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ss.fffZ', $inv)
        $m10 = $i10.LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ss.fffZ', $inv)

        $logTexte = Read-SharedText $LogGen
        $logItem = Get-Item -LiteralPath $LogGen
        $logLignes = @($logTexte -split "`r?`n" | Where-Object { $_ -ne '' })
        $last = ''
        if ($logLignes.Count -gt 0) { $last = [string]$logLignes[-1] }
        $idxDeb = 0
        for ($i = 0; $i -lt $logLignes.Count; $i++) {
            if ($logLignes[$i] -like 'LANCEUR_DEBUT*') { $idxDeb = $i }
        }
        $run = @($logLignes[$idxDeb..($logLignes.Count - 1)])
        $runTexte = ($run -join "`n")

        $etatTexte = Read-SharedText $EtatGen
        $etat = $etatTexte | ConvertFrom-Json
        $etatItem = Get-Item -LiteralPath $EtatGen

        $parts = @($part25 + $part10)
        $patientEncours = ''
        if ($parts.Count -gt 0) {
            $patientEncours = (($parts | ForEach-Object { $_.Name -replace '\.npy\.part$','' } | Sort-Object -Unique) -join ',')
        }

        $sous10 = $fFree -lt $SeuilF
        $fichiersComplets = ($npy25.Count -eq 99 -and $npy10.Count -eq 99 -and $part25.Count -eq 0 -and $part10.Count -eq 0 -and $deux.Count -eq 99)
        if ($fichiersComplets) { $complet = $true }

        $lastSafe = ($last -replace "`t", ' ')
        $ligne = @(
            $utcTxt,
            $(if ($alive) { '1' } else { '0' }),
            $cpu,
            $ws,
            [string]$npy25.Count,
            [string]$npy10.Count,
            [string]$part25.Count,
            [string]$part10.Count,
            [string]$cFree,
            [string]$fFree,
            [string]$logItem.Length,
            $patientEncours,
            [string]$etat.patients_termines,
            [string]$etat.coupes_terminees,
            [string]$etat.statut,
            [string]$i25.Length,
            $m25,
            [string]$i10.Length,
            $m10,
            $lastSafe
        ) -join "`t"
        Add-Utf8Line $Journal $ligne

        $hist = @()
        if (Test-Path -LiteralPath $Journal) {
            $texteJournal = Read-SharedText $Journal
            $hist = @($texteJournal -split "`r?`n" | Where-Object { $_ -ne '' -and $_ -notlike 'utc*' })
        }
        $recent = @($hist | Select-Object -Last 8)

        $cpuDeltaTxt = ''
        $deltaCTxt = ''
        $deltaFTxt = ''
        if ($hist.Count -ge 2) {
            $prev = $hist[-2] -split "`t"
            if ($alive) {
                $curCpu = 0.0
                $prevCpu = 0.0
                $cpuOk = [double]::TryParse($cpu, [System.Globalization.NumberStyles]::Float, $inv, [ref]$curCpu)
                if (-not $cpuOk) { $cpuOk = [double]::TryParse(($cpu -replace ',', '.'), [System.Globalization.NumberStyles]::Float, $inv, [ref]$curCpu) }
                $prevOk = [double]::TryParse(($prev[2] -replace ',', '.'), [System.Globalization.NumberStyles]::Float, $inv, [ref]$prevCpu)
                if ($cpuOk -and $prevOk) {
                    $deltaCpu = $curCpu - $prevCpu
                    if ($deltaCpu -ge 0) { $cpuDeltaTxt = $deltaCpu.ToString('0.###', $fr) }
                    else { $cpuDeltaTxt = 'non comparable, le releve precedent suivait un autre PID' }
                }
            }
            $prevC = [int64]0
            $prevF = [int64]0
            if ([int64]::TryParse($prev[8], [ref]$prevC) -and [int64]::TryParse($prev[9], [ref]$prevF)) {
                $deltaCTxt = ($cFree - $prevC).ToString('N0', $fr)
                $deltaFTxt = ($fFree - $prevF).ToString('N0', $fr)
            }
        }

        $sb = New-Object System.Text.StringBuilder
        [void]$sb.AppendLine('# Bilan generation Partie B')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine(('Constat UTC : {0}' -f $utcTxt))
        [void]$sb.AppendLine('Generation : **EN COURS**')
        [void]$sb.AppendLine(('**Partie B non terminee** ({0}/99 patients avec deux npy finaux). Les controles de lecture (shape, dtype, min/max, NaN, Inf) ne sont pas faits : 99/99 n''est pas atteint.' -f $deux.Count))
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('Historique : le PID 5804 (commande identique, demarre 2026-12-06 15:39:51, parent cmd 12184) etait vivant jusqu''au releve 17:07:48 UTC, patient C115 en cours. Il a disparu avant 17:13:43 UTC, en meme temps que le cmd 12184, sans Traceback ni LANCEUR_FIN dans generation.log. Le journal Systeme Windows a 17:11:39-17:12:09 UTC indique un echec d''ecriture differee NTFS sur dose10\C115.npy.part, un volume F: a reparer, et une reinitialisation du peripherique USB (UASPStor). Cette surveillance n''a pas tue 5804. Une seule relance a ete faite a 17:17:57 UTC : PID 23224, meme commande, parent cmd 8640, via lancer_complet.cmd, journal en ajout. Au demarrage de cette relance, C219, C180, C267 et C027 ont ete journalises PATIENT_REPRISE, sans PATIENT_ECRITURE. Les mtime de C219 sont restes 2026-12-06T12:28:15.826Z et 2026-12-06T12:28:15.830Z. Les .part orphelins de C115 ont ete supprimes par ce processus, pas a la main. Aucun second processus en parallele. generer_paires.py, la Partie A, les splits, les sources, le pilote et le prototype n''ont pas ete modifies. Aucune migration. F: au moment de la relance : HealthStatus Warning, OperationalStatus Full Repair Needed, fsutil : volume non integre. La relance a quand meme ete faite une fois, comme demande apres un arret avec des patients valides.')
        [void]$sb.AppendLine('Second arret : le PID 23224 etait vivant au releve 2026-12-06T18:48:35.826Z (CPU 3968,547 s, C224 en cours, 7 npy finaux par dose) et absent au releve 2026-12-06T18:52:36.114Z. Le cmd parent 8640 etait absent. generation.log n''a ni Traceback ni LANCEUR_FIN pour cet arret ; derniere ligne PATIENT_ECRITURE C224. Journal Systeme Windows 2026-12-06T18:50:44Z : ecriture differee NTFS echouee sur dose10\C224.npy.part, erreurs de pagination sur \Device\Harddisk1\DR6, journal de transactions F: non vide. fsutil : volume non integre. HealthStatus Warning, OperationalStatus Full Repair Needed. Le processus n''a pas ete tue. Reprise unique de cet arret : 2026-12-06 18:56:01 UTC, PID 24128, parent cmd 8808, meme commande, journal en ajout. Cette reprise a journalise PATIENT_REPRISE pour C219, C180, C267, C027, C115, C098 et C002, sans PATIENT_ECRITURE pour ces patients. Mtime C219 inchanges : 90 177 664 octets, 2026-12-06T12:28:15.826Z et 2026-12-06T12:28:15.830Z. Les .part de C224 ont ete supprimes par PID 24128. Un seul python. Si ce PID s''arrete immediatement, aucune autre relance.')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('## Processus')
        [void]$sb.AppendLine('')
        if ($alive) {
            [void]$sb.AppendLine(('- PID {0} : vivant.' -f $PidAttendu))
            [void]$sb.AppendLine(('- Creation : {0} (attendue {1}).' -f $creation, $CreationAttendue))
            [void]$sb.AppendLine(('- Parent PID : {0}.' -f $parent))
            [void]$sb.AppendLine(('- Commande : `{0}`' -f $cmd))
            $cpuAff = $cpu
            if ($cpuAff -match '^[0-9]+(\.[0-9]+)?$') { $cpuAff = ([double]$cpu).ToString('0.###', $fr) }
            [void]$sb.AppendLine(('- CPU cumulee : {0} s. Memoire de travail : {1} octets.' -f $cpuAff, (Format-Entier $ws)))
            if ($cpuDeltaTxt -ne '') {
                [void]$sb.AppendLine(('- Ecart de CPU depuis le releve precedent du journal de surveillance : {0} s.' -f $cpuDeltaTxt))
            }
        } else {
            [void]$sb.AppendLine(('- PID {0} : **arrete** au moment de ce releve. Ce script ne relance pas Python.' -f $PidAttendu))
            if ($erreurReleve) { [void]$sb.AppendLine(('- Detail : {0}' -f $erreurReleve)) }
            [void]$sb.AppendLine('- Aucune relance n''a ete faite par le script de surveillance.')
        }
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('## Dernier releve')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine(('- UTC : {0}' -f $utcTxt))
        [void]$sb.AppendLine(('- Patients avec deux npy finaux : **{0}/99**.' -f $deux.Count))
        [void]$sb.AppendLine(('- Fichiers npy finaux : dose25 = {0}, dose10 = {1}.' -f $npy25.Count, $npy10.Count))
        [void]$sb.AppendLine(('- Fichiers .part : dose25 = {0}, dose10 = {1}.' -f $part25.Count, $part10.Count))
        if ($patientEncours) {
            [void]$sb.AppendLine(('- Patient en cours (noms des .part) : {0}.' -f $patientEncours))
            foreach ($pf in $parts) {
                [void]$sb.AppendLine(('  - `{0}` : {1} octets, mtime {2}.' -f $pf.Name, (Format-Entier $pf.Length), $pf.LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ss.fffZ', $inv)))
            }
        } else {
            [void]$sb.AppendLine('- Aucun .part au releve.')
        }
        [void]$sb.AppendLine(('- Dernier patient marque termine dans etat_generation.json : {0}.' -f $etat.dernier))
        [void]$sb.AppendLine(('- etat_generation.json : statut={0}, patients_termines={1}, coupes_terminees={2}, coupes_attendues={3}, fichiers_dose25={4}, fichiers_dose10={5}, generation_complete_cohorte={6}, utc={7}, mtime fichier={8}.' -f $etat.statut, $etat.patients_termines, $etat.coupes_terminees, $etat.coupes_attendues, $etat.fichiers_dose25, $etat.fichiers_dose10, $etat.generation_complete_cohorte, $etat.utc, $etatItem.LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ss.fffZ', $inv)))
        [void]$sb.AppendLine(('- Les coupes_terminees du fichier d''etat comptent les patients deja clos. Elles n''incluent pas les coupes du patient encore en .part.') )
        [void]$sb.AppendLine(('- Derniere ligne de generation.log ({0} octets, mtime {1}) :' -f (Format-Entier $logItem.Length), $logItem.LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ss.fffZ', $inv)))
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('```')
        [void]$sb.AppendLine($last)
        [void]$sb.AppendLine('```')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('## C219 non recalcule')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine(('- dose25\C219.npy : {0} octets, mtime {1}.' -f (Format-Entier $i25.Length), $m25))
        [void]$sb.AppendLine(('- dose10\C219.npy : {0} octets, mtime {1}.' -f (Format-Entier $i10.Length), $m10))
        $c219ok = ($i25.Length -eq 90177664 -and $i10.Length -eq 90177664 -and $m25.StartsWith('2026-12-06T12:28:15') -and $m10.StartsWith('2026-12-06T12:28:15'))
        if ($c219ok) {
            [void]$sb.AppendLine('- Taille et mtime identiques au volume deja valide (90 177 664 octets, 2026-12-06 12:28:15 UTC). C219 n''a pas ete recalcule par le processus en cours.')
        } else {
            [void]$sb.AppendLine('- **ANOMALIE** : taille ou mtime de C219 differente de 90 177 664 octets et 2026-12-06T12:28:15Z. Ce constat ne masque pas l''ecart.')
        }
        if ($runTexte -match 'PATIENT_REPRISE C219') {
            [void]$sb.AppendLine('- Le lancement courant (dernier LANCEUR_DEBUT) contient PATIENT_REPRISE C219 volumes valides, non recalcules.')
        } else {
            [void]$sb.AppendLine('- **ANOMALIE** : le lancement courant ne contient pas PATIENT_REPRISE C219.')
        }
        $ecritCourant = $false
        foreach ($rl in $run) {
            if ($rl -like 'PATIENT_ECRITURE C219*') { $ecritCourant = $true }
        }
        if ($ecritCourant) {
            [void]$sb.AppendLine('- **ANOMALIE** : le lancement courant contient PATIENT_ECRITURE C219.')
        } else {
            [void]$sb.AppendLine('- Le lancement courant ne contient pas PATIENT_ECRITURE C219.')
        }
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('## Espace disque')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine(('- C: taille {0} octets, libre **{1}** octets.' -f (Format-Entier $cSize), (Format-Entier $cFree)))
        [void]$sb.AppendLine(('- F: taille {0} octets, libre **{1}** octets.' -f (Format-Entier $fSize), (Format-Entier $fFree)))
        if ($sous10) {
            [void]$sb.AppendLine('- **F: est sous 10 000 000 000 octets.** Le processus n''a pas ete tue.')
        } else {
            [void]$sb.AppendLine(('- F: libre reste au-dessus de 10 000 000 000 octets (ecart : {0} octets).' -f (Format-Entier ($fFree - $SeuilF))))
        }
        if ($deltaCTxt -ne '') {
            [void]$sb.AppendLine(('- Ecart depuis le releve precedent : C: {0} octets, F: {1} octets.' -f $deltaCTxt, $deltaFTxt))
        }
        [void]$sb.AppendLine('- C: est passe sous 10 000 000 000 octets entre les releves 2026-12-06T18:04:27.075Z (10 177 429 504 octets libres) et 2026-12-06T18:08:27.363Z (9 081 225 216 octets libres). Win32_PageFileUsage mesure ensuite : C:\pagefile.sys alloue 18 022 Mo, usage courante 1 646 Mo. Un releve anterieur, vers 17:14 UTC, indiquait 16 981 Mo alloues. Le processus n''a pas ete tue. Le seuil de 10 Go demande porte sur F:.')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('## Releves (8 derniers)')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('| UTC | PID vivant | CPU s | npy25 | npy10 | part | C: libre | F: libre | etat patients | patient .part |')
        [void]$sb.AppendLine('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
        foreach ($h in $recent) {
            $c = $h -split "`t", 20
            if ($c.Count -lt 14) { continue }
            $cpuCell = $c[2]
            $cpuNum = 0.0
            if ([double]::TryParse(($cpuCell -replace ',', '.'), [System.Globalization.NumberStyles]::Float, $inv, [ref]$cpuNum)) {
                $cpuCell = $cpuNum.ToString('0.###', $fr)
            }
            $partCell = '{0}+{1}' -f $c[6], $c[7]
            [void]$sb.AppendLine(('| {0} | {1} | {2} | {3} | {4} | {5} | {6} | {7} | {8} | {9} |' -f $c[0], $c[1], $cpuCell, $c[4], $c[5], $partCell, (Format-Entier $c[8]), (Format-Entier $c[9]), $c[12], $c[11]))
        }
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('Le journal de ces releves est `rapports\surveillance_pid5804.tsv`. Intervalle vise : 240 s.')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('## Erreurs et lancements anterieurs')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('Extrait du journal, sans reinterpretation :')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('```')
        foreach ($ll in $logLignes) {
            if ($ll -like 'LANCEUR_DEBUT*' -or $ll -like 'LANCEUR_FIN*' -or $ll -like 'PATIENT_OK*' -or $ll -like 'PATIENT_REPRISE*' -or $ll -like 'PATIENT_ECRITURE*' -or $ll -like 'PATIENT_DEBUT*' -or $ll -like 'PATIENT_FIN*' -or $ll -like '*Error*' -or $ll -like '*Traceback*') {
                [void]$sb.AppendLine($ll)
            }
        }
        [void]$sb.AppendLine('```')
        [void]$sb.AppendLine('')
        if ($runTexte -match 'Traceback|Error|STOP ') {
            [void]$sb.AppendLine('Le lancement courant contient une erreur ou un STOP. Dernieres lignes du lancement courant :')
            [void]$sb.AppendLine('')
            [void]$sb.AppendLine('```')
            $queue = $run
            if ($run.Count -gt 40) { $queue = @($run | Select-Object -Last 40) }
            foreach ($ql in $queue) { [void]$sb.AppendLine($ql) }
            [void]$sb.AppendLine('```')
            [void]$sb.AppendLine('')
        } else {
            [void]$sb.AppendLine('Le lancement courant (depuis le dernier LANCEUR_DEBUT) ne contient pas Traceback, Error ni STOP.')
            [void]$sb.AppendLine('')
        }
        [void]$sb.AppendLine('## Decision')
        [void]$sb.AppendLine('')
        if ($complet -and -not $alive) {
            [void]$sb.AppendLine('Les 99 patients ont deux npy finaux et plus aucun .part, et le PID est arrete. **Partie B non terminee** tant que les controles de lecture n''ont pas ete ecrits dans ce bilan.')
        } elseif ($complet -and $alive) {
            [void]$sb.AppendLine('Les 99 patients ont deux npy finaux et plus aucun .part, mais ce releve voit encore le PID. **Partie B non terminee** tant que les controles de lecture ne sont pas faits.')
        } elseif (-not $alive) {
            [void]$sb.AppendLine('**Partie B non terminee.** Le processus de generation est arrete avant 99/99. Aucune relance automatique.')
        } else {
            [void]$sb.AppendLine('**Partie B non terminee.** Generation laissee en marche.')
        }
        if ($sous10) {
            [void]$sb.AppendLine('')
            [void]$sb.AppendLine('Note : F: sous 10 Go. Processus non tue.')
        }

        Write-Utf8 $Bilan ($sb.ToString())

        $flag = 'RELEVE'
        if (-not $alive) { $flag = 'PROCESSUS_MORT' }
        elseif ($complet) { $flag = 'FICHIERS_COMPLETS' }
        elseif ($sous10) { $flag = 'F_SOUS_10GO' }
        Emit ('{0} utc={1} alive={2} cpu={3} npy25={4} npy10={5} part25={6} part10={7} c_free={8} f_free={9} etat={10}/{11} encours={12} last={13}' -f $flag, $utcTxt, [int]$alive, $cpu, $npy25.Count, $npy10.Count, $part25.Count, $part10.Count, $cFree, $fFree, $etat.patients_termines, $etat.patients_attendus, $patientEncours, $lastSafe)
    } catch {
        $erreurReleve = $_.Exception.Message
        Emit ('ERREUR_RELEVE {0}' -f $erreurReleve)
    }

    if ($mort -or $complet) { break }
    Start-Sleep -Seconds 240
}
if ($mort) { exit 2 }
if ($complet) { exit 0 }
exit 1
