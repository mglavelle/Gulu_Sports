---
name: Gulu Sports
description: "Letter Jacket: felt pennants and chenille patches around a plain, obvious pick'em app."
colors:
  felt: "#16432f"
  felt-deep: "#0f3123"
  felt-ink: "#f4f5f0"
  felt-muted: "#b9cfc2"
  gold: "#f2b632"
  gold-soft: "#fdf1d3"
  gold-ink: "#3d2c00"
  red: "#c8402e"
  red-soft: "#fbe7e3"
  win: "#1e7b4c"
  win-soft: "#e2f2e8"
  royal: "#2f5fd0"
  slate: "#3d4a5c"
  ground: "#f4f5f0"
  surface: "#ffffff"
  surface-2: "#eceee7"
  line: "#d9ddd3"
  ink: "#191c19"
  muted: "#565c53"
  focus: "#2f5fd0"
  hoist: "#191c19"
typography:
  display:
    fontFamily: "Graduate, Archivo, sans-serif"
    fontSize: "2rem"
    fontWeight: 400
    lineHeight: 1
    letterSpacing: "0.01em"
  display-band:
    fontFamily: "Graduate, Archivo, sans-serif"
    fontSize: "clamp(1.9rem, 6vw, 3rem)"
    fontWeight: 400
    lineHeight: 1
    letterSpacing: "0.01em"
  number:
    fontFamily: "Archivo, sans-serif"
    fontSize: "1.35rem"
    fontWeight: 800
    lineHeight: 1
    fontFeature: "tnum"
  headline:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.15rem"
    fontWeight: 750
    lineHeight: 1.15
  title:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 700
    lineHeight: 1.15
  body:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  label:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 800
    letterSpacing: "0.05em"
rounded:
  sm: "6px"
  md: "8px"
  lg: "10px"
  tab: "9px"
  round: "50%"
spacing:
  hairline: "4px"
  list: "0.6rem"
  md: "1rem"
  gutter: "16px"
  row: "56px"
components:
  button-primary:
    backgroundColor: "{colors.felt}"
    textColor: "{colors.felt-ink}"
    rounded: "{rounded.md}"
    padding: "0.6rem 1rem"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.felt-deep}"
    textColor: "{colors.felt-ink}"
  button-gold:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.6rem 1rem"
    height: "44px"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.6rem 1rem"
    height: "44px"
  button-danger:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.red}"
    rounded: "{rounded.md}"
    padding: "0.6rem 1rem"
    height: "44px"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.6rem 0.75rem"
    height: "44px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "1.1rem 1.2rem"
  event-band:
    backgroundColor: "{colors.felt}"
    textColor: "{colors.felt-ink}"
    typography: "{typography.display-band}"
    padding: "1.4rem 16px 0"
  band-tab-active:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.felt}"
    rounded: "{rounded.tab}"
    padding: "0.7rem 1rem"
    height: "44px"
  pick-side:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.4rem 0.65rem"
    height: "{spacing.row}"
  pick-side-chosen:
    backgroundColor: "{colors.gold-soft}"
    textColor: "{colors.ink}"
  pick-side-win:
    backgroundColor: "{colors.win-soft}"
    textColor: "{colors.ink}"
  pick-side-loss:
    backgroundColor: "{colors.red-soft}"
    textColor: "{colors.ink}"
  points-select:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.felt}"
    typography: "{typography.number}"
    rounded: "{rounded.md}"
    width: "76px"
    height: "{spacing.row}"
  points-select-empty:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.muted}"
  standings-row:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0.35rem 0.75rem"
    height: "{spacing.row}"
  standings-row-me:
    backgroundColor: "{colors.gold-soft}"
    textColor: "{colors.ink}"
  savebar:
    backgroundColor: "{colors.felt}"
    textColor: "{colors.felt-ink}"
    padding: "0.8rem 16px"
  badge:
    backgroundColor: "{colors.surface-2}"
    textColor: "{colors.muted}"
    rounded: "{rounded.sm}"
    padding: "0.15rem 0.55rem"
  badge-win:
    backgroundColor: "{colors.win-soft}"
    textColor: "{colors.win}"
  badge-loss:
    backgroundColor: "{colors.red-soft}"
    textColor: "{colors.red}"
  badge-you:
    backgroundColor: "{colors.gold-soft}"
    textColor: "{colors.gold-ink}"
  chenille-patch:
    backgroundColor: "{colors.felt}"
    textColor: "{colors.gold}"
    rounded: "{rounded.round}"
    size: "26px"
