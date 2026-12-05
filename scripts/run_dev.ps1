# Local Development Runner (Windows PowerShell)
Write-Host "Starting Smart Campus AI Backend (port 8000) and Frontend (port 5173)..."

$backend = Start-Process -PassThru -NoNewWindow -FilePath "py" -ArgumentList "-3.12 -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000"
Set-Location frontend
$frontend = Start-Process -PassThru -NoNewWindow -FilePath "npm" -ArgumentList "run dev"
Set-Location ..

Write-Host "Backend PID: $($backend.Id) | Frontend PID: $($frontend.Id)"
Write-Host "Open http://localhost:5173 in your browser."
Wait-Process -Id $backend.Id, $frontend.Id
