#!/usr/bin/env python3
"""
Minimalist, dark/light-adaptive SVG generator for github.com/Anuragh33.
Generates two calm, self-hosted visuals:
  1. assets/banner-{dark,light}.svg   — clean identity & quiet signal motif
  2. assets/activity-{dark,light}.svg — 52-week contribution grid + language bar
Zero external dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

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

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "card": "#0f141c",
        "border": "#212836",
        "ink": "#f0f6fc",
        "sub": "#9fb1c6",
        "muted": "#7d8fa6",
        "accent": "#58a6ff",
        "heat0": "#161d29",
        "heat1": "#1b3b66",
        "heat2": "#255a9e",
        "heat3": "#3b82f6",
        "heat4": "#79c0ff",
        "langs": "#58a6ff,#79c0ff,#a5d6ff,#56d364,#d2a8ff,#8b949e",
    },
    "light": {
        "card": "#f8fafc",
        "border": "#dce3ec",
        "ink": "#0f172a",
        "sub": "#475569",
        "muted": "#52637a",
        "accent": "#0969da",
        "heat0": "#e6edf5",
        "heat1": "#b6d4fe",
        "heat2": "#6ea8fe",
        "heat3": "#2f81f7",
        "heat4": "#0969da",
        "langs": "#0969da,#2f81f7,#54aeff,#1a7f37,#8250df,#57606a",
    },
}

GRAPHQL_QUERY = """
{
  user(login: "Anuragh33") {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        isPrivate
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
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
MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def fetch_github_stats() -> dict[str, Any] | None:
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    raw_json: dict[str, Any] | None = None

    if token:
        try:
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=json.dumps({"query": GRAPHQL_QUERY}).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "User-Agent": "Anuragh33-Profile",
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
    public_repos = 0
    for r in user["repositories"]["nodes"]:
        if not r["isPrivate"]:
            public_repos += 1
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in EXCLUDED_LANGS:
                continue
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]

    top_raw = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:6]
    total_bytes = sum(v for _, v in top_raw) or 1
    top_langs = [{"name": n, "pct": round(v * 100.0 / total_bytes, 1)} for n, v in top_raw]

    cal = user["contributionsCollection"]["contributionCalendar"]
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    weeks = [
        [
            {"date": d["date"], "count": d["contributionCount"], "level": level_map.get(d["contributionLevel"], 0)}
            for d in w["contributionDays"]
        ]
        for w in cal["weeks"]
    ]
    days = [d for w in weeks for d in w]
    longest = run = 0
    for d in days:
        if d["count"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    return {
        "updated_at": datetime.now(timezone.utc).strftime("%b %d, %Y"),
        "total_contributions": cal["totalContributions"],
        "total_repos": user["repositories"]["totalCount"],
        "public_repos": public_repos,
        "longest_streak": longest,
        "top_langs": top_langs,
        "weeks": weeks,
    }


def load_or_refresh_stats() -> dict[str, Any]:
    existing = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8")) if SNAPSHOT_PATH.exists() else None
    fresh = fetch_github_stats()
    if fresh:
        has_pat = bool(os.environ.get("PROFILE_TOKEN"))
        if (
            existing
            and not has_pat
            and os.environ.get("GITHUB_ACTIONS") == "true"
            and fresh["total_contributions"] < existing["total_contributions"] * 0.5
        ):
            return existing
        SNAPSHOT_PATH.write_text(json.dumps(fresh, indent=2), encoding="utf-8")
        return fresh
    if existing:
        return existing
    raise RuntimeError("No GitHub stats available.")


def build_banner(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 840, 168

    # Quiet, minimal 9-bar acoustic/signal motif on the right
    heights = [14, 28, 44, 22, 54, 34, 46, 24, 14]
    bars = []
    for i, bh in enumerate(heights):
        bx = 716 + i * 10
        by = 76 - bh / 2
        op = "0.95" if i == 4 else ("0.65" if i in (2, 6) else "0.35")
        bars.append(f'<rect x="{bx}" y="{by:.1f}" width="4" height="{bh}" rx="2" fill="{t["accent"]}" opacity="{op}"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Anuragh Ragidimilli — Full-Stack AI and Local-First Desktop Engineer">
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>

  <text x="36" y="60" font-family="{SANS}" font-size="28" font-weight="700" letter-spacing="-0.5" fill="{t["ink"]}">Anuragh Ragidimilli</text>
  <text x="36" y="88" font-family="{SANS}" font-size="15" font-weight="600" fill="{t["accent"]}">Full-Stack AI &amp; Local-First Desktop Engineer</text>
  <text x="36" y="116" font-family="{SANS}" font-size="13.5" fill="{t["sub"]}">4+ years enterprise AI (LangGraph, RAG, Next.js) — building fast, offline-first macOS &amp; desktop apps.</text>
  <text x="36" y="142" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{stats["total_contributions"]:,} contributions this year  ·  {stats["total_repos"]} repositories  ·  9+ shipped products</text>

  {"".join(bars)}
</svg>
'''


def build_activity(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 840, 186
    heat_colors = [t["heat0"], t["heat1"], t["heat2"], t["heat3"], t["heat4"]]
    lang_colors = t["langs"].split(",")

    # Clean 53-week contribution grid
    weeks = stats["weeks"][-53:]
    cell = 11.2
    gap = 3.2
    step = cell + gap
    gx, gy = 36, 42

    cells = []
    month_lbls = []
    seen: set[tuple[int, int]] = set()
    for wi, week in enumerate(weeks):
        wx = gx + wi * step
        if week:
            parts = week[0]["date"].split("-")
            ym = (int(parts[0]), int(parts[1]))
            if ym not in seen and wi < len(weeks) - 2:
                seen.add(ym)
                month_lbls.append(f'<text x="{wx:.1f}" y="{gy - 10}" font-family="{MONO}" font-size="9" fill="{t["muted"]}">{MONTHS[ym[1]]}</text>')
        for di, day in enumerate(week):
            dy = gy + di * step
            lvl = max(0, min(4, int(day["level"])))
            cells.append(f'<rect x="{wx:.1f}" y="{dy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2.5" fill="{heat_colors[lvl]}"/>')

    # Clean language bar + legend
    langs = stats["top_langs"]
    bx, by, bw, bh = 36, 152, 768, 7
    total_pct = sum(l["pct"] for l in langs) or 100.0
    segs, leg = [], []
    cx = bx
    for idx, l in enumerate(langs):
        c = lang_colors[idx % len(lang_colors)]
        sw = (l["pct"] / total_pct) * bw
        if idx == len(langs) - 1:
            sw = max(2.0, bx + bw - cx)
        segs.append(f'<rect x="{cx:.1f}" y="{by}" width="{max(2.0, sw - 2):.1f}" height="{bh}" rx="3" fill="{c}"/>')
        cx += sw

        lx = 36 + idx * 128
        leg.append(
            f'<circle cx="{lx + 4}" cy="172" r="3.5" fill="{c}"/>'
            f'<text x="{lx + 12}" y="175.5" font-family="{SANS}" font-size="10.5" font-weight="600" fill="{t["ink"]}">{esc(l["name"])}</text>'
            f'<text x="{lx + 12 + len(l["name"]) * 6.4 + 5:.1f}" y="175.5" font-family="{MONO}" font-size="9.5" fill="{t["muted"]}">{l["pct"]:.0f}%</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="GitHub Activity and Top Languages for Anuragh33">
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>

  {"".join(month_lbls)}
  {"".join(cells)}
  {"".join(segs)}
  {"".join(leg)}
</svg>
'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    stats = load_or_refresh_stats()
    for theme in ("dark", "light"):
        (ASSETS / f"banner-{theme}.svg").write_text(build_banner(theme, stats).strip() + "\n", encoding="utf-8")
        (ASSETS / f"activity-{theme}.svg").write_text(build_activity(theme, stats).strip() + "\n", encoding="utf-8")
    print(f"[ok] Generated 4 minimal SVGs (contributions={stats['total_contributions']}, repos={stats['total_repos']})")


if __name__ == "__main__":
    main()
