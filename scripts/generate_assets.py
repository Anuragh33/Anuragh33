#!/usr/bin/env python3
"""
Generate bespoke, dark/light-mode adaptive SVG visual assets for Anuragh33's GitHub Profile.
Zero external dependencies (Python 3 stdlib only) so it runs identically locally and in GitHub Actions.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SNAPSHOT_PATH = ROOT / "scripts" / "stats_snapshot.json"
USERNAME = "Anuragh33"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "card": "#111621",
        "card2": "#161d2b",
        "stage": "#090d14",
        "border": "#242f42",
        "border_strong": "#334155",
        "text": "#f1f5f9",
        "sub": "#94a3b8",
        "muted": "#64748b",
        "pill_bg": "#1a2234",
        "pill_border": "#2b3750",
        "pill_text": "#cbd5e1",
        "dot_grid": "#1e293b",
        "accent": "#8b5cf6",
        "accent2": "#22d3ee",
        "emerald": "#10b981",
        "amber": "#f59e0b",
        "rose": "#fb7185",
        "heat0": "#161d2b",
        "heat1": "#2e1f5e",
        "heat2": "#5b21b6",
        "heat3": "#8b5cf6",
        "heat4": "#22d3ee",
        "btn_bg": "#131a27",
        "btn_border": "#2a354a",
        "btn_text": "#e2e8f0",
        "tile_bg": "#0c111b",
    },
    "light": {
        "bg": "#ffffff",
        "card": "#f8fafc",
        "card2": "#ffffff",
        "stage": "#0d1320",  # Crisp dark macOS mockup stages on light cards (Apple-style contrast)
        "border": "#e2e8f0",
        "border_strong": "#cbd5e1",
        "text": "#0f172a",
        "sub": "#475569",
        "muted": "#64748b",
        "pill_bg": "#eef2ff",
        "pill_border": "#dbeafe",
        "pill_text": "#334155",
        "dot_grid": "#e2e8f0",
        "accent": "#7c3aed",
        "accent2": "#0891b2",
        "emerald": "#059669",
        "amber": "#d97706",
        "rose": "#e11d48",
        "heat0": "#e2e8f0",
        "heat1": "#ddd6fe",
        "heat2": "#a78bfa",
        "heat3": "#7c3aed",
        "heat4": "#0891b2",
        "btn_bg": "#ffffff",
        "btn_border": "#cbd5e1",
        "btn_text": "#0f172a",
        "tile_bg": "#ffffff",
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


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def fetch_github_stats() -> dict[str, Any] | None:
    """Fetch live stats from GitHub GraphQL API using GITHUB_TOKEN or local gh CLI."""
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
                    "User-Agent": "Anuragh33-Profile-Generator",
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
            lang_colors[name] = edge["node"]["color"] or "#8b5cf6"

    top_langs_raw = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:6]
    total_bytes = sum(v for _, v in top_langs_raw) or 1
    top_langs = [
        {"name": name, "pct": round(size * 100.0 / total_bytes, 1), "color": lang_colors[name]}
        for name, size in top_langs_raw
    ]

    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]

    longest_streak = 0
    run = 0
    active_days = 0
    peak_day = 0
    for d in days:
        c = d["contributionCount"]
        if c > 0:
            run += 1
            active_days += 1
            longest_streak = max(longest_streak, run)
            peak_day = max(peak_day, c)
        else:
            run = 0

    current_streak = 0
    for i in range(len(days) - 1, -1, -1):
        if days[i]["contributionCount"] > 0:
            current_streak += 1
        elif i == len(days) - 1:
            continue
        else:
            break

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
        for w in weeks
    ]

    return {
        "updated_at": datetime.now(timezone.utc).strftime("%b %d, %Y"),
        "total_contributions": cal["totalContributions"],
        "total_repos": user["repositories"]["totalCount"],
        "public_repos": public_repos,
        "active_days": active_days,
        "longest_streak": longest_streak,
        "current_streak": current_streak,
        "peak_day": peak_day,
        "top_langs": top_langs,
        "weeks": grid,
    }


def load_or_refresh_stats(allow_downgrade: bool = False) -> dict[str, Any]:
    existing: dict[str, Any] | None = None
    if SNAPSHOT_PATH.exists():
        existing = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))

    fresh = fetch_github_stats()
    if fresh:
        has_pat = bool(os.environ.get("PROFILE_TOKEN"))
        if (
            existing
            and not allow_downgrade
            and not has_pat
            and os.environ.get("GITHUB_ACTIONS") == "true"
            and fresh["total_contributions"] < existing["total_contributions"] * 0.5
        ):
            print("[info] Public-only CI token saw fewer contributions than snapshot; preserving private-inclusive snapshot.")
            return existing
        SNAPSHOT_PATH.write_text(json.dumps(fresh, indent=2), encoding="utf-8")
        return fresh

    if existing:
        return existing
    raise RuntimeError("Could not fetch GitHub stats and no local stats_snapshot.json exists.")


def pill_width(label: str, font_size: float = 10.5, pad_x: float = 18.0) -> float:
    return round(len(label) * (font_size * 0.61) + pad_x, 1)


def render_chips(
    chips: list[str],
    x_start: float,
    y: float,
    t: dict[str, str],
    max_x: float = 412.0,
    font_size: float = 10.0,
    height: float = 22.0,
    gap: float = 6.0,
) -> str:
    parts: list[str] = []
    cx = x_start
    for label in chips:
        w = pill_width(label, font_size, pad_x=16.0)
        if cx + w > max_x:
            break
        parts.append(
            f'<rect x="{cx:.1f}" y="{y:.1f}" width="{w:.1f}" height="{height:.1f}" rx="6" '
            f'fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>'
            f'<text x="{cx + w/2:.1f}" y="{y + height/2 + 3.5:.1f}" text-anchor="middle" '
            f'font-family="{MONO}" font-size="{font_size}" font-weight="500" fill="{t["pill_text"]}">{esc(label)}</text>'
        )
        cx += w + gap
    return "\n  ".join(parts)


# =============================================================================
# 1. HERO BANNER (880 x 272)
# =============================================================================
def build_hero_svg(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 272
    total_contrib = stats["total_contributions"]
    total_repos = stats["total_repos"]

    # Equalizer bars for the Vani mini-card inside hero
    eq_heights = [10, 18, 28, 16, 34, 22, 30, 14, 26, 36, 20, 14, 24, 12]
    eq_bars = []
    for i, bh in enumerate(eq_heights):
        bx = 562 + i * 9
        by = 122 - bh / 2
        delay = round(i * 0.09, 2)
        color = "#a78bfa" if i % 2 == 0 else "#22d3ee"
        eq_bars.append(
            f'<rect x="{bx}" y="{by:.1f}" width="4.5" height="{bh}" rx="2.25" fill="{color}" '
            f'class="eq-bar" style="transform-origin: {bx + 2.25}px 122px; animation-delay: {delay}s;"/>'
        )
    eq_svg = "\n    ".join(eq_bars)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Anuragh Ragidimilli — Full-Stack AI and Local-First Desktop Engineer">
  <defs>
    <linearGradient id="hero-title-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent"]}"/>
      <stop offset="55%" stop-color="{t["accent2"]}"/>
      <stop offset="100%" stop-color="{t["emerald"]}"/>
    </linearGradient>
    <radialGradient id="glow-left" cx="15%" cy="15%" r="60%">
      <stop offset="0%" stop-color="{t["accent"]}" stop-opacity="{0.22 if theme_name == 'dark' else 0.12}"/>
      <stop offset="100%" stop-color="{t["accent"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glow-right" cx="84%" cy="55%" r="48%">
      <stop offset="0%" stop-color="{t["accent2"]}" stop-opacity="{0.20 if theme_name == 'dark' else 0.10}"/>
      <stop offset="100%" stop-color="{t["accent2"]}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dot-grid" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="{t["dot_grid"]}" opacity="{0.65 if theme_name == 'dark' else 0.9}"/>
    </pattern>
    <linearGradient id="stage-border" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#8b5cf6" stop-opacity="0.55"/>
      <stop offset="50%" stop-color="#22d3ee" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#334155" stop-opacity="0.4"/>
    </linearGradient>
    <clipPath id="hero-clip">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18"/>
    </clipPath>
  </defs>
  <style>
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.4; transform: scale(0.85); }}
    }}
    @keyframes eqWave {{
      0%, 100% {{ transform: scaleY(0.45); opacity: 0.72; }}
      50% {{ transform: scaleY(1.08); opacity: 1; }}
    }}
    @keyframes blinkCursor {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @keyframes floatSlow {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-3px); }}
    }}
    .pulse-dot {{ animation: pulseDot 2.2s ease-in-out infinite; transform-origin: 43px 38px; }}
    .eq-bar {{ animation: eqWave 1.6s ease-in-out infinite; }}
    .cursor {{ animation: blinkCursor 1.1s steps(1) infinite; }}
    .float-slow {{ animation: floatSlow 4.5s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#hero-clip)">
    <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{t["card"]}"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#dot-grid)"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#glow-left)"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#glow-right)"/>

    <!-- Top status badge -->
    <rect x="30" y="25" width="276" height="26" rx="13" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>
    <circle cx="43" cy="38" r="4" fill="{t["emerald"]}" class="pulse-dot"/>
    <text x="55" y="42" font-family="{MONO}" font-size="10.5" font-weight="600" letter-spacing="0.5" fill="{t["pill_text"]}">OPEN TO AI PRODUCT ENGINEERING</text>

    <!-- Main Identity -->
    <text x="30" y="95" font-family="{SANS}" font-size="34" font-weight="800" letter-spacing="-0.8" fill="{t["text"]}">Anuragh Ragidimilli</text>
    <text x="30" y="124" font-family="{SANS}" font-size="16.5" font-weight="700" fill="url(#hero-title-grad)">Full-Stack AI &amp; Local-First Desktop Engineer</text>

    <!-- Value Prop -->
    <text x="30" y="156" font-family="{SANS}" font-size="13.5" fill="{t["sub"]}">4+ yrs enterprise AI (LangGraph · RAG · Next.js) — 47% workflow reduction</text>
    <text x="30" y="177" font-family="{SANS}" font-size="13.5" fill="{t["sub"]}">Building zero-cloud macOS &amp; desktop apps with Swift 6, Rust, Tauri &amp; AI</text>

    <!-- Bottom Highlight Pills -->
    <g transform="translate(30, 206)">
      <rect x="0" y="0" width="166" height="36" rx="10" fill="{t["tile_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
      <text x="14" y="15" font-family="{MONO}" font-size="9.5" fill="{t["muted"]}">YEARLY ACTIVITY</text>
      <text x="14" y="30" font-family="{SANS}" font-size="13" font-weight="700" fill="{t["text"]}">{total_contrib:,} contributions</text>

      <rect x="176" y="0" width="146" height="36" rx="10" fill="{t["tile_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
      <text x="190" y="15" font-family="{MONO}" font-size="9.5" fill="{t["muted"]}">SHIPPED SOLO</text>
      <text x="190" y="30" font-family="{SANS}" font-size="13" font-weight="700" fill="{t["text"]}">9+ AI products</text>

      <rect x="332" y="0" width="128" height="36" rx="10" fill="{t["tile_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
      <text x="346" y="15" font-family="{MONO}" font-size="9.5" fill="{t["muted"]}">REPOSITORIES</text>
      <text x="346" y="30" font-family="{SANS}" font-size="13" font-weight="700" fill="{t["text"]}">{total_repos} repos</text>
    </g>

    <!-- Right Visual Centerpiece: Stylized macOS Local-First AI Workspace -->
    <g class="float-slow">
      <!-- Outer desktop glass frame -->
      <rect x="524" y="24" width="326" height="224" rx="16" fill="{t["stage"]}" stroke="url(#stage-border)" stroke-width="1.2"/>
      <!-- Top menu bar + NotchHub Dynamic Island -->
      <rect x="525" y="25" width="324" height="26" rx="15" fill="#0d1320"/>
      <circle cx="542" cy="38" r="3.5" fill="#ef4444" opacity="0.85"/>
      <circle cx="554" cy="38" r="3.5" fill="#f59e0b" opacity="0.85"/>
      <circle cx="566" cy="38" r="3.5" fill="#10b981" opacity="0.85"/>
      <!-- Dynamic Island pill -->
      <rect x="628" y="30" width="118" height="17" rx="8.5" fill="#020617" stroke="#26334a" stroke-width="1"/>
      <circle cx="640" cy="38.5" r="3" fill="#22d3ee"/>
      <text x="649" y="42" font-family="{MONO}" font-size="8.5" fill="#e2e8f0">NotchHub · 24:10</text>
      <circle cx="736" cy="38.5" r="2.2" fill="#10b981"/>
      <text x="808" y="41.5" font-family="{MONO}" font-size="8.5" fill="#64748b">macOS</text>

      <!-- Card 1: Vani Live Waveform Widget -->
      <rect x="542" y="64" width="290" height="86" rx="12" fill="#111827" stroke="#243047" stroke-width="1"/>
      <text x="556" y="83" font-family="{MONO}" font-size="9.5" font-weight="700" fill="#c4b5fd">VANI · ON-DEVICE VOICE</text>
      <rect x="752" y="72" width="68" height="16" rx="8" fill="#1e1b4b" stroke="#6d28d9" stroke-width="0.8"/>
      <text x="786" y="83" text-anchor="middle" font-family="{MONO}" font-size="8" font-weight="600" fill="#a78bfa">OFFLINE</text>
      {eq_svg}
      <text x="706" y="118" font-family="{SANS}" font-size="10" font-weight="600" fill="#e2e8f0">Whisper Metal</text>
      <text x="706" y="132" font-family="{MONO}" font-size="8.5" fill="#64748b">Parakeet ONNX</text>

      <!-- Card 2: NeuralTerm / Local AI Split Pane -->
      <rect x="542" y="160" width="184" height="74" rx="11" fill="#0b1220" stroke="#1e293b" stroke-width="1"/>
      <text x="554" y="177" font-family="{MONO}" font-size="8.5" fill="#22d3ee">$ neuralterm --pty rust</text>
      <text x="554" y="193" font-family="{MONO}" font-size="8.5" fill="#94a3b8">▸ claude-session: ready</text>
      <text x="554" y="208" font-family="{MONO}" font-size="8.5" fill="#10b981">✓ 0 cloud latency</text>
      <rect x="554" y="216" width="6" height="9" rx="1" fill="#8b5cf6" class="cursor"/>

      <!-- Card 3: Local LLM / Swift 6 mini-tile -->
      <rect x="734" y="160" width="98" height="74" rx="11" fill="#111827" stroke="#243047" stroke-width="1"/>
      <text x="746" y="178" font-family="{MONO}" font-size="8.5" fill="#94a3b8">STACK</text>
      <text x="746" y="196" font-family="{MONO}" font-size="9.5" font-weight="700" fill="#f8fafc">Swift 6</text>
      <text x="746" y="210" font-family="{MONO}" font-size="9.5" font-weight="700" fill="#fb923c">Rust</text>
      <text x="746" y="224" font-family="{MONO}" font-size="9.5" font-weight="700" fill="#38bdf8">Next.js</text>
    </g>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" stroke="{t["border"]}" stroke-width="1"/>
</svg>
'''


# =============================================================================
# 2. UNIFIED ACTION BUTTONS (4 custom pill SVGs matching theme)
# =============================================================================
def build_button_svg(theme_name: str, label: str, sub: str, accent: str, icon_svg: str, width: int = 196) -> str:
    t = THEMES[theme_name]
    h = 42
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}" fill="none" role="img" aria-label="{esc(label)}">
  <rect x="0.5" y="0.5" width="{width-1}" height="{h-1}" rx="11" fill="{t["btn_bg"]}" stroke="{t["btn_border"]}" stroke-width="1"/>
  <rect x="9" y="9" width="24" height="24" rx="7" fill="{accent}" fill-opacity="0.16"/>
  {icon_svg}
  <text x="42" y="19.5" font-family="{SANS}" font-size="12" font-weight="700" fill="{t["btn_text"]}">{esc(label)}</text>
  <text x="42" y="32.5" font-family="{MONO}" font-size="9.5" fill="{t["muted"]}">{esc(sub)}</text>
  <text x="{width - 18}" y="25" font-family="{SANS}" font-size="12" font-weight="600" fill="{accent}">↗</text>
</svg>
'''


# =============================================================================
# 3. 6 BESPOKE VISUAL PRODUCT SHOWCASE CARDS (430 x 244 each)
# =============================================================================
def wrap_project_card(
    theme_name: str,
    card_id: str,
    title: str,
    badge: str,
    accent: str,
    accent2: str,
    desc1: str,
    desc2: str,
    chips: list[str],
    stage_artwork: str,
    extra_css: str = "",
) -> str:
    t = THEMES[theme_name]
    w, h = 430, 244
    badge_w = pill_width(badge, 9.0, pad_x=16.0)
    chips_svg = render_chips(chips, 20, 206, t, max_x=410, font_size=9.5, height=22)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(title)} — {esc(desc1)}">
  <defs>
    <radialGradient id="g-{card_id}" cx="75%" cy="18%" r="72%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.30"/>
      <stop offset="55%" stop-color="{accent2}" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="{t["stage"]}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="clip-{card_id}">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16"/>
    </clipPath>
    <clipPath id="stage-clip-{card_id}">
      <rect x="10" y="10" width="410" height="106" rx="11"/>
    </clipPath>
  </defs>
  <style>
    {extra_css}
  </style>
  <g clip-path="url(#clip-{card_id})">
    <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16" fill="{t["card"]}"/>

    <!-- Visual Product Stage -->
    <g clip-path="url(#stage-clip-{card_id})">
      <rect x="10" y="10" width="410" height="106" rx="11" fill="{t["stage"]}"/>
      <rect x="10" y="10" width="410" height="106" rx="11" fill="url(#g-{card_id})"/>
      {stage_artwork}
    </g>
    <rect x="10.5" y="10.5" width="409" height="105" rx="11" stroke="{accent}" stroke-opacity="0.28" stroke-width="1"/>

    <!-- Card Editorial Body -->
    <text x="20" y="144" font-family="{SANS}" font-size="18" font-weight="800" letter-spacing="-0.3" fill="{t["text"]}">{esc(title)}</text>

    <!-- Status Pill -->
    <rect x="{410 - badge_w:.1f}" y="127" width="{badge_w:.1f}" height="21" rx="10.5" fill="{accent}" fill-opacity="{0.18 if theme_name == 'dark' else 0.12}" stroke="{accent}" stroke-opacity="0.45" stroke-width="1"/>
    <text x="{410 - badge_w/2:.1f}" y="140.5" text-anchor="middle" font-family="{MONO}" font-size="9" font-weight="700" fill="{accent if theme_name == 'light' else '#f8fafc'}">{esc(badge)}</text>

    <!-- Description -->
    <text x="20" y="168" font-family="{SANS}" font-size="12.5" fill="{t["sub"]}">{esc(desc1)}</text>
    <text x="20" y="186" font-family="{SANS}" font-size="12.5" fill="{t["sub"]}">{esc(desc2)}</text>

    <!-- Tech Stack Chips -->
    {chips_svg}
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16" stroke="{t["border"]}" stroke-width="1"/>
</svg>
'''


def build_project_cards(theme_name: str) -> dict[str, str]:
    cards: dict[str, str] = {}

    # 1. VANI — animated offline voice waveform + Option keycap
    vani_bars = []
    heights = [12, 22, 34, 18, 44, 28, 38, 16, 48, 30, 22, 40, 26, 16, 32, 20, 14]
    for i, bh in enumerate(heights):
        bx = 166 + i * 11
        by = 63 - bh / 2
        delay = round(i * 0.08, 2)
        c = "#a78bfa" if i % 2 == 0 else "#22d3ee"
        vani_bars.append(
            f'<rect x="{bx}" y="{by:.1f}" width="5.5" height="{bh}" rx="2.75" fill="{c}" '
            f'class="vw" style="transform-origin:{bx+2.75}px 63px; animation-delay:{delay}s;"/>'
        )
    vani_art = f'''
      <rect x="28" y="32" width="114" height="62" rx="10" fill="#111827" stroke="#312e81" stroke-width="1"/>
      <rect x="38" y="42" width="44" height="20" rx="5" fill="#1e1b4b" stroke="#7c3aed" stroke-width="1"/>
      <text x="60" y="55" text-anchor="middle" font-family="{MONO}" font-size="9.5" font-weight="700" fill="#ddd6fe">⌥ Opt</text>
      <text x="89" y="55" font-family="{MONO}" font-size="8.5" fill="#94a3b8">HOLD</text>
      <text x="38" y="81" font-family="{MONO}" font-size="8.5" fill="#22d3ee">● 100% OFFLINE</text>
      {"".join(vani_bars)}
      <rect x="364" y="24" width="44" height="18" rx="9" fill="#0f172a" stroke="#22d3ee" stroke-opacity="0.5" stroke-width="1"/>
      <text x="386" y="36" text-anchor="middle" font-family="{MONO}" font-size="8" font-weight="700" fill="#67e8f9">v2.1</text>
    '''
    vani_css = "@keyframes vw { 0%,100% { transform: scaleY(0.45); opacity:0.7; } 50% { transform: scaleY(1.05); opacity:1; } } .vw { animation: vw 1.5s ease-in-out infinite; }"
    cards["vani"] = wrap_project_card(
        theme_name, "vani", "Vani (वाणी)", "LIVE SITE ↗", "#8b5cf6", "#22d3ee",
        "100% offline voice dictation & hands-free voice actions.",
        "Whisper Metal, Parakeet ONNX & Apple AI — zero cloud.",
        ["Tauri v2", "Rust", "Swift", "Whisper / ONNX"],
        vani_art, vani_css,
    )

    # 2. NOTCHHUB — MacBook Dynamic Island HUD
    notch_art = f'''
      <!-- MacBook top bezel bar -->
      <rect x="10" y="10" width="410" height="16" fill="#020617"/>
      <!-- Expanded Dynamic Island -->
      <path d="M 68 10 L 362 10 L 362 78 C 362 92 350 102 336 102 L 94 102 C 80 102 68 92 68 78 Z" fill="#030712" stroke="#334155" stroke-width="1.2"/>
      <!-- Camera pill cutout -->
      <circle cx="215" cy="21" r="4" fill="#1e293b" stroke="#475569" stroke-width="1"/>
      <circle cx="215" cy="21" r="1.5" fill="#38bdf8"/>
      <!-- Left widget: AI Quotas -->
      <text x="86" y="45" font-family="{MONO}" font-size="8.5" font-weight="700" fill="#94a3b8">AI QUOTAS</text>
      <text x="86" y="61" font-family="{MONO}" font-size="8.5" fill="#e2e8f0">Claude</text>
      <rect x="124" y="54" width="52" height="6" rx="3" fill="#1e293b"/>
      <rect x="124" y="54" width="41" height="6" rx="3" fill="#8b5cf6"/>
      <text x="86" y="79" font-family="{MONO}" font-size="8.5" fill="#e2e8f0">Codex</text>
      <rect x="124" y="72" width="52" height="6" rx="3" fill="#1e293b"/>
      <rect x="124" y="72" width="46" height="6" rx="3" fill="#22d3ee"/>
      <!-- Center divider -->
      <line x1="194" y1="36" x2="194" y2="88" stroke="#1e293b" stroke-width="1"/>
      <!-- Center widget: Pomodoro Ring -->
      <circle cx="234" cy="63" r="20" stroke="#1e293b" stroke-width="4"/>
      <circle cx="234" cy="63" r="20" stroke="#f59e0b" stroke-width="4" stroke-dasharray="92 126" stroke-linecap="round" transform="rotate(-90 234 63)"/>
      <text x="234" y="66" text-anchor="middle" font-family="{MONO}" font-size="9" font-weight="700" fill="#fef3c7">24:10</text>
      <!-- Right divider -->
      <line x1="274" y1="36" x2="274" y2="88" stroke="#1e293b" stroke-width="1"/>
      <!-- Right widget: Drop Shelf -->
      <rect x="288" y="40" width="58" height="46" rx="8" fill="#0f172a" stroke="#38bdf8" stroke-dasharray="3 2" stroke-width="1"/>
      <text x="317" y="61" text-anchor="middle" font-family="{SANS}" font-size="11" fill="#38bdf8">⇣</text>
      <text x="317" y="75" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="#94a3b8">DROP SHELF</text>
    '''
    cards["notchhub"] = wrap_project_card(
        theme_name, "notchhub", "NotchHub", "v1.5.2 DMG ↗", "#f59e0b", "#38bdf8",
        "Native macOS Dynamic Island hub in your MacBook notch.",
        "Live AI subscription quotas, Pomodoro timer & drop shelf.",
        ["Swift 6", "SwiftUI", "AppKit", "macOS 15+"],
        notch_art,
    )

    # 3. SHORTLY — Video Timeline + 9:16 Vertical Shorts Preview
    shortly_art = f'''
      <!-- Timeline tracks -->
      <rect x="26" y="24" width="252" height="78" rx="9" fill="#0f172a" stroke="#243047" stroke-width="1"/>
      <text x="38" y="39" font-family="{MONO}" font-size="8" fill="#94a3b8">AI SCENE CUTS · OLLAMA / MLX</text>
      <!-- Track 1 -->
      <rect x="38" y="47" width="64" height="14" rx="4" fill="#7c3aed" fill-opacity="0.8"/>
      <rect x="108" y="47" width="84" height="14" rx="4" fill="#06b6d4" fill-opacity="0.8"/>
      <rect x="198" y="47" width="66" height="14" rx="4" fill="#f43f5e" fill-opacity="0.8"/>
      <!-- Track 2 -->
      <rect x="38" y="67" width="110" height="11" rx="3.5" fill="#1e293b" stroke="#475569" stroke-width="0.8"/>
      <rect x="154" y="67" width="110" height="11" rx="3.5" fill="#1e293b" stroke="#475569" stroke-width="0.8"/>
      <!-- Track 3 captions -->
      <rect x="38" y="84" width="226" height="8" rx="4" fill="#1e293b"/>
      <rect x="52" y="84" width="46" height="8" rx="4" fill="#f59e0b"/>
      <rect x="130" y="84" width="62" height="8" rx="4" fill="#a78bfa"/>
      <!-- Animated Playhead -->
      <g class="playhead">
        <line x1="118" y1="42" x2="118" y2="96" stroke="#22d3ee" stroke-width="1.8"/>
        <polygon points="113,42 123,42 118,48" fill="#22d3ee"/>
      </g>

      <!-- 9:16 Vertical Preview Card -->
      <rect x="304" y="20" width="54" height="86" rx="9" fill="#111827" stroke="#f43f5e" stroke-opacity="0.7" stroke-width="1.2"/>
      <rect x="311" y="29" width="40" height="44" rx="5" fill="#1e1b4b"/>
      <polygon points="327,44 327,58 338,51" fill="#f8fafc"/>
      <rect x="312" y="79" width="38" height="6" rx="3" fill="#f59e0b"/>
      <rect x="316" y="89" width="30" height="5" rx="2.5" fill="#475569"/>
      <text x="386" y="54" text-anchor="middle" font-family="{SANS}" font-size="14" font-weight="800" fill="#f8fafc">20+</text>
      <text x="386" y="69" text-anchor="middle" font-family="{MONO}" font-size="8" fill="#fb7185">SHORTS</text>
      <text x="386" y="81" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="#94a3b8">9:16 AI</text>
    '''
    shortly_css = "@keyframes slideHead { 0%,100% { transform: translateX(0px); } 50% { transform: translateX(72px); } } .playhead { animation: slideHead 4.5s ease-in-out infinite; }"
    cards["shortly"] = wrap_project_card(
        theme_name, "shortly", "SHORTLY", "LIVE SITE ↗", "#f43f5e", "#8b5cf6",
        "On-device AI video studio: 1 long video → 20+ vertical shorts.",
        "Powered locally by Ollama, Gemma 4, MLX & FFmpeg.",
        ["TypeScript", "Swift", "Local LLM", "FFmpeg"],
        shortly_art, shortly_css,
    )

    # 4. NEURALTERM — Split-pane AI Terminal Multiplexer
    nt_art = f'''
      <rect x="26" y="20" width="378" height="86" rx="10" fill="#050810" stroke="#1e293b" stroke-width="1.2"/>
      <!-- Top bar -->
      <circle cx="40" cy="31" r="3" fill="#ef4444"/>
      <circle cx="50" cy="31" r="3" fill="#f59e0b"/>
      <circle cx="60" cy="31" r="3" fill="#10b981"/>
      <text x="215" y="34" text-anchor="middle" font-family="{MONO}" font-size="8.5" fill="#64748b">neuralterm — zsh | claude-bridge</text>
      <line x1="26" y1="41" x2="404" y2="41" stroke="#1e293b" stroke-width="1"/>
      <!-- Split divider -->
      <line x1="224" y1="41" x2="224" y2="106" stroke="#1e293b" stroke-width="1"/>
      <!-- Left pane: Rust PTY -->
      <text x="36" y="56" font-family="{MONO}" font-size="8.5" fill="#22d3ee">$ cargo build --release</text>
      <text x="36" y="70" font-family="{MONO}" font-size="8.5" fill="#94a3b8">  Compiling pty-mux v0.9</text>
      <text x="36" y="84" font-family="{MONO}" font-size="8.5" fill="#10b981">  Finished in 1.42s ✓</text>
      <rect x="36" y="91" width="6" height="9" rx="1" fill="#22d3ee" class="nt-cur"/>
      <!-- Right pane: Claude Context -->
      <rect x="234" y="48" width="84" height="14" rx="4" fill="#164e63"/>
      <text x="276" y="58" text-anchor="middle" font-family="{MONO}" font-size="7.5" font-weight="700" fill="#67e8f9">✦ CLAUDE CTX</text>
      <text x="234" y="75" font-family="{MONO}" font-size="8.5" fill="#e2e8f0">Exit 0 · parsed stdout</text>
      <text x="234" y="89" font-family="{MONO}" font-size="8.5" fill="#a78bfa">Ready for next repair →</text>
    '''
    nt_css = "@keyframes ntBlink { 0%,49% { opacity:1; } 50%,100% { opacity:0; } } .nt-cur { animation: ntBlink 1.1s steps(1) infinite; }"
    cards["neuralterm"] = wrap_project_card(
        theme_name, "neuralterm", "NeuralTerm", "LIVE SITE ↗", "#06b6d4", "#10b981",
        "AI-native desktop terminal multiplexer for real dev work.",
        "Native Rust PTY split panes, SSH & Claude context bridge.",
        ["Tauri", "Rust PTY", "TypeScript", "Claude AI"],
        nt_art, nt_css,
    )

    # 5. POINTERSENSE — Highlighted text + cursor + floating glass AI pill
    ps_art = f'''
      <!-- Background document lines -->
      <rect x="28" y="26" width="166" height="8" rx="4" fill="#1e293b"/>
      <rect x="28" y="42" width="64" height="12" rx="4" fill="#1e293b"/>
      <!-- Selected text highlight -->
      <rect x="98" y="40" width="106" height="16" rx="4" fill="#7c3aed" fill-opacity="0.45" stroke="#a78bfa" stroke-width="1"/>
      <text x="151" y="51" text-anchor="middle" font-family="{MONO}" font-size="8" fill="#ede9fe">zero-copy buffer</text>
      <rect x="28" y="64" width="142" height="8" rx="4" fill="#1e293b"/>
      <rect x="28" y="80" width="112" height="8" rx="4" fill="#1e293b"/>
      <!-- macOS pointer cursor -->
      <polygon points="196,52 196,74 202,68 207,77 211,75 206,66 213,66" fill="#f8fafc" stroke="#0f172a" stroke-width="1.2"/>
      <!-- Floating AI Explanation Pill -->
      <rect x="224" y="24" width="180" height="78" rx="12" fill="#111827" stroke="#38bdf8" stroke-opacity="0.6" stroke-width="1.2"/>
      <circle cx="240" cy="40" r="6" fill="#7c3aed"/>
      <text x="240" y="43" text-anchor="middle" font-family="{SANS}" font-size="8" fill="#ffffff">✦</text>
      <text x="252" y="43" font-family="{SANS}" font-size="10" font-weight="700" fill="#f8fafc">PointerSense AI</text>
      <text x="236" y="61" font-family="{SANS}" font-size="9" fill="#cbd5e1">Transfers memory directly</text>
      <text x="236" y="75" font-family="{SANS}" font-size="9" fill="#cbd5e1">without intermediate copies.</text>
      <rect x="236" y="84" width="64" height="11" rx="5.5" fill="#1e293b"/>
      <text x="268" y="92" text-anchor="middle" font-family="{MONO}" font-size="7" fill="#38bdf8">INSTANT HUD</text>
    '''
    cards["pointersense"] = wrap_project_card(
        theme_name, "pointersense", "PointerSense", "LIVE SITE ↗", "#38bdf8", "#8b5cf6",
        "Your cursor reads the screen anywhere on macOS.",
        "Select any text to get an instant AI explanation pill.",
        ["macOS", "TypeScript", "Screen AI", "Floating HUD"],
        ps_art,
    )

    # 6. OLIVER — Invisible Meeting Overlay HUD
    oliver_art = f'''
      <!-- Dimmed meeting call grid behind -->
      <rect x="26" y="22" width="146" height="82" rx="9" fill="#0f172a" stroke="#1e293b" stroke-width="1"/>
      <circle cx="72" cy="54" r="14" fill="#1e293b"/>
      <path d="M 52 84 C 52 72 92 72 92 84" fill="#1e293b"/>
      <circle cx="132" cy="54" r="14" fill="#1e293b"/>
      <path d="M 112 84 C 112 72 152 72 152 84" fill="#1e293b"/>
      <rect x="36" y="30" width="46" height="13" rx="6.5" fill="#020617"/>
      <circle cx="45" cy="36.5" r="2.5" fill="#ef4444"/>
      <text x="53" y="39.5" font-family="{MONO}" font-size="7" fill="#94a3b8">CALL</text>

      <!-- Floating Translucent Stealth HUD -->
      <rect x="150" y="20" width="254" height="86" rx="12" fill="#0b1322" fill-opacity="0.95" stroke="#10b981" stroke-opacity="0.65" stroke-width="1.2"/>
      <circle cx="166" cy="36" r="3.5" fill="#10b981" class="ol-pulse"/>
      <text x="176" y="39" font-family="{MONO}" font-size="8.5" font-weight="700" fill="#6ee7b7">OLIVER · STEALTH OVERLAY</text>
      <rect x="344" y="28" width="48" height="15" rx="7.5" fill="#064e3b"/>
      <text x="368" y="38.5" text-anchor="middle" font-family="{MONO}" font-size="7.5" font-weight="700" fill="#34d399">HIDDEN</text>
      <line x1="162" y1="49" x2="392" y2="49" stroke="#1e293b" stroke-width="1"/>
      <text x="164" y="65" font-family="{SANS}" font-size="9.5" font-weight="600" fill="#f1f5f9">Suggested response:</text>
      <text x="164" y="80" font-family="{SANS}" font-size="9" fill="#94a3b8">Use LangGraph state checkpoints for</text>
      <text x="164" y="93" font-family="{SANS}" font-size="9" fill="#94a3b8">deterministic retries &amp; audit trails.</text>
    '''
    oliver_css = "@keyframes olPulse { 0%,100% { opacity:1; } 50% { opacity:0.3; } } .ol-pulse { animation: olPulse 1.8s ease-in-out infinite; }"
    cards["oliver"] = wrap_project_card(
        theme_name, "oliver", "Oliver", "LIVE SITE ↗", "#10b981", "#06b6d4",
        "Invisible AI overlay built for live macOS meetings.",
        "Listens in real time & surfaces concise answers on screen.",
        ["Rust", "macOS", "Real-Time AI", "Stealth Overlay"],
        oliver_art, oliver_css,
    )

    return cards


# =============================================================================
# 4. STACK ARCHITECTURE BENTO (880 x 196)
# =============================================================================
def build_stack_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 880, 196
    cols = [
        (
            "NATIVE & DESKTOP",
            "Local-first macOS & cross-platform apps",
            t["accent"],
            [["Swift 6", "SwiftUI", "AppKit"], ["Rust", "Tauri v2", "Electron"]],
        ),
        (
            "FULL-STACK WEB",
            "Production apps, APIs & design systems",
            t["accent2"],
            [["TypeScript", "Next.js", "React"], ["FastAPI", "Node.js", "Go", "Tailwind"]],
        ),
        (
            "AI SYSTEMS & AGENTS",
            "Enterprise RAG & on-device inference",
            t["emerald"],
            [["LangGraph", "LangChain", "Python"], ["Whisper", "ONNX", "Ollama", "MCP", "AWS"]],
        ),
    ]

    col_w = 272
    gap = 16
    start_x = 16
    col_svgs = []
    for idx, (heading, sub, accent, rows) in enumerate(cols):
        x = start_x + idx * (col_w + gap)
        row1 = render_chips(rows[0], x + 16, 98, t, max_x=x + col_w - 14, font_size=9.5, height=26, gap=6)
        row2 = render_chips(rows[1], x + 16, 132, t, max_x=x + col_w - 14, font_size=9.5, height=26, gap=6)
        col_svgs.append(f'''
    <rect x="{x}" y="16" width="{col_w}" height="164" rx="14" fill="{t["tile_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
    <rect x="{x + 16}" y="32" width="28" height="4" rx="2" fill="{accent}"/>
    <text x="{x + 16}" y="54" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="0.6" fill="{t["text"]}">{esc(heading)}</text>
    <text x="{x + 16}" y="73" font-family="{SANS}" font-size="11.5" fill="{t["muted"]}">{esc(sub)}</text>
    {row1}
    {row2}''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Engineering Stack — Native Desktop, Full-Stack Web, AI Systems">
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>
  {"".join(col_svgs)}
</svg>
'''


# =============================================================================
# 5. LIVE GITHUB TELEMETRY DASHBOARD (880 x 332)
# =============================================================================
def build_telemetry_svg(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 332

    # KPI tiles
    kpis = [
        ("CONTRIBUTIONS (12 MO)", f"{stats['total_contributions']:,}", f"{stats['active_days']} active days", t["accent"]),
        ("OWNED REPOSITORIES", f"{stats['total_repos']}", f"{stats['public_repos']} public repos", t["accent2"]),
        ("LONGEST STREAK", f"{stats['longest_streak']} days", f"{stats['current_streak']}d current streak", t["emerald"]),
        ("PEAK OUTPUT DAY", f"{stats['peak_day']} commits", "single-day high", t["amber"]),
    ]
    kpi_svgs = []
    kw = 198
    kgap = 12
    for i, (label, val, sub, color) in enumerate(kpis):
        x = 26 + i * (kw + kgap)
        kpi_svgs.append(f'''
    <rect x="{x}" y="52" width="{kw}" height="64" rx="12" fill="{t["tile_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
    <rect x="{x}" y="64" width="3" height="40" rx="1.5" fill="{color}"/>
    <text x="{x + 14}" y="70" font-family="{MONO}" font-size="9" font-weight="600" letter-spacing="0.4" fill="{t["muted"]}">{esc(label)}</text>
    <text x="{x + 14}" y="94" font-family="{SANS}" font-size="20" font-weight="800" fill="{t["text"]}">{esc(val)}</text>
    <text x="{x + 14}" y="109" font-family="{MONO}" font-size="9" fill="{t["sub"]}">{esc(sub)}</text>''')

    # 53-week real Contribution Heatmap
    weeks = stats["weeks"][-53:]
    cell = 11
    cgap = 3.6
    step = cell + cgap
    grid_x = 54
    grid_y = 168
    heat_colors = [t["heat0"], t["heat1"], t["heat2"], t["heat3"], t["heat4"]]

    cells_svg = []
    month_labels_svg = []
    seen_months: set[tuple[int, int]] = set()
    month_names = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for wi, week in enumerate(weeks):
        wx = grid_x + wi * step
        if week:
            parts = week[0]["date"].split("-")
            ym = (int(parts[0]), int(parts[1]))
            if ym not in seen_months and wi < len(weeks) - 1:
                seen_months.add(ym)
                month_labels_svg.append(
                    f'<text x="{wx:.1f}" y="{grid_y - 7}" font-family="{MONO}" font-size="8.5" fill="{t["muted"]}">{month_names[ym[1]]}</text>'
                )
        for di, day in enumerate(week):
            dy = grid_y + di * step
            lvl = max(0, min(4, int(day["level"])))
            fill = heat_colors[lvl]
            cells_svg.append(
                f'<rect x="{wx:.1f}" y="{dy:.1f}" width="{cell}" height="{cell}" rx="2.6" fill="{fill}"/>'
            )

    # Day labels
    day_labels = [(1, "Mon"), (3, "Wed"), (5, "Fri")]
    day_lbl_svg = "".join(
        f'<text x="26" y="{grid_y + idx * step + 8.5:.1f}" font-family="{MONO}" font-size="8.5" fill="{t["muted"]}">{lbl}</text>'
        for idx, lbl in day_labels
    )

    # Language stacked bar
    langs = stats["top_langs"]
    bar_x = 26
    bar_y = 286
    bar_w = 828
    bar_h = 9
    seg_svg = []
    leg_svg = []
    cur_x = bar_x
    total_pct = sum(l["pct"] for l in langs) or 100.0
    for idx, l in enumerate(langs):
        sw = (l["pct"] / total_pct) * bar_w
        if idx == len(langs) - 1:
            sw = max(2.0, bar_x + bar_w - cur_x)
        seg_svg.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{max(2.0, sw - 2):.1f}" height="{bar_h}" rx="3" fill="{l["color"]}"/>')
        cur_x += sw

        lx = 26 + idx * 138
        leg_svg.append(
            f'<circle cx="{lx + 4}" cy="310" r="4" fill="{l["color"]}"/>'
            f'<text x="{lx + 13}" y="313.5" font-family="{SANS}" font-size="10.5" font-weight="600" fill="{t["text"]}">{esc(l["name"])}</text>'
            f'<text x="{lx + 13 + len(l["name"]) * 6.5 + 6:.1f}" y="313.5" font-family="{MONO}" font-size="10" fill="{t["muted"]}">{l["pct"]:.1f}%</text>'
        )

    # Dedicated header bar for Heatmap + Legend (no collision with month labels)
    legend_x = 730
    legend_swatches = "".join(
        f'<rect x="{legend_x + 30 + i * 13}" y="131" width="9.5" height="9.5" rx="2" fill="{heat_colors[i]}"/>'
        for i in range(5)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Live GitHub Telemetry for Anuragh33">
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>

  <!-- Header -->
  <circle cx="33" cy="30" r="4" fill="{t["accent2"]}"/>
  <text x="45" y="34" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="0.8" fill="{t["text"]}">LIVE GITHUB TELEMETRY</text>
  <rect x="688" y="19" width="166" height="22" rx="11" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>
  <text x="771" y="33.5" text-anchor="middle" font-family="{MONO}" font-size="9" fill="{t["muted"]}">Synced · {esc(stats["updated_at"])}</text>

  <!-- KPI Row -->
  {"".join(kpi_svgs)}

  <!-- Heatmap Section Header -->
  <text x="26" y="139" font-family="{MONO}" font-size="9" font-weight="600" letter-spacing="0.6" fill="{t["muted"]}">CONTRIBUTION HEATMAP · LAST 52 WEEKS</text>
  <text x="{legend_x}" y="139" font-family="{MONO}" font-size="8.5" fill="{t["muted"]}">Less</text>
  {legend_swatches}
  <text x="{legend_x + 99}" y="139" font-family="{MONO}" font-size="8.5" fill="{t["muted"]}">More</text>
  {"".join(month_labels_svg)}
  {day_lbl_svg}
  {"".join(cells_svg)}

  <!-- Language Breakdown -->
  {"".join(seg_svg)}
  {"".join(leg_svg)}
</svg>
'''


# =============================================================================
# 6. FOOTER STRIP (880 x 58)
# =============================================================================
def build_footer_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 880, 58
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Off the clock: gaming or out on a bike">
  <defs>
    <linearGradient id="foot-line" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent"]}" stop-opacity="0"/>
      <stop offset="30%" stop-color="{t["accent"]}" stop-opacity="0.8"/>
      <stop offset="70%" stop-color="{t["accent2"]}" stop-opacity="0.8"/>
      <stop offset="100%" stop-color="{t["emerald"]}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="24" y="1" width="832" height="1.5" fill="url(#foot-line)"/>
  <text x="440" y="33.5" text-anchor="middle" font-family="{MONO}" font-size="11.5" fill="{t["sub"]}">Off the clock: gaming or out on a bike  ·  anuragh.fyi  ·  @Anuragh33</text>
</svg>
'''


def write_svg(filename: str, content: str) -> None:
    path = ASSETS / filename
    path.write_text(content.strip() + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--telemetry-only", action="store_true", help="Only refresh telemetry + hero stats SVGs")
    args = parser.parse_args()

    ASSETS.mkdir(parents=True, exist_ok=True)
    stats = load_or_refresh_stats()

    for theme in ("dark", "light"):
        write_svg(f"hero-{theme}.svg", build_hero_svg(theme, stats))
        write_svg(f"telemetry-{theme}.svg", build_telemetry_svg(theme, stats))

        if not args.telemetry_only:
            # Action buttons
            t = THEMES[theme]
            globe_icon = f'<circle cx="21" cy="21" r="6" stroke="{t["accent"]}" stroke-width="1.5"/><path d="M15.5 21h11M21 15c1.8 2 1.8 10 0 12M21 15c-1.8 2-1.8 10 0 12" stroke="{t["accent"]}" stroke-width="1.2"/>'
            in_icon = f'<text x="21" y="25" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="800" fill="#0ea5e9">in</text>'
            mail_icon = f'<rect x="14.5" y="16.5" width="13" height="9" rx="1.5" stroke="{t["emerald"]}" stroke-width="1.4"/><path d="M15 17.5l6 4.5 6-4.5" stroke="{t["emerald"]}" stroke-width="1.4"/>'
            gh_icon = f'<circle cx="21" cy="21" r="5.5" stroke="{t["amber"]}" stroke-width="1.5"/><path d="M18 21h6M21 18v6" stroke="{t["amber"]}" stroke-width="1.5"/>'

            write_svg(f"btn-portfolio-{theme}.svg", build_button_svg(theme, "Portfolio", "anuragh.fyi", t["accent"], globe_icon, 208))
            write_svg(f"btn-linkedin-{theme}.svg", build_button_svg(theme, "LinkedIn", "/in/anur3", "#0ea5e9", in_icon, 208))
            write_svg(f"btn-email-{theme}.svg", build_button_svg(theme, "Email", "icloud.com", t["emerald"], mail_icon, 208))
            write_svg(f"btn-repos-{theme}.svg", build_button_svg(theme, "All Repos", f"{stats['public_repos']} public", t["amber"], gh_icon, 208))

            for cid, svg in build_project_cards(theme).items():
                write_svg(f"card-{cid}-{theme}.svg", svg)

            write_svg(f"stack-{theme}.svg", build_stack_svg(theme))
            write_svg(f"footer-{theme}.svg", build_footer_svg(theme))

    print(f"[ok] Generated SVGs in {ASSETS} (contributions={stats['total_contributions']}, repos={stats['total_repos']})")


if __name__ == "__main__":
    main()
