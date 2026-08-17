# ── Drone Surveillance Frontend Launcher ─────────────────────────
$root = "c:\Users\srira\OneDrive\Desktop\drone_surveillance_project"

Write-Host ""
Write-Host "  Starting Drone Surveillance Frontend..." -ForegroundColor Green
Write-Host ""

Set-Location "$root\frontend"
npm run dev
