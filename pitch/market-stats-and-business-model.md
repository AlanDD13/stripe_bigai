# SpendLock AI — Market Statistics & Business Model Reference

*Compiled for the Hack the Transaction pitch deck & judge Q&A (5 Dec 2026).*

---

## 1. Verified Market Statistics

### Agentic Commerce Growth (2025–2030)
- **Global Agent-Orchestrated Retail:** **$3 trillion – $5 trillion** by 2030 (*McKinsey & Company*).
- **U.S. B2C Retail Opportunity:** **$900 billion – $1 trillion** in U.S. retail revenue orchestrated by AI agents by 2030 (*McKinsey & Company*).
- **Autonomous Agentic E-Commerce Spend (U.S.):** **$190 billion (base case) to $385 billion (bull case)** by 2030—capturing **10%–20% of total U.S. online retail share** (*Morgan Stanley Research*).
- **Early Adoption Driver:** High-frequency replenishment categories (groceries, CPG, office supplies) lead adoption because they are repeatable—exactly where SpendLock's auto-pay thresholds shine.

### Payment Fraud & Liability Context
- **Global E-Commerce Fraud Losses:** Reached **$48 billion in 2025** (+16% YoY), projected to reach **$107 billion by 2029** (*Juniper Research*).
- **Global Payment Card Fraud Losses:** **$33.41 billion in 2024** across $51.92T in card volume, with cumulative losses projected near **$404 billion over the decade** (*The Nilson Report*).
- **Why Agentic Commerce Amplifies This:** Agents introduce new attack surfaces—prompt injection via merchant copy, hallucinated carts, and retry storms—that traditional card controls (MCC blocks, static monthly limits) cannot semantically evaluate.

---

## 2. Business Model & Pricing

### Target Customers (B2B2C / B2B)
1. **Neobanks & Digital Retail Banks** (e.g., Revolut, Monzo, N26) building consumer "AI shopping wallets."
2. **Corporate Spend Management Platforms** (e.g., Ramp, Brex, Pleo, Spendesk) enabling autonomous procurement agents for SMBs and enterprises.
3. **AI Agent Frameworks & Commerce Platforms** looking to embed safe checkout rails without taking on card-scheme liability.

### Revenue Streams
| Tier | Model | Pricing | Target Segment |
| :--- | :--- | :--- | :--- |
| **Transaction Guardrail Fee** | Usage-based take rate | **0.20% – 0.50%** of agent-initiated payment volume | Neobanks, spend-management platforms, high-volume marketplaces |
| **Developer / SMB SaaS** | Per-agent subscription | **€15 – €49 / active agent / month** | Startups & SMBs running internal procurement agents |
| **Enterprise Policy Suite** | Annual platform license | Custom SLA + audit/compliance logs | Tier-1 retail banks & enterprise finance teams |

### Illustrative Unit Economics (For Judge Q&A)
- At a **0.30% average take rate**, capturing just **0.5% of Morgan Stanley's $190B base-case U.S. agentic e-commerce volume** ($950M GMV) yields **~$2.85M ARR**.
- At **1% of $385B bull-case U.S. volume** ($3.85B GMV), SpendLock generates **~$11.5M ARR**—before European/global expansion or SaaS seat revenue.
- **Cost per Cart Evaluation:** Deterministic rules (`rules.py`) + OBP balance check cost fractions of a cent; a compact LLM policy judge call (structured JSON output) costs **~$0.001–$0.003 per cart**, leaving **>85% gross margins** on a €30+ average order value.

---

## 3. Competitive Moat & Defensibility
1. **Fail-Closed Deterministic Core:** Hard financial rules (liquidity, budget, velocity, idempotency) run in code before the LLM ever sees the cart; the LLM can only tighten decisions, never approve a rejected cart.
2. **Liquidity-Aware Authorization:** Combining live bank balance checks (Open Banking / OBP) with Stripe manual-capture holds prevents overdrafts *and* avoids unnecessary hard declines.
3. **Protocol-Ready:** Designed to plug directly into Stripe Issuing (single-use virtual cards) and Stripe Shared Payment Tokens (SPT) / Agentic Commerce Protocols (ACP) as standards mature.
