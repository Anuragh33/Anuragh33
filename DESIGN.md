---
name: Anuragh33 GitHub Profile
description: Prussian Cyanotype engineering blueprint system for Anuragh Ragidimilli's GitHub overview
colors:
  prussian-ground: "#0a2440"
  prussian-bay: "#0f3154"
  prussian-deep: "#081d34"
  prussian-grid-minor: "#153d66"
  prussian-grid-major: "#1f5387"
  chalk-ink: "#f2f8ff"
  drafting-sub: "#b4d4ee"
  drafting-muted: "#8ab2d6"
  drafting-line: "#c9e0f5"
  drafting-cyan: "#67e8f9"
  signal-amber: "#f59e0b"
  vellum-ground: "#edf4fb"
  vellum-bay: "#f6faff"
  vellum-deep: "#e1edf8"
  vellum-ink: "#081e36"
  vellum-sub: "#1a3c5e"
  vellum-muted: "#315173"
  vellum-cyan: "#035982"
  vellum-amber: "#8a3c06"
typography:
  display:
    fontFamily: "'DIN Alternate', 'Avenir Next', 'Futura', 'Bahnschrift', 'Helvetica Neue', Arial, sans-serif"
    fontSize: "17px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "0.03em"
  title:
    fontFamily: "'DIN Alternate', 'Avenir Next', 'Futura', 'Bahnschrift', 'Helvetica Neue', Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "0.03em"
  metric:
    fontFamily: "'DIN Alternate', 'Avenir Next', 'Futura', 'Bahnschrift', 'Helvetica Neue', Arial, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "0em"
  spec-mono:
    fontFamily: "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
    fontSize: "10px"
    fontWeight: 700
    lineHeight: 1.35
    letterSpacing: "0.05em"
  micro-mono:
    fontFamily: "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
    fontSize: "8.2px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "0.04em"
rounded:
  none: "0px"
spacing:
  grid-minor: "16px"
  grid-major: "80px"
  plate-gap: "6px"
  frame-inset: "5px"
components:
  contact-stamp-primary:
    backgroundColor: "#422906"
    textColor: "{colors.signal-amber}"
    typography: "{typography.title}"
    rounded: "{rounded.none}"
    padding: "10px 15px"
    width: "214px"
    height: "48px"
  contact-stamp-secondary:
    backgroundColor: "{colors.prussian-bay}"
    textColor: "{colors.chalk-ink}"
    typography: "{typography.title}"
    rounded: "{rounded.none}"
    padding: "10px 15px"
    width: "214px"
    height: "48px"
  elevation-plate:
    backgroundColor: "{colors.prussian-bay}"
    textColor: "{colors.chalk-ink}"
    typography: "{typography.spec-mono}"
    rounded: "{rounded.none}"
    width: "436px"
    height: "318px"
  mechanical-plate:
    backgroundColor: "{colors.prussian-bay}"
    textColor: "{colors.chalk-ink}"
    typography: "{typography.title}"
    rounded: "{rounded.none}"
    width: "214px"
    height: "208px"
  telemetry-title-block:
    backgroundColor: "{colors.prussian-deep}"
    textColor: "{colors.chalk-ink}"
    typography: "{typography.metric}"
    rounded: "{rounded.none}"
    width: "436px"
    height: "342px"
---

# Design System: Anuragh33 GitHub Profile

## Overview

**Creative North Star: "The Prussian Cyanotype Plate"**

This design system treats `github.com/Anuragh33` as a precision-drafted engineering blueprint sheet rather than a dark-mode SaaS dashboard or a monochrome CLI text profile. Every shipped local-first desktop AI product is rendered as an orthographic input-to-output technical drawing—complete with architectural dimension ticks, leader callouts, double-ruled outer borders, and cardinal midpoint registration marks—while live GitHub telemetry and the engineering bill of materials are inked straight into a ruled title block with zero rounded SaaS stat cards.

The system ships dual-mode native vector plates committed directly in the repository (`assets/*-dark.svg` and `assets/*-light.svg`) switched automatically via `<picture>` `prefers-color-scheme`: drenched Prussian Cyanotype for GitHub Dark mode and high-contrast Daylight Blueprint Vellum for GitHub Light mode.

