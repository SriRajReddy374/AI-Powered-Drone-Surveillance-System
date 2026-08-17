# ── Drone Surveillance Backend Launcher ──────────────────────────
$root = "c:\Users\srira\OneDrive\Desktop\drone_surveillance_project"

Write-Host ""
Write-Host "  Starting Drone Surveillance Backend..." -ForegroundColor Cyan
Write-Host ""

# Activate virtual environment
& "$root\.venv\Scripts\Activate.ps1"

# Launch uvicorn
Set-Location "$root\drone_surveillance"
uvicorn backend.app:app --port 8000 --reload
