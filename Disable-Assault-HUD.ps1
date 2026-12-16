param([switch]$TestCopy)
$ErrorActionPreference = 'Stop'
$mods = 'D:\SteamLibrary\steamapps\common\The Last of Us Part II\mods'
if ($TestCopy) {
    $mods = Join-Path $PSScriptRoot 'diagnostics\hud-rollback-test\mods'
} elseif (Get-Process -Name 'tlou-ii' -ErrorAction SilentlyContinue) {
    throw 'Close the game before disabling the HUD.'
}
$file = Join-Path $mods 'NR_Assault_HUD_5slots.psarc'
$digest = 'c225a2eb364880e9a88b4eb63aaeb6675be900f0b143f20ce947c744afceff46'
if (Test-Path -LiteralPath $file) {
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $digest) {
        throw 'Unexpected HUD version. No change made.'
    }
    [IO.File]::Move($file, $file+'.disabled')
}
Write-Output '5-slot Assault HUD disabled. Gameplay mods and title are unchanged.'
