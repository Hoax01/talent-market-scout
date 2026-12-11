$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$localPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$workspacePython = Join-Path $PSScriptRoot '..\..\work\venv\Scripts\python.exe'
if (Test-Path -LiteralPath $localPython) {
    & $localPython -m streamlit run app.py
} elseif (Test-Path -LiteralPath $workspacePython) {
    & $workspacePython -m streamlit run app.py
} else {
    Write-Host 'First follow the Python environment setup in README.md.'
}
