# Plays a list of keys in the emulator and saves screenshots.
# First:  .\build.ps1 -Test
# Usage:  .\tools\test.ps1 -Keys 'snap SPACE snap W W E snap' [-Out dir] [-Save file] [-Wav]
#   words: a single character, SPACE RETURN DEL F1 F3 F5 F7, snap (screenshot),
#   pad:B (Y SELECT START UP DOWN LEFT RIGHT A X L R): the controller, hold:B for 60/50 s,
#   wait:n (n/50 s, at most 250). The emulator switches itself off at the end.
#   glide:n (1-9): steps and turns stop at their picture n, glide:0: no more.
#   -Ram 512: as a standard X16, without the recorded sounds.
#   -Build: another folder with a test build in it.
# Each run works in its own folder (-Out), so several can run at once.
param([string]$Keys, [string]$Out = (Join-Path $PSScriptRoot '..\build\test'), [int]$Wait = 25,
      [string]$Save, [switch]$Wav, [int]$Ram = 1024, [int]$Timeout = 50, [string]$Build = (Join-Path $PSScriptRoot '..\build\sdtest'), [string]$Emulator = 'x16emu.exe')
$ErrorActionPreference = 'Stop'
$Emulator = (Get-Command $Emulator).Source
$root = Split-Path $PSScriptRoot
$names = @{ SPACE = 0x20; RETURN = 0x0d; DEL = 0x14; F1 = 0x85; F3 = 0x86; F5 = 0x87; F7 = 0x88; snap = 0xfe }
$pad = 'B', 'Y', 'SELECT', 'START', 'UP', 'DOWN', 'LEFT', 'RIGHT', 'A', 'X', 'L', 'R'
[byte[]]$b = foreach ($w in ($Keys -split '\s+' | Where-Object { $_ })) {
    if ($w -match '^wait:(\d+)$') { [int]$Matches[1]; 0; continue }
    if ($w -match '^glide:(\d+)$') { $Wait; 0xc0 + [int]$Matches[1]; continue }
    if ($w -match '^(pad|hold):(\w+)$') {
        $n = [array]::IndexOf($pad, $Matches[2].ToUpper()); if ($n -lt 0) { throw "no button $w" }
        $Wait; $n + $(if ($Matches[1] -eq 'pad') { 0xe0 } else { 0xf0 }); continue
    }
    $Wait; if ($names.ContainsKey($w)) { $names[$w] } else { [int][char]$w.ToUpper() }
}
if ($b.Count -gt 508) { throw 'too many keys: 254 at most' }
$sd = Join-Path $Out 'sd'
New-Item -ItemType Directory -Force $sd | Out-Null
$sd = (Resolve-Path $sd).Path
$Out = Split-Path $sd
Copy-Item (Join-Path $Build '*') $sd
if ($Save) { Copy-Item $Save (Join-Path $sd 'DDSAVE') }
[IO.File]::WriteAllBytes((Join-Path $sd 'TESTKEYS.BIN'), [byte[]]($b + 50 + 0xff))
$gif = Join-Path $Out 'test.gif'
$a = @('-ram', $Ram, '-rom', (Join-Path (Split-Path $Emulator) 'rom.bin'), '-fsroot', $sd, '-startin', $sd, '-prg',
    (Join-Path $sd 'DARKDELVE.PRG'), '-run', '-gif', "$gif,wait")
if ($Wav) { $a += '-wav', (Join-Path $Out 'test.wav') } else { $a += '-sound', 'none' }
$a = $a | ForEach-Object { if ("$_" -match ' ') { "`"$_`"" } else { "$_" } }     # (folders with spaces)
$p = Start-Process $Emulator -ArgumentList $a -PassThru -RedirectStandardOutput (Join-Path $Out 'log.txt')
if (-not $p.WaitForExit($Timeout * 1000)) { $p.Kill(); $p.WaitForExit(); Write-Host 'TIMED OUT' }
Add-Type -AssemblyName System.Drawing
$img = [Drawing.Image]::FromFile($gif)
$dim = New-Object Drawing.Imaging.FrameDimension $img.FrameDimensionsList[0]
$n = $img.GetFrameCount($dim)
for ($i = 0; $i -lt $n; $i++) {
    [void]$img.SelectActiveFrame($dim, $i)
    $bm = New-Object Drawing.Bitmap $img
    $bm.Save((Join-Path $Out ('{0:d2}.png' -f $i)))
    $bm.Dispose()
}
$img.Dispose()
Write-Host "$n frames in $Out"