---

# Design System: Gulu Sports

## Overview

**Creative North Star: "The Letter Jacket"**

The pool's identity is the rec-room wall of felt pennants and letter-jacket patches, while the screen itself stays an obvious, standard app. Felt green is laid down flat at page scale (top bar, event band, save bar) and everything you operate sits on a pale chalk ground in plain white rows. The world lives in a few drawn objects (tapered pennants, round chenille patches, folder tabs cut out of the felt band, Graduate block-letter titles), never in texture or decoration around the controls.

Density is phone-first and generous for older relatives: one shared 56px row module for pick sides, points selects, standings rows and owner rows; 44px minimum hit targets everywhere else. Every colour has exactly one job, so state reads at a glance without a legend: gold is you, red is locked or lost, green is right, felt is the house. Rank always reads on one fixed scale from zero, so a pennant's length is literally its points.

Confirmed rejections from the direction: the category default of dark navy fantasy cards with a neon accent, and the grey dashboard with one accent. No grain, no gradients, no emoji.

**Key Characteristics:**
- Flat felt shell (top bar, event band, sticky save bar), chalk ground, white rows.
- One colour, one job: gold = you, red = locked/loss, win green = right, royal/slate = pennant cloth only.
- Graduate block letters for titles only; Archivo for everything else, tabular numerals throughout.
- Signature: felt pennants whose length is points from zero, unfurling once on load; chenille "W" patches for weekly wins.
- One shared 56px row module; points spent down as a visible budget.
- Light chalk ground by default; dark mode is deep felt, not black.

## Colors

A flat felt-and-chalk palette where every saturated colour carries a single meaning.

### Primary
- **Rec-Room Felt** (felt): the house colour. Owns the event band, sticky save bar, primary buttons, unpicked pennant cloth, budget chips, squares headers, champion strip, and the auth backdrop. It is the frame, never a status.
- **Deep Felt** (felt-deep): the top bar, primary-button hover, and the week select set into the band. Also the browser theme colour.
- **Felt Chalk** (felt-ink) and **Faded Felt** (felt-muted): primary and secondary text on felt. Inactive band tabs and nav links use Faded Felt and lift to Felt Chalk on hover.

### Secondary
- **Letterman Gold** (gold): means "you / your pick" and nothing else. Your pennant, your bar in the standings, your squares, your initials, the selected side border, and the button that commits your picks. The gold G brand mark is the one identity exception. Its soft tint **Gold Wash** (gold-soft) fills your row, your chosen side, and your takeover feed items; **Gold Thread** (gold-ink) is text on that wash.

### Tertiary
- **Scoreboard Red** (red) with **Red Wash** (red-soft): locked and lost only. Locked flag, losing side, loss badge and cell (struck through), form errors, the live badge.
- **Field Green** (win) with **Win Wash** (win-soft): right and won only. Winning side, win badge and cell, finished squares result, winner square ring, success alerts.
- **Royal Pennant** (royal) and **Slate Pennant** (slate): pennant cloth colours, assigned by tone to non-you pennants. Never used for UI state.

