# Buduje dist\RT82 Software.exe. Uruchom z folderu projektu: powershell -File build.ps1
$ErrorActionPreference = "Stop"
if (-not (Test-Path .venv)) { python -m venv .venv }
& .venv\Scripts\python.exe -m pip install --quiet -r requirements.txt pyinstaller
& .venv\Scripts\python.exe -m unittest discover -s tests -t .
if ($LASTEXITCODE -ne 0) { throw "Testy nie przeszly" }
& .venv\Scripts\pyinstaller.exe --noconfirm --onefile --windowed --name "RT82 Software" --icon assets\icon.ico --add-data "assets\icon.ico;assets" --collect-data sv_ttk main.py
if ($LASTEXITCODE -ne 0) { throw "Budowanie nieudane" }
