# SpendLock dashboard

One page for the mandate, purchases, human approval and actual agent activity. Vite + React, self-hosted Manrope font, plain CSS. All frontend work is under this directory.

## Run

Requires Node.js 20.19+ (20.x) or 22.12+; verified with Node.js 24.

Start the backend from the repository root as described in the root README. For an offline local demo use `JUDGE_MODE=stub` and `STRIPE_MODE=stub` (never use live Stripe keys).

Then, in another terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints. The development server proxies `/api` to `http://127.0.0.1:8000`. Set the **server-side** `API_TARGET` environment variable to use a different backend port. The UI polls `/events?agent_id=office-agent` about once a second.

**Ask your agent** uses `GET /agent/scenarios` for sample prompts and `POST /agent/run` to start a request. Run progress and outcomes come from the existing event feed. Use a backend with those endpoints and set `ANTHROPIC_API_KEY` in its environment or the local repository `.env`. The terminal demo scripts remain available.

For deployment, `npm run build` outputs static files in `dist`. Configure the hosting reverse proxy to forward `/api/*` to FastAPI (stripping `/api`), or build with public `VITE_API_BASE_URL=https://your-backend.example`. `vite preview` previews static files and does not provide the development API proxy. No deployment is configured by this change.

Optional public build settings: `VITE_AGENT_ID` (defaults to `office-agent`) and `VITE_API_BASE_URL`. Never put credentials into `VITE_*` variables: they are shipped to browsers.

## Interaction

- Purchases are ordered with held orders first. New held orders expand automatically; other rows expand individually.
- Policy, budget breakdown, item descriptions, service modes and full activity use accessible disclosures. Polls preserve unsaved policy edits and disclosure state.
- All five API statuses have distinct text. Successful actions update only from server-confirmed results. Failed or uncertain actions show errors; offline state disables payment and policy actions.
- `spent_eur` is budget used, including held reservations. The bank balance is separate.
- Reset is secondary, requires inline confirmation and calls the existing cancellation-aware `/reset` endpoint.
- Incoming text is rendered as text, including product descriptions containing HTML or injected instructions.

## Checks

```sh
npm run build
npm test
```

Browser tests launch an isolated stub backend on `8011` and Vite on `4174`, and use installed Google Chrome. The runner uses the repository root `.venv` from the backend setup. If that environment doesn't exist, it looks for `frontend/.venv`. `TEST_PYTHON` can point at a different Python interpreter with the backend dependencies.

Tests seed synthetic carts into the isolated backend on `8011`.

Reference mockups and research are in `.impeccable/mocks/`. The implemented composition follows the user's revision: C's header and ledger, B's modularity, less visible detail. The generated images are design explorations rather than pixel-level specifications.
