---
name: rinsesoft-design
description: Visual and interaction design rules for the Rinsesoft website and other Rinsesoft-built pages. Use before changing layout, color, typography, hero sections, cards, buttons, navigation, motion, or decoration, and when reviewing whether a page looks corporate rather than AI-generated.
---

# Rinsesoft design guidance

Local guidance for Claude. It combines the Bascik UI and UX skills (repository-only in the Bascik repo, branch `bascik-design-skills`, `.github/skills/bascik-ui` and `bascik-ux`), the Bascik template design contract (`create/TEMPLATE-DESIGN.md`), decisions Collin has made on this site, and advice mined from the YouTube channel `@charles.unemployed`. The general rules also live in the user-level `ui-ux-design` skill (`~/.claude/skills/ui-ux-design`) for other projects. Pair this file with the brand writing guide in `.github/instructions/rinsesoft-brand-writing.instructions.md`.

## Direction for this site

Mature, institutional, quiet. A mid-market executive should read it as an established firm, not a startup landing page or an AI-generated template. Off-white paper, dark green ink, white panels, hairline rules, Inter.

## Color

- Two base tones and one accent. The lime green (`--accent`) is a signal, not a theme.
- The accent appears only on: the header "Let's talk" button, the hover state of a primary action button, the footer social hover (Collin's circle highlight, keep it), and the logo itself.
- Never use the accent for washes, glows, gradients, borders, underlines, dots, icons, or card hover states. Use ink (`--text-main`) or `--border-strong` for those.
- One dark ink panel per page at most (the closing call to action). On it, the action is a white button that turns accent on hover.
- Check contrast on every surface. Lime on off-white fails as text or as a thin line.

## Decoration: what Collin has rejected as AI tropes

- Status dots before eyebrows or labels.
- Circuit, node-and-line, or grid-line backgrounds, and animated "trace" lines.
- Identical decorative glyphs repeated on every card.
- Accent radial washes, diagonal hatching, and soft gradient panels.
- Any ornament that carries no information. If it can be removed without losing meaning, remove it.

Show real substance instead: the actual process, the actual deliverable, a real photo.

## Hierarchy and layout

- Make the most important thing visibly dominant. One h1, one primary action per view.
- Group with spacing and hairline rules before reaching for cards. Reserve bordered white panels for content that is genuinely a unit (the engagement panel, service cards, engagement steps).
- Flat surfaces. A 1px border and at most a barely visible shadow. No glass, gloss, or bevels.
- Left-aligned text. The footer is a structured two-column block, not a centered stack.
- Process steps are for executives: number, short title, one short sentence. No deliverable lists or delivery mechanics. Numbers are for real sequences only, never as decoration on cards or section labels.
- Let headings wrap naturally (`text-wrap: balance`); do not hide or truncate required copy.

## Typography

- Inter, self-hosted, `font-display: optional`. Tabular figures for step numbers and comparable numbers.
- Tight tracking on large headings only. Small uppercase eyebrows are labels; keep them short and do not decorate them.

## Motion and interaction

- No animation on above-the-fold content at load. The homepage currently has no decorative animation at all; keep it that way.
- Buttons and links get clear hover and focus states. Underlines thicken in ink on hover.
- Semantic HTML first. Everything essential works without JavaScript and without hover.
- Respect `prefers-reduced-motion`. 44px minimum touch targets.

## Review checklist

1. Count the green. If it shows up anywhere outside the list above, remove it.
2. Remove any element that is decoration only.
3. Check desktop (1440), tablet (900), and phone (375 to 390) widths.
4. Check keyboard focus, long headings, and the page with JavaScript disabled.
5. Run `npm run check` and `npm test` (set `PLAYWRIGHT_CHANNEL=chrome` if Playwright's bundled Chromium is not installed).

## General rules and the slop check

The general rules, the catalog of generated-looking patterns, and the exact CSS values live in the user-level `ui-ux-design` skill (`~/.claude/skills/ui-ux-design`). Load it for any design work here. Before calling design work done, build and run its checker:

```sh
node ~/.claude/skills/ui-ux-design/scripts/slop-check.mjs dist
```

## Open questions for this site

The channel would flag these, and Collin has not asked to change them. Raise them before acting:

- Inter is on his "AI-looking fonts" list. His alternatives are mostly paid foundry faces (Switzer is a free one).
- Headings end with periods and use tight negative tracking across the site.
- Every section has an all-caps eyebrow, and several buttons carry arrows.
- The page background is an off-white close to "cream".
- The homepage has a row of three cards.
- The core headline ("Stronger operations. Greater capacity to grow.") and several section headings are two short sentences, which the checker reports as a tell. Collin has confirmed the headline is core messaging and stays.
- Hover styles are not wrapped in `@media (hover: hover)`, and copy uses straight apostrophes.
