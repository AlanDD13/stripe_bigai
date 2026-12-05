---
name: "SpendLock AI"
description: "A spending firewall for your agent."
colors:
  yellow: "#f6ca38"
  yellow-hover: "#edbd21"
  ink: "#242622"
  muted: "#65695f"
  line: "#e6e8e1"
  surface: "#fff"
  page: "#f3f4f1"
  activity: "#ebede7"
  success: "#22613d"
  success-soft: "#eaf5e9"
  warning: "#805207"
  warning-soft: "#fbeac0"
  danger: "#a5332e"
  danger-soft: "#fbecea"
  neutral-status: "#5d6457"
  neutral-soft: "#edf0e9"
  field: "#fafbf8"
  field-border: "#ced2c6"
  secondary-border: "#c9cdbf"
  secondary-hover: "#ecefe5"
  focus: "#816108"
typography:
  headline:
    fontFamily: "'Manrope Variable', 'Segoe UI', sans-serif"
    fontSize: "27px"
    fontWeight: 750
    lineHeight: 1.3
    letterSpacing: "-0.8px"
  title:
    fontFamily: "'Manrope Variable', 'Segoe UI', sans-serif"
    fontSize: "18px"
    fontWeight: 750
    letterSpacing: "-0.4px"
  body:
    fontFamily: "'Manrope Variable', 'Segoe UI', sans-serif"
    fontSize: "14px"
    lineHeight: 1.7
  label:
    fontFamily: "'Manrope Variable', 'Segoe UI', sans-serif"
    fontSize: "12px"
    fontWeight: 700
  amount:
    fontFamily: "'Manrope Variable', 'Segoe UI', sans-serif"
    fontSize: "30px"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.6px"
rounded:
  track: "4px"
  chip: "6px"
  control: "8px"
  inset: "12px"
  panel: "16px"
spacing:
  compact: "8px"
  control: "12px"
  module: "20px"
  panel: "24px"
  page-inline: "48px"
components:
  button-primary:
    backgroundColor: "{colors.yellow}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "12px 17px"
  button-primary-hover:
    backgroundColor: "{colors.yellow-hover}"
  button-secondary:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "12px 17px"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.control}"
    padding: "12px 17px"
  field:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "12px 13px"
  chip-warning:
    backgroundColor: "{colors.warning-soft}"
    textColor: "{colors.warning}"
    rounded: "{rounded.chip}"
    padding: "6px 7px"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.panel}"
  header:
    backgroundColor: "{colors.yellow}"
    textColor: "{colors.ink}"
  policy-disclosure:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.panel}"
    padding: "19px 22px"
---

# Design System: SpendLock AI

## Overview

**Creative North Star: "Human control, clearly framed"**

Sunflower yellow establishes the SpendLock identity; a charcoal budget surface and quiet white modules make money and decisions easy to distinguish. Manrope, compact purchase rows and softly rounded controls give this spending workspace a direct, approachable character.

Supporting evidence uses progressive disclosure so the visible decision stays clear. This is an original SpendLock system inspired by the approved banking palette; it carries no borrowed bank identity or assets.

**Key Characteristics:**
- Yellow identity and primary actions.
- Charcoal financial emphasis, white controls, muted activity surfaces.
- Compact readable amounts and expandable supporting evidence.

## Colors

### Primary

Sunflower yellow anchors the header, approval actions and paid-budget progress. Its darker hover value gives buttons a restrained response.

### Secondary

Forest green, warm amber and muted red communicate confirmed, held and refused outcomes. Their pale companions sit behind compact labeled status chips.

### Neutral

Charcoal carries main text and the budget module. Sage-tinted page and activity surfaces, white modules, muted text and fine pale dividers create separation without decoration. Field and focus tokens distinguish editable controls and keyboard location.

**The Color Has a Job Rule.** Use yellow for identity and primary actions; use green, amber and red for labeled outcome states.

## Typography

