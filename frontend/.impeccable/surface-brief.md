# Office spending dashboard

Mode: Operate. Route: /. Audience: Maria and hackathon judges. Ownership: frontend/.

## Direction contract

THESIS: Human approval is the focal task. Keep the first view short through progressive disclosure, with purchase decisions taking precedence over supporting financial and log detail.

OWN-WORLD: Original SpendLock sunflower yellow header, charcoal budget module, light neutral page, white purchase modules, Manrope text and rounded structural surfaces. Inspired by the inspected Uzbekistan Kapitalbank app, without its identity or assets.

STORY: Maria sees budget availability and held purchases, expands the evidence, and approves or rejects. Actual agent messages explain the wait. Modes identify stub, test and fallback services.

FIRST VIEWPORT: Yellow compact header, modest title and a single charcoal available-budget strip, then a 65/35 modular workspace. Purchases and a collapsed policy editor are left. Three recent log lines, collapsed bank explanation and demo controls are right. One held row opens by default; cart descriptions and full log remain collapsed. Mobile stacks the columns.

FORM: User-directed combination of mockups C and B, revised to reduce density. Original exploration seed f6767bb5. User explicitly superseded the image layout: "I like Purchases screen and header from C, but modularity of B is better" and "If we can hide more info with pull down menus it would be great." The generated comps are references, not a measured pixel contract; direct code iteration is now authorized.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Behavior

GET /events every second, one request at a time; ignore stale polls crossing a mutation. Preserve unsaved policy drafts and disclosure state. Support all five decision states. Mutation errors retain last confirmed data; disconnected state disables mutations. Reset has explicit inline confirmation. Raw backend/product text is never interpreted as HTML. No agent launch controls, invented shopping progress or client secrets.

## Verification

Inspect desktop and mobile together once, fix observed issues in one batch, then confirm once. Exercise actual stub-backend payment actions, policy edits, filters, reset, disconnection, failed capture and stale-poll behavior. Report actual limits of the checks.
