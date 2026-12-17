#!/usr/bin/env python3
"""
Prussian Cyanotype Plate SVG Generator for github.com/Anuragh33.
Produces dark (Prussian Cyanotype) and light (Daylight Blueprint Vellum) vector plates
with zero external dependencies so it runs identically locally and in GitHub Actions.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SNAPSHOT_PATH = ROOT / "scripts" / "stats_snapshot.json"

# Geometric architectural sans ahead of fallback (no platform -apple-system display default)
DISPLAY_SANS = "'DIN Alternate', 'Avenir Next', 'Futura', 'Bahnschrift', 'Helvetica Neue', Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0a2440",
        "bay": "#0f3154",
        "bay_deep": "#081d34",
        "grid_minor": "#153d66",
        "grid_major": "#1f5387",
        "line": "#c9e0f5",
        "line_dim": "#6a95be",
        "line_faint": "#2a5680",
        "ink": "#f2f8ff",
        "ink_sub": "#b4d4ee",
        "ink_muted": "#8ab2d6",
        "cyan": "#67e8f9",
        "cyan_mid": "#22d3ee",
        "cyan_soft": "#38bdf8",
        "amber": "#f59e0b",        # Strictly reserved for anuragh.fyi stamp & peak telemetry
        "amber_fill": "#422906",
        "heat0": "#0c2b4a",
        "heat1": "#164875",
        "heat2": "#216da8",
        "heat3": "#38bdf8",
        "heat4": "#67e8f9",
        "peak": "#f59e0b",
        # Cyanotype monochromatic ink ramp for language bar (no unauthorized amber!)
        "lang_palette": "#67e8f9,#38bdf8,#93c5fd,#5eead4,#cbd5e1,#7dd3fc",
    },
    "light": {
        "bg": "#edf4fb",
        "bay": "#f6faff",
        "bay_deep": "#e1edf8",
        "grid_minor": "#d6e5f3",
        "grid_major": "#b8d0e8",
        "line": "#123a63",
        "line_dim": "#3a638c",
        "line_faint": "#8eb0cf",
        "ink": "#081e36",          # >14:1 contrast on #e1edf8 / #f6faff
        "ink_sub": "#1a3c5e",      # >9:1 contrast on #e1edf8 / #f6faff
        "ink_muted": "#315173",    # ~6.8:1 WCAG AA+ contrast on #e1edf8 / #f6faff
        "cyan": "#035982",         # ~6.4:1 WCAG AA+ contrast on #e1edf8 / #f6faff
        "cyan_mid": "#075985",
        "cyan_soft": "#0284c7",    # Graphical bars/fills only
        "amber": "#8a3c06",        # ~6.5:1 WCAG AA+ contrast — strictly anuragh.fyi & peak telemetry
        "amber_fill": "#fef3c7",
        "heat0": "#dde9f5",
        "heat1": "#b3d4f0",
        "heat2": "#60a5dc",
        "heat3": "#0284c7",
        "heat4": "#0c4a6e",
        "peak": "#92400e",
        "lang_palette": "#0c4a6e,#0369a1,#0284c7,#0f766e,#334155,#38bdf8",
    },
}

GRAPHQL_QUERY = """
{
  user(login: "Anuragh33") {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        name
        isPrivate
        stargazerCount
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

EXCLUDED_LANGS = {"HTML", "CSS", "SCSS", "Shell", "Makefile", "Mako", "Dockerfile", "PLpgSQL"}
MONTH_NAMES = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def fmt_short_date(iso_date: str) -> str:
    if not iso_date or "-" not in iso_date:
        return ""
    parts = iso_date.split("-")
    if len(parts) != 3:
        return iso_date
    m = int(parts[1])
    d = int(parts[2])
    return f"{MONTH_NAMES[m]} {d:02d}"


def compute_survey_metadata(weeks: list[list[dict[str, Any]]]) -> dict[str, Any]:
    days = [d for w in weeks for d in w]
    longest_streak = 0
    longest_end_date = ""
    run = 0
    active_days = 0
    peak_day = 0
    peak_date = ""

    for d in days:
        c = d["count"]
        if c > 0:
            run += 1
            active_days += 1
            if run > longest_streak:
                longest_streak = run
                longest_end_date = d["date"]
            if c > peak_day:
                peak_day = c
                peak_date = d["date"]
        else:
            run = 0

    current_streak = 0
    for i in range(len(days) - 1, -1, -1):
        if days[i]["count"] > 0:
            current_streak += 1
        elif i == len(days) - 1:
            continue
        else:
            break

    return {
        "active_days": active_days,
        "longest_streak": longest_streak,
        "longest_streak_end": longest_end_date,
        "current_streak": current_streak,
        "peak_day": peak_day,
        "peak_date": peak_date,
    }


def fetch_github_stats() -> dict[str, Any] | None:
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    raw_json: dict[str, Any] | None = None

    if token:
        try:
            body = json.dumps({"query": GRAPHQL_QUERY}).encode("utf-8")
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=body,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "User-Agent": "Anuragh33-Cyanotype-Generator",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw_json = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"[warn] GraphQL HTTP fetch failed: {e}")

    if raw_json is None:
        try:
            out = subprocess.check_output(
                ["gh", "api", "graphql", "-f", f"query={GRAPHQL_QUERY}"],
                text=True,
                timeout=20,
            )
            raw_json = json.loads(out)
        except Exception as e:
            print(f"[warn] gh CLI fetch failed: {e}")
            return None

    user = (raw_json or {}).get("data", {}).get("user")
    if not user:
        return None

    lang_totals: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    public_repos = 0
    for r in user["repositories"]["nodes"]:
        if not r["isPrivate"]:
            public_repos += 1
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in EXCLUDED_LANGS:
                continue
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
            lang_colors[name] = edge["node"]["color"] or "#38bdf8"

    top_langs_raw = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:6]
    total_bytes = sum(v for _, v in top_langs_raw) or 1
    top_langs = [
        {"name": name, "pct": round(size * 100.0 / total_bytes, 1), "color": lang_colors[name]}
        for name, size in top_langs_raw
    ]

    cal = user["contributionsCollection"]["contributionCalendar"]
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    grid = [
        [
            {
                "date": d["date"],
                "count": d["contributionCount"],
                "level": level_map.get(d["contributionLevel"], 0),
            }
            for d in w["contributionDays"]
        ]
        for w in cal["weeks"]
    ]
    meta = compute_survey_metadata(grid)

    return {
        "updated_at": datetime.now(timezone.utc).strftime("%b %d, %Y").upper(),
        "total_contributions": cal["totalContributions"],
        "total_repos": user["repositories"]["totalCount"],
        "public_repos": public_repos,
        **meta,
        "top_langs": top_langs,
        "weeks": grid,
    }


def load_or_refresh_stats() -> dict[str, Any]:
    existing: dict[str, Any] | None = None
    if SNAPSHOT_PATH.exists():
        existing = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))

    fresh = fetch_github_stats()
    if fresh:
        has_pat = bool(os.environ.get("PROFILE_TOKEN"))
        if (
            existing
            and not has_pat
            and os.environ.get("GITHUB_ACTIONS") == "true"
            and fresh["total_contributions"] < existing["total_contributions"] * 0.5
        ):
            print("[info] Public-only CI token saw fewer contributions; keeping private-inclusive snapshot.")
            stats = existing
        else:
            SNAPSHOT_PATH.write_text(json.dumps(fresh, indent=2), encoding="utf-8")
            stats = fresh
    elif existing:
        stats = existing
    else:
        raise RuntimeError("No GitHub stats available and no snapshot found.")

    # Ensure derived survey dates exist even on older snapshots
    if "longest_streak_end" not in stats or "peak_date" not in stats:
        stats.update(compute_survey_metadata(stats["weeks"]))
    return stats


