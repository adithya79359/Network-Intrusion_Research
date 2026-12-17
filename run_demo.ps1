$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$idsPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $idsPython)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the virtual environment.' }
}
& $idsPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
if (-not (Test-Path -LiteralPath 'demo_results\model_2017_42_RF_12.pkl')) {
    & $idsPython experiment.py --demo --seeds 42 --out demo_results
    if ($LASTEXITCODE -ne 0) { throw 'Demo training failed.' }
}
& $idsPython reporting.py --results demo_results
if ($LASTEXITCODE -ne 0) { throw 'Report generation failed.' }
& $idsPython -m streamlit run app.py --server.address=127.0.0.1
