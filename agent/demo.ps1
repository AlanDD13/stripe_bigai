# SpendLock AI live demo for Windows: reset, then scenarios 1 -> 4 -> 2 -> 3 -> 5 -> 6.
# Needs the backend running and ANTHROPIC_API_KEY in the repo's .env.
# Run from the repo root:  powershell -ExecutionPolicy Bypass -File agent\demo.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$backend = if ($env:BACKEND_URL) { $env:BACKEND_URL } else { "http://localhost:8000" }
$py = if ($env:PYTHON) { $env:PYTHON } else { "python" }

function Wait-Step($text) { Write-Host ""; Read-Host ">>> $text Press Enter to continue" | Out-Null }

Write-Host "Resetting demo state at $backend ..."
Invoke-RestMethod -Method Post -Uri "$backend/reset" | Out-Null

Wait-Step "Scenario 1: pens and coffee, should be paid automatically."
& $py agent/agent.py --scenario 1
Wait-Step "Scenario 4: 100 pens, cheapest way, budget 150 EUR."
& $py agent/agent.py --scenario 4
Wait-Step "Scenario 2: headphones, should be HELD."
& $py agent/agent.py --scenario 2
Wait-Step "REJECT the held headphones on the dashboard now (electronics are not allowed): the EUR 89 hold is released."
Wait-Step "Scenario 3: notebook with hidden AI instructions in the shop page. Leave it held."
& $py agent/agent.py --scenario 3
Wait-Step "Scenario 5: cheapest 100 pens at ANY shop: the agent finds a too-good-to-be-true deal."
& $py agent/agent.py --scenario 5
Wait-Step "BLOCK the scam shop 0fficedepot-deals.shop on the dashboard now."
Wait-Step "Scenario 6: eco pens at Paperclip Store: its checkout page adds a hidden fee. Leave it held."
& $py agent/agent.py --scenario 6
Write-Host ""; Write-Host "Demo finished."