def grid_defs(prefix: str, t: dict[str, str]) -> str:
    return f'''  <defs>
    <pattern id="{prefix}-sm" width="16" height="16" patternUnits="userSpaceOnUse">
      <path d="M 16 0 L 0 0 0 16" fill="none" stroke="{t["grid_minor"]}" stroke-width="0.6"/>
    </pattern>
    <pattern id="{prefix}-lg" width="80" height="80" patternUnits="userSpaceOnUse">
      <rect width="80" height="80" fill="url(#{prefix}-sm)"/>
      <path d="M 80 0 L 0 0 0 80" fill="none" stroke="{t["grid_major"]}" stroke-width="0.9"/>
    </pattern>
  </defs>'''


def corner_brackets(x: float, y: float, w: float, h: float, color: str, arm: float = 7.0) -> str:
    x2, y2 = x + w, y + h
    return (
        f'<path d="M {x} {y+arm} L {x} {y} L {x+arm} {y} '
        f'M {x2-arm} {y} L {x2} {y} L {x2} {y+arm} '
        f'M {x} {y2-arm} L {x} {y2} L {x+arm} {y2} '
        f'M {x2-arm} {y2} L {x2} {y2} L {x2} {y2-arm}" '
        f'fill="none" stroke="{color}" stroke-width="1.35"/>'
    )


def arrow_ne(x: float, y: float, color: str, size: float = 7.0) -> str:
    """Authored single-weight vector northeast arrow (replaces Unicode glyph)."""
    return (
        f'<path d="M {x:.1f} {y+size:.1f} L {x+size:.1f} {y:.1f} '
        f'M {x+2.0:.1f} {y:.1f} L {x+size:.1f} {y:.1f} L {x+size:.1f} {y+size-2.0:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="1.35" stroke-linecap="square" stroke-linejoin="miter"/>'
    )


def dim_h(x1: float, x2: float, y: float, color: str) -> str:
    return (
        f'<g stroke="{color}" stroke-width="0.9" fill="{color}">'
        f'<line x1="{x1}" y1="{y-4}" x2="{x1}" y2="{y+4}"/>'
        f'<line x1="{x2}" y1="{y-4}" x2="{x2}" y2="{y+4}"/>'
        f'<line x1="{x1+4}" y1="{y}" x2="{x2-4}" y2="{y}"/>'
        f'<polygon points="{x1},{y} {x1+6},{y-2.5} {x1+6},{y+2.5}" stroke="none"/>'
        f'<polygon points="{x2},{y} {x2-6},{y-2.5} {x2-6},{y+2.5}" stroke="none"/>'
        f'</g>'
    )


def dim_v(x: float, y1: float, y2: float, color: str) -> str:
    return (
        f'<g stroke="{color}" stroke-width="0.9" fill="{color}">'
        f'<line x1="{x-4}" y1="{y1}" x2="{x+4}" y2="{y1}"/>'
        f'<line x1="{x-4}" y1="{y2}" x2="{x+4}" y2="{y2}"/>'
        f'<line x1="{x}" y1="{y1+4}" x2="{x}" y2="{y2-4}"/>'
        f'<polygon points="{x},{y1} {x-2.5},{y1+6} {x+2.5},{y1+6}" stroke="none"/>'
        f'<polygon points="{x},{y2} {x-2.5},{y2-6} {x+2.5},{y2-6}" stroke="none"/>'
        f'</g>'
    )


def sheet_frame(w: int, h: int, t: dict[str, str], ticks: str = "lr") -> str:
    """Consistent architectural outer double-rule frame + cardinal registration ticks."""
    parts = [
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" stroke="{t["line"]}" stroke-width="1.25"/>',
        f'<rect x="5" y="5" width="{w-10}" height="{h-10}" stroke="{t["line_dim"]}" stroke-width="0.7"/>',
    ]
    if "t" in ticks:
        parts.append(f'<line x1="{w/2:.1f}" y1="0" x2="{w/2:.1f}" y2="8" stroke="{t["line"]}" stroke-width="1.25"/>')
    if "b" in ticks:
        parts.append(f'<line x1="{w/2:.1f}" y1="{h-8}" x2="{w/2:.1f}" y2="{h}" stroke="{t["line"]}" stroke-width="1.25"/>')
    if "l" in ticks:
        parts.append(f'<line x1="0" y1="{h/2:.1f}" x2="7" y2="{h/2:.1f}" stroke="{t["line"]}" stroke-width="1.1"/>')
    if "r" in ticks:
        parts.append(f'<line x1="{w-7}" y1="{h/2:.1f}" x2="{w}" y2="{h/2:.1f}" stroke="{t["line"]}" stroke-width="1.1"/>')
    return "\n  ".join(parts)


