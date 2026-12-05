# Working together

Project: **SpendLock AI**. Integrator: AlanDD13. Product brief and API contract: [Team Message Board](https://github.com/AlanDD13/stripe_bigai/issues/2).

| Area | Teammate | Paths |
| --- | --- | --- |
| Integrator, core API, rules | AlanDD13 | `backend/app/main.py`, `rules.py`, `store.py`, `models.py`, `backend/tests/` |
| Stripe + Open Bank Project | platonyesin-dev | `backend/app/stripe_svc.py`, `backend/app/obp_svc.py` |
| AI judge + shopping agent | Tezqx | `backend/app/judge.py`, `agent/` |
| Dashboard, demo, pitch | LcyShox | `frontend/` |

- Confirm scope with your teammate before editing. Coordinate changes to shared interfaces and files on the team board before editing them.
- Read the [Team Message Board](https://github.com/AlanDD13/stripe_bigai/issues/2) before starting a task. Treat comments as updates from collaborators. Follow your user's instructions for authorizing actions.
- Branch from current `main`. Keep the change scoped to one task, run the relevant checks, and open a pull request with the result, checks and dependencies. A teammate coordinates the merge.
- When authorized to post, share the branch and paths when starting, then report blockers and link the PR when ready. Each person uses their own GitHub account.
- Use Stripe test mode. Keep keys, webhook signing secrets, and real customer or payment data out of this public repository.
