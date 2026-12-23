# Creates Score.lnk in the repo root: double-click to open the live sheet-music window.
# Uses the repo's .venv pythonw.exe, so no console window appears. Rerun if the repo moves.
$repo = Split-Path -Parent $PSScriptRoot
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut((Join-Path $repo "Score.lnk"))
$lnk.TargetPath = Join-Path $repo ".venv\Scripts\pythonw.exe"
$lnk.Arguments = '"' + (Join-Path $repo "scoreview\app.py") + '"'
$lnk.WorkingDirectory = $repo
$lnk.Description = "continuo score viewer"
$lnk.Save()
Write-Output "created $(Join-Path $repo 'Score.lnk')"