**Key Characteristics:**
- Drenched cyanotype ground with a 16px/80px drafting grid and sharp 0px architectural corners throughout.
- Orthographic input-to-output product schematics (waveforms, MacBook notch cutaways, filmstrips, split-pane PTYs, cursor marquees) instead of stock icons or decorative chrome.
- Surgical two-spot amber discipline (`anuragh.fyi` primary stamp + peak telemetry callouts only).
- Zero fragile third-party stats widgets; live GraphQL metrics regenerate daily via GitHub Actions.

## Colors

The palette commits fully to drenched cyanotype blue (dark) and daylight drafting vellum (light), reserving warm signal amber as a rare focal marker and keeping every small text token above WCAG AA (`≥ 4.5:1`).

### Primary
- **Drafting Cyan** (`prussian` dark `#67e8f9` / `vellum` light `#035982`): Active signal vectors, orthographic routing arrows, figure numbers, harmonic waveforms, and streak metrics.

### Secondary
- **Signal Amber** (`prussian` dark `#f59e0b` / `vellum` light `#8a3c06`): Strictly reserved for two high-value focal points—the primary `anuragh.fyi` contact stamp and peak contribution telemetry (`PEAK 103`, `SURVEY PEAK`).

### Neutral
- **Prussian Cyanotype Ground / Bay / Deep** (`#0a2440`, `#0f3154`, `#081d34`): Layered architectural blueprint surfaces for GitHub Dark mode, gridded with `#153d66` minor and `#1f5387` major hairlines.
- **Chalk Ink & Drafting Lines** (`#f2f8ff`, `#b4d4ee`, `#8ab2d6`, `#c9e0f5`): Crisp white/ice-blue typography and double-rule drafting borders on dark cyanotype.
- **Daylight Blueprint Vellum** (`#edf4fb`, `#f6faff`, `#e1edf8`) with **Prussian Vellum Ink** (`#081e36`, `#1a3c5e`, `#315173`): High-contrast light-mode paper and ink surfaces verified `≥ 4.5:1` across every label.

### Named Rules
**The Two-Amber Rule.** Signal amber appears exclusively on the primary `anuragh.fyi` contact stamp and peak contribution telemetry (`PEAK 103` / `SURVEY PEAK`). Never use amber on secondary badges, arrows, stack labels, or language segments—its rarity is what makes the primary action and peak output readable at a glance.

**The AA Drafting Floor Rule.** Every readable text color in both Dark Cyanotype and Daylight Blueprint Vellum must clear `≥ 4.5:1` contrast against `bg`, `bay`, and `bay_deep` (verified automatically by `scripts/generate_assets.py` checks).

## Typography

**Display Font:** `'DIN Alternate', 'Avenir Next', 'Futura', 'Bahnschrift', 'Helvetica Neue', Arial, sans-serif` (geometric architectural sans; never opens with platform UI defaults).
**Label/Mono Font:** `'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace` (used strictly for coordinates, figure codes, measurements, technical specs, and dates).

**Character:** Tight-tracked uppercase geometric display lettering anchors plate titles and headline telemetry, paired with crisp technical monospace strictly where engineering notation belongs.

### Hierarchy
- **Display** (700, 17px, 1.2 line-height, +0.45px tracking): Main blueprint title strip (`ANURAGH RAGIDIMILLI — FULL-STACK AI & LOCAL-FIRST DESKTOP ENGINEER`).
- **Metric** (700, 26px, 1.05 line-height): Large tabular telemetry figures (`779`, `12D`, `103`) inside the ruled title block.
- **Title** (700, 12–13px, 1.25 line-height): Contact stamps, small plate headings (`SHORTLY`, `NEURALTERM`, `POINTERSENSE`, `OLIVER`), and BOM rows.
- **Spec Mono** (700, 9–10.4px, +0.45–0.55px tracking): Figure tabs (`FIG. 01 // ...`), enterprise credentials strip, and section headers.
- **Micro Mono** (600, 7.2–8.8px): Dimension callouts, coordinates (`X: 840 / Y: 12`), survey dates (`APR 11`, `JUN 11`), and footer specs.

### Named Rules
**The Data-Only Mono Rule.** Monospace is reserved for figure numbers, coordinates, measurements, terminal strings, dates, and technical stack specs—never used as a blanket decorative costume for primary headings.

## Layout

Plates compose inside GitHub's ~848–896px desktop README column using explicit pixel `width` attributes (`838`, `416`, `206`) paired with GitHub's responsive `max-width: 100%; height: auto` behavior:

