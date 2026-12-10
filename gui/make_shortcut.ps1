# Creates Continuo.lnk in the repo root: double-click to open the instrument window.
# Uses the repo's .venv pythonw.exe, so no console window appears. Rerun if the repo moves.
$repo = Split-Path -Parent $PSScriptRoot
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut((Join-Path $repo "Continuo.lnk"))
$lnk.TargetPath = Join-Path $repo ".venv\Scripts\pythonw.exe"
$lnk.Arguments = '"' + (Join-Path $repo "gui\app.py") + '"'
$lnk.WorkingDirectory = $repo
$lnk.Description = "continuo instrument"
$lnk.Save()
Write-Output "created $(Join-Path $repo 'Continuo.lnk')"
