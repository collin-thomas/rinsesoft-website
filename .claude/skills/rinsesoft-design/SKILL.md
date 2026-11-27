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

## Advice from @charles.unemployed

Mined from 40 of the channel's 57 shorts (transcripts read in November 2026). Rules are paraphrased. Ones that conflict with the current site are marked as open questions, not instructions.

### Color

- 60/30/10: about 60% background, 30% a lighter or darker shade of that background for surfaces, 10% accent.
- The accent goes only on what you want clicked. Squint test: if more than one thing stands out, it is overused. Use less than you think.
- Keep the two base colors quiet so the accent can be loud. It should be the brightest color on the page.
- When two colors compete, lower the chroma of one instead of changing both.
- Tint neutrals slightly toward the brand hue; pure grey looks default. On a colored or dark surface, tint the text toward that surface instead of using pure white or black.
- Keep one hue across a color ramp. Build ramps in OKLCH so equal lightness looks equal.
- Prefer alpha borders (`rgb(0 0 0 / 0.12)`) so they sit on any background.
- Low-contrast text is a common tell. Check it.

### Typography

- Left-align paragraphs. Body at regular weight. Headlines get a tighter line height than body.
- Sentence case for labels and buttons.
- Balance headline wraps; no widows.
- Tabular numerals wherever digits align; right-align numbers in tables.
- Curly quotes and apostrophes. `text-underline-offset` around 0.2em.
- Match icon stroke weight to adjacent text and keep one icon set.
- Use monospace only where it is functionally needed.

### Spacing and layout

- Group by proximity before boxes and dividers. No box inside a box.
- Nested radii: inner radius = outer radius minus padding.
- More horizontal than vertical padding in buttons. More space above a heading than below it.
- Align mixed text sizes on the baseline. Trust optical alignment over pixel values.
- `100dvh`, not `100vh`. Reserve space so nothing jumps on load.
- Use familiar layouts. Settle layout and flow before fonts and color.

### Hero

- One title, one idea, one clear primary action.
- A specific headline beats a generic one.
- No pill, badge, or eyebrow above the headline unless it carries real information.
- Show the real product or process. A background must relate to the subject or go.

### Components

- Shadows: several small layered ones, tinted toward the page color, never one large black blur.
- Button labels say what happens. Never "Submit".
- Never ship a native `<select>` with only padding and a border. The browser draws its arrow flush against the right edge and ignores the padding. Set `appearance: none`, add right padding of about 3rem, and draw a chevron as a `background-image` positioned `right 1rem center`, in the text color. Add `text-overflow: ellipsis` for long options and check it at phone width.
- Labels above fields; a placeholder is not a label. Inputs at 16px or more on phones.
- Forms: confirm progress immediately, hold errors until the person is done with the field.
- Hover styles inside `@media (hover: hover)`; give touch its own `:active` state.
- Social proof must be real and specific, or absent.

### Tells that a page was AI-generated

One alone is fine. A page that stacks many is the giveaway.

- Purple or dark gradient heroes, blurry glows, liquid glass, everything in a bordered card.
- Pills or tags above the headline, pulsing "live" dots, small dots between words, sparkle icons.
- Numbered section labels such as "01 /", three icon cards in a row, colored left borders on cards, dividers everywhere.
- Decorative flowcharts, diagrams, or fake UI mock-ups.
- One italic word in a headline, Instrument Serif, heavy monospace, strongly negative letter spacing.
- Arrows on every button, all-caps eyebrows on every section, periods at the end of titles.
- Sections fading in on scroll, endless marquees.
- Copy: made-up stats, two-word sentences, the words "quiet" and "real", redundant labels.
- Cream backgrounds and many opacities of one color.

### Motion

- UI animation under 300ms; exits about 20% shorter than entrances; ease-out in, ease-in-out for moves.
- Popovers grow from their trigger, starting near scale 0.95.
- The more often something is used, the less it should animate. Respond within 400ms.

### Open questions for this site

The channel would flag these, and Collin has not asked to change them. Raise them before acting:

- Inter is on his "AI-looking fonts" list. His alternatives are mostly paid foundry faces (Switzer is a free one).
- Headings end with periods and use tight negative tracking across the site.
- Every section has an all-caps eyebrow, and several buttons carry arrows.
- The page background is an off-white close to "cream".
- The homepage has a row of three cards.
