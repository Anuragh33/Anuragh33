---
name: Anuragh33 GitHub Profile
description: Distilled minimal dual-mode visual profile for github.com/Anuragh33
colors:
  dark-card: "#0f141c"
  dark-border: "#212836"
  dark-ink: "#f0f6fc"
  dark-sub: "#9fb1c6"
  dark-muted: "#7d8fa6"
  dark-accent: "#58a6ff"
  light-card: "#f8fafc"
  light-border: "#dce3ec"
  light-ink: "#0f172a"
  light-sub: "#475569"
  light-muted: "#52637a"
  light-accent: "#0969da"
typography:
  display:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.5
  mono:
    fontFamily: "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
    fontSize: "11px"
    fontWeight: 400
    lineHeight: 1.4
rounded:
  card: "12px"
  cell: "2.5px"
spacing:
  card-pad: "36px"
---

# Design System: Anuragh33 GitHub Profile

## Overview

**Creative North Star: "Quiet Clarity"**

Distilled from a multi-plate blueprint layout down to two self-hosted, theme-adaptive SVGs (`banner` and `activity`) plus native GitHub Markdown for the shipped product table and links. Every element earns its pixel: generous whitespace, native GitHub typography and link behavior, zero decorative noise, and zero third-party card failures.

**Key Characteristics:**
- Two self-hosted SVGs (`banner-{dark,light}.svg` and `activity-{dark,light}.svg`) synced daily via GitHub Actions.
- Single calm blue accent (`#58a6ff` dark / `#0969da` light) on native GitHub-aligned dark/light neutrals.
- Native Markdown table for the 6 shipped products so links stay accessible, searchable, and legible on any screen width.

## Colors

### Primary
- **GitHub Signal Blue** (`#58a6ff` dark / `#0969da` light): Role headline, subtle 9-bar acoustic motif, and contribution intensity ramp.

### Neutral
- **Dark Surface & Ink** (`#0f141c` card, `#212836` border, `#f0f6fc` ink, `#9fb1c6` sub, `#7d8fa6` muted).
- **Light Surface & Ink** (`#f8fafc` card, `#dce3ec` border, `#0f172a` ink, `#475569` sub, `#52637a` muted).

## Typography

Native system sans (`-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif`) for headings and prose, paired with monospace strictly for contribution counts, month labels, and percentages.

## Layout

Single-column vertical flow inside GitHub's README container:
1. Full-width identity banner (`840×168`)
2. Centered inline link strip (`anuragh.fyi · LinkedIn · Email · Repositories`)
3. Scannable 6-row `Shipped` table in native Markdown
4. Full-width `Activity` heatmap + language bar (`840×186`)
5. One-line personal footer

## Do's and Don'ts

### Do:
- **Do** keep total visual assets minimal (banner + activity) and let native GitHub Markdown carry links and tables.
- **Do** keep all dark and light text pairs `≥ 4.5:1` WCAG AA contrast.

### Don't:
- **Don't** add heavy multi-card grids, glowing neon borders, eyebrow badges, or external third-party stats widgets.
