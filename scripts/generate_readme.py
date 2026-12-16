#!/usr/bin/env python3
"""Procedural slim 8-bit SVG & WebP-hero GitHub Profile README generator for RDSM243."""

from __future__ import annotations

import argparse
import base64
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT_DIR = Path(__file__).resolve().parent.parent
FONTS_DIR = Path(__file__).resolve().parent / "fonts"
ASSETS_DIR = ROOT_DIR / "assets"
README_PATH = ROOT_DIR / "README.md"

GITHUB_USERNAME = "RDSM243"

LANGUAGE_COLORS = {
    "PHP": "#8b93d6",
    "Python": "#4ea8de",
    "TypeScript": "#38bdf8",
    "JavaScript": "#facc15",
    "C++": "#f472b6",
    "C": "#94a3b8",
    "GDScript": "#60a5fa",
    "Luau": "#a78bfa",
    "Lua": "#60a5fa",
    "Shell": "#4ade80",
    "HTML": "#fb923c",
    "CSS": "#818cf8",
}

FALLBACK_GITHUB = {
    "public_repos": 17,
    "followers": 6,
    "total_stars": 7,
    "languages": [
        ("Lua", 55),
        ("C++", 39),
        ("TypeScript", 3),
        ("Python", 2),
        ("GDScript", 1),
    ],
}

PROJECTS = [
    {
        "slug": "portfolio",
        "name": "rsmendes.dev.br",
        "tags": ["React", "Three.js"],
        "desc": "Interactive portfolio with ASCII ocean & 3D room",
        "url": "https://rsmendes.dev.br",
        "accent": "#38bdf8",
        "cta": "↗ site",
    },
    {
        "slug": "youterm",
        "name": "YouTerm",
        "tags": ["TypeScript", "React"],
        "desc": "Open-source Linux YouTube Music terminal player",
        "url": "https://github.com/RDSM243/YouTerm",
        "accent": "#4ade80",
        "cta": "↗ repo",
    },
    {
        "slug": "fallen_lobo",
        "name": "fallen-lobo-driver",
        "tags": ["Python", "PyQt6"],
        "desc": "Linux userspace HID driver, CLI & GUI",
        "url": "https://github.com/RDSM243/fallen-lobo-driver",
        "accent": "#fbbf24",
        "cta": "↗ repo",
    },
    {
        "slug": "sdl",
        "name": "SDL-2D-Game-Engine",
        "tags": ["C++", "SDL"],
        "desc": "Custom 2D game engine built from scratch",
        "url": "https://github.com/RDSM243/SDL-2D-Game-Engine",
        "accent": "#f472b6",
        "cta": "↗ repo",
    },
    {
        "slug": "noctalia",
        "name": "Noctalia Plugins",
        "tags": ["Luau"],
        "desc": "Quick Alarm & Wallpaper Brightness plugins",
        "url": "https://github.com/RDSM243/community-plugins",
        "accent": "#a78bfa",
        "cta": "↗ repo",
    },
]

ICON_PALETTES = {
    "PHP": {"a": "#4f5b93", "b": "#777bb4", "w": "#f8fafc"},
    "Laravel": {"r": "#ff2d20", "l": "#ff6b61"},
    "PostgreSQL": {"b": "#336791", "l": "#60a5fa", "w": "#f8fafc"},
    "Python": {"b": "#3776ab", "y": "#ffd43b", "w": "#ffffff"},
    "TypeScript": {"b": "#3178c6", "w": "#ffffff"},
    "JS": {"y": "#f7df1e", "k": "#111827"},
    "React": {"c": "#61dafb", "w": "#e0f2fe"},
    "Tailwind": {"c": "#38bdf8", "l": "#7dd3fc"},
    "Linux": {"k": "#475569", "d": "#0f172a", "w": "#f8fafc", "y": "#facc15"},
    "Docker": {"b": "#2496ed", "c": "#7dd3fc", "w": "#f8fafc"},
    "Git": {"r": "#f05032", "w": "#ffffff"},
    "C++": {"b": "#00599c", "l": "#659ad2", "w": "#ffffff"},
    "Godot": {"b": "#478cbf", "l": "#7dd3fc", "w": "#ffffff", "k": "#0f172a"},
    "SDL": {"b": "#60a5fa", "d": "#1e3a8a", "p": "#f472b6", "w": "#e2e8f0"},
}

