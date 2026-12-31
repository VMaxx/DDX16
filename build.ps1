# Build DarkDelve X16: generate data, assemble, and put the files for the SD
# card in build\sd.
# Usage:  .\build.ps1          (build)
#         .\build.ps1 -Run     (build and start in the emulator)
#         .\build.ps1 -Test    (a build for tools\test.ps1, in build\sdtest)
#         .\build.ps1 -Level 12 -Run  (to try a level: a new game starts there
#                              with a strong party; in build\sdlevel)
#         .\build.ps1 -Run -Ram 512   (as on a standard X16: without the
#                              recorded sounds, which need 1024)
# 64tass.exe and x16emu.exe are looked for in the PATH; or say where they are with
# -Tass C:\path\64tass.exe and -Emulator C:\path\x16emu.exe
param([switch]$Run, [switch]$Test, [ValidateRange(0, 12)][int]$Level = 0, [int]$Ram = 1024, [string]$Emulator = 'x16emu.exe',
      [string]$Tass = '64tass.exe')
$ErrorActionPreference = 'Stop'
$root   = $PSScriptRoot
$asm    = (Get-Command $Tass -ErrorAction SilentlyContinue).Source
if (-not $asm) { throw "64tass not found ($Tass): put it in the PATH or use -Tass C:\path\64tass.exe" }
if ($Run) {
    $found = (Get-Command $Emulator -ErrorAction SilentlyContinue).Source
    if (-not $found) { throw "emulator not found ($Emulator): put it in the PATH or use -Emulator C:\path\x16emu.exe" }
    $Emulator = $found
}
$python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $python -or $python -like '*WindowsApps*') {
    $python = Join-Path $env:LOCALAPPDATA 'Python\bin\python.exe'
}
function Invoke-Tool($name, $arg) {
    & $python (Join-Path $root "tools\$name") $arg
    if ($LASTEXITCODE) { throw "$name failed" }
}
$gen = Join-Path $root 'gen'
New-Item -ItemType Directory -Force $gen, (Join-Path $root 'build') | Out-Null
$env:DD_LEVEL = $Level
try { Invoke-Tool 'build_data.py' $gen } finally { $env:DD_LEVEL = $null }
Invoke-Tool 'build_music.py'
Invoke-Tool 'build_font.py' $gen
Invoke-Tool 'build_splash.py'
Invoke-Tool 'split_geom.py'
Invoke-Tool 'build_art.py'
Invoke-Tool 'build_cast.py'
Invoke-Tool 'build_glide.py'
Invoke-Tool 'pack_data.py' 'dir'

$def = if ($Test) { 1 } else { 0 }
& $asm -C -B -D "TEST=$def" -D "TRYLEVEL=$Level" --vice-labels -l (Join-Path $root 'build\all.lbl') `
    -L (Join-Path $root 'build\all.lst') -o (Join-Path $root 'build\all.prg') (Join-Path $root 'src\main.asm')
if ($LASTEXITCODE) { throw 'assembly failed' }
$sd = Join-Path $root $(if ($Test) { 'build\sdtest' } elseif ($Level) { 'build\sdlevel' } else { 'build\sd' })
Invoke-Tool 'pack_data.py' $sd
Invoke-Tool 'build_sound.py' $sd
Write-Host "Built $sd"

if ($Run) {
    & $Emulator -ram $Ram -rom (Join-Path (Split-Path $Emulator) 'rom.bin') -fsroot $sd -startin $sd `
        -prg (Join-Path $sd 'DARKDELVE.PRG') -run
}
