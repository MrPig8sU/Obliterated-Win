# Creates Obliterated.lnk in the install folder. It starts the app with the runtime's pythonw.exe,
# which is signed by the Python Software Foundation (an unsigned launcher exe gets flagged by Defender).
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root 'runtime\pythonw.exe'                       # bundled Python copy
if (-not (Test-Path $py)) { $py = Join-Path $root 'runtime\Scripts\pythonw.exe' }  # venv made by setup.bat
if (-not (Test-Path $py)) { Write-Error 'No runtime found. Run setup.bat first.'; exit 1 }
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $root 'Obliterated.lnk'))
$s.TargetPath = $py
$s.Arguments = '-s "' + (Join-Path $root 'app\app.py') + '"'
$s.WorkingDirectory = Join-Path $root 'app'
$s.IconLocation = Join-Path $root 'app\ui\obliterated.ico'
$s.Description = 'Obliterated - model optimizer'
$s.Save()
Write-Host "Created $(Join-Path $root 'Obliterated.lnk')"
