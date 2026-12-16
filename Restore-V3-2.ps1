param([switch]$TestCopy, [switch]$KeepTimer, [switch]$KeepRosters, [switch]$DisableTitleOnly)
$ErrorActionPreference = 'Stop'
$mods = 'D:\SteamLibrary\steamapps\common\The Last of Us Part II\mods'
if ($TestCopy) {
    $mods = Join-Path $PSScriptRoot 'diagnostics\restore-title-test\mods'
} elseif (Get-Process -Name 'tlou-ii' -ErrorAction SilentlyContinue) {
    throw 'Close The Last of Us Part II before restoring mods.'
}
$backup = Join-Path $PSScriptRoot 'backups\V3-2-verified'
$expected = [ordered]@{
    'NR_Hunted_Holdout_plus50pct_v3-1.psarc' = 'ef900fece1e335136e0cb5b533f693f8d165746672ca6912e6811ee42068dd22'
    'NR_Assault_5waves_v3-2.psarc' = '94337cc6a165078f014b2cd15470426b88a497967e4a304d2ad3bd598ef7bef4'
}
function Confirm-ArchiveHash([string]$Path, [string]$ExpectedHash) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $ExpectedHash) {
        throw "File differs from tested V3-2. Will not overwrite: $Path"
    }
}
$titleFile = Join-Path $mods 'NR_Title_plus50pct.psarc'
$titleDigest = 'bd51662c42ed89a59353f497e389674c5cd354a0d63a1395b2624bb6514f018d'
if ($DisableTitleOnly) {
    if (Test-Path -LiteralPath $titleFile) {
        Confirm-ArchiveHash $titleFile $titleDigest
        [IO.File]::Move($titleFile, ($titleFile+'.disabled'))
        Confirm-ArchiveHash ($titleFile+'.disabled') $titleDigest
    }
    Write-Output 'Title label disabled. Combat archives unchanged.'
    return
}
$timer = Join-Path $mods 'NR_Capture_timer_plus50pct_v3-3.psarc'
$timerHash = '07ddbdbeac07bac840febbe572023f46b358c9e2d147a954c44111ce31b5da3a'
$combined = Join-Path $mods 'NR_Assault5_Capture_capped_plus50pct_v3-4.psarc'
$combinedHash = 'c0213080e0cb615c69d14ddf978731cbf3a07727b80ee951cec308165c4aad20'
$shortTimer = Join-Path $mods 'NR_Capture_timer_plus25pct_v3-3.psarc'
$shortHash = '9bb5e5c6a35d5233bef60ce182efba23bd524acbd0e79acd5de866dba443349f'
if ($KeepRosters) { $KeepTimer = $true }
if ($KeepTimer) {
    $backup = Join-Path $PSScriptRoot 'backups\V3-3-verified'
    $expected[[IO.Path]::GetFileName($timer)] = $timerHash
}
if ($KeepRosters) {
    $backup = Join-Path $PSScriptRoot 'backups\V3-4-verified'
    $expected.Remove('NR_Assault_5waves_v3-2.psarc')
    $expected[[IO.Path]::GetFileName($combined)] = $combinedHash
}
foreach ($file in Get-ChildItem -LiteralPath $mods -File -Recurse -Filter '*.psarc') {
    if ($file.FullName -eq $titleFile) {
        Confirm-ArchiveHash $titleFile $titleDigest
        continue
    }
    if ($file.FullName -eq $shortTimer) {
        Confirm-ArchiveHash $shortTimer $shortHash
        if (Test-Path -LiteralPath ($shortTimer+'.disabled')) { throw 'Existing disabled +25% timer.' }
        continue
    }
    if (!$KeepRosters -and $file.FullName -eq $combined) {
        Confirm-ArchiveHash $combined $combinedHash
        if (Test-Path -LiteralPath ($combined+'.disabled')) { throw 'Existing disabled V3-4 file. Check mods first.' }
        continue
    }
    if (!$KeepTimer -and $file.FullName -eq $timer) {
        Confirm-ArchiveHash $timer $timerHash
        if (Test-Path -LiteralPath ($timer+'.disabled')) { throw 'Existing disabled V3-3 file. Check mods first.' }
        continue
    }
    if (!$expected.Contains($file.Name) -or $file.DirectoryName -ne $mods) {
        throw "Unexpected active archive. Check before restoring: $($file.FullName)"
    }
}
foreach ($name in $expected.Keys) {
    Confirm-ArchiveHash (Join-Path $backup $name) $expected[$name]
    $target = Join-Path $mods $name
    if (Test-Path -LiteralPath $target) {
        Confirm-ArchiveHash $target $expected[$name]
    } elseif (Test-Path -LiteralPath ($target + '.disabled')) {
        Confirm-ArchiveHash ($target + '.disabled') $expected[$name]
    }
}
foreach ($name in $expected.Keys) {
    $target = Join-Path $mods $name
    if (-not (Test-Path -LiteralPath $target)) {
        if (Test-Path -LiteralPath ($target + '.disabled')) {
            [IO.File]::Move(($target + '.disabled'), $target)
        } else {
            [IO.File]::Copy((Join-Path $backup $name), $target, $false)
        }
    }
    Confirm-ArchiveHash $target $expected[$name]
}
if (Test-Path -LiteralPath $shortTimer) {
    [IO.File]::Move($shortTimer, ($shortTimer+'.disabled'))
    Confirm-ArchiveHash ($shortTimer+'.disabled') $shortHash
}
if ($KeepRosters) {
    Write-Output 'V3-4 verified. Capture +50% timer and increased rosters restored.'
    return
}
if (Test-Path -LiteralPath $combined) {
    [IO.File]::Move($combined, ($combined+'.disabled'))
    Confirm-ArchiveHash ($combined+'.disabled') $combinedHash
}
if ($KeepTimer) {
    Write-Output 'V3-3 verified. Capture timer retained. Original Capture rosters and 5 Assault waves restored.'
    return
}
if (Test-Path -LiteralPath $timer) {
    [IO.File]::Move($timer, ($timer+'.disabled'))
    Confirm-ArchiveHash ($timer+'.disabled') $timerHash
}
Write-Output 'V3-2 verified. Hunted, Holdout and Assault archives are in place. V3-3 timer is off.'
