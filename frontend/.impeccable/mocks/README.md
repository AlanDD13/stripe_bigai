# SpendLock mockup review

Status: the user selected a revised hybrid for implementation: C's header and Purchases screen, B's modularity, and supporting information behind expandable sections. The exact generated compositions are references rather than pixel-level contracts. Built-in image_gen produced all three images; exact prompts are saved beside each PNG and embedded in its metadata. All monetary values, timestamps, mode labels and activity messages in the images are illustrative design data.

## Reference analysis

Reviewed published Kapitalbank Uzbekistan app screenshots linked through its store presence and the official banking site, rather than a logged-in app session. Published screenshot generations differ; this is an analysis of the inspected images, not a claim about every current screen.

- [Official App Store listing](https://apps.apple.com/uz/app/kapitalbank/id1546213356)
- [Official mobile-app guide](https://kapital24.uz/uz/remote-banking/kapitalbank/)
- [Published account/home screenshot](https://fastly.mwm-storage.mwmcdn.com/raw_files/47c7ba2e-3f48-4f11-95d4-f9cf5fb6fb6e)
- [Published payments screenshot, Apple CDN](https://is1-ssl.mzstatic.com/image/thumb/PurpleSource221/v4/df/19/39/df1939e0-f546-3510-a32f-223befe4cc6b/iOS_4.png/471x1024.jpeg)
- [Published deposits screenshot, Apple CDN](https://is1-ssl.mzstatic.com/image/thumb/PurpleSource211/v4/24/2a/b9/242ab996-a094-1597-c1b6-86cce68e6f44/iOS_5.png/471x1024.jpeg)

The inspected home image places balances on charcoal, a yellow primary action below them, and white rounded sections underneath. The payments image uses light input surfaces, yellow selection states, compact icon shortcuts and short transaction rows. The deposit image combines a white reading surface, yellow selected currency and dark product rows. The promotional screenshot backgrounds are separate from the actual application UI; the mockups do not reproduce the marketing banners.

Adaptation: use contrast to divide financial context, human actions and detail. Preserve prominent amounts, readable labels, rounded structural sections and compact records. Create an original SpendLock layout, outline lock mark and task-specific hierarchy. Do not copy the bank's logo, slash motif, card artwork, promotional text or mobile navigation.

Proposed palette, visually interpreted rather than sampled brand specifications: yellow #FFD12B; charcoal #222320; off-white #F4F5F5; white #FFFFFF. Green is a small success signal; amber warnings have text and icons so brand yellow does not carry approval status alone. Exact contrast and token values will be verified during implementation.

## A — Overview band

[Image](a-overview-band.png) · [Exact prompt](a-overview-band.prompt.txt)

Charcoal full-width financial overview, white controls and held purchase below, open agent timeline on the right. Strong visual link to the app's account-area treatment. Tradeoff: financial metrics occupy more attention and vertical space than they need for the demo.

## B — Decision first

[Image](b-decision-first.png) · [Exact prompt](b-decision-first.prompt.txt)

Light workspace with a large held-purchase decision and charcoal agent panel. Recommended starting composition for the projected demo: strongest purchase/action hierarchy and clearest separation between Maria and agent. Suggested revision before coding: shrink the right-side bank amount, use the euro symbol with consistent spacing, and replace the extra robot emblem with the same restrained icon vocabulary used elsewhere.

## C — Purchase ledger

[Image](c-purchase-ledger.png) · [Exact prompt](c-purchase-ledger.prompt.txt)

Yellow masthead, compact dark budget section, purchase ledger with an inline expanded approval row, light cart/log detail beside it. Best compact scan of multiple orders. Tradeoff: denser and less immediately dramatic than B for judging.

## Requirements retained across all three

- Maria's controls on the left, real agent/cart activity on the right.
- EUR200 budget, auto-pay strictly below EUR50.
- EUR57.40 paid + EUR89 reserved = EUR146.40 budget used; EUR53.60 remains.
- Bank balance stays independent; fallback/test/stub labels are explicit demonstration examples.
- No frontend agent launch or replay controls.
- Policy editing, Approve/Reject, purchase history, cart details and secondary reset.
- Implemented UI will support captured, held, approved, rejected and refused, plus loading, empty, offline and request-error states.
- Render real backend reasons and logs. Mockup source labels are not a promise of API message text.

## User decision

User authorized direct code iteration on the revised hybrid, with more information hidden behind disclosures. All three individual sidecars remain approved=false because no single image was approved as a literal layout. The implemented direction is recorded in ../surface-brief.md.