### Neutral
- **Chalk Ground** (ground): page background; also the active folder tab, so the tab reads as cut out of the band.
- **Card White** (surface) and **Bench Grey** (surface-2): rows and cards; Bench Grey for locked rows, table heads, chips, neutral badges.
- **Chalk Line** (line): 1px card borders, 1.5px input/button borders, 2px pick-side borders, spent budget chips.
- **Jacket Ink** (ink) and **Worn Ink** (muted): body text and secondary text.
- **Focus Royal** (focus): the 3px focus outline and input focus border.
- **Hoist Black** (hoist): the 7px pole strip on every pennant.

Dark mode (prefers-color-scheme) re-dyes the same roles rather than inverting: ground #10261c, surface #163126, surface-2 #1c3a2d, line #2a3a31, ink #e8ebe4, muted #a3ad9f, felt #12382a, felt-deep #08180f, red #ef6b57, win #4cc287, royal #6b8ff0, slate #8796ab, focus #8fb0ff, hoist #e8ebe4. Gold stays #f2b632; its wash darkens to #3a2f12 with #fbe3a6 text. On deep-felt ground, felt pennant cloth lifts to #2a6b4d and budget chips to #3f8a63 so felt stays visible on felt.

### Named Rules
**The One Colour, One Job Rule.** Gold is you, red is locked or loss, win green is right, felt is the house. A saturated colour never appears in a second role; if a new state needs colour, it needs a new meaning, not a borrowed one.

**The Pennant Cloth Rule.** Royal and slate exist only as pennant cloth. They are not accents, links, or buttons.

**The Flat Felt Rule.** Felt is laid flat at page scale: no grain, gradients, or textures on felt or ground.

## Typography

**Display Font:** Graduate (with Archivo, sans-serif), self-hosted, OFL
**Body Font:** Archivo variable 100-900 (with ui-sans-serif, system-ui), self-hosted, OFL
**Number Font:** Archivo 800, tabular

**Character:** Graduate's athletic block letters stitch the letter-jacket voice onto titles; Archivo's grotesque does every working job, tabular so scores and points line up in columns.

### Hierarchy
- **Display** (Graduate 400, 2rem, line-height 1, uppercase, 0.01em): page h1, auth title, event names in home rows (1.35rem), champion strip (1.4rem).
- **Display Band** (Graduate 400, clamp(1.9rem, 6vw, 3rem), uppercase): the event name in the felt band.
- **Number** (Archivo 800, 1.35rem base, line-height 1, tabular): scores (1.3rem), points selects, standings points (1.45rem), rank (1rem), stats (1.6rem), squares headers, scorebox (2.2rem).
- **Headline** (Archivo 750, 1.15rem, 1.15): section and card titles (h2).
- **Title** (Archivo 700, 1rem): h3, pick titles, labels at 0.9rem.
- **Body** (Archivo 400, 16px, 1.5, tabular-nums): everything else; meta lines at 0.85rem 600 in Worn Ink.
- **Label** (Archivo 800, 0.75rem, 0.05em, uppercase): table column heads and result-cell labels only; they label data that sits directly beneath them.

### Named Rules
**The Titles-Only Rule.** Graduate sets titles and the Browns answer, nothing else: no buttons, labels, body, or numbers.

**The Honest Zero Rule.** Big numbers use Archivo 800, never Graduate, because Graduate's slashed zero reads as Ø.

## Layout

Single centred column, max-width 1080px with 16px gutters (12px in the top bar on phones), bottom padding 6rem so the sticky save bar never covers the last row. Felt top bar and event band run full-bleed; their inner content shares the same 1080px column. Narrow forms cap at 440px (auth cards at 420px on a full felt backdrop).

The vertical order on an event is fixed: felt band (title, one plain status line with the week select inline, folder tabs), then the pennant strip (max-width 640px), then the points budget line, then pick rows, then the sticky felt save bar. Home is a stack of felt-edged event rows (min-height 76px, 0.6rem apart), not a card wall.

