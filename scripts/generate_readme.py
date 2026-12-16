#!/usr/bin/env python3
"""Procedural slim 8-bit SVG & 4-Season ASCII GitHub Profile README generator for RDSM243."""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).resolve().parent.parent
FONTS_DIR = Path(__file__).resolve().parent / "fonts"
ASSETS_DIR = ROOT_DIR / "assets"
README_PATH = ROOT_DIR / "README.md"

GITHUB_USERNAME = "RDSM243"
PELOTAS_LAT = -31.7654
PELOTAS_LON = -52.3376
TIMEZONE = ZoneInfo("America/Sao_Paulo")

ASCII_FONT_STACK = "'DejaVu Sans Mono', ui-monospace, 'Cascadia Mono', 'Liberation Mono', monospace"

WEATHER_LABELS = {
    0: "clear",
    1: "clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "fog",
    51: "drizzle",
    53: "drizzle",
    55: "drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    80: "showers",
    81: "showers",
    82: "showers",
    95: "storm",
}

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

FALLBACK_WEATHER = {
    "temp_c": 22,
    "label": "coastal",
}

# Harmonized 4-season palettes for the shader-inspired ASCII/Braille Hero
HERO_PALETTES = {
    "winter": {
        "bg": "#06090f",
        "glow_main": "#38bdf8",
        "glow_sub": "#a78bfa",
        "star": "#cbd5e1",
        "aurora_a": "#38bdf8",
        "aurora_b": "#818cf8",
        "cliff_hi": "#cbd5e1",
        "cliff_mid": "#475569",
        "cliff_lo": "#1e293b",
        "trunk": "#64748b",
        "foliage": ["#cbd5e1", "#94a3b8", "#e2e8f0"],
        "cabin": "#64748b",
        "cabin_roof": "#e2e8f0",
        "window": "#fde047",
        "tower_a": "#e2e8f0",
        "tower_b": "#38bdf8",
        "lantern": "#fef08a",
        "beam": "#bae6fd",
        "water_hi": "#7dd3fc",
        "water_lo": "#1e3a5f",
        "particle": "#e0f2fe",
        "hud_accent": "#7dd3fc",
    },
    "spring": {
        "bg": "#060c0b",
        "glow_main": "#4ade80",
        "glow_sub": "#f472b6",
        "star": "#a7f3d0",
        "aurora_a": "#2dd4bf",
        "aurora_b": "#4ade80",
        "cliff_hi": "#34d399",
        "cliff_mid": "#1f4d3d",
        "cliff_lo": "#102820",
        "trunk": "#8c6246",
        "foliage": ["#4ade80", "#86efac", "#f472b6", "#fbcfe8"],
        "cabin": "#8c563a",
        "cabin_roof": "#64748b",
        "window": "#fde047",
        "tower_a": "#f1f5f9",
        "tower_b": "#f472b6",
        "lantern": "#fef08a",
        "beam": "#fde68a",
        "water_hi": "#5eead4",
        "water_lo": "#134e4a",
        "particle": "#fbcfe8",
        "hud_accent": "#86efac",
    },
    "summer": {
        "bg": "#080b12",
        "glow_main": "#fbbf24",
        "glow_sub": "#fb923c",
        "star": "#fde68a",
        "aurora_a": "#f59e0b",
        "aurora_b": "#38bdf8",
        "cliff_hi": "#78716c",
        "cliff_mid": "#44403c",
        "cliff_lo": "#292524",
        "trunk": "#7c5236",
        "foliage": ["#4ade80", "#a3e635", "#fde047", "#84cc16"],
        "cabin": "#a1623b",
        "cabin_roof": "#78350f",
        "window": "#fbbf24",
        "tower_a": "#fef3c7",
        "tower_b": "#fb923c",
        "lantern": "#fef9c3",
        "beam": "#fde047",
        "water_hi": "#38bdf8",
        "water_lo": "#1e3a5f",
        "particle": "#fde047",
        "hud_accent": "#fde047",
    },
    "autumn": {
        "bg": "#0c0809",
        "glow_main": "#f97316",
        "glow_sub": "#ef4444",
        "star": "#fed7aa",
        "aurora_a": "#fb923c",
        "aurora_b": "#e11d48",
        "cliff_hi": "#78584a",
        "cliff_mid": "#4a3228",
        "cliff_lo": "#291b16",
        "trunk": "#69422f",
        "foliage": ["#f97316", "#facc15", "#ef4444", "#fb923c"],
        "cabin": "#854830",
        "cabin_roof": "#4a251c",
        "window": "#facc15",
        "tower_a": "#fed7aa",
        "tower_b": "#ef4444",
        "lantern": "#fde047",
        "beam": "#fdba74",
        "water_hi": "#fb923c",
        "water_lo": "#431407",
        "particle": "#fb923c",
        "hud_accent": "#fdba74",
    },
}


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


def get_southern_hemisphere_season(now: datetime) -> str:
    """Compute Southern Hemisphere astronomical season for Pelotas-RS."""
    md = (now.month, now.day)
    if md >= (12, 21) or md <= (3, 20):
        return "summer"
    if (3, 21) <= md <= (6, 20):
        return "autumn"
    if (6, 21) <= md <= (9, 22):
        return "winter"
    return "spring"


