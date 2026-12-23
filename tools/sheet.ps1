param($Dir,$Cols=3,$Out)
Add-Type -AssemblyName System.Drawing
$f=@(Get-ChildItem $Dir -Filter '??.png'|sort Name); $r=[math]::Ceiling($f.Count/$Cols)
$b=New-Object Drawing.Bitmap (640*$Cols),(490*$r); $g=[Drawing.Graphics]::FromImage($b); $g.Clear([Drawing.Color]::Red)
for($i=0;$i -lt $f.Count;$i++){$m=[Drawing.Image]::FromFile($f[$i].FullName);$g.DrawImage($m,640*($i%$Cols),490*[math]::Floor($i/$Cols),640,480);$m.Dispose()}
$b.Save($Out)