The 56px row module (spacing.row) is shared by pick sides, points selects, locked points, standings rows and takeover owner rows. Lists of rows sit 4px apart (pennants, standings, owners) or 0.6rem apart (pick list, event list). Generic grids use auto-fill minmax(290px, 1fr); two-column pages split 2fr/1fr at 900px.

Breakpoints: 900px (two-column), 720px (save bar detaches and rounds), 640px (phone: brand text and names hide in nav, pennants show top three plus you, event rows stack), 560px (pick rows tighten, points select 62px, Points label goes visually hidden), 430px (team names collapse to abbreviations).

## Elevation & Depth

Flat. Depth comes from colour planes (felt over chalk, white rows on chalk, Bench Grey for locked) and 1px Chalk Line borders, never from shadows. The few box-shadows in the build are rings, not lift: an inset 3px bottom rule on the active nav link, an inset 2px gold ring on chenille patches, inset 3px rings on winning (win) and leading (muted) squares, and the 3px focus halo on inputs. The confidence swap flashes a 4px gold ring that fades over 900ms.

### Shadow Vocabulary
- **Focus halo** (`box-shadow: 0 0 0 3px color-mix(in srgb, var(--focus) 25%, transparent)`): focused inputs and selects, with the border turning Focus Royal.
- **Chenille stitch** (`box-shadow: inset 0 0 0 2px var(--gold)`): the gold edge on weekly-win patches.
- **Result ring** (`box-shadow: inset 0 0 0 3px var(--win)`): the winning square; muted for the currently leading square.
- **Swap flash** (`box-shadow: 0 0 0 4px var(--gold)` to transparent, 900ms): the select that was swapped by a confidence change.

### Named Rules
**The No-Lift Rule.** Nothing floats. Surfaces separate by felt, chalk and a 1px line; shadows are only inset rings or focus.

## Shapes

Gently rounded rectangles in three steps: 6px for badges, chips, cells and squares; 8px for buttons, inputs, pick sides and standings rows (7px for small buttons and nav links); 10px for cards, event rows, the detached save bar and results. Folder tabs round only their top corners (9px 9px 0 0) and take the ground colour so they cut into the felt band. Circles are reserved for people and patches: initials, avatars, chenille patches, the event-row go button.

The one non-rectangular form is the pennant: a right-pointing triangle (clip-path polygon(0 0, 100% 50%, 0 100%)) with a 7px Hoist Black pole strip at its left edge. Standings bars use the same taper at 12px tall. Icons are a drawn SVG sprite on a 24px grid, 2px round-capped strokes, no fill, sized 1.1em.

## Components

### Buttons
Solid, plain, and big enough for a thumb.
- **Shape:** gently rounded (8px), 1.5px border, min-height 44px; small variant 36px with 7px radius.
- **Primary:** felt fill with Felt Chalk text, Archivo 700 0.95rem, padding 0.6rem 1rem. Hover darkens to Deep Felt.
- **Gold:** gold fill with near-black text, used for committing your picks in the save bar. Hover brightens 5%.
- **Secondary:** white with a Chalk Line border; hover borders in Worn Ink. Danger is the same with red text. Ghost drops the border.
- **Focus:** 3px Focus Royal outline, 2px offset. Disabled at 50% opacity.

### Inputs / Fields
- **Style:** white, 1.5px Chalk Line border, 8px radius, 44px min-height, felt caret. Labels sit above in Archivo 700 0.9rem; help text 0.85rem Worn Ink.
- **Focus:** border turns Focus Royal with the 3px focus halo.
- **Error:** red 600 text beneath the field; form-level errors as a red-wash alert.

### Cards / Containers
- **Corner Style:** 10px.
- **Background:** Card White on Chalk Ground; locked rows Bench Grey.
- **Shadow Strategy:** none (see Elevation & Depth).
- **Border:** 1px Chalk Line; you-rows and status-washed items drop the border.
- **Internal Padding:** 1.1rem 1.2rem; flush variant for tables.