Manrope Variable is bundled locally; Segoe UI and sans-serif are fallbacks. Main headings are compact and heavy, rather than oversized display typography. Headline, title, body, label and amount roles in frontmatter reflect the shipped page heading, section heading, decision evidence, form label and budget amount respectively; they are sampled roles, not a universal type scale.

The page headline becomes 24px and the budget amount 28px on mobile. Buttons use 13px at weight 750; purchase names use 15px at weight 750. Money and timestamps use tabular numerals. Secondary operational metadata varies by context; it is not a new display or eyebrow role.

## Layout

Centered header and workspace containers stop at 1504px. Desktop uses 48px horizontal padding and a 1.85:1 main grid with a 24px gap. Within each column, modules are separated by 20px. Panel headings usually use 24px padding; purchase rows use a tighter grid with aligned amounts, status and chevrons.

At 1180px, outer padding becomes 28px, the grid becomes 1.65:1 and its gap 18px. At 900px, the main grid stacks and supporting modules share two columns. At 620px, the header wraps, workspace padding becomes 16px, supporting modules stack, and purchase badges move below names. At 1600px and wider the workspace top padding increases to 42px. Long backend content wraps; supporting history scrolls inside its bounded region.

## Elevation & Depth

**The Flat Surface Rule.** Separate modules through surface tone, spacing and fine borders; the implementation uses no box shadows.

The service menu layers with positioning and a fine border. Held purchase details receive a pale warm fill and inset outline. Neither treatment establishes a general raised-card style.

## Shapes

Structural panels have 16px corners, inset surfaces 12px, buttons and fields 8px, and status chips 6px. Fine one-pixel borders distinguish fields, secondary actions and ledger rows. Icons use inline SVG with rounded strokes (1.7px) and joins, typically 16–24px; the brand lock is larger.

## Components

### Buttons

Primary actions use yellow with charcoal text; secondary actions have a transparent surface and a fine neutral border; quiet actions use muted text. All share 8px corners, 12px by 17px padding, a 44px minimum height and weight 750. Background transitions take 150ms ease-out. Disabled buttons use opacity .48 and a not-allowed cursor. Keyboard focus is a 3px outline with a 4px offset. Approval buttons adapt to fill mobile action rows.

### Chips

Compact labeled outcomes use pale semantic fills with darker text and matching SVG icons. They have 6px corners, 6px by 7px padding and 10px heavy text, reduced to 9px on mobile. They report status and are not selectable filters.

### Cards / Containers

White panels are flat and borderless at the outer edge. The budget module is charcoal with light text; the activity module uses the muted activity surface. Ledger rows rely on dividers and open-state fills instead of nested floating cards.

### Inputs / Fields

Fields use a pale fill, a fine field-border stroke, 8px corners and 12px by 13px padding. Text is 14px. Labels sit above fields; inline error text uses the danger color. Focus follows the common outline. Textareas resize vertically with a 95px minimum height.

### Navigation

The yellow header carries the lock wordmark, workspace name, connection state and service disclosure. It has an 82px minimum desktop height, becoming a wrapping 105px mobile header. There is no tab bar or sidebar navigation to extrapolate.

### Disclosures

Native details/summary controls reveal policy, budget breakdown, service modes, bank explanation, item descriptions and full activity. A compact summary combines an icon, descriptive label and chevron; chevrons rotate when opened with a 180ms transition. Purchase rows use a button with aria-expanded and the same visual grammar. Preserve the underlying disclosure semantics. Reduced-motion preferences disable animations and transitions.

## Do's and Don'ts

### Do:
- **Do** pair status color with text and an icon.
- **Do** preserve visible keyboard focus and the reduced-motion override.
- **Do** use tabular numerals for money and timestamps.
- **Do** allow controls and supporting modules to reflow on small screens.

### Don't:
- **Don't** use the brand yellow as a substitute for outcome labels.
- **Don't** add drop shadows to the established flat module language.
- **Don't** replace inline SVG icons with emoji or icon-font glyphs.
