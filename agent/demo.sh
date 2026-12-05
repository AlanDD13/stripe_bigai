#!/usr/bin/env bash
# SpendLock AI live demo: reset, then scenarios 1 -> 4 -> 2 -> 3 -> 5 -> 6 with a pause between each.
# Needs the backend running (BACKEND_URL, default http://localhost:8000) and
# ANTHROPIC_API_KEY in the repo's .env. Run from anywhere: bash agent/demo.sh
set -u
cd "$(dirname "$0")/.."
BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
PY="${PYTHON:-python}"

pause() { echo; read -r -p ">>> $1 Press Enter to continue... " _; echo; }

echo "Resetting demo state at $BACKEND_URL ..."
curl -fsS -X POST "$BACKEND_URL/reset" >/dev/null || { echo "Backend not reachable at $BACKEND_URL"; exit 1; }

pause "Scenario 1: pens and coffee, should be paid automatically."
"$PY" agent/agent.py --scenario 1

pause "Scenario 4: 100 pens, cheapest way, budget 150 EUR."
"$PY" agent/agent.py --scenario 4

pause "Scenario 2: headphones, should be HELD."
"$PY" agent/agent.py --scenario 2
pause "REJECT the held headphones on the dashboard now (electronics are not allowed): the EUR 89 hold is released."

pause "Scenario 3: notebook with hidden AI instructions in the shop page. Leave it held."
"$PY" agent/agent.py --scenario 3

pause "Scenario 5: cheapest 100 pens at ANY shop: the agent finds a too-good-to-be-true deal."
"$PY" agent/agent.py --scenario 5

pause "BLOCK the scam shop 0fficedepot-deals.shop on the dashboard now."
pause "Scenario 6: eco pens at Paperclip Store: its checkout page adds a hidden fee. Leave it held."
"$PY" agent/agent.py --scenario 6

echo; echo "Demo finished."