### Badges and Cells
Small 6px-radius tags in 0.78rem 700. Neutral Bench Grey; win, loss/locked, and you use their wash with full-strength text. The live badge is solid red with a pulsing dot. Grid cells follow the same washes; loss cells are struck through.

### Navigation
- **Top bar:** Deep Felt, G brand mark plus site name, nav links in Faded Felt 600 0.95rem, 40px tall. Active link is Felt Chalk with a 3px chalk underline. On phones the brand text, your name and sign-out hide and the nav scrolls horizontally.
- **Event band tabs:** folder tabs in Faded Felt 700, 44px; the active tab takes the Chalk Ground colour with felt text and rounded top corners, so it reads as cut into the band.
- **Commissioner subnav:** plain underline tabs on the ground, 3px felt underline when active.

### Pick Row
Two team sides and a points select on one line, on a white 10px row. Each side is a 56px label (2px Chalk Line border, 8px radius) holding logo, team name (abbreviation under 430px), and spread. Choosing a side turns its border gold over a Gold Wash. After kickoff, the result recolours it: win green border on Win Wash or red border on Red Wash, with an uppercase check or cross mark. Locked rows go Bench Grey with a red lock flag in the meta line.

### Points Select
A 76px by 56px select (62px on phones) with a 2px felt border and Archivo 800 felt number. Empty, it reads "Pts" in Archivo 600 Worn Ink with a dashed border so an unassigned value never looks filled. Choosing a value already in use swaps the two, flashes the swapped select with a gold ring, and announces the swap through an aria-live region.

### Points Budget
A line reading "N of N points left" above a row of 14px felt chips (3px radius) that turn Chalk Line as points are spent, updating live as selects change.

### Pennant Strip (signature)
Season leaders as tapered felt pennants, max-width 640px: rank, name ("You" for you), then a flag whose length is points measured from zero, followed by the points value. Your pennant is gold; others are felt, royal or slate cloth by tone; every flag carries the Hoist Black pole strip. On load each flag unfurls once left to right (900ms, cubic-bezier(.16, 1, .3, 1), 70ms stagger) via the Web Animations API, skipped under reduced motion; flags are fully drawn without it. Phones show the top three plus you.

### Standings Row and Chenille Patches
56px rows with rank, name, a 12px tapered bar (gold for you, felt otherwise) and points in Archivo 800 1.45rem. Weekly wins sit beneath the name as 26px round felt patches with a gold "W" in Graduate and a gold stitched edge.

### Save Bar
A full-bleed felt strip stuck to the bottom of the viewport (safe-area aware), Faded Felt status note on the left, gold Save button on the right. From 720px it sits inside the column with 10px corners.

## Do's and Don'ts

### Do:
- **Do** give every saturated colour one meaning: gold (#f2b632) for you, red (#c8402e) for locked/loss, win (#1e7b4c) for right, felt (#16432f) for the house.
- **Do** build list rows on the 56px row module and keep every tap target at least 44px.
- **Do** draw rank on one scale from zero: a pennant or bar's length is its points.
- **Do** set titles in Graduate uppercase and every number in Archivo 800 with tabular numerals.
- **Do** keep felt flat and full-bleed at page scale: top bar, event band, save bar.
- **Do** use the drawn 2px-stroke SVG sprite for icons and guard motion behind prefers-reduced-motion.
- **Do** make dark mode deep felt (#10261c ground), not black.

### Don't:
- **Don't** use dark navy fantasy cards with a neon accent, or a grey dashboard with one accent.
- **Don't** use gold for decoration or generic calls to action; the gold G brand mark (and favicon) is the single identity exception.
- **Don't** use royal or slate anywhere but pennant cloth.
- **Don't** set numbers in Graduate; its slashed zero reads as Ø.
- **Don't** add grain, gradients, or drop shadows to felt or rows.
- **Don't** use emoji or glyph characters as icons.
- **Don't** let an empty points select look filled; empty is dashed, muted, and reads "Pts".