ICON_SPRITES = {
    "PHP": [
        "..aaaaaa..",
        ".abbbbbba.",
        "abwwwwbbba",
        "abwbbwbwwa",
        "abwwwwbwwa",
        "abwbbbbwba",
        "abwbbbbwba",
        ".abbbbbba.",
        "..aaaaaa..",
        "..........",
    ],
    "Laravel": [
        ".rr.......",
        ".rll......",
        ".rll..rr..",
        ".rll..rll.",
        ".rll..rll.",
        ".rllrrrrl.",
        ".rlllllll.",
        "..rrrrrll.",
        "....rrrr..",
        "..........",
    ],
    "PostgreSQL": [
        "..bbbbbb..",
        ".bllllllb.",
        "bllwllwllb",
        "bllllllllb",
        "bllbbbbllb",
        ".blb..blb.",
        ".blb..bbb.",
        "..bb...bb.",
        ".......bb.",
        "........b.",
    ],
    "Python": [
        "...bbbb...",
        "..bwlbbb..",
        "..bbbbbb..",
        ".bbbbbby..",
        ".bbbbbyyy.",
        "..bbbbyyy.",
        "...yyyyyy.",
        "..yyyywyy.",
        "...yyyy...",
        "..........",
    ],
    "TypeScript": [
        ".bbbbbbbb.",
        "bbbbbbbbbb",
        "bbbbbbbbbb",
        "bbbbbbbbbb",
        "bwwwbbwwwb",
        "bbwbbbwbbb",
        "bbwbbbwwwb",
        "bbwbbbbbw.",
        "bbwbbbwwwb",
        ".bbbbbbbb.",
    ],
    "JS": [
        ".yyyyyyyy.",
        "yyyyyyyyyy",
        "yyyyyyyyyy",
        "yyyyyyyyyy",
        "yyykbykkky",
        "yyykbykyyy",
        "yyykbykkky",
        "ykykbyyyky",
        "ykkkyykkky",
        ".yyyyyyyy.",
    ],
    "React": [
        "...c..c...",
        ".cc....cc.",
        "c..c..c..c",
        ".c..ww..c.",
        "..cwwwwc..",
        ".c..ww..c.",
        "c..c..c..c",
        ".cc....cc.",
        "...c..c...",
        "..........",
    ],
    "Tailwind": [
        "..........",
        "...lcc....",
        "..lcclcc..",
        ".lccc..cc.",
        "..........",
        "..lcc.....",
        ".lcclcc...",
        "lccc..cc..",
        "..........",
        "..........",
    ],
    "Linux": [
        "...kkkk...",
        "..kdkkdk..",
        "..kkyykk..",
        "..kkwwkk..",
        ".kwwwwwwk.",
        ".kwwwwwwk.",
        ".kwwwwwwk.",
        "..kwwwwk..",
        ".yyk..kyy.",
        "yyy....yyy",
    ],
    "Docker": [
        "....cc....",
        "..cc..cc..",
        ".cc.cc.cc.",
        "..........",
        "bbbbbbbb.b",
        "bwbbbbbbbw",
        "bbbbbbbbbb",
        ".bbbbbbbb.",
        "..bbbbbb..",
        "..........",
    ],
    "Git": [
        "....rr....",
        "...rrrr...",
        "..rrwrrr..",
        ".rrrwwrrr.",
        "rrrrwrrwrr",
        "rrrrwrrwrr",
        ".rrrwrrrr.",
        "..rrwrrr..",
        "...rrrr...",
        "....rr....",
    ],
    "C++": [
        "...bbbb...",
        ".bblbbbbl.",
        "bbwwbbbbbb",
        "bwbbbwbwbb",
        "bwbbwwwwwb",
        "bwbbbwbwbb",
        "bbwwbbbbbb",
        ".bblbbbbl.",
        "...bbbb...",
        "..........",
    ],
    "Godot": [
        ".bb.bb.bb.",
        "bbbbbbbbbb",
        "bllllllllb",
        "blwwllwwlb",
        "blwkllkwlb",
        "bllllllllb",
        "bllbbbbllb",
        ".bbbbbbbb.",
        "..bbbbbb..",
        "..........",
    ],
    "SDL": [
        "..........",
        "..bbbbbb..",
        ".bddddddbb",
        "bdwddpddpb",
        "bdwwdddddb",
        "bdwddddpdb",
        "bddddddddb",
        "bb..bb..bb",
        "b........b",
        "..........",
    ],
}