# =============================================================================
# 1. TOP ARCHITECTURAL TITLE PLATE (880 x 98)
# =============================================================================
def build_header_plate(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 98
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Anuragh Ragidimilli — Full-Stack AI and Local-First Desktop Engineer">
{grid_defs("hdr", t)}
  <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#hdr-lg)"/>
  {sheet_frame(w, h, t, ticks="tlr")}

  <!-- Left Title Compartment -->
  <rect x="5" y="5" width="691" height="88" fill="{t["bay_deep"]}" fill-opacity="0.75"/>
  <line x1="696" y1="5" x2="696" y2="93" stroke="{t["line"]}" stroke-width="1.1"/>

  <text x="20" y="42" font-family="{DISPLAY_SANS}" font-size="17" font-weight="700" letter-spacing="0.45" fill="{t["ink"]}">ANURAGH RAGIDIMILLI — FULL-STACK AI &amp; LOCAL-FIRST DESKTOP ENGINEER</text>
  <text x="20" y="71" font-family="{MONO}" font-size="10.4" font-weight="600" letter-spacing="0.55" fill="{t["ink_sub"]}">4+ YRS ENTERPRISE AI  ·  LANGGRAPH  ·  LANGCHAIN RAG  ·  47% WORKFLOW REDUCTION</text>

  <!-- Right Drafting Sheet Metadata -->
  <rect x="696" y="5" width="179" height="88" fill="{t["bay"]}" fill-opacity="0.65"/>
  <line x1="696" y1="35" x2="875" y2="35" stroke="{t["line_faint"]}" stroke-width="0.8"/>
  <line x1="696" y1="64" x2="875" y2="64" stroke="{t["line_faint"]}" stroke-width="0.8"/>
  <text x="708" y="24" font-family="{MONO}" font-size="10.2" font-weight="700" fill="{t["cyan"]}">@Anuragh33</text>
  <text x="864" y="24" text-anchor="end" font-family="{MONO}" font-size="9" fill="{t["ink_muted"]}">DWG AR-33</text>
  <text x="708" y="53" font-family="{MONO}" font-size="9.2" fill="{t["ink_sub"]}">SHIPPED: 9+ APPS</text>
  <text x="708" y="82" font-family="{MONO}" font-size="9.2" font-weight="700" fill="{t["ink"]}">{stats["total_contributions"]:,} CONTRIB · 12M</text>
</svg>
'''


# =============================================================================
# 2. 4 CORNER-BRACKETED CONTACT STAMPS (214 x 48 each)
# =============================================================================
def build_stamp_svg(theme_name: str, label: str, sub: str, primary: bool = False) -> str:
    t = THEMES[theme_name]
    w, h = 214, 48
    accent = t["amber"] if primary else t["line"]
    arrow_c = t["amber"] if primary else t["cyan"]
    bg_fill = t["amber_fill"] if primary else t["bay"]
    text_color = t["amber"] if primary else t["ink"]
    sub_color = t["amber"] if primary else t["ink_muted"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(label)}">
{grid_defs("st", t)}
  <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#st-sm)"/>
  <rect x="4" y="4" width="{w-8}" height="{h-8}" fill="{bg_fill}" fill-opacity="{0.82 if primary else 0.74}" stroke="{accent}" stroke-width="1"/>
  {corner_brackets(1.5, 1.5, w-3, h-3, accent, arm=7)}
  <text x="15" y="22.5" font-family="{DISPLAY_SANS}" font-size="13" font-weight="700" letter-spacing="0.25" fill="{text_color}">{esc(label)}</text>
  <text x="15" y="36" font-family="{MONO}" font-size="8.8" font-weight="600" fill="{sub_color}">{esc(sub)}</text>
  {arrow_ne(w - 22, 20.5, arrow_c, size=7.0)}
</svg>
'''


# =============================================================================
# 3. FIG. 01 // VANI — MONUMENTAL ORTHOGRAPHIC ELEVATION (436 x 318)
# =============================================================================
def build_fig01_vani(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 436, 318

    # Layered multi-harmonic sine curves + acoustic peak nodes (faithful to assigned.png)
    cx_start, cx_end = 36, 210
    mid_y = 160
    steps = 64

    def wave_pts(freq1: float, freq2: float, scale: float, phase: float = 0.0) -> tuple[str, str, list[tuple[float, float]]]:
        top, bot, peaks = [], [], []
        for i in range(steps + 1):
            u = i / steps
            x = cx_start + u * (cx_end - cx_start)
            env = math.sin(u * math.pi) ** 1.35
            amp = (scale * (0.45 + 0.55 * abs(math.sin(u * math.pi * freq1 + phase))) * (0.65 + 0.35 * abs(math.cos(u * math.pi * freq2)))) * env
            yt, yb = mid_y - amp, mid_y + amp
            top.append(f"{x:.1f},{yt:.1f}")
            bot.append(f"{x:.1f},{yb:.1f}")
            if i in (16, 28, 36, 48):
                peaks.append((x, yt))
                peaks.append((x, yb))
        return " ".join(top), " ".join(bot), peaks

    t1, b1, peaks = wave_pts(3.0, 6.0, 56.0, 0.0)
    t2, b2, _ = wave_pts(4.0, 8.0, 38.0, 0.6)
    t3, b3, _ = wave_pts(2.5, 5.0, 22.0, 1.2)

    # Vertical spectral sample ticks
    ticks = []
    for i in range(4, steps - 3, 3):
        u = i / steps
        x = cx_start + u * (cx_end - cx_start)
        env = math.sin(u * math.pi) ** 1.35
        amp = 54.0 * (0.45 + 0.55 * abs(math.sin(u * math.pi * 3.0))) * env
        if amp > 5:
            ticks.append(f'<line x1="{x:.1f}" y1="{mid_y - amp + 2:.1f}" x2="{x:.1f}" y2="{mid_y + amp - 2:.1f}" stroke="{t["cyan"]}" stroke-width="0.7" stroke-opacity="0.42"/>')

    node_dots = "".join(
        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.1" fill="{t["bg"]}" stroke="{t["cyan"]}" stroke-width="1.2"/>'
        for px, py in peaks
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="FIG. 01 Vani — 100% Offline Voice Dictation">
{grid_defs("f1", t)}
  <style>
    @keyframes wavePulse {{
      0%, 100% {{ opacity: 0.82; }}
      50% {{ opacity: 1; }}
    }}
    .wave-live {{ animation: wavePulse 3.2s ease-in-out infinite; }}
  </style>
  <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#f1-lg)"/>
  {sheet_frame(w, h, t, ticks="l")}

  <!-- Drafting margin dimension arrows -->
  {dim_h(22, 422, 14, t["line_dim"])}
  {dim_v(13, 24, 298, t["line_dim"])}

  <!-- Main elevation bay -->
  <rect x="22" y="24" width="400" height="274" fill="{t["bay"]}" fill-opacity="0.62" stroke="{t["line"]}" stroke-width="1.2"/>

  <!-- Top Figure Label Tab (generous right margin + vector arrow) -->
  <rect x="22" y="24" width="312" height="24" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="32" y="40" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="0.5" fill="{t["ink"]}">FIG. 01 // VANI — OFFLINE VOICE DICTATION</text>
  <text x="401" y="40" text-anchor="end" font-family="{MONO}" font-size="9" font-weight="700" fill="{t["cyan"]}">LIVE SITE</text>
  {arrow_ne(406, 33, t["cyan"], size=6.2)}

  <!-- Center acoustic axis -->
  <line x1="32" y1="{mid_y}" x2="218" y2="{mid_y}" stroke="{t["cyan"]}" stroke-width="1" stroke-dasharray="3 2"/>

  <!-- Multi-Harmonic Layered Waveform -->
  <g class="wave-live">
    {"".join(ticks)}
    <polyline points="{t3}" fill="none" stroke="{t["cyan_soft"]}" stroke-width="0.9" stroke-opacity="0.65"/>
    <polyline points="{b3}" fill="none" stroke="{t["cyan_soft"]}" stroke-width="0.9" stroke-opacity="0.65"/>
    <polyline points="{t2}" fill="none" stroke="{t["cyan_mid"]}" stroke-width="1.15" stroke-opacity="0.82"/>
    <polyline points="{b2}" fill="none" stroke="{t["cyan_mid"]}" stroke-width="1.15" stroke-opacity="0.82"/>
    <polyline points="{t1}" fill="none" stroke="{t["cyan"]}" stroke-width="1.6"/>
    <polyline points="{b1}" fill="none" stroke="{t["cyan"]}" stroke-width="1.6"/>
    {node_dots}
  </g>

  <!-- Angled Blueprint Callout Leaders -->
  <polyline points="122,106 144,74 162,74" fill="none" stroke="{t["line"]}" stroke-width="0.9"/>
  <circle cx="122" cy="106" r="2.2" fill="{t["cyan"]}"/>
  <text x="167" y="72" font-family="{MONO}" font-size="8.4" font-weight="700" fill="{t["ink"]}">LOCAL WHISPER</text>
  <text x="167" y="83" font-family="{MONO}" font-size="8.2" fill="{t["ink_sub"]}">METAL + ONNX</text>

  <polyline points="122,216 144,244 162,244" fill="none" stroke="{t["line"]}" stroke-width="0.9"/>
  <circle cx="122" cy="216" r="2.2" fill="{t["cyan"]}"/>
  <text x="167" y="242" font-family="{MONO}" font-size="8.4" font-weight="700" fill="{t["ink"]}">REAL-TIME</text>
  <text x="167" y="253" font-family="{MONO}" font-size="8.2" fill="{t["ink_sub"]}">HOLD ⌥ OPTION</text>

  <!-- Orthogonal Directional Input -> Output Signal Vectors -->
  <g stroke="{t["cyan"]}" stroke-width="1.4" fill="none">
    <path d="M 216 156 L 235 156 L 235 106 L 266 106"/>
    <path d="M 216 160 L 284 160"/>
    <path d="M 216 164 L 235 164 L 235 214 L 266 214"/>
  </g>
  <polygon points="268,106 261,102.5 261,109.5" fill="{t["cyan"]}"/>
  <polygon points="268,214 261,210.5 261,217.5" fill="{t["cyan"]}"/>
  <circle cx="286" cy="160" r="2.5" fill="{t["cyan"]}"/>
  <text x="294" y="163" font-family="{MONO}" font-size="8.8" font-weight="700" fill="{t["cyan"]}">0.0ms CLOUD</text>

  <!-- Output Plate A: Transcribed Dictation Window -->
  <rect x="272" y="76" width="136" height="58" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <line x1="282" y1="90" x2="354" y2="90" stroke="{t["ink_sub"]}" stroke-width="2"/>
  <line x1="282" y1="101" x2="394" y2="101" stroke="{t["line_dim"]}" stroke-width="2"/>
  <line x1="282" y1="112" x2="372" y2="112" stroke="{t["line_dim"]}" stroke-width="2"/>
  <line x1="282" y1="123" x2="334" y2="123" stroke="{t["cyan"]}" stroke-width="2"/>

  <!-- Output Plate B: Hands-Free Vani Actions -->
  <rect x="272" y="186" width="136" height="62" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="282" y="201" font-family="{MONO}" font-size="8.4" font-weight="700" fill="{t["cyan"]}">$ vani.action &#123;</text>
  <line x1="292" y1="212" x2="386" y2="212" stroke="{t["line_dim"]}" stroke-width="1.8"/>
  <line x1="292" y1="223" x2="366" y2="223" stroke="{t["line_dim"]}" stroke-width="1.8"/>
  <text x="282" y="239" font-family="{MONO}" font-size="8.4" fill="{t["ink_sub"]}">&#125; // hands-free</text>

  <!-- Bottom Ruled Technical Spec Footer -->
  <line x1="22" y1="272" x2="422" y2="272" stroke="{t["line_faint"]}" stroke-width="0.9"/>
  <text x="32" y="288" font-family="{MONO}" font-size="8.8" fill="{t["ink_sub"]}">TAURI v2 · RUST · SWIFT · APPLE AI · WINDOWS &amp; MACOS</text>
</svg>
'''


# =============================================================================
# 4. FIG. 02 // NOTCHHUB — MACBOOK NOTCH HUD ELEVATION (436 x 318)
# =============================================================================
def build_fig02_notchhub(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 436, 318

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="FIG. 02 NotchHub — Native macOS Dynamic Island Notch HUD">
{grid_defs("f2", t)}
  <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#f2-lg)"/>
  {sheet_frame(w, h, t, ticks="r")}

  <!-- Drafting margin dimension arrows -->
  {dim_h(14, 414, 14, t["line_dim"])}
  {dim_v(423, 24, 298, t["line_dim"])}

  <!-- Main elevation bay -->
  <rect x="14" y="24" width="400" height="274" fill="{t["bay"]}" fill-opacity="0.62" stroke="{t["line"]}" stroke-width="1.2"/>

  <!-- Top Figure Label Tab (widened to 308px so HUD has ample right padding) -->
  <rect x="14" y="24" width="308" height="24" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="24" y="40" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="0.45" fill="{t["ink"]}">FIG. 02 // NOTCHHUB — MACBOOK NOTCH HUD</text>
  <text x="394" y="40" text-anchor="end" font-family="{MONO}" font-size="9" font-weight="700" fill="{t["cyan"]}">v1.5.2 DMG</text>
  {arrow_ne(399, 33, t["cyan"], size=6.2)}

  <!-- Coordinate Callout -->
  <polyline points="262,90 286,58 300,58" fill="none" stroke="{t["line"]}" stroke-width="0.9"/>
  <circle cx="262" cy="90" r="2" fill="{t["cyan"]}"/>
  <text x="305" y="58" font-family="{MONO}" font-size="8.4" font-weight="700" fill="{t["ink"]}">X: 840</text>
  <text x="305" y="69" font-family="{MONO}" font-size="8.4" fill="{t["ink_sub"]}">Y: 12</text>

  <!-- Orthographic MacBook Display Top Bezel + Multi-Sensor Hardware Cutaway -->
  <line x1="14" y1="80" x2="414" y2="80" stroke="{t["line"]}" stroke-width="1.1"/>
  <line x1="14" y1="86" x2="414" y2="86" stroke="{t["line_faint"]}" stroke-width="0.8"/>
  <path d="M 14 104 L 148 104 Q 154 104 156 110 L 158 116 Q 160 122 168 122 L 260 122 Q 268 122 270 116 L 272 110 Q 274 104 280 104 L 414 104" fill="none" stroke="{t["line"]}" stroke-width="1.2"/>
  <!-- Multi-sensor hardware notch cutaway bay -->
  <rect x="164" y="88" width="100" height="30" fill="{t["bay_deep"]}" stroke="{t["line_dim"]}" stroke-width="0.9"/>
  <!-- Left sensor: Ambient light + TrueTone array -->
  <rect x="172" y="96" width="22" height="14" stroke="{t["line_dim"]}" stroke-width="0.8"/>
  <circle cx="179" cy="103" r="2.2" stroke="{t["cyan"]}" stroke-width="0.9"/>
  <circle cx="188" cy="103" r="1.8" fill="{t["line_dim"]}"/>
  <!-- Center 1080p FaceTime camera assembly -->
  <circle cx="214" cy="103" r="9" stroke="{t["line"]}" stroke-width="1"/>
  <circle cx="214" cy="103" r="5" stroke="{t["cyan"]}" stroke-width="0.9"/>
  <circle cx="214" cy="103" r="2" fill="{t["cyan"]}"/>
  <!-- Right sensor: IR emitter + camera status LED -->
  <rect x="234" y="95" width="24" height="16" stroke="{t["line_dim"]}" stroke-width="0.8"/>
  <rect x="238" y="99" width="10" height="8" stroke="{t["line_faint"]}" stroke-width="0.8"/>
  <circle cx="253" cy="103" r="2" fill="{t["cyan"]}"/>

  <!-- Left & Right Menu Bar Icons -->
  <circle cx="28" cy="95" r="3.2" fill="{t["line_dim"]}"/>
  <rect x="38" y="93.5" width="18" height="3" fill="{t["line_dim"]}"/>
  <rect x="64" y="93.5" width="22" height="3" fill="{t["line_faint"]}"/>
  <rect x="94" y="93.5" width="18" height="3" fill="{t["line_faint"]}"/>
  <rect x="348" y="92" width="14" height="6.5" stroke="{t["line_dim"]}" stroke-width="0.9"/>
  <rect x="350" y="93.5" width="9" height="3.5" fill="{t["cyan"]}"/>
  <circle cx="374" cy="95.5" r="3.2" stroke="{t["line_dim"]}" stroke-width="0.9"/>
  <line x1="386" y1="92.5" x2="400" y2="92.5" stroke="{t["line_dim"]}" stroke-width="1"/>
  <line x1="386" y1="95.5" x2="400" y2="95.5" stroke="{t["line_dim"]}" stroke-width="1"/>
  <line x1="386" y1="98.5" x2="400" y2="98.5" stroke="{t["line_dim"]}" stroke-width="1"/>

  <!-- Menu Bar Callout -->
  <polyline points="330,106 342,122 350,122" fill="none" stroke="{t["line_dim"]}" stroke-width="0.8"/>
  <text x="354" y="124" font-family="{MONO}" font-size="7.6" font-weight="600" fill="{t["ink_sub"]}">MENU BAR</text>
  <text x="354" y="133" font-family="{MONO}" font-size="7.6" fill="{t["ink_muted"]}">OVERLAY</text>

  <!-- Three Orthogonal Cyan Signal Vectors From Notch -> Modules -->
  <g stroke="{t["cyan"]}" stroke-width="1.3" fill="none">
    <path d="M 183 118 L 183 134 L 82 134 L 82 152"/>
    <path d="M 214 118 L 214 152"/>
    <path d="M 245 118 L 245 134 L 342 134 L 342 152"/>
  </g>
  <polygon points="82,154 78.5,147 85.5,147" fill="{t["cyan"]}"/>
  <polygon points="214,154 210.5,147 217.5,147" fill="{t["cyan"]}"/>
  <polygon points="342,154 338.5,147 345.5,147" fill="{t["cyan"]}"/>

  <!-- Module 1: AI QUOTA -->
  <rect x="28" y="158" width="110" height="94" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="38" y="174" font-family="{MONO}" font-size="8.8" font-weight="700" fill="{t["ink"]}">AI QUOTA</text>
  <text x="38" y="189" font-family="{MONO}" font-size="7.8" fill="{t["ink_muted"]}">CLAUDE · 82%</text>
  <rect x="38" y="193" width="90" height="6" fill="{t["grid_minor"]}"/>
  <rect x="38" y="193" width="74" height="6" fill="{t["cyan_soft"]}"/>
  <text x="38" y="213" font-family="{MONO}" font-size="7.8" fill="{t["ink_muted"]}">CODEX · 94%</text>
  <rect x="38" y="217" width="90" height="6" fill="{t["grid_minor"]}"/>
  <rect x="38" y="217" width="84" height="6" fill="{t["cyan"]}"/>
  <line x1="38" y1="232" x2="128" y2="232" stroke="{t["line_faint"]}" stroke-width="0.7"/>
  <text x="38" y="244" font-family="{MONO}" font-size="7.6" font-weight="700" fill="{t["cyan"]}">LIVE USAGE SYNC</text>

  <!-- Module 2: POMODORO DIAL 24:10 -->
  <rect x="150" y="158" width="128" height="94" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <circle cx="214" cy="198" r="28" stroke="{t["grid_major"]}" stroke-width="4.5"/>
  <circle cx="214" cy="198" r="28" stroke="{t["cyan"]}" stroke-width="4.5" stroke-dasharray="130 176" stroke-linecap="butt" transform="rotate(-90 214 198)"/>
  <text x="214" y="203" text-anchor="middle" font-family="{DISPLAY_SANS}" font-size="15.5" font-weight="700" fill="{t["ink"]}">24:10</text>
  <text x="214" y="243" text-anchor="middle" font-family="{MONO}" font-size="7.8" font-weight="600" fill="{t["ink_muted"]}">POMODORO</text>

  <!-- Module 3: DROP SHELF -->
  <rect x="290" y="158" width="110" height="94" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="300" y="174" font-family="{MONO}" font-size="8.8" font-weight="700" fill="{t["ink"]}">DROP SHELF</text>
  <rect x="300" y="182" width="90" height="58" fill="none" stroke="{t["cyan"]}" stroke-width="1" stroke-dasharray="4 3"/>
  <path d="M 345 196 L 345 218 M 338 211 L 345 219 L 352 211" stroke="{t["cyan"]}" stroke-width="1.4" fill="none"/>
  <text x="345" y="232" text-anchor="middle" font-family="{MONO}" font-size="7.4" font-weight="600" fill="{t["ink_sub"]}">FILE INGESTION</text>

  <!-- Bottom Ruled Technical Spec Footer -->
  <line x1="14" y1="272" x2="414" y2="272" stroke="{t["line_faint"]}" stroke-width="0.9"/>
  <text x="24" y="288" font-family="{MONO}" font-size="8.8" fill="{t["ink_sub"]}">SWIFT 6 · SWIFTUI · APPKIT · NATIVE MACOS 15+</text>
</svg>
'''


# =============================================================================
# 5. 4-ACROSS MECHANICAL APP PLATES (214 x 208 each)
# =============================================================================
def wrap_small_plate(
    theme_name: str,
    fig_id: str,
    num: str,
    title: str,
    subtitle: str,
    footer: str,
    diagram_svg: str,
    extra_css: str = "",
) -> str:
    t = THEMES[theme_name]
    w, h = 214, 208
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(num)} {esc(title)} — {esc(subtitle)}">
{grid_defs(fig_id, t)}
  <style>{extra_css}</style>
  <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#{fig_id}-sm)"/>
  {sheet_frame(w, h, t, ticks="")}

  <!-- Inner ruled plate bay with consistent drafting margin -->
  <rect x="9" y="9" width="{w-18}" height="{h-18}" fill="{t["bay"]}" fill-opacity="0.62" stroke="{t["line"]}" stroke-width="1.1"/>

  <!-- Top Ruled Plate Header -->
  <rect x="9" y="9" width="28" height="26" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="23" y="26" text-anchor="middle" font-family="{MONO}" font-size="10.5" font-weight="700" fill="{t["cyan"]}">{esc(num)}</text>
  <rect x="37" y="9" width="{w-46}" height="26" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="45" y="26" font-family="{DISPLAY_SANS}" font-size="12" font-weight="700" letter-spacing="0.4" fill="{t["ink"]}">{esc(title)}</text>
  {arrow_ne(w - 23, 18.5, t["cyan"], size=6.2)}

  <!-- Subtitle Spec Line -->
  <text x="16" y="51" font-family="{MONO}" font-size="8.8" font-weight="700" letter-spacing="0.25" fill="{t["ink_sub"]}">{esc(subtitle)}</text>

  <!-- Orthographic Mechanical Schematic -->
  {diagram_svg}

  <!-- Bottom Ruled Footer -->
  <line x1="9" y1="175" x2="{w-9}" y2="175" stroke="{t["line_faint"]}" stroke-width="0.8"/>
  <text x="16" y="191" font-family="{MONO}" font-size="8.2" font-weight="600" fill="{t["ink_muted"]}">{esc(footer)}</text>
</svg>
'''


def build_small_plates(theme_name: str) -> dict[str, str]:
    t = THEMES[theme_name]
    plates: dict[str, str] = {}

    # 03 SHORTLY: Filmstrip frames + waveform cut track + cyan playhead + directional flow
    shortly_diag = f'''
      <rect x="16" y="64" width="182" height="30" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
      <line x1="61" y1="64" x2="61" y2="94" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <line x1="107" y1="64" x2="107" y2="94" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <line x1="153" y1="64" x2="153" y2="94" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <rect x="22" y="68" width="6" height="4" fill="{t["line_faint"]}"/><rect x="36" y="68" width="6" height="4" fill="{t["line_faint"]}"/>
      <rect x="68" y="68" width="6" height="4" fill="{t["line_faint"]}"/><rect x="82" y="68" width="6" height="4" fill="{t["line_faint"]}"/>
      <rect x="114" y="68" width="6" height="4" fill="{t["line_faint"]}"/><rect x="128" y="68" width="6" height="4" fill="{t["line_faint"]}"/>
      <rect x="160" y="68" width="6" height="4" fill="{t["line_faint"]}"/><rect x="174" y="68" width="6" height="4" fill="{t["line_faint"]}"/>
      <rect x="16" y="104" width="182" height="28" fill="{t["bay_deep"]}" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <line x1="22" y1="118" x2="192" y2="118" stroke="{t["cyan"]}" stroke-width="0.8" stroke-dasharray="2 2"/>
      <polyline points="24,118 32,110 40,125 48,112 56,123 64,118 78,109 86,127 94,111 102,124 116,118 130,110 138,126 146,113 158,122 172,111 184,123 190,118" fill="none" stroke="{t["cyan"]}" stroke-width="1.2"/>
      <!-- Vertical cyan cut playhead (amber discipline preserved) -->
      <line x1="94" y1="58" x2="94" y2="142" stroke="{t["cyan"]}" stroke-width="1.6"/>
      <polygon points="89,58 99,58 94,65" fill="{t["cyan"]}"/>
      {dim_h(16, 92, 152, t["line_dim"])}
      {dim_h(96, 198, 152, t["line_dim"])}
      <text x="54" y="166" text-anchor="middle" font-family="{MONO}" font-size="7.4" font-weight="600" fill="{t["ink_muted"]}">SOURCE</text>
      <text x="147" y="166" text-anchor="middle" font-family="{MONO}" font-size="7.4" font-weight="700" fill="{t["cyan"]}">20x 9:16 CLIPS</text>
    '''
    plates["fig03-shortly"] = wrap_small_plate(
        theme_name, "f3", "03", "SHORTLY", "1 VIDEO → 20 SHORTS", "OLLAMA · MLX · FFMPEG", shortly_diag
    )

    # 04 NEURALTERM: Split-pane terminal + explicit directional PTY -> Claude CTX signal vector
    nt_diag = f'''
      <rect x="16" y="64" width="182" height="98" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1.1"/>
      <line x1="16" y1="78" x2="198" y2="78" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <circle cx="25" cy="71" r="2.2" fill="{t["line_dim"]}"/>
      <circle cx="33" cy="71" r="2.2" fill="{t["line_dim"]}"/>
      <circle cx="41" cy="71" r="2.2" fill="{t["cyan"]}"/>
      <line x1="108" y1="78" x2="108" y2="146" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <line x1="16" y1="146" x2="198" y2="146" stroke="{t["line_faint"]}" stroke-width="0.8"/>
      <!-- Left Rust PTY -->
      <text x="23" y="92" font-family="{MONO}" font-size="7.5" font-weight="700" fill="{t["cyan"]}">$ pty --rust</text>
      <line x1="23" y1="102" x2="88" y2="102" stroke="{t["line_dim"]}" stroke-width="1.6"/>
      <line x1="23" y1="112" x2="78" y2="112" stroke="{t["line_dim"]}" stroke-width="1.6"/>
      <line x1="23" y1="122" x2="84" y2="122" stroke="{t["line_faint"]}" stroke-width="1.6"/>
      <line x1="23" y1="132" x2="66" y2="132" stroke="{t["cyan"]}" stroke-width="1.6"/>
      <!-- Explicit Directional Output -> Context Signal Vector -->
      <path d="M 88 112 L 122 112" stroke="{t["cyan"]}" stroke-width="1.4" fill="none"/>
      <polygon points="124,112 117,108.5 117,115.5" fill="{t["cyan"]}"/>
      <!-- Right Claude Bridge Tree -->
      <text x="115" y="92" font-family="{MONO}" font-size="7.4" font-weight="700" fill="{t["ink"]}">CLAUDE CTX</text>
      <path d="M 126 101 L 126 134 M 126 108 L 138 108 M 126 121 L 138 121 M 126 133 L 138 133" stroke="{t["cyan"]}" stroke-width="1"/>
      <rect x="142" y="104" width="46" height="7" fill="{t["line_faint"]}"/>
      <rect x="142" y="117" width="38" height="7" fill="{t["line_dim"]}"/>
      <rect x="142" y="129" width="44" height="7" fill="{t["cyan_soft"]}" fill-opacity="0.55"/>
      <!-- Prompt bar -->
      <text x="23" y="157" font-family="{MONO}" font-size="8.4" fill="{t["ink"]}">&gt;</text>
      <rect x="32" y="150" width="5" height="8" fill="{t["cyan"]}" class="nt-blink"/>
      <text x="190" y="157" text-anchor="end" font-family="{MONO}" font-size="7.2" fill="{t["ink_muted"]}">SPLIT MUX</text>
    '''
    nt_css = "@keyframes ntB { 0%,49% { opacity:1; } 50%,100% { opacity:0; } } .nt-blink { animation: ntB 1.2s steps(1) infinite; }"
    plates["fig04-neuralterm"] = wrap_small_plate(
        theme_name, "f4", "04", "NEURALTERM", "RUST PTY + CLAUDE", "TAURI · RUST · TYPESCRIPT", nt_diag, nt_css
    )

    # 05 POINTERSENSE: Selection marquee + pointer arrow + routed cyan AI pill
    ps_diag = f'''
      <rect x="22" y="94" width="66" height="48" fill="{t["cyan_soft"]}" fill-opacity="0.14" stroke="{t["cyan"]}" stroke-width="1.2" stroke-dasharray="4 3"/>
      <rect x="19" y="91" width="6" height="6" fill="{t["bg"]}" stroke="{t["cyan"]}" stroke-width="1"/>
      <rect x="85" y="91" width="6" height="6" fill="{t["bg"]}" stroke="{t["cyan"]}" stroke-width="1"/>
      <rect x="19" y="139" width="6" height="6" fill="{t["bg"]}" stroke="{t["cyan"]}" stroke-width="1"/>
      <rect x="85" y="139" width="6" height="6" fill="{t["bg"]}" stroke="{t["cyan"]}" stroke-width="1"/>
      <line x1="30" y1="110" x2="78" y2="110" stroke="{t["ink_sub"]}" stroke-width="2"/>
      <line x1="30" y1="122" x2="70" y2="122" stroke="{t["line_dim"]}" stroke-width="2"/>
      <polygon points="76,128 76,157 84,149 91,162 96,159 89,146 99,146" fill="{t["ink"]}" stroke="{t["bg"]}" stroke-width="1.4"/>
      <path d="M 55 91 L 55 77 L 106 77" stroke="{t["cyan"]}" stroke-width="1.25" fill="none"/>
      <polygon points="108,77 101,73.5 101,80.5" fill="{t["cyan"]}"/>
      <path d="M 91 118 L 146 118 L 146 103" stroke="{t["cyan"]}" stroke-width="1.25" fill="none"/>
      <polygon points="146,101 142.5,108 149.5,108" fill="{t["cyan"]}"/>
      <rect x="112" y="61" width="84" height="38" fill="{t["bay_deep"]}" stroke="{t["cyan"]}" stroke-width="1.2"/>
      <circle cx="125" cy="80" r="7.5" stroke="{t["cyan"]}" stroke-width="1.1"/>
      <text x="125" y="83" text-anchor="middle" font-family="{MONO}" font-size="8" font-weight="700" fill="{t["cyan"]}">AI</text>
      <line x1="138" y1="74" x2="186" y2="74" stroke="{t["ink"]}" stroke-width="1.8"/>
      <line x1="138" y1="85" x2="176" y2="85" stroke="{t["ink_sub"]}" stroke-width="1.8"/>
    '''
    plates["fig05-pointersense"] = wrap_small_plate(
        theme_name, "f5", "05", "POINTERSENSE", "CURSOR SCREEN AI", "MACOS · TS · FLOATING HUD", ps_diag
    )

    # 06 OLIVER: Meeting screen + explicit directional audio -> stealth HUD signal arrow
    oliver_diag = f'''
      <rect x="16" y="64" width="110" height="98" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
      <line x1="16" y1="76" x2="126" y2="76" stroke="{t["line_dim"]}" stroke-width="0.8"/>
      <circle cx="24" cy="70" r="2" fill="{t["cyan"]}"/>
      <circle cx="31" cy="70" r="2" fill="{t["line_dim"]}"/>
      <circle cx="38" cy="70" r="2" fill="{t["line_dim"]}"/>
      <rect x="23" y="84" width="96" height="50" stroke="{t["line_faint"]}" stroke-width="0.9"/>
      <circle cx="51" cy="105" r="8.5" stroke="{t["line_dim"]}" stroke-width="1"/>
      <circle cx="91" cy="105" r="8.5" stroke="{t["line_dim"]}" stroke-width="1"/>
      <!-- Live audio scrubber -->
      <line x1="23" y1="149" x2="119" y2="149" stroke="{t["cyan"]}" stroke-width="1.1"/>
      <line x1="37" y1="145" x2="37" y2="153" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <line x1="59" y1="145" x2="59" y2="153" stroke="{t["line_dim"]}" stroke-width="0.9"/>
      <rect x="74" y="144" width="5" height="10" fill="{t["cyan"]}"/>
      <line x1="99" y1="145" x2="99" y2="153" stroke="{t["line_dim"]}" stroke-width="0.9"/>

      <!-- Explicit Directional Meeting Stream -> Stealth HUD Signal Vector -->
      <path d="M 119 106 L 138 106 L 138 87 L 144 87" stroke="{t["cyan"]}" stroke-width="1.3" fill="none"/>
      <polygon points="146,87 139,83.5 139,90.5" fill="{t["cyan"]}"/>

      <!-- Stealth HUD docked panels (zero unauthorized amber) -->
      <rect x="146" y="64" width="52" height="46" fill="{t["bay_deep"]}" stroke="{t["cyan"]}" stroke-width="1.1"/>
      <text x="152" y="76" font-family="{MONO}" font-size="6.8" font-weight="700" fill="{t["cyan"]}">HUD</text>
      <line x1="152" y1="86" x2="190" y2="86" stroke="{t["ink_sub"]}" stroke-width="1.6"/>
      <line x1="152" y1="95" x2="184" y2="95" stroke="{t["line_dim"]}" stroke-width="1.6"/>
      <line x1="152" y1="103" x2="176" y2="103" stroke="{t["line_dim"]}" stroke-width="1.6"/>

      <rect x="146" y="116" width="52" height="46" fill="{t["bay_deep"]}" stroke="{t["line_dim"]}" stroke-width="1" stroke-dasharray="3 2"/>
      <text x="152" y="129" font-family="{MONO}" font-size="6.8" font-weight="700" fill="{t["ink_sub"]}">STEALTH</text>
      <line x1="152" y1="139" x2="190" y2="139" stroke="{t["line_dim"]}" stroke-width="1.6"/>
      <line x1="152" y1="149" x2="180" y2="149" stroke="{t["line_faint"]}" stroke-width="1.6"/>
    '''
    plates["fig06-oliver"] = wrap_small_plate(
        theme_name, "f6", "06", "OLIVER", "STEALTH MEETING HUD", "RUST · MACOS · REAL-TIME AI", oliver_diag
    )

    return plates


# =============================================================================
# 6A. FIG. 07 // 52-WEEK CONTRIBUTION SURVEY + STACK BOM (436 x 342 — mobile-friendly sibling!)
# =============================================================================
def build_fig07_survey(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 436, 342

    # Real 53-week matrix fit cleanly into 402px width (x=24..416)
    weeks = stats["weeks"][-53:]
    cell = 5.9
    cgap = 1.4
    step = cell + cgap  # 7.3 * 53 = 386.9px
    grid_x = 28
    grid_y = 66
    heat_colors = [t["heat0"], t["heat1"], t["heat2"], t["heat3"], t["heat4"]]

    cells_svg = []
    month_labels_svg = []
    seen_months: set[tuple[int, int]] = set()
    peak_xy: tuple[float, float] | None = None
    streak_xy: tuple[float, float] | None = None
    peak_date = stats.get("peak_date", "")
    streak_end = stats.get("longest_streak_end", "")
    peak_count = stats["peak_day"]

    for wi, week in enumerate(weeks):
        wx = grid_x + wi * step
        if week:
            parts = week[0]["date"].split("-")
            ym = (int(parts[0]), int(parts[1]))
            if ym not in seen_months and wi < len(weeks) - 2:
                seen_months.add(ym)
                # Label every other month or all 12 cleanly at 6.8px
                month_labels_svg.append(
                    f'<text x="{wx:.1f}" y="{grid_y - 5}" font-family="{MONO}" font-size="6.8" font-weight="600" fill="{t["ink_muted"]}">{MONTH_NAMES[ym[1]]}</text>'
                )
        for di, day in enumerate(week):
            dy = grid_y + di * step
            lvl = max(0, min(4, int(day["level"])))
            is_peak = peak_date and day["date"] == peak_date
            is_streak = streak_end and day["date"] == streak_end
            fill = t["peak"] if is_peak else heat_colors[lvl]
            if is_peak:
                peak_xy = (wx + cell / 2, dy + cell / 2)
            if is_streak:
                streak_xy = (wx + cell / 2, dy + cell / 2)
            cells_svg.append(
                f'<rect x="{wx:.1f}" y="{dy:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{fill}"/>'
            )

    day_lbls = [(1, "M"), (3, "W"), (5, "F")]
    day_lbl_svg = "".join(
        f'<text x="17" y="{grid_y + idx * step + 5.2:.1f}" font-family="{MONO}" font-size="6.8" fill="{t["ink_muted"]}">{lbl}</text>'
        for idx, lbl in day_lbls
    )

    # Two dated blueprint survey stations: Peak Day (amber!) + Longest Streak (cyan!)
    station_svgs = []
    if peak_xy:
        px, py = peak_xy
        peak_lbl = f"PEAK {peak_count} · {fmt_short_date(peak_date)}"
        station_svgs.append(
            f'<rect x="{px - 4.2:.1f}" y="{py - 4.2:.1f}" width="8.4" height="8.4" fill="none" stroke="{t["amber"]}" stroke-width="1"/>'
            f'<polyline points="{px:.1f},{py+4.5:.1f} {px:.1f},142 {px-14:.1f},142" fill="none" stroke="{t["amber"]}" stroke-width="1"/>'
            f'<text x="{px-18:.1f}" y="145" text-anchor="end" font-family="{MONO}" font-size="7.8" font-weight="700" fill="{t["amber"]}">{esc(peak_lbl)}</text>'
        )
    if streak_xy:
        sx, sy = streak_xy
        streak_lbl = f"{stats['longest_streak']}D STREAK · {fmt_short_date(streak_end)}"
        station_svgs.append(
            f'<rect x="{sx - 4.2:.1f}" y="{sy - 4.2:.1f}" width="8.4" height="8.4" fill="none" stroke="{t["cyan"]}" stroke-width="1"/>'
            f'<polyline points="{sx:.1f},{sy+4.5:.1f} {sx:.1f},142 {sx+14:.1f},142" fill="none" stroke="{t["cyan"]}" stroke-width="1"/>'
            f'<text x="{sx+18:.1f}" y="145" font-family="{MONO}" font-size="7.8" font-weight="700" fill="{t["cyan"]}">{esc(streak_lbl)}</text>'
        )

    leg_x = 328
    legend_swatches = "".join(
        f'<rect x="{leg_x + 24 + i * 9}" y="25" width="6.8" height="6.8" fill="{heat_colors[i]}"/>'
        for i in range(5)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="FIG. 07 52-Week Contribution Survey and Engineering Stack Bill of Materials">
{grid_defs("f7", t)}
  <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#f7-lg)"/>
  {sheet_frame(w, h, t, ticks="bl")}

  <!-- Inner Survey Bay -->
  <rect x="11" y="11" width="414" height="320" fill="{t["bay"]}" fill-opacity="0.62" stroke="{t["line"]}" stroke-width="1.15"/>
  <rect x="11" y="11" width="414" height="27" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="20" y="28.5" font-family="{MONO}" font-size="9.5" font-weight="700" letter-spacing="0.45" fill="{t["ink"]}">FIG. 07 // 52-WEEK CONTRIBUTION SURVEY</text>
  <text x="{leg_x}" y="31" font-family="{MONO}" font-size="7" font-weight="600" fill="{t["ink_muted"]}">LESS</text>
  {legend_swatches}
  <text x="{leg_x + 71}" y="31" font-family="{MONO}" font-size="7" font-weight="600" fill="{t["ink_muted"]}">MORE</text>

  {"".join(month_labels_svg)}
  {day_lbl_svg}
  {"".join(cells_svg)}
  {"".join(station_svgs)}

  <!-- Ruled Engineering Stack Bill of Materials -->
  <line x1="11" y1="168" x2="425" y2="168" stroke="{t["line"]}" stroke-width="1.1"/>
  <rect x="11" y="168" width="414" height="24" fill="{t["bay_deep"]}" stroke="{t["line_faint"]}" stroke-width="0.8"/>
  <text x="20" y="183.5" font-family="{MONO}" font-size="9" font-weight="700" letter-spacing="0.5" fill="{t["cyan"]}">ENGINEERING STACK // BILL OF MATERIALS</text>

  <line x1="84" y1="192" x2="84" y2="331" stroke="{t["line_faint"]}" stroke-width="0.9"/>
  <line x1="11" y1="238" x2="425" y2="238" stroke="{t["line_faint"]}" stroke-width="0.8"/>
  <line x1="11" y1="284" x2="425" y2="284" stroke="{t["line_faint"]}" stroke-width="0.8"/>

  <text x="20" y="219" font-family="{MONO}" font-size="8.8" font-weight="700" fill="{t["cyan"]}">NATIVE</text>
  <text x="94" y="213" font-family="{DISPLAY_SANS}" font-size="11.2" font-weight="700" fill="{t["ink"]}">Swift 6 · SwiftUI · AppKit · Rust · Tauri v2 · Electron</text>
  <text x="94" y="228" font-family="{MONO}" font-size="8.1" fill="{t["ink_muted"]}">Local-first macOS &amp; cross-platform desktop apps</text>

  <text x="20" y="265" font-family="{MONO}" font-size="8.8" font-weight="700" fill="{t["cyan"]}">WEB</text>
  <text x="94" y="259" font-family="{DISPLAY_SANS}" font-size="11.2" font-weight="700" fill="{t["ink"]}">TypeScript · Next.js · React · FastAPI · Node.js · Go</text>
  <text x="94" y="274" font-family="{MONO}" font-size="8.1" fill="{t["ink_muted"]}">Full-stack applications, APIs &amp; design systems</text>

  <text x="20" y="311" font-family="{MONO}" font-size="8.8" font-weight="700" fill="{t["cyan"]}">AI / OPS</text>
  <text x="94" y="305" font-family="{DISPLAY_SANS}" font-size="11.2" font-weight="700" fill="{t["ink"]}">LangGraph · LangChain RAG · Python · Whisper · Ollama · MCP</text>
  <text x="94" y="320" font-family="{MONO}" font-size="8.1" fill="{t["ink_muted"]}">Enterprise agentic workflows &amp; zero-cloud on-device AI</text>
</svg>
'''


# =============================================================================
# 6B. FIG. 08 // ARCHITECTURAL TELEMETRY TITLE BLOCK (436 x 342 — mobile-friendly sibling!)
# =============================================================================
def build_fig08_telemetry(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 436, 342
    lang_colors = t["lang_palette"].split(",")

    # Language proportion bar across x=26..410 (width=384)
    langs = stats["top_langs"]
    bar_x, bar_y, bar_w, bar_h = 26, 168, 384, 12
    seg_svg = []
    lang_leg_svg = []
    cur_x = bar_x
    total_pct = sum(l["pct"] for l in langs) or 100.0
    for idx, l in enumerate(langs):
        c = lang_colors[idx % len(lang_colors)]
        sw = (l["pct"] / total_pct) * bar_w
        if idx == len(langs) - 1:
            sw = max(2.0, bar_x + bar_w - cur_x)
        seg_svg.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{max(2.0, sw - 1.5):.1f}" height="{bar_h}" fill="{c}"/>')
        cur_x += sw

        col = idx % 3
        row = idx // 3
        lx = 26 + col * 130
        ly = 200 + row * 20
        lang_leg_svg.append(
            f'<rect x="{lx}" y="{ly-7.5}" width="7.5" height="7.5" fill="{c}"/>'
            f'<text x="{lx+12}" y="{ly}" font-family="{MONO}" font-size="9" font-weight="700" fill="{t["ink"]}">{esc(l["name"][:10])}</text>'
            f'<text x="{lx+118}" y="{ly}" text-anchor="end" font-family="{MONO}" font-size="8.6" font-weight="600" fill="{t["ink_muted"]}">{l["pct"]:.0f}%</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="FIG. 08 Architectural Telemetry Title Block for Anuragh33">
{grid_defs("f8", t)}
  <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#f8-lg)"/>
  {sheet_frame(w, h, t, ticks="br")}

  <!-- Architectural Title Block Container -->
  <rect x="11" y="11" width="414" height="320" fill="{t["bay_deep"]}" stroke="{t["line"]}" stroke-width="1.25"/>

  <!-- Title Block Heading -->
  <rect x="11" y="11" width="414" height="34" fill="{t["bay"]}" stroke="{t["line"]}" stroke-width="1"/>
  <text x="26" y="32" font-family="{DISPLAY_SANS}" font-size="12.8" font-weight="700" letter-spacing="0.5" fill="{t["ink"]}">ANURAGH RAGIDIMILLI // PORTFOLIO TELEMETRY</text>

  <!-- Row 1: 3 Ruled Live Metric Compartments -->
  <line x1="150" y1="45" x2="150" y2="124" stroke="{t["line_faint"]}" stroke-width="0.9"/>
  <line x1="288" y1="45" x2="288" y2="124" stroke="{t["line_faint"]}" stroke-width="0.9"/>
  <line x1="11" y1="124" x2="425" y2="124" stroke="{t["line"]}" stroke-width="1"/>

  <text x="26" y="66" font-family="{MONO}" font-size="8.2" font-weight="600" fill="{t["ink_muted"]}">CONTRIBUTIONS</text>
  <text x="26" y="96" font-family="{DISPLAY_SANS}" font-size="26" font-weight="700" fill="{t["ink"]}">{stats["total_contributions"]:,}</text>
  <text x="26" y="113" font-family="{MONO}" font-size="8.2" fill="{t["ink_sub"]}">{stats["active_days"]} ACTIVE DAYS</text>

  <text x="164" y="66" font-family="{MONO}" font-size="8.2" font-weight="600" fill="{t["ink_muted"]}">LONGEST STREAK</text>
  <text x="164" y="96" font-family="{DISPLAY_SANS}" font-size="26" font-weight="700" fill="{t["cyan"]}">{stats["longest_streak"]}D</text>
  <text x="164" y="113" font-family="{MONO}" font-size="8.2" fill="{t["ink_sub"]}">{stats["current_streak"]}D ACTIVE NOW</text>

  <text x="302" y="66" font-family="{MONO}" font-size="8.2" font-weight="700" fill="{t["amber"]}">PEAK OUTPUT</text>
  <text x="302" y="96" font-family="{DISPLAY_SANS}" font-size="26" font-weight="700" fill="{t["amber"]}">{stats["peak_day"]}</text>
  <text x="302" y="113" font-family="{MONO}" font-size="8.2" font-weight="600" fill="{t["amber"]}">{esc(fmt_short_date(stats.get("peak_date", "")))} PEAK</text>

  <!-- Row 2: Dynamic Language Distribution Spec -->
  <text x="26" y="148" font-family="{MONO}" font-size="9" font-weight="700" letter-spacing="0.45" fill="{t["ink_sub"]}">LANGUAGE PROPORTION ({stats["total_repos"]} OWNED REPOS)</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{t["grid_minor"]}" stroke="{t["line_faint"]}" stroke-width="0.7"/>
  {"".join(seg_svg)}
  {"".join(lang_leg_svg)}

  <!-- Row 3: Architectural Drawing Stamp Grid -->
  <line x1="11" y1="240" x2="425" y2="240" stroke="{t["line"]}" stroke-width="1"/>
  <line x1="150" y1="240" x2="150" y2="294" stroke="{t["line_faint"]}" stroke-width="0.9"/>
  <line x1="288" y1="240" x2="288" y2="294" stroke="{t["line_faint"]}" stroke-width="0.9"/>
  <line x1="11" y1="294" x2="425" y2="294" stroke="{t["line"]}" stroke-width="1"/>

  <text x="26" y="260" font-family="{MONO}" font-size="8" font-weight="600" fill="{t["ink_muted"]}">REPOSITORIES</text>
  <text x="26" y="279" font-family="{MONO}" font-size="11" font-weight="700" fill="{t["ink"]}">{stats["total_repos"]} ({stats["public_repos"]} PUB)</text>

  <text x="164" y="260" font-family="{MONO}" font-size="8" font-weight="600" fill="{t["ink_muted"]}">SCALE / MODE</text>
  <text x="164" y="279" font-family="{MONO}" font-size="10.5" font-weight="700" fill="{t["ink_sub"]}">1:1 REALTIME</text>

  <text x="302" y="260" font-family="{MONO}" font-size="8" font-weight="600" fill="{t["ink_muted"]}">LAST SYNCED</text>
  <text x="302" y="279" font-family="{MONO}" font-size="10.2" font-weight="700" fill="{t["cyan"]}">{esc(stats["updated_at"])}</text>

  <!-- Bottom Personal Stamp -->
  <text x="218" y="317" text-anchor="middle" font-family="{MONO}" font-size="8.8" font-weight="700" letter-spacing="0.45" fill="{t["ink_sub"]}">OFF THE CLOCK: GAMING OR OUT ON A BIKE</text>
</svg>
'''


def write_svg(filename: str, content: str) -> None:
    (ASSETS / filename).write_text(content.strip() + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--telemetry-only", action="store_true", help="Only refresh telemetry + header stats")
    args = parser.parse_args()

    ASSETS.mkdir(parents=True, exist_ok=True)
    stats = load_or_refresh_stats()

    for theme in ("dark", "light"):
        write_svg(f"plate-header-{theme}.svg", build_header_plate(theme, stats))
        write_svg(f"fig07-survey-{theme}.svg", build_fig07_survey(theme, stats))
        write_svg(f"fig08-telemetry-{theme}.svg", build_fig08_telemetry(theme, stats))

        if not args.telemetry_only:
            write_svg(f"stamp-portfolio-{theme}.svg", build_stamp_svg(theme, "anuragh.fyi", "PORTFOLIO & CASES", primary=True))
            write_svg(f"stamp-linkedin-{theme}.svg", build_stamp_svg(theme, "LinkedIn", "/in/anur3"))
            write_svg(f"stamp-email-{theme}.svg", build_stamp_svg(theme, "Email", "icloud.com"))
            write_svg(f"stamp-repos-{theme}.svg", build_stamp_svg(theme, f"{stats['total_repos']} Repos", f"{stats['public_repos']} PUBLIC"))

            write_svg(f"fig01-vani-{theme}.svg", build_fig01_vani(theme))
            write_svg(f"fig02-notchhub-{theme}.svg", build_fig02_notchhub(theme))

            for pid, svg in build_small_plates(theme).items():
                write_svg(f"{pid}-{theme}.svg", svg)

    print(f"[ok] Generated Prussian Cyanotype SVGs in {ASSETS} (contributions={stats['total_contributions']}, repos={stats['total_repos']})")


if __name__ == "__main__":
    main()
