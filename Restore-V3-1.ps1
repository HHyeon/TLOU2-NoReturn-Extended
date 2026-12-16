param([switch]$TestCopy)
$ErrorActionPreference = 'Stop'
$mods = 'D:\SteamLibrary\steamapps\common\The Last of Us Part II\mods'
if ($TestCopy) {
    $mods = Join-Path $PSScriptRoot 'diagnostics\restore-v3-1-test\mods'
} elseif (Get-Process -Name 'tlou-ii' -ErrorAction SilentlyContinue) {
    throw 'Close The Last of Us Part II first, then run this file again.'
}
$baseName = 'NR_Hunted_Holdout_plus50pct_v3-1.psarc'
$baseHash = 'ef900fece1e335136e0cb5b533f693f8d165746672ca6912e6811ee42068dd22'
$extraHash = '94337cc6a165078f014b2cd15470426b88a497967e4a304d2ad3bd598ef7bef4'
$backup = Join-Path $PSScriptRoot ('backups\V3-1-verified\' + $baseName)
$base = Join-Path $mods $baseName
$extra = Join-Path $mods 'NR_Assault_5waves_v3-2.psarc'
$disabled = $extra + '.disabled'
function Confirm-ModDigest([string]$FilePath, [string]$Digest) {
    if ((Get-FileHash -LiteralPath $FilePath -Algorithm SHA256).Hash -ne $Digest) {
        throw "Unexpected file contents. No overwrite allowed: $FilePath"
    }
}
if (Test-Path -LiteralPath $base) {
    Confirm-ModDigest $base $baseHash
} else {
    Confirm-ModDigest $backup $baseHash
}
if (Test-Path -LiteralPath $extra) {
    Confirm-ModDigest $extra $extraHash
    if (Test-Path -LiteralPath $disabled) { throw 'An earlier disabled add-on already exists.' }
}
if (-not (Test-Path -LiteralPath $base)) {
    [IO.File]::Copy($backup, $base, $false)
    Confirm-ModDigest $base $baseHash
}
if (Test-Path -LiteralPath $extra) {
    [IO.File]::Move($extra, $disabled)
    Confirm-ModDigest $disabled $extraHash
}
Write-Output 'V3-1 verified. V3-2 Assault add-on is off.'
