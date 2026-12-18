# Skydive Dyalna installer (Windows)
$ErrorActionPreference = 'Stop'
python --version
pip install -r requirements.txt
Write-Host "Done. Run: python app\gui.py" -ForegroundColor Green