def render_pixel_icon(name: str, ox: float, oy: float) -> str:
    """Render a 10x10 8-bit pixel-art icon with merged horizontal color runs."""
    sprite = ICON_SPRITES.get(name)
    palette = ICON_PALETTES.get(name)
    if not sprite or not palette:
        return ""
    rects: list[str] = []
    for y, row in enumerate(sprite):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == "." or ch not in palette:
                x += 1
                continue
            run_start = x
            while x < len(row) and row[x] == ch:
                x += 1
            w = x - run_start
            rects.append(
                f'<rect x="{ox + run_start:.1f}" y="{oy + y:.1f}" width="{w}" height="1" '
                f'fill="{palette[ch]}" shape-rendering="crispEdges"/>'
            )
    return "".join(rects)


def load_font_b64(filename: str) -> str:
    """Return base64 string of a cached WOFF2 font in scripts/fonts."""
    return base64.b64encode((FONTS_DIR / filename).read_bytes()).decode("ascii")


def build_font_css(fonts_b64: dict[str, str], include_vt: bool = True, include_pix: bool = True) -> str:
    """Build embedded @font-face CSS only for requested slim pixel fonts."""
    rules: list[str] = []
    if include_vt:
        rules.append(
            "@font-face {"
            "font-family:'VT323';"
            "font-style:normal;font-weight:400;"
            f"src:url(data:font/woff2;base64,{fonts_b64['vt323']}) format('woff2');"
            "}"
        )
    if include_pix:
        rules.append(
            "@font-face {"
            "font-family:'Pixelify Sans';"
            "font-style:normal;font-weight:400;"
            f"src:url(data:font/woff2;base64,{fonts_b64['pixelify']}) format('woff2');"
            "}"
        )
    return "\n".join(rules)


def fetch_json(url: str, headers: dict[str, str] | None = None, timeout: int = 8) -> dict | list:
    """Fetch JSON from URL with optional headers."""
    req_headers = {"User-Agent": "RDSM243-Profile-Generator/2.1"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_telemetry(offline: bool) -> dict:
    """Fetch public GitHub profile and language stats for RDSM243."""
    if offline:
        return dict(FALLBACK_GITHUB)

    headers: dict[str, str] = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        user = fetch_json(f"https://api.github.com/users/{GITHUB_USERNAME}", headers=headers, timeout=10)
        repos = fetch_json(
            f"https://api.github.com/users/{GITHUB_USERNAME}/repos?per_page=100&type=owner",
            headers=headers,
            timeout=10,
        )
        if not isinstance(user, dict) or not isinstance(repos, list):
            return dict(FALLBACK_GITHUB)

        public_repos = int(user.get("public_repos", FALLBACK_GITHUB["public_repos"]))
        followers = int(user.get("followers", FALLBACK_GITHUB["followers"]))
        total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos if isinstance(r, dict))

        lang_weights: dict[str, int] = {}
        for repo in repos:
            if not isinstance(repo, dict) or repo.get("fork"):
                continue
            lang = repo.get("language")
            if not lang:
                continue
            size = max(1, int(repo.get("size", 1)))
            lang_weights[lang] = lang_weights.get(lang, 0) + size

        if not lang_weights:
            top_langs = list(FALLBACK_GITHUB["languages"])
        else:
            total_weight = sum(lang_weights.values())
            sorted_langs = sorted(lang_weights.items(), key=lambda x: x[1], reverse=True)[:5]
            top_langs = [(name, max(1, round((w / total_weight) * 100))) for name, w in sorted_langs]
            diff = 100 - sum(pct for _, pct in top_langs)
            if top_langs and len(lang_weights) <= 5 and diff != 0:
                n0, p0 = top_langs[0]
                top_langs[0] = (n0, max(1, p0 + diff))

        return {
            "public_repos": public_repos,
            "followers": followers,
            "total_stars": total_stars,
            "languages": top_langs,
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError):
        return dict(FALLBACK_GITHUB)