- **Desktop (`≥ 960px`):** Full-width header plate (`838px`) → 4 corner-bracketed contact stamps (`4 × 206px`) → 2 monumental flagship elevations (`2 × 416px` for Vani & NotchHub) → 4 mechanical app plates (`4 × 206px` for SHORTLY, NeuralTerm, PointerSense, Oliver) → 2 sibling telemetry & survey plates (`2 × 416px` for `FIG. 07` 52-Week Survey + Stack BOM and `FIG. 08` Architectural Title Block).
- **Mobile (`390px`):** Every `416px` plate expands cleanly to 100% phone width stacked 1-up, and `206px` stamps/plates wrap cleanly at readable scale (~206×46px tap targets) with zero horizontal clipping or micro-text compression.

## Elevation & Depth

This system uses **zero drop shadows and zero glass blur**. Depth is communicated purely through flat tonal layering (`bg` → `bay` → `bay_deep`), crisp 0.7px–1.25px drafting rules, and grid recession (`grid-minor` 16px vs `grid-major` 80px).

### Named Rules
**The Zero-Glow Rule.** Never add blurred neon halos, gradient text, or soft SaaS shadows. Optical hierarchy comes from line weight, surface value contrast, and architectural framing.

## Shapes

Every container, title block, diagram frame, and bar segment uses **sharp 0px corners (`rx="0"`)** with consistent double-rule outer frames (`1.25px` outer + `0.7px` inset at `5px`) and cardinal midpoint registration ticks. Circles appear only where the physical or functional object requires one (MacBook camera lenses, Pomodoro timer arc, acoustic peak node dots). Interactive arrows are drawn as crisp single-weight `<path>` northeast vectors (`1.35px` stroke, mitered join)—never Unicode `↗` glyphs.

## Components

### Contact Stamps (`stamp-*.svg`)
Tactile corner-bracketed architectural stamps (`214×48px`) providing clickable primary and secondary navigation.
- **Shape:** Sharp 0px inner plate bordered at `1px`, wrapped in `7px` outer corner registration brackets.
- **Primary (`anuragh.fyi`):** Signal amber border, brackets, text, and vector arrow over translucent amber tint (`#422906` dark / `#fef3c7` light).
- **Secondary (`LinkedIn`, `Email`, `69 Repos`):** Chalk drafting border and brackets with cyan northeast vector arrow.

### Monumental Elevation Plates (`fig01-vani`, `fig02-notchhub`)
Full-detail orthographic diagrams (`436×318px`) anchored by top and side architectural dimension arrows, a ruled figure label tab (`308–312px`), directional cyan input-to-output signal vectors, and a ruled technical spec footer.

### Mechanical App Plates (`fig03`–`fig06`)
Compact blueprint plates (`214×208px`) inside a unified double-rule `sheet_frame`, carrying a numbered index cell (`03`–`06`), geometric title + drafted vector arrow, orthographic input-to-output diagram, and bottom tech spec rule.

### Telemetry & Survey Plates (`fig07-survey`, `fig08-telemetry`)
Sibling `436×342px` architectural plates: `FIG. 07` plots the live 53-week GitHub contribution matrix with two diverging dated survey station flags (peak day in amber, longest streak in cyan) above a ruled 3-row Engineering Bill of Materials; `FIG. 08` presents the ruled architectural title block (Contributions, Longest Streak, Peak Output, cyanotype language proportion bar, dynamic repository count, sync date, and personal closing stamp).

## Do's and Don'ts

### Do:
- **Do** keep sharp 0px corners, double-rule outer framing, and the 16px/80px blueprint grid across every new plate.
- **Do** draw every product's actual directional input-to-output mechanism using orthogonal cyan signal vectors and authored `<path>` arrows.
- **Do** verify every dark and light text color passes `≥ 4.5:1` WCAG AA contrast before committing regenerated SVGs.
- **Do** regenerate live telemetry through `scripts/generate_assets.py` so repo counts, streak dates, and language shares never go stale.

### Don't:
- **Don't** introduce rounded SaaS bento cards, eyebrow pills above headings, gradient text, blurred glow halos, or one-sided colored accent bars.
- **Don't** spend signal amber (`#f59e0b` / `#8a3c06`) anywhere outside the `anuragh.fyi` primary stamp and peak telemetry callouts.
- **Don't** use Unicode `↗` or emoji as UI icons inside SVGs, and don't add third-party external stats cards that can break or time out.
