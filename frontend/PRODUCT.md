# SpendLock AI frontend

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Vite + React + plain CSS, as agreed on the team board and accepted for frontend planning. Backend: FastAPI. Frontend ownership: LcyShox; changes stay under frontend/.

## Users

Maria, the owner of a small design studio, supervises an office shopping agent. Hackathon judges watch the same dashboard during a three-minute live demonstration.

## Product Purpose

Show what the shopping agent buys, why each payment was paid, held or refused, and let Maria approve or reject held payments.

## Positioning

Hard spending rules control money movement. AI can tighten decisions and explain them, but cannot override a refusal.

## Operating Context

One desktop page with Maria's control panel on the left and agent activity on the right. Scenarios launch from the terminal. Poll GET /events once per second. Canonical sequence: scenario 1, scenario 4, scenario 2, human approval, scenario 3. Default mandate: EUR200 budget, auto-pay strictly below EUR50.

## Capabilities and Constraints

Mandate editing, orders, reasons, held-order Approve/Reject, cart detail, actual agent logs and provider-mode badges. Five order decisions: captured, held, approved, rejected, refused. Budget used includes paid and reserved funds. OBP bank balance is independent of Stripe test reservations. Reset must report cancellation failure without implying funds were released. Backend owns shared APIs. Secrets never enter the frontend or this public repository.

## Brand Commitments

User requests inspiration from Uzbekistan Kapitalbank's mobile app palette and design choices, without copying its identity or screens. SpendLock keeps its own name, content, layout and iconography. User requests analysis, then generated mockups for review, then code.

User approved a revised combination for implementation: mockup C's header and Purchases screen, B's modularity, and more supporting information inside expandable sections. The exact generated compositions are superseded by this simplified code iteration.

## Evidence on Hand

Kapitalbank Uzbekistan App Store listing: https://apps.apple.com/uz/app/kapitalbank/id1546213356
Official app guide: https://kapital24.uz/uz/remote-banking/kapitalbank/
Published screenshots inspected: charcoal account header, yellow action buttons/selected controls, white rounded content sections, prominent amounts and compact transaction lists. Screenshot generations vary; these observations describe the inspected published screens, not a live authenticated app session.
Team contract: https://github.com/AlanDD13/stripe_bigai/issues/2
Backend schema: ../backend/app/models.py. Demo catalog: ../agent/catalog.json.

## Product Principles

- Human decisions are the primary action on screen.
- Display confirmed backend state and genuine activity.
- Distinguish paid, reserved, remaining budget and bank balance.
- Provider modes and errors stay visible.
- Review mockups before implementing the interface.