def generate_profile_sheet_svg(fonts_b64: dict[str, str]) -> str:
    """Generate top 8-bit About & Stack sheet (assets/profile_sheet.svg, 860x236)."""
    w, h = 860, 236
    font_css = build_font_css(fonts_b64, include_vt=True, include_pix=True)

    stack_rows = [
        ["PHP", "Laravel", "PostgreSQL", "Python"],
        ["TypeScript", "JS", "React", "Tailwind"],
        ["Linux", "Docker", "Git"],
        ["C++", "Godot", "SDL"],
    ]

    stack_parts: list[str] = []
    sy = 108
    for row in stack_rows:
        sx = 532
        for item in row:
            pw = max(46, round(len(item) * 6.8) + 24)
            stack_parts.append(
                f'<rect x="{sx}" y="{sy}" width="{pw}" height="22" fill="#0d1420" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>'
                f'{render_pixel_icon(item, sx + 6, sy + 6)}'
                f'<text x="{sx + 20}" y="{sy + 15}" font-family="\'Pixelify Sans\', monospace" font-size="11" fill="#e2e8f0">{escape(item)}</text>'
            )
            sx += pw + 6
        sy += 27

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Rodrigo Mendes - About and Tech Stack">
  <defs>
    <style>{font_css}</style>
  </defs>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="#090d14" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="0" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="{w - 4}" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="0" y="{h - 4}" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="{w - 4}" y="{h - 4}" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>

  <!-- Top Header Strip -->
  <text x="28" y="45" font-family="'VT323', monospace" font-size="30" fill="#f8fafc">Rodrigo Mendes</text>
  <text x="{w - 28}" y="43" text-anchor="end" font-family="'Pixelify Sans', monospace" font-size="12" fill="#94a3b8">Full Stack Developer · Game Dev · Pelotas, RS</text>
  <line x1="28" y1="64" x2="{w - 28}" y2="64" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>

  <!-- Vertical column divider -->
  <line x1="514" y1="80" x2="514" y2="216" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>

  <!-- Left Column: About -->
  <text x="28" y="96" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// about</text>
  <text x="28" y="118" font-family="'Pixelify Sans', monospace" font-size="12" fill="#e2e8f0">Full Stack Developer at COINPEL, building public and internal</text>
  <text x="28" y="135" font-family="'Pixelify Sans', monospace" font-size="12" fill="#e2e8f0">municipal web systems with PHP, Laravel, PostgreSQL, JS &amp; Docker.</text>

  <text x="28" y="161" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#cbd5e1">· Studying ADS @ Unisinos &amp; Computer Science @ UFPel</text>
  <text x="28" y="181" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#cbd5e1">· Backend architecture, SQL performance, REST APIs &amp; Linux</text>
  <text x="28" y="201" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#cbd5e1">· Hobbyist game dev (Godot, C++ / SDL) &amp; open-source tinkerer</text>

  <!-- Right Column: Stack -->
  <text x="532" y="96" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// stack</text>
  {"".join(stack_parts)}
</svg>
"""


def generate_projects_header_svg(fonts_b64: dict[str, str]) -> str:
    """Generate Selected Projects section header SVG (860x36)."""
    w, h = 860, 36
    font_css = build_font_css(fonts_b64, include_vt=True, include_pix=False)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Selected Projects">
  <defs><style>{font_css}</style></defs>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="#090d14" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="0" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="{w - 4}" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <text x="28" y="23" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// selected projects</text>
  <text x="832" y="22" text-anchor="end" font-family="'VT323', monospace" font-size="15" fill="#64748b">click any project to open ↗</text>
</svg>
"""


def generate_project_card_svg(project: dict, fonts_b64: dict[str, str]) -> str:
    """Generate a full-width clickable 8-bit project card SVG (860x54)."""
    w, h = 860, 54
    font_css = build_font_css(fonts_b64, include_vt=True, include_pix=True)
    accent = project["accent"]
    tag_text = " · ".join(project["tags"])
    aria = f"{project['name']} — {project['desc']}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(aria)}">
  <defs><style>{font_css}</style></defs>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="#090d14" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="0" y="0" width="3" height="{h}" fill="{accent}" shape-rendering="crispEdges"/>
  <text x="28" y="23" font-family="'Pixelify Sans', monospace" font-size="13.5" fill="#f8fafc">{escape(project['name'])}</text>
  <text x="28" y="40" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#94a3b8">{escape(project['desc'])}</text>
  <text x="730" y="32" text-anchor="end" font-family="'VT323', monospace" font-size="16" fill="#7dd3fc">{escape(tag_text)}</text>
  <rect x="748" y="14" width="84" height="26" fill="#0d1420" stroke="{accent}" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="754" y="25" width="3" height="3" fill="{accent}" shape-rendering="crispEdges"/>
  <text x="794" y="31" text-anchor="middle" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#f8fafc">{escape(project['cta'])}</text>