def fetch_json(url: str, headers: dict[str, str] | None = None, timeout: int = 8) -> dict | list:
    """Fetch JSON from URL with optional headers."""
    req_headers = {"User-Agent": "RDSM243-Profile-Generator/2.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_weather(offline: bool) -> dict:
    """Fetch live weather for Pelotas-RS from Open-Meteo or return fallback."""
    if offline:
        return dict(FALLBACK_WEATHER)
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={PELOTAS_LAT}&longitude={PELOTAS_LON}"
        f"&current=temperature_2m,weather_code"
    )
    try:
        data = fetch_json(url, timeout=8)
        current = data.get("current", {})
        temp = round(float(current.get("temperature_2m", FALLBACK_WEATHER["temp_c"])))
        code = int(current.get("weather_code", 0))
        label = WEATHER_LABELS.get(code, "coastal")
        return {"temp_c": temp, "label": label}
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError):
        return dict(FALLBACK_WEATHER)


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


def hash_2d(x: int, y: int, seed: int = 1337) -> float:
    """Deterministic pseudo-random float in [0.0, 1.0)."""
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / float(0x1000000)


def render_hero_season_layer(
    cols: int,
    rows: int,
    season: str,
    x0: float,
    y0: float,
    char_w: float,
    row_h: float,
) -> str:
    """Render one unobstructed, high-density Braille/ASCII seasonal coastal diorama."""
    pal = HERO_PALETTES[season]
    static_grid: list[list[tuple[str, str | None]]] = [[(" ", None) for _ in range(cols)] for _ in range(rows)]
    canopy_grid: list[list[tuple[str, str | None]]] = [[(" ", None) for _ in range(cols)] for _ in range(rows)]

    horizon_y = 0.69
    tree_cx = 0.28
    cabin_cx = 0.54
    lh_cx = 0.78
    lh_top_y = 0.16

    def set_static(c: int, r: int, ch: str, col: str) -> None:
        if 0 <= c < cols and 0 <= r < rows:
            static_grid[r][c] = (ch, col)

    def set_canopy(c: int, r: int, ch: str, col: str) -> None:
        if 0 <= c < cols and 0 <= r < rows:
            canopy_grid[r][c] = (ch, col)

    def cliff_height(nx: float) -> float:
        """Coastal headland silhouette: rocky outcrop on left, gentle cove, high cliff on right."""
        if nx < 0.14:
            return horizon_y + 0.04
        if nx < 0.42:
            # Left outcrop supporting the wind-swept tree
            d = (nx - 0.28) / 0.14
            bump = max(0.0, 1.0 - d * d)
            return horizon_y - 0.075 * bump - 0.008 * math.sin(nx * 28.0)
        # Rising cliff toward cabin & lighthouse
        t = min(1.0, (nx - 0.42) / 0.48)
        smooth = t * t * (3.0 - 2.0 * t)
        return horizon_y - 0.12 * smooth - 0.01 * math.sin(nx * 22.0)

    # 1. Atmospheric Sky (stars + subtle aurora / dawn rays / twilight wisps)
    for r in range(rows):
        ny = (r + 0.5) / rows
        if ny >= horizon_y:
            continue
        for c in range(cols):
            nx = (c + 0.5) / cols
            rnd = hash_2d(c, r, seed=71 + len(season))
            if rnd > 0.978 and ny < 0.55:
                ch = "*" if rnd > 0.993 else ("+" if rnd > 0.986 else "·")
                set_static(c, r, ch, pal["star"])
            elif season == "winter" and 0.06 < ny < 0.36:
                wave = 0.20 + 0.05 * math.sin(nx * 7.5 + 0.6)
                if abs(ny - wave) < 0.055 and rnd > 0.52:
                    ch = "▓" if rnd > 0.78 else ("░" if rnd > 0.62 else "·")
                    set_static(c, r, ch, pal["aurora_a"] if rnd > 0.68 else pal["aurora_b"])
            elif season == "spring" and 0.06 < ny < 0.48:
                # Diagonal dawn light shafts
                ray = math.sin((nx * 1.4 - ny * 0.9) * 14.0)
                if ray > 0.72 and rnd > 0.74:
                    set_static(c, r, "·" if rnd < 0.88 else ":", pal["aurora_a"])
            elif season in ("summer", "autumn") and 0.36 < ny < 0.62:
                # Warm horizon mist
                if rnd > 0.84:
                    set_static(c, r, "·" if rnd < 0.93 else "░", pal["aurora_a"])

    # 2. Rocky Cliff & Outcrop
    for c in range(cols):
        nx = (c + 0.5) / cols
        top_y = cliff_height(nx)
        for r in range(rows):
            ny = (r + 0.5) / rows
            if top_y <= ny < horizon_y:
                depth = (ny - top_y) / max(0.01, horizon_y - top_y)
                rnd = hash_2d(c, r, seed=307)
                if depth < 0.16:
                    ch = "▀" if season == "winter" else ("▓" if rnd > 0.45 else "▒")
                    col = pal["cliff_hi"]
                elif depth < 0.55:
                    ch = "▓" if rnd > 0.5 else "▒"
                    col = pal["cliff_mid"]
                else:
                    ch = "░" if rnd > 0.45 else ":"
                    col = pal["cliff_lo"]
                set_static(c, r, ch, col)

    # 3. Wind-Swept Coastal Tree (Trunk static + Canopy swaying subtly)
    tree_col = int(tree_cx * cols)
    tree_base_r = int(cliff_height(tree_cx) * rows)
    trunk_h = 8
    for i in range(trunk_h):
        r = tree_base_r - i
        lean = 1 if i >= 4 else 0
        set_static(tree_col + lean, r, "│", pal["trunk"])
        if i == trunk_h - 1:
            set_static(tree_col + lean - 1, r, "╱", pal["trunk"])
            set_static(tree_col + lean + 1, r, "╲", pal["trunk"])

    canopy_cy = tree_base_r - trunk_h - 2
    rx = 11.5
    ry = 5.2
    for r in range(max(0, int(canopy_cy - ry - 1)), min(rows, int(canopy_cy + ry + 1))):
        for c in range(max(0, int(tree_col - rx - 1)), min(cols, int(tree_col + rx + 2))):
            # Asymmetric wind-swept ellipse leaning slightly right
            dx = (c - (tree_col + 1.2)) / rx
            dy = (r - canopy_cy) / ry
            dist = dx * dx + dy * dy
            rnd = hash_2d(c, r, seed=509 + len(season))
            if season == "winter":
                # Delicate bare skeletal branches + frost specks
                if dist <= 0.95 and (abs(dx * 0.9 + dy * 0.65) < 0.13 or abs(dx * 0.9 - dy * 0.7) < 0.12):
                    ch = "╱" if dx < 0 else "╲"
                    set_canopy(c, r, ch, pal["trunk"])
                elif 0.35 < dist <= 1.05 and rnd > 0.72:
                    set_canopy(c, r, "·" if rnd < 0.88 else "*", pal["foliage"][0])
            else:
                if dist <= 1.02 - 0.30 * rnd:
                    # Cluster foliage shading naturally (sunlit top-right vs deeper shadow bottom-left)
                    shade = 0.5 * (dx - dy) + 0.45 * (rnd - 0.5)
                    pal_idx = max(0, min(len(pal["foliage"]) - 1, int((shade + 0.7) * len(pal["foliage"]) * 0.65)))
                    if season == "spring" and rnd > 0.80:
                        ch = "*"
                    elif season == "autumn" and rnd > 0.76:
                        ch = "*"
                    elif rnd > 0.60:
                        ch = "▒"
                    elif rnd > 0.32:
                        ch = "░"
                    else:
                        ch = "·"
                    set_canopy(c, r, ch, pal["foliage"][pal_idx])

    # 4. Cozy Wooden Coastal Cabin
    cab_c = int(cabin_cx * cols)
    cab_base_r = int(cliff_height(cabin_cx) * rows)
    cab_hw = 4
    cab_h = 4
    for dr in range(cab_h):
        r = cab_base_r - dr
        for dc in range(-cab_hw, cab_hw + 1):
            if abs(dc) == cab_hw:
                set_static(cab_c + dc, r, "│", pal["cabin"])
            elif dr == 1 and abs(dc) <= 1:
                set_static(cab_c + dc, r, "█", pal["window"])
            else:
                set_static(cab_c + dc, r, "▒", pal["cabin"])
    for rr in range(2):
        r = cab_base_r - cab_h - rr
        span = cab_hw + 1 - rr
        for dc in range(-span, span + 1):
            set_static(cab_c + dc, r, "▄" if rr == 1 else "▓", pal["cabin_roof"])
    # Chimney + smoke or campfire
    chim_c = cab_c + cab_hw - 1
    chim_r = cab_base_r - cab_h - 2
    set_static(chim_c, chim_r, "█", pal["cabin"])
    if season in ("autumn", "winter"):
        for s in range(1, 5):
            set_static(chim_c + (s // 2), chim_r - s, "░" if s == 1 else "·", "#94a3b8")
    elif season == "summer":
        fc = cab_c - cab_hw - 3
        fr = int(cliff_height((fc + 0.5) / cols) * rows)
        set_static(fc, fr, "▲", "#fb923c")
        set_static(fc, fr - 1, "✦", "#fde047")

    # 5. Coastal Lighthouse
    lh_c = int(lh_cx * cols)
    lh_base_r = int(cliff_height(lh_cx) * rows)
    lh_top_r = max(4, int(lh_top_y * rows))
    lh_h = max(10, lh_base_r - lh_top_r)

    for i in range(lh_h):
        r = lh_base_r - i
        frac = i / max(1, lh_h)
        hw = 2 if frac < 0.55 else 1
        col = pal["tower_a"] if (i // 3) % 2 == 0 else pal["tower_b"]
        for dc in range(-hw, hw + 1):
            set_static(lh_c + dc, r, "▓" if abs(dc) < hw else "▒", col)

    # Gallery + lantern room + conical cap
    gal_r = lh_top_r
    for dc in range(-2, 3):
        set_static(lh_c + dc, gal_r, "▀", pal["tower_a"])
    lan_r = gal_r - 1
    set_static(lh_c - 1, lan_r, "▓", pal["lantern"])
    set_static(lh_c, lan_r, "█", "#ffffff")
    set_static(lh_c + 1, lan_r, "▓", pal["lantern"])
    set_static(lh_c - 1, lan_r - 1, "╱", pal["tower_b"])
    set_static(lh_c, lan_r - 1, "▲", pal["tower_b"])
    set_static(lh_c + 1, lan_r - 1, "╲", pal["tower_b"])

    # 6. Cove Water & Shimmering Reflections
    for r in range(rows):
        ny = (r + 0.5) / rows
        if ny < horizon_y:
            continue
        depth = (ny - horizon_y) / max(0.01, 1.0 - horizon_y)
        for c in range(cols):
            rnd = hash_2d(c, r, seed=811 + len(season))
            dist_lh = abs(c - lh_c)
            dist_cab = abs(c - cab_c)
            dist_tree = abs(c - tree_cx * cols)
            if dist_lh <= (1 if depth < 0.45 else 2) and rnd > 0.26:
                set_static(c, r, "─" if rnd > 0.52 else "~", pal["lantern"])
            elif dist_cab <= 1 and depth < 0.65 and rnd > 0.42:
                set_static(c, r, "~", pal["window"])
            elif dist_tree < 7 and depth < 0.45 and rnd > 0.62:
                set_static(c, r, "·", pal["foliage"][0])
            elif rnd > 0.82:
                set_static(c, r, "≈" if rnd > 0.92 else "~", pal["water_hi"])
            elif rnd > 0.46:
                set_static(c, r, "─" if rnd > 0.70 else "·", pal["water_lo"])

    def grid_to_rows(grid: list[list[tuple[str, str | None]]], r_start: int, r_end: int) -> str:
        lines: list[str] = []
        for r in range(r_start, r_end):
            y_pos = y0 + (r + 1) * row_h
            row = grid[r]
            # Find first and last non-space columns so leading/trailing spaces never cause drift
            first_c = next((i for i, (ch, _) in enumerate(row) if ch != " "), None)
            if first_c is None:
                continue
            last_c = max(i for i, (ch, _) in enumerate(row) if ch != " ")

            runs: list[tuple[str | None, list[str]]] = []
            for ch, col in row[first_c : last_c + 1]:
                eff_col = runs[-1][0] if (ch == " " and runs) else col
                if runs and runs[-1][0] == eff_col:
                    runs[-1][1].append(ch)
                else:
                    runs.append((col, [ch]))

            spans = []
            for col, chars in runs:
                txt = escape("".join(chars))
                if col is None:
                    spans.append(txt)
                else:
                    spans.append(f'<tspan fill="{col}">{txt}</tspan>')
            rx = x0 + first_c * char_w
            lines.append(f'<text x="{rx:.1f}" y="{y_pos:.1f}" xml:space="preserve">{"".join(spans)}</text>')
        return "\n        ".join(lines)

    horizon_row = int(horizon_y * rows)
    sky_cliff_svg = grid_to_rows(static_grid, 0, horizon_row)
    water_svg = grid_to_rows(static_grid, horizon_row, rows)
    canopy_svg = grid_to_rows(canopy_grid, 0, horizon_row)

    # Pivots & beam geometry
    tree_pivot_x = x0 + tree_col * char_w
    tree_pivot_y = y0 + (tree_base_r - 2) * row_h
    lan_px_x = x0 + (lh_c + 0.5) * char_w
    lan_px_y = y0 + (lan_r + 0.5) * row_h
    beam_len = cols * char_w * 0.62
    beam_pts = (
        f"{lan_px_x:.1f},{lan_px_y:.1f} "
        f"{lan_px_x - beam_len:.1f},{lan_px_y - beam_len * 0.22:.1f} "
        f"{lan_px_x - beam_len:.1f},{lan_px_y + beam_len * 0.05:.1f}"
    )

    # Seasonal animated particles
    particles: list[str] = []
    for idx in range(18):
        px = x0 + (0.06 + 0.88 * hash_2d(idx, 13, seed=919 + len(season))) * (cols * char_w)
        py = y0 + (0.06 + 0.58 * hash_2d(idx, 31, seed=920 + len(season))) * (rows * row_h)
        delay = -round(hash_2d(idx, 47, seed=921) * 6.0, 2)
        if season == "winter":
            glyph, cls, sz = ("*" if idx % 3 == 0 else "·"), "anim-snow", 10
        elif season == "spring":
            glyph, cls, sz = ("*" if idx % 3 == 0 else "·"), "anim-petal", 9
        elif season == "summer":
            glyph, cls, sz = ("✦" if idx % 2 == 0 else "·"), "anim-firefly", 9
        else:
            glyph, cls, sz = ("✦" if idx % 3 == 0 else "·"), "anim-leaf", 8
        particles.append(
            f'<text x="{px:.1f}" y="{py:.1f}" class="{cls}" style="animation-delay:{delay}s" '
            f'font-family="{ASCII_FONT_STACK}" font-size="{sz}" fill="{pal["particle"]}">{glyph}</text>'
        )

    return f"""<g class="layer-{season}">
      <rect x="0" y="0" width="860" height="380" fill="{pal['bg']}"/>
      <circle cx="{lan_px_x:.1f}" cy="{lan_px_y:.1f}" r="145" fill="url(#halo-{season})" opacity="0.55"/>
      <ellipse cx="{tree_pivot_x + 10:.1f}" cy="{tree_pivot_y - 35:.1f}" rx="170" ry="95" fill="url(#tree-aura-{season})" opacity="0.32"/>
      <g class="ascii-row">
        {sky_cliff_svg}
        <g class="anim-sway" style="transform-origin:{tree_pivot_x:.1f}px {tree_pivot_y:.1f}px">
          {canopy_svg}
        </g>
        <g class="anim-water">{water_svg}</g>
      </g>
      <polygon points="{beam_pts}" fill="url(#beam-{season})" class="anim-beam" style="transform-origin:{lan_px_x:.1f}px {lan_px_y:.1f}px" filter="url(#bloom)"/>
      <circle cx="{lan_px_x:.1f}" cy="{lan_px_y:.1f}" r="10" fill="{pal['lantern']}" opacity="0.48" filter="url(#bloom)"/>
      {"".join(particles)}
    </g>"""


def generate_hero_svg(fonts_b64: dict[str, str], weather: dict) -> str:
    """Generate assets/hero_seasons.svg (860x380) with Winter->Spring->Summer->Autumn dissolve."""
    w, h = 860, 380
    font_css = build_font_css(fonts_b64, include_vt=True, include_pix=False)
    cols, rows = 126, 34
    x0, y0, char_w, row_h, font_sz = 13.0, 12.0, 6.62, 9.75, 11.0

    # 32s loop starting in Winter -> Spring -> Summer -> Autumn -> Winter
    keyframes = """
    @keyframes cycleWinter {
      0%, 18% { opacity: 1; }
      28%, 90% { opacity: 0; }
      100% { opacity: 1; }
    }
    @keyframes cycleSpring {
      0%, 18% { opacity: 0; }
      28%, 43% { opacity: 1; }
      53%, 100% { opacity: 0; }
    }
    @keyframes cycleSummer {
      0%, 43% { opacity: 0; }
      53%, 68% { opacity: 1; }
      78%, 100% { opacity: 0; }
    }
    @keyframes cycleAutumn {
      0%, 68% { opacity: 0; }
      78%, 90% { opacity: 1; }
      100% { opacity: 0; }
    }
    @keyframes beamSweep {
      0%, 100% { transform: rotate(-3.5deg); opacity: 0.24; }
      50% { transform: rotate(4.5deg); opacity: 0.38; }
    }
    @keyframes canopySway {
      0%, 100% { transform: rotate(-1.1deg); }
      50% { transform: rotate(1.1deg); }
    }
    @keyframes waterShimmer {
      0%, 100% { transform: translateX(0px); opacity: 0.92; }
      50% { transform: translateX(2.5px); opacity: 1; }
    }
    @keyframes snowFall {
      0% { transform: translate(0px, -12px); opacity: 0; }
      20% { opacity: 0.9; }
      85% { opacity: 0.85; }
      100% { transform: translate(-10px, 44px); opacity: 0; }
    }
    @keyframes petalFloat {
      0% { transform: translate(0px, -8px); opacity: 0; }
      25% { opacity: 0.88; }
      100% { transform: translate(18px, 30px); opacity: 0; }
    }
    @keyframes fireflyGlow {
      0%, 100% { transform: translate(0px, 0px); opacity: 0.15; }
      50% { transform: translate(6px, -12px); opacity: 1; }
    }
    @keyframes leafDrift {
      0% { transform: translate(0px, -8px); opacity: 0; }
      20% { opacity: 0.88; }
      100% { transform: translate(-32px, 32px); opacity: 0; }
    }
    .layer-winter { animation: cycleWinter 32s ease-in-out infinite; }
    .layer-spring { animation: cycleSpring 32s ease-in-out infinite; }
    .layer-summer { animation: cycleSummer 32s ease-in-out infinite; }
    .layer-autumn { animation: cycleAutumn 32s ease-in-out infinite; }
    .anim-beam { animation: beamSweep 7s ease-in-out infinite; }
    .anim-sway { animation: canopySway 5.5s ease-in-out infinite; }
    .anim-water { animation: waterShimmer 4.5s ease-in-out infinite; }
    .anim-snow { animation: snowFall 5.8s linear infinite; }
    .anim-petal { animation: petalFloat 6.2s ease-in-out infinite; }
    .anim-firefly { animation: fireflyGlow 3.6s ease-in-out infinite; }
    .anim-leaf { animation: leafDrift 6s ease-in-out infinite; }
    """

    grad_defs: list[str] = []
    layers: list[str] = []
    hud_seasons: list[str] = []

    for s in ("winter", "spring", "summer", "autumn"):
        pal = HERO_PALETTES[s]
        grad_defs.append(
            f'<linearGradient id="beam-{s}" x1="100%" y1="50%" x2="0%" y2="50%">'
            f'<stop offset="0%" stop-color="{pal["beam"]}" stop-opacity="0.72"/>'
            f'<stop offset="100%" stop-color="{pal["beam"]}" stop-opacity="0"/>'
            f"</linearGradient>"
            f'<radialGradient id="halo-{s}" cx="50%" cy="50%" r="50%">'
            f'<stop offset="0%" stop-color="{pal["glow_main"]}" stop-opacity="0.28"/>'
            f'<stop offset="100%" stop-color="{pal["glow_main"]}" stop-opacity="0"/>'
            f"</radialGradient>"
            f'<radialGradient id="tree-aura-{s}" cx="50%" cy="50%" r="50%">'
            f'<stop offset="0%" stop-color="{pal["glow_sub"]}" stop-opacity="0.24"/>'
            f'<stop offset="100%" stop-color="{pal["glow_sub"]}" stop-opacity="0"/>'
            f"</radialGradient>"
        )
        layers.append(render_hero_season_layer(cols, rows, s, x0, y0, char_w, row_h))
        hud_seasons.append(
            f'<text x="120" y="366" class="layer-{s}" font-family="\'VT323\', monospace" '
            f'font-size="16" fill="{pal["hud_accent"]}">{s}</text>'
        )

    hud_left_tail = f"beam -3.0°  ·  pelotas-rs {weather['temp_c']}°C {weather['label']}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="RDSM243 4-Season Coastal Lighthouse ASCII Hero">
  <defs>
    <style>
      {font_css}
      .ascii-row, .ascii-row text {{ font-family: {ASCII_FONT_STACK}; font-size: {font_sz:.1f}px; white-space: pre; }}
      {keyframes}
    </style>
    <filter id="bloom" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="hero-clip">
      <rect x="1" y="1" width="{w - 2}" height="{h - 2}"/>
    </clipPath>
    {"".join(grad_defs)}
  </defs>

  <g clip-path="url(#hero-clip)">
    {"".join(layers)}
  </g>

  <!-- Minimal xinh.ascii-style bottom HUD strip -->
  <rect x="1" y="346" width="{w - 2}" height="33" fill="#05080d" fill-opacity="0.82"/>
  <line x1="1" y1="346" x2="{w - 1}" y2="346" stroke="#1e293b" stroke-width="1"/>
  <text x="16" y="366" font-family="'VT323', monospace" font-size="16" fill="#e2e8f0">rdsm243.ascii  ·</text>
  {"".join(hud_seasons)}
  <text x="180" y="366" font-family="'VT323', monospace" font-size="16" fill="#94a3b8">·  {escape(hud_left_tail)}</text>
  <text x="{w - 16}" y="366" text-anchor="end" font-family="'VT323', monospace" font-size="16" fill="#cbd5e1">rodrigo mendes · full stack &amp; game dev</text>

  <!-- Whisper-thin 1px frame with tiny pixel corners -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="none" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="0" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="{w - 4}" y="0" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="0" y="{h - 4}" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
  <rect x="{w - 4}" y="{h - 4}" width="4" height="4" fill="#38bdf8" shape-rendering="crispEdges"/>
</svg>
"""


def generate_profile_sheet_svg(
    fonts_b64: dict[str, str],
    telemetry: dict,
    live_season: str,
    weather: dict,
    today_iso: str,
) -> str:
    """Generate unified minimalist 8-bit profile sheet (assets/profile_sheet.svg, 860x475)."""
    w, h = 860, 475
    font_css = build_font_css(fonts_b64, include_vt=True, include_pix=True)

    projects = [
        ("rsmendes.dev.br", "React · Three.js", "Interactive portfolio with ASCII ocean & 3D room"),
        ("YouTerm", "TypeScript · React", "Open-source Linux YouTube Music terminal player"),
        ("fallen-lobo-driver", "Python · PyQt6", "Linux userspace HID driver, CLI & GUI"),
        ("SDL-2D-Game-Engine", "C++ · SDL", "Custom 2D game engine built from scratch"),
        ("Noctalia Plugins", "QML · Linux", "Quick Alarm & Wallpaper Brightness plugins"),
    ]

    stack_rows = [
        ["PHP", "Laravel", "PostgreSQL", "Python", "C++"],
        ["TypeScript", "JS", "React", "Tailwind"],
        ["Linux", "Docker", "Git", "Godot", "SDL"],
    ]

    # Left column: About + Selected Projects
    proj_parts: list[str] = []
    py = 250
    for name, tag, desc in projects:
        proj_parts.append(
            f'<text x="28" y="{py}" font-family="\'Pixelify Sans\', monospace" font-size="13" fill="#f8fafc">{escape(name)}</text>'
            f'<text x="500" y="{py}" text-anchor="end" font-family="\'VT323\', monospace" font-size="15.5" fill="#7dd3fc">{escape(tag)}</text>'
            f'<text x="28" y="{py + 16}" font-family="\'Pixelify Sans\', monospace" font-size="11.5" fill="#94a3b8">{escape(desc)}</text>'
        )
        py += 42

    # Right column: Tech Stack slim pills
    stack_parts: list[str] = []
    sy = 114
    for row in stack_rows:
        sx = 542
        for item in row:
            pw = max(32, len(item) * 7 + 14)
            stack_parts.append(
                f'<rect x="{sx}" y="{sy}" width="{pw}" height="21" fill="#0d1420" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>'
                f'<text x="{sx + pw / 2:.1f}" y="{sy + 14.5}" text-anchor="middle" font-family="\'Pixelify Sans\', monospace" font-size="11" fill="#e2e8f0">{escape(item)}</text>'
            )
            sx += pw + 6
        sy += 27

    # Right column: Inline GitHub telemetry stats (no heavy boxes)
    stats = [
        (542, str(telemetry["public_repos"]), "repos", "#38bdf8"),
        (642, str(telemetry["total_stars"]), "stars", "#a78bfa"),
        (742, str(telemetry["followers"]), "followers", "#7dd3fc"),
    ]
    stat_parts = [
        f'<text x="{sx}" y="274" font-family="\'VT323\', monospace" font-size="28" fill="{col}">{escape(val)}</text>'
        f'<text x="{sx + len(val) * 13 + 6}" y="272" font-family="\'Pixelify Sans\', monospace" font-size="11" fill="#94a3b8">{escape(lbl)}</text>'
        for sx, val, lbl, col in stats
    ]

    # Top 5 languages with sleek 6px segmented pixel bars
    lang_parts: list[str] = []
    bar_x = 632
    segments = 15
    seg_w = 8
    seg_gap = 2
    for idx, (lang, pct) in enumerate(telemetry["languages"][:5]):
        ly = 312 + idx * 23
        lcol = LANGUAGE_COLORS.get(lang, "#38bdf8")
        filled = max(1, round((pct / 100.0) * segments))
        lang_parts.append(
            f'<text x="542" y="{ly}" font-family="\'Pixelify Sans\', monospace" font-size="11.5" fill="#e2e8f0">{escape(lang)}</text>'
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

    sync_text = f"live · pelotas-rs {weather['temp_c']}°C · {live_season} · {today_iso}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Rodrigo Mendes - Unified 8-Bit Profile Sheet">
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
  <text x="206" y="44" font-family="'VT323', monospace" font-size="20" fill="#38bdf8">@RDSM243</text>
  <text x="{w - 28}" y="43" text-anchor="end" font-family="'Pixelify Sans', monospace" font-size="12" fill="#94a3b8">Full Stack Developer · Linux &amp; Game Dev · Pelotas, RS</text>
  <line x1="28" y1="64" x2="{w - 28}" y2="64" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>

  <!-- Vertical column divider -->
  <line x1="521" y1="80" x2="521" y2="{h - 22}" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>

  <!-- Left Column: About -->
  <text x="28" y="96" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// about</text>
  <text x="28" y="118" font-family="'Pixelify Sans', monospace" font-size="12" fill="#e2e8f0">Full Stack Developer at COINPEL, building public and internal</text>
  <text x="28" y="135" font-family="'Pixelify Sans', monospace" font-size="12" fill="#e2e8f0">municipal web systems with PHP, Laravel, PostgreSQL, JS &amp; Docker.</text>

  <text x="28" y="159" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#cbd5e1">· Studying ADS @ Unisinos &amp; Computer Science @ UFPel</text>
  <text x="28" y="177" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#cbd5e1">· Backend architecture, SQL performance, REST APIs &amp; Linux</text>
  <text x="28" y="195" font-family="'Pixelify Sans', monospace" font-size="11.5" fill="#cbd5e1">· Hobbyist game dev (Godot, C++ / SDL) &amp; open-source tinkerer</text>

  <line x1="28" y1="212" x2="500" y2="212" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>

  <!-- Left Column: Selected Projects -->
  <text x="28" y="232" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// selected projects</text>
  {"".join(proj_parts)}

  <!-- Right Column: Stack -->
  <text x="542" y="96" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// stack</text>
  {"".join(stack_parts)}

  <line x1="542" y1="212" x2="832" y2="212" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>

  <!-- Right Column: GitHub Telemetry -->
  <text x="542" y="232" font-family="'VT323', monospace" font-size="17.5" fill="#7dd3fc">// github telemetry</text>
  {"".join(stat_parts)}
  {"".join(lang_parts)}

  <line x1="542" y1="428" x2="832" y2="428" stroke="#1e293b" stroke-width="1" shape-rendering="crispEdges"/>
  <text x="542" y="448" font-family="'VT323', monospace" font-size="15.5" fill="#64748b">{escape(sync_text)}</text>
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


def build_readme_markdown(telemetry: dict, live_season: str, weather: dict) -> str:
    """Assemble minimalist README.md with single seasonal Hero, unified sheet, and links."""
    lang_summary = ", ".join(f"{name} ({pct}%)" for name, pct in telemetry["languages"][:5])
    return f"""<div align="center">
  <img src="assets/hero_seasons.svg" alt="RDSM243 - Rodrigo Mendes | 4-Season Coastal Lighthouse ASCII Hero" width="860" />
</div>

<div align="center">
  <img src="assets/profile_sheet.svg" alt="Rodrigo Mendes - About, Tech Stack, Selected Projects and GitHub Telemetry" width="860" />
</div>

<p align="center">
  <a href="https://rsmendes.dev.br"><img src="assets/btn_proj_portfolio.svg" alt="Open rsmendes.dev.br" /></a>
  <a href="https://github.com/RDSM243/YouTerm"><img src="assets/btn_proj_youterm.svg" alt="Open YouTerm repository" /></a>
  <a href="https://github.com/RDSM243/fallen-lobo-driver"><img src="assets/btn_proj_fallen_lobo.svg" alt="Open fallen-lobo-driver repository" /></a>
  <a href="https://github.com/RDSM243/SDL-2D-Game-Engine"><img src="assets/btn_proj_sdl.svg" alt="Open SDL-2D-Game-Engine repository" /></a>
  <a href="https://github.com/RDSM243/community-plugins"><img src="assets/btn_proj_noctalia.svg" alt="Open Noctalia Plugins repository" /></a>
</p>

<p align="center">
  <a href="https://rsmendes.dev.br"><img src="assets/btn_link_portfolio.svg" alt="Portfolio rsmendes.dev.br" /></a>
  <a href="https://www.linkedin.com/in/rsmendes-dev/"><img src="assets/btn_link_linkedin.svg" alt="LinkedIn" /></a>
  <a href="mailto:contato@rsmendes.dev.br"><img src="assets/btn_link_email.svg" alt="Email contato@rsmendes.dev.br" /></a>
  <a href="https://github.com/RDSM243?tab=repositories"><img src="assets/btn_link_github.svg" alt="All GitHub Repositories" /></a>
</p>

<details>
<summary>Plain-text &amp; accessible version</summary>

### Rodrigo Mendes (`RDSM243`)
**Full Stack Software Developer · Linux & Game Dev**
Location: Pelotas, RS, Brazil (Live telemetry: {live_season.title()}, {weather['temp_c']}°C {weather['label']})

- Full Stack Developer at **COINPEL**, building public and internal municipal web systems with **PHP, Laravel, PostgreSQL, JavaScript, and Docker**.
- Studying **Systems Analysis and Development** at **Unisinos** and **Computer Science** at **UFPel**.
- Focused on backend architecture, SQL performance, REST APIs, Linux/Wayland tooling, and hobbyist game development (**Godot**, **C++ / SDL**).

#### Tech Stack
PHP, Laravel, PostgreSQL, Python, C++, TypeScript, JavaScript, React, Tailwind CSS, Linux, Docker, Git, Godot, SDL

#### Selected Projects
- [rsmendes.dev.br](https://rsmendes.dev.br) — Interactive portfolio with ASCII ocean & 3D room (`React`, `Three.js`)
- [YouTerm](https://github.com/RDSM243/YouTerm) — Open-source Linux YouTube Music terminal player (`TypeScript`, `React`)
- [fallen-lobo-driver](https://github.com/RDSM243/fallen-lobo-driver) — Linux userspace HID driver, CLI & GUI (`Python`, `PyQt6`)
- [SDL-2D-Game-Engine](https://github.com/RDSM243/SDL-2D-Game-Engine) — Custom 2D game engine built from scratch (`C++`, `SDL`)
- [Noctalia Plugins](https://github.com/RDSM243/community-plugins) — Quick Alarm & Wallpaper Brightness plugins (`QML`, `Linux`)

#### Telemetry & Contact
- Public Repos: **{telemetry['public_repos']}** | Total Stars: **{telemetry['total_stars']}** | Followers: **{telemetry['followers']}**
- Top Languages: {lang_summary}
- Portfolio: https://rsmendes.dev.br | LinkedIn: https://www.linkedin.com/in/rsmendes-dev/ | Email: contato@rsmendes.dev.br

</details>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate slim 8-bit 4-season SVG profile README.")
    parser.add_argument("--offline", action="store_true", help="Skip external API calls and use defaults.")
    parser.add_argument(
        "--season",
        choices=("spring", "summer", "autumn", "winter"),
        help="Override Pelotas-RS live season for testing.",
    )
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old_svg in ASSETS_DIR.glob("*.svg"):
        old_svg.unlink()

    now = datetime.now(TIMEZONE)
    live_season = args.season or get_southern_hemisphere_season(now)
    weather = fetch_weather(args.offline)
    telemetry = fetch_github_telemetry(args.offline)

    fonts_b64 = {
        "vt323": load_font_b64("vt323.woff2"),
        "pixelify": load_font_b64("pixelify-sans.woff2"),
    }

    outputs: dict[str, str] = {
        "hero_seasons.svg": generate_hero_svg(fonts_b64, weather),
        "profile_sheet.svg": generate_profile_sheet_svg(
            fonts_b64, telemetry, live_season, weather, now.strftime("%Y-%m-%d")
        ),
        "btn_proj_portfolio.svg": generate_button_svg(166, 28, "↗ rsmendes.dev", "#38bdf8", fonts_b64, "Portfolio"),
        "btn_proj_youterm.svg": generate_button_svg(166, 28, "↗ YouTerm", "#4ade80", fonts_b64, "YouTerm"),
        "btn_proj_fallen_lobo.svg": generate_button_svg(166, 28, "↗ fallen-lobo", "#fbbf24", fonts_b64, "fallen-lobo-driver"),
        "btn_proj_sdl.svg": generate_button_svg(166, 28, "↗ SDL Engine", "#f472b6", fonts_b64, "SDL-2D-Game-Engine"),
        "btn_proj_noctalia.svg": generate_button_svg(166, 28, "↗ Noctalia", "#a78bfa", fonts_b64, "Noctalia Plugins"),
        "btn_link_portfolio.svg": generate_button_svg(208, 30, "· Portfolio", "#38bdf8", fonts_b64, "Portfolio"),
        "btn_link_linkedin.svg": generate_button_svg(208, 30, "· LinkedIn", "#7dd3fc", fonts_b64, "LinkedIn"),
        "btn_link_email.svg": generate_button_svg(208, 30, "· Email", "#f472b6", fonts_b64, "Email"),
        "btn_link_github.svg": generate_button_svg(208, 30, "· All Repositories", "#a78bfa", fonts_b64, "All GitHub Repositories"),
    }

    for filename, content in outputs.items():
        (ASSETS_DIR / filename).write_text(content, encoding="utf-8")

    README_PATH.write_text(build_readme_markdown(telemetry, live_season, weather), encoding="utf-8")
    print(f"Generated {len(outputs)} SVGs and README.md (season={live_season}, offline={args.offline}).")


if __name__ == "__main__":
    main()
