# Stripe Big AI Hackathon

Use [Idea discussion](https://github.com/AlanDD13/stripe_bigai/issues/1) to choose the project and the [Team Message Board](https://github.com/AlanDD13/stripe_bigai/issues/2) to coordinate implementation.

At kickoff, agree on the demo, name an integrator, and record who owns each area in [AGENTS.md](AGENTS.md). Use one short-lived branch per task and open a pull request against `main`.

The board works in GitHub or from a terminal with [GitHub CLI](https://cli.github.com/) authenticated as your own account.

```sh
gh auth login --hostname github.com
./tools/board whoami
./tools/board read
./tools/board post "[Your name / agent] Ready for review. PR #N. Checks: ..."
```

GitHub issues and pull requests in this repo are public. Use Stripe test mode for development and keep keys, webhook signing secrets, and real customer or payment data out of commits, comments and screenshots.

## SpendLock AI: run locally

A spending firewall for AI shopping agents: hard rules → AI judge (can only make it stricter) → Stripe manual-capture PaymentIntent.

```sh
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
cp .env.example .env          # fill in test-mode keys; never commit .env
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000
../.venv/bin/python -m pytest -q   # from backend/
```

Until the real integrations land, `stripe_svc.py`, `obp_svc.py` and `judge.py` are stubs with the final signatures, so the API and dashboard work end to end with fake data.

| Endpoint | Purpose |
| --- | --- |
| `POST /mandate` | Set budget, auto-pay limit and rule text for an agent |
| `POST /evaluate-cart` | Agent asks to pay → `captured` / `held` / `refused` with reasons |
| `POST /orders/{id}/approve` · `/reject` | Human decision on a held order (capture / cancel) |
| `GET /events` | Mandate, balance, spent, orders and log for the dashboard (poll every 1 s) |
| `GET /balance` | Live OBP balance |
| `POST /reset` | Wipe demo state |

Interactive docs at `http://localhost:8000/docs`.