</svg>
"""


def generate_telemetry_sheet_svg(fonts_b64: dict[str, str], telemetry: dict) -> str:
    """Generate GitHub Telemetry & Top Languages 8-bit sheet (860x154)."""
    w, h = 860, 154
    font_css = build_font_css(fonts_b64, include_vt=True, include_pix=True)

    stats = [
        (28, str(telemetry["public_repos"]), "repos", "#38bdf8"),
        (137, str(telemetry["total_stars"]), "stars", "#a78bfa"),
        (246, str(telemetry["followers"]), "followers", "#7dd3fc"),
    ]
    stat_parts = [
        f'<rect x="{sx}" y="52" width="100" height="74" fill="#0d1420" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>'
        f'<text x="{sx + 50}" y="88" text-anchor="middle" font-family="\'VT323\', monospace" font-size="28" fill="{col}">{escape(val)}</text>'
        f'<text x="{sx + 50}" y="108" text-anchor="middle" font-family="\'Pixelify Sans\', monospace" font-size="11" fill="#94a3b8">{escape(lbl)}</text>'
        for sx, val, lbl, col in stats
    ]

    lang_parts: list[str] = []
    bar_x = 496
    segments = 24
    seg_w = 10
    seg_gap = 2
    for idx, (lang, pct) in enumerate(telemetry["languages"][:5]):
        ly = 56 + idx * 20
        lcol = LANGUAGE_COLORS.get(lang, "#38bdf8")
        filled = max(1, round((pct / 100.0) * segments))
        lang_parts.append(
            f'<text x="396" y="{ly}" font-family="\'Pixelify Sans\', monospace" font-size="11.5" fill="#e2e8f0">{escape(lang)}</text>'
        )
        for s in range(segments):
            fx = bar_x + s * (seg_w + seg_gap)
            fill = lcol if s < filled else "#131c2b"
            lang_parts.append(
                f'<rect x="{fx}" y="{ly - 7}" width="{seg_w}" height="6" fill="{fill}" shape-rendering="crispEdges"/>'
            )
        lang_parts.append(
            f'<text x="832" y="{ly}" text-anchor="end" font-family="\'VT323\', monospace" font-size="15.5" fill="#94a3b8">{pct}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub Telemetry and Top Languages">
  <defs><style>{font_css}</style></defs>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="#090d14" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="0" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="{w - 4}" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="0" y="{h - 4}" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="{w - 4}" y="{h - 4}" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>

  <text x="28" y="30" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// github telemetry</text>
  {"".join(stat_parts)}

  <line x1="372" y1="20" x2="372" y2="134" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>

  <text x="396" y="30" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// top languages</text>
  {"".join(lang_parts)}
</svg>
"""


def generate_button_svg(
    width: int,
    height: int,
    label: str,
    accent: str,
    fonts_b64: dict[str, str],
    aria_label: str,
) -> str:
    """Generate a sleek, thin-bordered 8-bit clickable button SVG."""
    font_css = build_font_css(fonts_b64, include_vt=False, include_pix=True)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(aria_label)}">
  <defs><style>{font_css}</style></defs>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" fill="#090d14" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="6" y="{height // 2 - 2}" width="3" height="3" fill="{accent}" shape-rendering="crispEdges"/>
  <text x="{width / 2 + 3:.1f}" y="{height / 2 + 4:.1f}" text-anchor="middle" font-family="'Pixelify Sans', monospace" font-size="12" fill="#e2e8f0">{escape(label)}</text>
</svg>
"""


def build_readme_markdown(telemetry: dict) -> str:
    """Assemble minimalist README.md with animated WebP Hero, clickable cards, and telemetry."""
    lang_summary = ", ".join(f"{name} ({pct}%)" for name, pct in telemetry["languages"][:5])
    project_links = "<br/>\n".join(
        f'  <a href="{p["url"]}"><img src="assets/proj_{p["slug"]}.svg" alt="{escape(p["name"])} — {escape(p["desc"])}" width="860" /></a>'
        for p in PROJECTS
    )
    project_bullets = "\n".join(
        f"- [{p['name']}]({p['url']}) — {p['desc']} ({', '.join(f'`{t}`' for t in p['tags'])})"
        for p in PROJECTS
    )
    return f"""<div align="center">
  <img src="assets/hero_seasons.webp" alt="RDSM243 - Rodrigo Mendes | 4-Season Coastal ASCII Shader" width="860" />
