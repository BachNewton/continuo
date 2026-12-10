# Creates Board.lnk in the repo root: double-click to open the vocabulary board window.
# Uses the repo's .venv pythonw.exe, so no console window appears. Rerun if the repo moves.
$repo = Split-Path -Parent $PSScriptRoot
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut((Join-Path $repo "Board.lnk"))
$lnk.TargetPath = Join-Path $repo ".venv\Scripts\pythonw.exe"
$lnk.Arguments = '"' + (Join-Path $repo "board\app.py") + '"'
$lnk.WorkingDirectory = $repo
$lnk.Description = "continuo vocabulary board"
$lnk.Save()
Write-Output "created $(Join-Path $repo 'Board.lnk')"