</div>

<div align="center">
  <img src="assets/profile_sheet.svg" alt="Rodrigo Mendes - About and Tech Stack" width="860" />
</div>

<div align="center">
  <a href="https://github.com/RDSM243?tab=repositories"><img src="assets/projects_header.svg" alt="Selected Projects" width="860" /></a><br/>
{project_links}
</div>

<div align="center">
  <a href="https://github.com/RDSM243?tab=repositories"><img src="assets/telemetry_sheet.svg" alt="GitHub Telemetry and Top Languages" width="860" /></a>
</div>

<p align="center">
  <a href="https://rsmendes.dev.br"><img src="assets/btn_link_portfolio.svg" alt="Portfolio rsmendes.dev.br" /></a>
  <a href="https://www.linkedin.com/in/rsmendes-dev/"><img src="assets/btn_link_linkedin.svg" alt="LinkedIn" /></a>
  <a href="mailto:contato@rsmendes.dev.br"><img src="assets/btn_link_email.svg" alt="Email contato@rsmendes.dev.br" /></a>
  <a href="https://github.com/RDSM243?tab=repositories"><img src="assets/btn_link_github.svg" alt="All GitHub Repositories" /></a>
</p>

<details>
<summary>Plain-text &amp; accessible version</summary>

### Rodrigo Mendes
**Full Stack Software Developer · Game Dev**
Location: Pelotas, RS, Brazil

- Full Stack Developer at **COINPEL**, building public and internal municipal web systems with **PHP, Laravel, PostgreSQL, JavaScript, and Docker**.
- Studying **Systems Analysis and Development** at **Unisinos** and **Computer Science** at **UFPel**.
- Focused on backend architecture, SQL performance, REST APIs, and hobbyist game development (**Godot**, **C++ / SDL**).

#### Tech Stack
PHP, Laravel, PostgreSQL, Python, C++, TypeScript, JavaScript, React, Tailwind CSS, Linux, Docker, Git, Godot, SDL

#### Selected Projects
{project_bullets}

#### Telemetry & Contact
- Public Repos: **{telemetry['public_repos']}** | Total Stars: **{telemetry['total_stars']}** | Followers: **{telemetry['followers']}**
- Top Languages: {lang_summary}
- Portfolio: https://rsmendes.dev.br | LinkedIn: https://www.linkedin.com/in/rsmendes-dev/ | Email: contato@rsmendes.dev.br

</details>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate slim 8-bit SVG profile sheets & README.")
    parser.add_argument("--offline", action="store_true", help="Skip external API calls and use defaults.")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old_svg in ASSETS_DIR.glob("*.svg"):
        old_svg.unlink()

    telemetry = fetch_github_telemetry(args.offline)

    fonts_b64 = {
        "vt323": load_font_b64("vt323.woff2"),
        "pixelify": load_font_b64("pixelify-sans.woff2"),
    }

    outputs: dict[str, str] = {
        "profile_sheet.svg": generate_profile_sheet_svg(fonts_b64),
        "projects_header.svg": generate_projects_header_svg(fonts_b64),
        "telemetry_sheet.svg": generate_telemetry_sheet_svg(fonts_b64, telemetry),
        "btn_link_portfolio.svg": generate_button_svg(208, 30, "· Portfolio", "#38bdf8", fonts_b64, "Portfolio"),
        "btn_link_linkedin.svg": generate_button_svg(208, 30, "· LinkedIn", "#7dd3fc", fonts_b64, "LinkedIn"),
        "btn_link_email.svg": generate_button_svg(208, 30, "· Email", "#f472b6", fonts_b64, "Email"),
        "btn_link_github.svg": generate_button_svg(208, 30, "· All Repositories", "#a78bfa", fonts_b64, "All GitHub Repositories"),
    }
    for project in PROJECTS:
        outputs[f"proj_{project['slug']}.svg"] = generate_project_card_svg(project, fonts_b64)

    for filename, content in outputs.items():
        (ASSETS_DIR / filename).write_text(content, encoding="utf-8")

    README_PATH.write_text(build_readme_markdown(telemetry), encoding="utf-8")
    print(f"Generated {len(outputs)} SVGs and README.md (offline={args.offline}).")


if __name__ == "__main__":
    main()
