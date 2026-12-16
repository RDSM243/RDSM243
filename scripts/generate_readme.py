#!/usr/bin/env python3
"""Procedural 8-bit SVG & 4-Season ASCII GitHub Profile README generator for RDSM243."""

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
    0: "CLEAR",
    1: "MAINLY CLEAR",
    2: "PARTLY CLOUDY",
    3: "OVERCAST",
    45: "FOG",
    48: "RIME FOG",
    51: "LIGHT DRIZZLE",
    53: "DRIZZLE",
    55: "HEAVY DRIZZLE",
    61: "LIGHT RAIN",
    63: "RAIN",
    65: "HEAVY RAIN",
    80: "SHOWERS",
    81: "SHOWERS",
    82: "HEAVY SHOWERS",
    95: "STORM",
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
    "public_repos": 18,
    "followers": 14,
    "total_stars": 26,
    "languages": [
        ("PHP", 28),
        ("Python", 25),
        ("TypeScript", 22),
        ("JavaScript", 15),
        ("C++", 10),
    ],
}

FALLBACK_WEATHER = {
    "temp_c": 22,
    "label": "COASTAL",
}

SEASON_PALETTES = {
    "spring": {
        "bg": "#0b1512",
        "bg_alt": "#10201a",
        "frame": "#4ade80",
        "frame_dim": "#166534",
        "accent": "#f472b6",
        "accent2": "#86efac",
        "text": "#ecfdf5",
        "muted": "#86efac",
        "sky_top": "#09181e",
        "sky_mid": "#112b30",
        "sky_low": "#1d4042",
        "star": "#bef264",
        "cliff_hi": "#2d5a46",
        "cliff_mid": "#1b3b2e",
        "cliff_lo": "#10241d",
        "tower_a": "#e2e8f0",
        "tower_b": "#f472b6",
        "lantern": "#fef08a",
        "beam": "#fde047",
        "cabin": "#7c4a32",
        "cabin_roof": "#475569",
        "window": "#fde047",
        "foliage": ["#22c55e", "#4ade80", "#86efac", "#f472b6", "#fbcfe8"],
        "trunk": "#6b442a",
        "water_top": "#13363c",
        "water_mid": "#0d262b",
        "water_lo": "#08171b",
        "wave_hi": "#5eead4",
        "particle": "#f9a8d4",
    },
    "summer": {
        "bg": "#0e1422",
        "bg_alt": "#162036",
        "frame": "#fbbf24",
        "frame_dim": "#92400e",
        "accent": "#38bdf8",
        "accent2": "#fb923c",
        "text": "#fffbeb",
        "muted": "#fde68a",
        "sky_top": "#0f172a",
        "sky_mid": "#1e293b",
        "sky_low": "#7c2d12",
        "star": "#fde047",
        "cliff_hi": "#57534e",
        "cliff_mid": "#3f3a36",
        "cliff_lo": "#272320",
        "tower_a": "#fef3c7",
        "tower_b": "#f97316",
        "lantern": "#fef9c3",
        "beam": "#fde047",
        "cabin": "#9a5833",
        "cabin_roof": "#78350f",
        "window": "#fbbf24",
        "foliage": ["#16a34a", "#22c55e", "#84cc16", "#eab308", "#bef264"],
        "trunk": "#5c3a21",
        "water_top": "#163654",
        "water_mid": "#0f243b",
        "water_lo": "#091626",
        "wave_hi": "#38bdf8",
        "particle": "#fde047",
    },
    "autumn": {
        "bg": "#17100e",
        "bg_alt": "#241814",
        "frame": "#f97316",
        "frame_dim": "#7c2d12",
        "accent": "#facc15",
        "accent2": "#ef4444",
        "text": "#fff7ed",
        "muted": "#fdba74",
        "sky_top": "#160e14",
        "sky_mid": "#3b1b1e",
        "sky_low": "#6b2b1d",
        "star": "#fed7aa",
        "cliff_hi": "#5c4338",
        "cliff_mid": "#3d2a22",
        "cliff_lo": "#241813",
        "tower_a": "#fed7aa",
        "tower_b": "#dc2626",
        "lantern": "#fde047",
        "beam": "#fb923c",
        "cabin": "#6e3b25",
        "cabin_roof": "#432219",
        "window": "#facc15",
        "foliage": ["#ea580c", "#f97316", "#facc15", "#dc2626", "#fb923c"],
        "trunk": "#4a2c1d",
        "water_top": "#2d1d24",
        "water_mid": "#1d1318",
        "water_lo": "#110b0e",
        "wave_hi": "#fb923c",
        "particle": "#f97316",
    },
    "winter": {
        "bg": "#09111d",
        "bg_alt": "#0f1c2e",
        "frame": "#38bdf8",
        "frame_dim": "#075985",
        "accent": "#a78bfa",
        "accent2": "#bae6fd",
        "text": "#f0f9ff",
        "muted": "#7dd3fc",
        "sky_top": "#050b14",
        "sky_mid": "#0c1b2e",
        "sky_low": "#172d47",
        "star": "#e0f2fe",
        "cliff_hi": "#cbd5e1",
        "cliff_mid": "#475569",
        "cliff_lo": "#1e293b",
        "tower_a": "#e0f2fe",
        "tower_b": "#0284c7",
        "lantern": "#fef08a",
        "beam": "#bae6fd",
        "cabin": "#52433d",
        "cabin_roof": "#e2e8f0",
        "window": "#fde047",
        "foliage": ["#cbd5e1", "#94a3b8", "#64748b", "#e2e8f0", "#7dd3fc"],
        "trunk": "#334155",
        "water_top": "#0d2238",
        "water_mid": "#081726",
        "water_lo": "#050d17",
        "wave_hi": "#7dd3fc",
        "particle": "#e0f2fe",
    },
}


def load_font_b64(filename: str) -> str:
    """Return base64 string of a cached WOFF2 font in scripts/fonts."""
    font_path = FONTS_DIR / filename
    return base64.b64encode(font_path.read_bytes()).decode("ascii")


def build_font_css(fonts_b64: dict[str, str], include_press: bool = True, include_silk_reg: bool = True, include_silk_bold: bool = True) -> str:
    """Build embedded @font-face CSS only for requested fonts."""
    rules: list[str] = []
    if include_press:
        rules.append(
            "@font-face {"
            "font-family:'Press Start 2P';"
            "font-style:normal;font-weight:400;"
            f"src:url(data:font/woff2;base64,{fonts_b64['press']}) format('woff2');"
            "}"
        )
    if include_silk_reg:
        rules.append(
            "@font-face {"
            "font-family:'Silkscreen';"
            "font-style:normal;font-weight:400;"
            f"src:url(data:font/woff2;base64,{fonts_b64['silk_reg']}) format('woff2');"
            "}"
        )
    if include_silk_bold:
        rules.append(
            "@font-face {"
            "font-family:'Silkscreen';"
            "font-style:normal;font-weight:700;"
            f"src:url(data:font/woff2;base64,{fonts_b64['silk_bold']}) format('woff2');"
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
    req_headers = {"User-Agent": "RDSM243-Profile-Generator/1.0"}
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
        label = WEATHER_LABELS.get(code, "COASTAL")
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
            # Adjust rounding so top languages sum cleanly if <= 100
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
    """Deterministic pseudo-random float in [0.0, 1.0) for grid coordinates."""
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / float(0x1000000)


def pixel_frame(width: int, height: int, frame_color: str, dim_color: str, bg_color: str) -> str:
    """Render an 8-bit double-pixel window border with corner brackets."""
    parts = [
        f'<rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="{bg_color}" shape-rendering="crispEdges"/>',
        f'<rect x="4" y="4" width="{width - 8}" height="{height - 8}" fill="none" stroke="{dim_color}" stroke-width="2" shape-rendering="crispEdges"/>',
        f'<rect x="8" y="8" width="{width - 16}" height="{height - 16}" fill="none" stroke="{frame_color}" stroke-width="2" shape-rendering="crispEdges"/>',
    ]
    # Crisp 8-bit corner pixel notches
    corners = [
        (4, 4),
        (width - 12, 4),
        (4, height - 12),
        (width - 12, height - 12),
    ]
    for cx, cy in corners:
        parts.append(f'<rect x="{cx}" y="{cy}" width="8" height="8" fill="{frame_color}" shape-rendering="crispEdges"/>')
        parts.append(f'<rect x="{cx + 2}" y="{cy + 2}" width="4" height="4" fill="{bg_color}" shape-rendering="crispEdges"/>')
    return "\n  ".join(parts)


def render_coastal_scene(
    cols: int,
    rows: int,
    season: str,
    x0: float,
    y0: float,
    char_w: float,
    row_h: float,
    font_size: float,
    panoramic: bool = False,
) -> dict[str, str]:
    """Generate deterministic ASCII/Braille grid tspans + geometric beam & particles."""
    pal = SEASON_PALETTES[season]
    grid: list[list[tuple[str, str | None]]] = [[(" ", None) for _ in range(cols)] for _ in range(rows)]

    horizon_y = 0.70 if not panoramic else 0.71
    # Anchors in normalized [0..1] space
    if panoramic:
        tree_cx, tree_base_y = 0.57, 0.65
        cabin_cx, cabin_base_y = 0.72, 0.63
        lh_cx, lh_base_y = 0.87, 0.61
        lh_top_y = 0.21
    else:
        tree_cx, tree_base_y = 0.23, 0.64
        cabin_cx, cabin_base_y = 0.49, 0.61
        lh_cx, lh_base_y = 0.77, 0.58
        lh_top_y = 0.17

    def set_cell(c: int, r: int, ch: str, color: str) -> None:
        if 0 <= c < cols and 0 <= r < rows:
            grid[r][c] = (ch, color)

    def cliff_height(nx: float) -> float:
        """Return y coordinate of rocky coastal slope."""
        if panoramic:
            # Rises gently from mid-left (nx=0.40) toward lighthouse cliff on right
            if nx < 0.36:
                return horizon_y + 0.05
            t = min(1.0, (nx - 0.36) / 0.54)
            smooth = t * t * (3.0 - 2.0 * t)
            return horizon_y - 0.11 * smooth - 0.015 * math.sin(nx * 24.0)
        else:
            if nx < 0.08:
                return horizon_y + 0.02
            t = min(1.0, (nx - 0.08) / 0.85)
            smooth = t * t * (3.0 - 2.0 * t)
            return horizon_y - 0.13 * smooth - 0.015 * math.sin(nx * 19.0)

    # 1. Sky + Stars / Aurora / Clouds
    for r in range(rows):
        ny = (r + 0.5) / rows
        if ny >= horizon_y:
            continue
        for c in range(cols):
            nx = (c + 0.5) / cols
            rnd = hash_2d(c, r, seed=101 + len(season))
            if ny < 0.28:
                sky_col = pal["sky_top"]
            elif ny < 0.50:
                sky_col = pal["sky_mid"]
            else:
                sky_col = pal["sky_low"]

            # Background atmospheric dither
            if rnd > 0.968 and ny < 0.52:
                star_ch = "✦" if rnd > 0.992 else ("*" if rnd > 0.984 else "·")
                set_cell(c, r, star_ch, pal["star"])
            elif season == "winter" and 0.08 < ny < 0.34:
                # Subtle aurora ribbon
                wave = 0.20 + 0.06 * math.sin(nx * 8.0 + 0.7)
                if abs(ny - wave) < 0.055 and rnd > 0.45:
                    ch = "░" if rnd < 0.7 else "▒"
                    acol = "#38bdf8" if rnd < 0.72 else "#a78bfa"
                    set_cell(c, r, ch, acol)
                elif rnd > 0.82:
                    set_cell(c, r, "·", sky_col)
            elif season in ("spring", "autumn") and 0.10 < ny < 0.32:
                # Soft drifting cloud bank
                cloud_band = math.sin(nx * 9.5 + (0.0 if season == "spring" else 1.8))
                if cloud_band > 0.45 and rnd > 0.55:
                    ch = "░" if rnd < 0.8 else "▒"
                    set_cell(c, r, ch, pal["sky_low"] if season == "autumn" else "#234e52")
                elif rnd > 0.80:
                    set_cell(c, r, "·", sky_col)
            elif rnd > 0.82:
                set_cell(c, r, "·", sky_col)

    # 2. Rocky coastal cliff & slope
    for c in range(cols):
        nx = (c + 0.5) / cols
        top_y = cliff_height(nx)
        for r in range(rows):
            ny = (r + 0.5) / rows
            if top_y <= ny < horizon_y:
                depth = (ny - top_y) / max(0.01, horizon_y - top_y)
                rnd = hash_2d(c, r, seed=303)
                if depth < 0.18:
                    ch = "▀" if season == "winter" else ("▓" if rnd > 0.4 else "▒")
                    col = pal["cliff_hi"]
                elif depth < 0.58:
                    ch = "▓" if rnd > 0.45 else "⣿"
                    col = pal["cliff_mid"]
                else:
                    ch = "▒" if rnd > 0.5 else "░"
                    col = pal["cliff_lo"]
                set_cell(c, r, ch, col)

    # 3. Coastal Tree (transforms per season)
    tree_col = int(tree_cx * cols)
    tree_base_r = int(cliff_height(tree_cx) * rows)
    trunk_h = max(4, int(rows * 0.15))
    for i in range(trunk_h):
        r = tree_base_r - i
        lean = -1 if i > trunk_h // 2 else 0
        set_cell(tree_col + lean, r, "┃", pal["trunk"])
        if i == trunk_h - 1:
            set_cell(tree_col + lean - 1, r, "╱", pal["trunk"])
            set_cell(tree_col + lean + 1, r, "╲", pal["trunk"])

    canopy_cy = tree_base_r - trunk_h - (1 if rows > 24 else 0)
    rx = max(3.5, cols * (0.065 if panoramic else 0.13))
    ry = max(2.4, rows * 0.14)
    for r in range(max(0, int(canopy_cy - ry - 1)), min(rows, int(canopy_cy + ry + 1))):
        for c in range(max(0, int(tree_col - rx - 1)), min(cols, int(tree_col + rx + 1))):
            dx = (c - (tree_col - 0.5)) / rx
            dy = (r - canopy_cy) / ry
            dist = dx * dx + dy * dy
            rnd = hash_2d(c, r, seed=505 + len(season))
            if season == "winter":
                # Bare artistic winter branches + frost tips
                if dist <= 0.92 and (abs(dx + dy * 0.6) < 0.18 or abs(dx - dy * 0.7) < 0.16):
                    ch = "╱" if dx < 0 else "╲"
                    set_cell(c, r, ch, pal["trunk"])
                elif 0.55 < dist <= 1.05 and rnd > 0.74:
                    set_cell(c, r, "⠿" if rnd > 0.88 else "·", "#e0f2fe")
            else:
                if dist <= 1.0 - 0.25 * rnd:
                    pal_idx = min(len(pal["foliage"]) - 1, int(rnd * len(pal["foliage"])))
                    if season == "spring" and rnd > 0.80:
                        ch = "✿"
                    elif season == "autumn" and rnd > 0.78:
                        ch = "✦"
                    else:
                        ch = ("⣿", "⠿", "▓", "▒")[int(rnd * 4) % 4]
                    set_cell(c, r, ch, pal["foliage"][pal_idx])

    # 4. Cozy Wooden Cabin
    cab_c = int(cabin_cx * cols)
    cab_base_r = int(cliff_height(cabin_cx) * rows)
    cab_half_w = max(2, int(cols * (0.032 if panoramic else 0.065)))
    cab_h = max(3, int(rows * 0.12))
    roof_h = 2
    # Cabin walls
    for dr in range(cab_h):
        r = cab_base_r - dr
        for dc in range(-cab_half_w, cab_half_w + 1):
            c = cab_c + dc
            if abs(dc) == cab_half_w:
                set_cell(c, r, "┃", pal["cabin"])
            elif dr == 1 and abs(dc) <= 1:
                # Warm glowing window
                set_cell(c, r, "█", pal["window"])
            else:
                set_cell(c, r, "▒", pal["cabin"])
    # Pitched roof
    for rr in range(roof_h):
        r = cab_base_r - cab_h - rr
        span = cab_half_w + 1 - rr
        for dc in range(-span, span + 1):
            ch = "▀" if rr == roof_h - 1 else "▓"
            set_cell(cab_c + dc, r, ch, pal["cabin_roof"])
    # Chimney + smoke (autumn/winter) or campfire (summer)
    chim_c = cab_c + max(1, cab_half_w - 1)
    chim_r = cab_base_r - cab_h - roof_h
    set_cell(chim_c, chim_r, "▄", pal["cabin"])
    if season in ("autumn", "winter"):
        for s in range(1, 4):
            sc = chim_c + (s // 2)
            sr = chim_r - s
            set_cell(sc, sr, "░" if s == 1 else "·", "#94a3b8")
    elif season == "summer":
        fire_c = cab_c - cab_half_w - 2
        fire_r = int(cliff_height((fire_c + 0.5) / cols) * rows)
        set_cell(fire_c, fire_r, "▲", "#fb923c")
        set_cell(fire_c, fire_r - 1, "*", "#fde047")

    # 5. Coastal Lighthouse
    lh_c = int(lh_cx * cols)
    lh_base_r = int(cliff_height(lh_cx) * rows)
    lh_top_r = max(3, int(lh_top_y * rows))
    lh_height = max(6, lh_base_r - lh_top_r)

    for i in range(lh_height):
        r = lh_base_r - i
        frac = i / max(1, lh_height)
        half_w = 2 if (frac < 0.45 and cols >= 44) else 1
        band_col = pal["tower_a"] if (i // 2) % 2 == 0 else pal["tower_b"]
        for dc in range(-half_w, half_w + 1):
            set_cell(lh_c + dc, r, "█" if abs(dc) < half_w else "▓", band_col)

    # Gallery balcony + lantern room + cap
    gal_r = lh_top_r
    for dc in range(-2, 3):
        set_cell(lh_c + dc, gal_r, "▀", pal["frame"])
    lan_r = gal_r - 1
    set_cell(lh_c - 1, lan_r, "▓", pal["lantern"])
    set_cell(lh_c, lan_r, "█", "#ffffff")
    set_cell(lh_c + 1, lan_r, "▓", pal["lantern"])
    set_cell(lh_c - 1, lan_r - 1, "▄", pal["tower_b"])
    set_cell(lh_c, lan_r - 1, "▲", pal["tower_b"])
    set_cell(lh_c + 1, lan_r - 1, "▄", pal["tower_b"])

    # 6. Water & Reflection Plane
    for r in range(rows):
        ny = (r + 0.5) / rows
        if ny < horizon_y:
            continue
        depth = (ny - horizon_y) / max(0.01, 1.0 - horizon_y)
        for c in range(cols):
            rnd = hash_2d(c, r, seed=808 + len(season))
            # Reflection columns from lighthouse lantern & cabin window
            dist_lh = abs(c - lh_c)
            dist_cab = abs(c - cab_c)
            if dist_lh <= (1 if depth < 0.5 else 2) and rnd > 0.25:
                ch = "═" if rnd > 0.55 else "~"
                set_cell(c, r, ch, pal["lantern"])
            elif dist_cab <= 1 and depth < 0.65 and rnd > 0.45:
                set_cell(c, r, "~", pal["window"])
            else:
                if depth < 0.30:
                    wcol = pal["water_top"]
                elif depth < 0.68:
                    wcol = pal["water_mid"]
                else:
                    wcol = pal["water_lo"]

                if rnd > 0.84:
                    ch = "≈" if rnd > 0.93 else "~"
                    set_cell(c, r, ch, pal["wave_hi"])
                elif rnd > 0.48:
                    ch = "─" if rnd > 0.70 else "·"
                    set_cell(c, r, ch, wcol)
                else:
                    set_cell(c, r, "·", wcol)

    # Convert grid rows to compact <text><tspan> lines
    row_lines: list[str] = []
    water_lines: list[str] = []
    horizon_row = int(horizon_y * rows)

    for r in range(rows):
        y_pos = y0 + (r + 1) * row_h
        runs: list[tuple[str | None, list[str]]] = []
        for ch, col in grid[r]:
            if runs and runs[-1][0] == col:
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

        line_el = (
            f'<text x="{x0:.1f}" y="{y_pos:.1f}" '
            f'class="ascii-row" xml:space="preserve">{"".join(spans)}</text>'
        )
        if r >= horizon_row:
            water_lines.append(line_el)
        else:
            row_lines.append(line_el)

    # Lighthouse geometric beam (glowing wedge pointing across sky)
    lan_px_x = x0 + (lh_c + 0.5) * char_w
    lan_px_y = y0 + (lan_r + 0.5) * row_h
    beam_len = cols * char_w * (0.58 if panoramic else 0.72)
    beam_dx = -beam_len
    beam_dy_top = -beam_len * 0.24
    beam_dy_bot = beam_len * 0.06
    beam_pts = (
        f"{lan_px_x:.1f},{lan_px_y:.1f} "
        f"{lan_px_x + beam_dx:.1f},{lan_px_y + beam_dy_top:.1f} "
        f"{lan_px_x + beam_dx:.1f},{lan_px_y + beam_dy_bot:.1f}"
    )

    # Seasonal animated particle glyphs
    particles: list[str] = []
    p_count = 14 if panoramic else 9
    for idx in range(p_count):
        px = x0 + (0.10 + 0.84 * hash_2d(idx, 11, seed=911 + len(season))) * (cols * char_w)
        py = y0 + (0.08 + 0.56 * hash_2d(idx, 29, seed=912 + len(season))) * (rows * row_h)
        delay = -round(hash_2d(idx, 43, seed=913) * 6.0, 2)
        if season == "spring":
            glyph, cls, sz = "✿", "anim-petal", 10
        elif season == "summer":
            glyph, cls, sz = "✦", "anim-firefly", 9
        elif season == "autumn":
            glyph, cls, sz = "🍂" if False else "◆", "anim-leaf", 8
        else:
            glyph, cls, sz = "*", "anim-snow", 11
        particles.append(
            f'<text x="{px:.1f}" y="{py:.1f}" class="{cls}" '
            f'style="animation-delay:{delay}s" '
            f'font-family="{ASCII_FONT_STACK}" font-size="{sz}" '
            f'fill="{pal["particle"]}">{glyph}</text>'
        )

    lantern_glow = (
        f'<circle cx="{lan_px_x:.1f}" cy="{lan_px_y:.1f}" r="9" '
        f'fill="{pal["lantern"]}" opacity="0.38" filter="url(#glow)"/>'
    )

    return {
        "sky_rows": "\n      ".join(row_lines),
        "water_rows": "\n      ".join(water_lines),
        "beam_pts": beam_pts,
        "beam_origin": f"{lan_px_x:.1f}px {lan_px_y:.1f}px",
        "lantern_glow": lantern_glow,
        "particles": "\n      ".join(particles),
    }


def scene_animations_css() -> str:
    """Shared lightweight CSS keyframes for water shimmer, lighthouse beam, and particles."""
    return """
    @keyframes beamSweep {
      0%, 100% { transform: rotate(-4deg); opacity: 0.24; }
      50% { transform: rotate(5deg); opacity: 0.36; }
    }
    @keyframes waterShimmer {
      0%, 100% { transform: translateX(0px); opacity: 0.94; }
      50% { transform: translateX(3px); opacity: 1; }
    }
    @keyframes snowFall {
      0% { transform: translate(0px, -10px); opacity: 0; }
      20% { opacity: 0.95; }
      85% { opacity: 0.9; }
      100% { transform: translate(-12px, 42px); opacity: 0; }
    }
    @keyframes leafDrift {
      0% { transform: translate(0px, -8px) rotate(0deg); opacity: 0; }
      20% { opacity: 0.9; }
      100% { transform: translate(-34px, 34px) rotate(35deg); opacity: 0; }
    }
    @keyframes petalFloat {
      0% { transform: translate(0px, -6px); opacity: 0; }
      25% { opacity: 0.9; }
      100% { transform: translate(18px, 30px); opacity: 0; }
    }
    @keyframes fireflyGlow {
      0%, 100% { transform: translate(0px, 0px); opacity: 0.2; }
      50% { transform: translate(5px, -12px); opacity: 1; }
    }
    .anim-beam { animation: beamSweep 7s ease-in-out infinite; }
    .anim-water { animation: waterShimmer 4.5s ease-in-out infinite; }
    .anim-snow { animation: snowFall 5.5s linear infinite; }
    .anim-leaf { animation: leafDrift 6s ease-in-out infinite; }
    .anim-petal { animation: petalFloat 6.2s ease-in-out infinite; }
    .anim-firefly { animation: fireflyGlow 3.6s ease-in-out infinite; }
    """


def common_defs(font_css: str) -> str:
    """Common SVG defs: embedded fonts, bloom glow, CRT scanline pattern."""
    return f"""<defs>
    <style>
      {font_css}
      {scene_animations_css()}
    </style>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="2" fill="#000000" opacity="0.06"/>
    </pattern>
  </defs>"""


def generate_hero_svg(fonts_b64: dict[str, str], live_season: str, weather: dict) -> str:
    """Generate 00_hero_seasons.svg (860x310) with 4-season crossfade loop."""
    w, h = 860, 310
    font_css = build_font_css(fonts_b64, include_press=True, include_silk_reg=True, include_silk_bold=True)
    vx, vy, vw, vh = 14, 14, 832, 282
    cols, rows = 114, 27
    char_w, row_h, font_sz = 7.2, 9.7, 11.5

    season_keyframes = """
    @keyframes cycleSpring {
      0%, 20% { opacity: 1; }
      26%, 93% { opacity: 0; }
      100% { opacity: 1; }
    }
    @keyframes cycleSummer {
      0%, 20% { opacity: 0; }
      26%, 45% { opacity: 1; }
      51%, 100% { opacity: 0; }
    }
    @keyframes cycleAutumn {
      0%, 45% { opacity: 0; }
      51%, 70% { opacity: 1; }
      76%, 100% { opacity: 0; }
    }
    @keyframes cycleWinter {
      0%, 70% { opacity: 0; }
      76%, 94% { opacity: 1; }
      100% { opacity: 0; }
    }
    .layer-spring { animation: cycleSpring 28s ease-in-out infinite; }
    .layer-summer { animation: cycleSummer 28s ease-in-out infinite; }
    .layer-autumn { animation: cycleAutumn 28s ease-in-out infinite; }
    .layer-winter { animation: cycleWinter 28s ease-in-out infinite; }
    """

    layer_blocks: list[str] = []
    grad_defs: list[str] = []
    badge_blocks: list[str] = []

    season_labels = {
        "spring": ("SPRING // BLOOM", "#4ade80"),
        "summer": ("SUMMER // SOLSTICE", "#fbbf24"),
        "autumn": ("AUTUMN // DRIFT", "#f97316"),
        "winter": ("WINTER // FROST", "#38bdf8"),
    }

    for s in ("spring", "summer", "autumn", "winter"):
        pal = SEASON_PALETTES[s]
        scene = render_coastal_scene(cols, rows, s, vx + 6, vy + 2, char_w, row_h, font_sz, panoramic=True)
        grad_defs.append(
            f'<linearGradient id="beam-{s}" x1="100%" y1="50%" x2="0%" y2="50%">'
            f'<stop offset="0%" stop-color="{pal["beam"]}" stop-opacity="0.72"/>'
            f'<stop offset="100%" stop-color="{pal["beam"]}" stop-opacity="0"/>'
            f"</linearGradient>"
        )
        layer_blocks.append(
            f'<g class="layer-{s}">\n'
            f'      <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="{pal["bg"]}"/>\n'
            f'      {scene["sky_rows"]}\n'
            f'      <g class="anim-water">{scene["water_rows"]}</g>\n'
            f'      <polygon points="{scene["beam_pts"]}" fill="url(#beam-{s})" '
            f'class="anim-beam" style="transform-origin:{scene["beam_origin"]}" filter="url(#glow)"/>\n'
            f'      {scene["lantern_glow"]}\n'
            f'      {scene["particles"]}\n'
            f"    </g>"
        )
        lbl, scol = season_labels[s]
        badge_blocks.append(
            f'<g class="layer-{s}">\n'
            f'    <rect x="654" y="24" width="180" height="24" fill="#080d14" fill-opacity="0.86" '
            f'stroke="{scol}" stroke-width="2" shape-rendering="crispEdges"/>\n'
            f'    <text x="744" y="40" text-anchor="middle" font-family="\'Silkscreen\', monospace" '
            f'font-weight="700" font-size="10.5" fill="{scol}">{escape(lbl)}</text>\n'
            f"  </g>"
        )

    live_str = f"PELOTAS-RS // LIVE: {live_season.upper()} • {weather['temp_c']}°C {weather['label']}"
    if len(live_str) > 44:
        live_str = f"PELOTAS-RS // {live_season.upper()} • {weather['temp_c']}°C {weather['label']}"
    if len(live_str) > 44:
        live_str = f"PELOTAS-RS // {live_season.upper()} • {weather['temp_c']}°C"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="RDSM243 4-Season Coastal Lighthouse ASCII Hero">
  <defs>
    <style>
      {font_css}
      .ascii-row {{ font-family: {ASCII_FONT_STACK}; font-size: {font_sz:.1f}px; }}
      {scene_animations_css()}
      {season_keyframes}
    </style>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="2" fill="#000000" opacity="0.06"/>
    </pattern>
    <clipPath id="hero-clip">
      <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}"/>
    </clipPath>
    {"".join(grad_defs)}
  </defs>

  {pixel_frame(w, h, "#38bdf8", "#1e3a5f", "#070b12")}

  <g clip-path="url(#hero-clip)">
    {"".join(layer_blocks)}
    <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="url(#scanlines)"/>
  </g>

  <!-- Left Translucent Pixel HUD -->
  <rect x="26" y="26" width="414" height="214" fill="#070c14" fill-opacity="0.86" stroke="#38bdf8" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="30" y="30" width="406" height="206" fill="none" stroke="#1e3a5f" stroke-width="1" shape-rendering="crispEdges"/>

  <text x="48" y="60" font-family="'Silkscreen', monospace" font-weight="700" font-size="10.5" fill="#7dd3fc">SYSTEM://PROFILE_BOOT --8BIT</text>
  <text x="49" y="106" font-family="'Press Start 2P', monospace" font-size="25" fill="#0f172a">RDSM243</text>
  <text x="47" y="104" font-family="'Press Start 2P', monospace" font-size="25" fill="#f8fafc">RDSM243</text>

  <text x="47" y="134" font-family="'Press Start 2P', monospace" font-size="11.5" fill="#fbbf24">RODRIGO MENDES</text>
  <text x="47" y="160" font-family="'Silkscreen', monospace" font-weight="400" font-size="11.5" fill="#cbd5e1">FULL STACK DEV • LINUX &amp; GAME DEV</text>

  <rect x="47" y="178" width="372" height="26" fill="#0d1726" stroke="#334155" stroke-width="1.5" shape-rendering="crispEdges"/>
  <circle cx="61" cy="191" r="4" fill="#4ade80" filter="url(#glow)"/>
  <text x="73" y="195" font-family="'Silkscreen', monospace" font-weight="700" font-size="10" fill="#bae6fd">{escape(live_str)}</text>

  <text x="47" y="224" font-family="'Silkscreen', monospace" font-weight="400" font-size="9.5" fill="#94a3b8">SCROLL DOWN: 4 SECTIONS • 4 SEASONS</text>

  <!-- Synced Season Badge Top-Right -->
  {"".join(badge_blocks)}

  <!-- Bottom xinh.ascii-inspired Technical HUD Strip -->
  <rect x="14" y="272" width="832" height="24" fill="#060a10" fill-opacity="0.90" shape-rendering="crispEdges"/>
  <line x1="14" y1="272" x2="846" y2="272" stroke="#1e3a5f" stroke-width="1.5" shape-rendering="crispEdges"/>
  <text x="26" y="288" font-family="'Silkscreen', monospace" font-weight="400" font-size="10" fill="#7dd3fc">rdsm243.ascii  │  scene: coastal-lighthouse  │  cycle: 4 seasons  │  beam: +3.0°</text>
</svg>
"""


def wrap_season_panel(
    width: int,
    height: int,
    season: str,
    header_title: str,
    badge_text: str,
    left_content: str,
    fonts_b64: dict[str, str],
    hud_caption: str,
    rows: int,
    aria_label: str,
) -> str:
    """Wrap left 8-bit content and right seasonal ASCII lighthouse scene in a unified frame."""
    pal = SEASON_PALETTES[season]
    font_css = build_font_css(fonts_b64, include_press=True, include_silk_reg=True, include_silk_bold=True)
    vx, vy, vw, vh = 576, 16, 268, height - 32
    cols = 46
    char_w, row_h, font_sz = 5.65, (vh - 18) / rows, 9.5

    scene = render_coastal_scene(cols, rows, season, vx + 4, vy + 2, char_w, row_h, font_sz, panoramic=False)

    # Pixel-segmented vertical divider at x=566
    divider_ticks = []
    for y in range(20, height - 20, 12):
        divider_ticks.append(
            f'<rect x="565" y="{y}" width="3" height="6" fill="{pal["frame_dim"]}" shape-rendering="crispEdges"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(aria_label)}">
  <defs>
    <style>
      {font_css}
      .ascii-row {{ font-family: {ASCII_FONT_STACK}; font-size: {font_sz:.1f}px; }}
      {scene_animations_css()}
    </style>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="2" fill="#000000" opacity="0.06"/>
    </pattern>
    <clipPath id="scene-clip-{season}">
      <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}"/>
    </clipPath>
    <linearGradient id="beam-panel-{season}" x1="100%" y1="50%" x2="0%" y2="50%">
      <stop offset="0%" stop-color="{pal['beam']}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{pal['beam']}" stop-opacity="0"/>
    </linearGradient>
  </defs>

  {pixel_frame(width, height, pal["frame"], pal["frame_dim"], pal["bg"])}

  <!-- Left Header Bar -->
  <rect x="20" y="18" width="536" height="30" fill="{pal['bg_alt']}" stroke="{pal['frame_dim']}" stroke-width="1.5" shape-rendering="crispEdges"/>
  <text x="32" y="38" font-family="'Press Start 2P', monospace" font-size="11.5" fill="{pal['frame']}">{escape(header_title)}</text>
  <rect x="448" y="23" width="98" height="20" fill="{pal['bg']}" stroke="{pal['accent']}" stroke-width="1.5" shape-rendering="crispEdges"/>
  <text x="497" y="37" text-anchor="middle" font-family="'Silkscreen', monospace" font-weight="700" font-size="10" fill="{pal['accent']}">{escape(badge_text)}</text>

  <!-- Left Content -->
  {left_content}

  <!-- Vertical Pixel Divider -->
  {"".join(divider_ticks)}

  <!-- Right Seasonal ASCII Scene Viewport -->
  <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="{pal['bg_alt']}" stroke="{pal['frame_dim']}" stroke-width="1.5" shape-rendering="crispEdges"/>
  <g clip-path="url(#scene-clip-{season})">
    <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="{pal['bg']}"/>
    {scene["sky_rows"]}
    <g class="anim-water">{scene["water_rows"]}</g>
    <polygon points="{scene['beam_pts']}" fill="url(#beam-panel-{season})" class="anim-beam" style="transform-origin:{scene['beam_origin']}" filter="url(#glow)"/>
    {scene["lantern_glow"]}
    {scene["particles"]}
    <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="url(#scanlines)"/>
    <!-- Mini Season HUD -->
    <rect x="{vx}" y="{vy + vh - 20}" width="{vw}" height="20" fill="#05080f" fill-opacity="0.86" shape-rendering="crispEdges"/>
    <line x1="{vx}" y1="{vy + vh - 20}" x2="{vx + vw}" y2="{vy + vh - 20}" stroke="{pal['frame_dim']}" stroke-width="1"/>
    <text x="{vx + 8}" y="{vy + vh - 6}" font-family="'Silkscreen', monospace" font-weight="700" font-size="9.5" fill="{pal['muted']}">{escape(hud_caption)}</text>
  </g>
</svg>
"""


def generate_about_spring_svg(fonts_b64: dict[str, str]) -> str:
    """Section 01: SPRING // ABOUT ME (860x270)."""
    pal = SEASON_PALETTES["spring"]
    lines = [
        ("Full Stack Software Developer from Pelotas, Brazil,", pal["text"]),
        ("building public & internal web systems at COINPEL", pal["text"]),
        ("with PHP, Laravel, PostgreSQL, JS & Docker.", pal["muted"]),
    ]
    bullets = [
        ("EDU ", "ADS @ Unisinos & Computer Science @ UFPel"),
        ("CORE", "Backend architecture, SQL tuning, REST & Linux"),
        ("GAME", "Hobbyist game dev with Godot & C++ / SDL"),
        ("OSS ", "Linux HID drivers & Noctalia desktop plugins"),
    ]
    parts = [
        f'<rect x="20" y="58" width="536" height="68" fill="{pal["bg_alt"]}" stroke="{pal["frame_dim"]}" stroke-width="1" shape-rendering="crispEdges"/>'
    ]
    for i, (txt, col) in enumerate(lines):
        parts.append(
            f'<text x="32" y="{77 + i * 19}" font-family="\'Silkscreen\', monospace" font-size="11" fill="{col}">{escape(txt)}</text>'
        )

    y_start = 148
    for i, (tag, desc) in enumerate(bullets):
        y = y_start + i * 28
        parts.append(
            f'<rect x="20" y="{y - 13}" width="48" height="19" fill="{pal["bg_alt"]}" stroke="{pal["frame"]}" stroke-width="1.5" shape-rendering="crispEdges"/>'
            f'<text x="44" y="{y}" text-anchor="middle" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="10" fill="{pal["frame"]}">{escape(tag)}</text>'
            f'<text x="78" y="{y}" font-family="\'Silkscreen\', monospace" font-size="10.5" fill="{pal["text"]}">{escape(desc)}</text>'
        )

    return wrap_season_panel(
        860,
        270,
        "spring",
        "01 // ABOUT_ME.SH",
        "[SPRING]",
        "\n  ".join(parts),
        fonts_b64,
        "SPRING // BLOOM  │  COASTAL CLIFF",
        rows=24,
        aria_label="About Me - Spring Section",
    )


def generate_stack_summer_svg(fonts_b64: dict[str, str]) -> str:
    """Section 02: SUMMER // TECH STACK (860x285)."""
    pal = SEASON_PALETTES["summer"]
    groups = [
        ("BACKEND & DATA", pal["frame"], ["PHP", "Laravel", "PostgreSQL", "Python", "C++"]),
        ("FRONTEND & WEB", pal["accent"], ["TypeScript", "JavaScript", "React", "Tailwind", "Bootstrap"]),
        ("LINUX & GAME DEV", pal["accent2"], ["Linux/Wayland", "Docker", "Git", "Godot", "SDL / Raylib"]),
    ]

    parts: list[str] = []
    y = 70
    for title, accent_col, items in groups:
        parts.append(
            f'<text x="24" y="{y}" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="10.5" fill="{accent_col}">▸ {escape(title)}</text>'
        )
        cx = 24
        chip_y = y + 9
        for item in items:
            chip_w = max(56, len(item) * 8 + 20)
            parts.append(
                f'<rect x="{cx}" y="{chip_y}" width="{chip_w}" height="25" fill="{pal["bg_alt"]}" stroke="{accent_col}" stroke-width="1.5" shape-rendering="crispEdges"/>'
                f'<rect x="{cx + 2}" y="{chip_y + 2}" width="3" height="21" fill="{accent_col}" shape-rendering="crispEdges"/>'
                f'<text x="{cx + chip_w / 2 + 1:.1f}" y="{chip_y + 16}" text-anchor="middle" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="10.5" fill="{pal["text"]}">{escape(item)}</text>'
            )
            cx += chip_w + 8
        y += 66

    parts.append(
        f'<text x="24" y="266" font-family="\'Silkscreen\', monospace" font-size="9.5" fill="{pal["muted"]}">INVENTORY SLOTS: 15/15 EQUIPPED  │  ENV: LINUX / NIRI</text>'
    )

    return wrap_season_panel(
        860,
        285,
        "summer",
        "02 // TECH_STACK.CFG",
        "[SUMMER]",
        "\n  ".join(parts),
        fonts_b64,
        "SUMMER // SOLSTICE  │  FIREFLIES",
        rows=25,
        aria_label="Tech Stack - Summer Section",
    )


def generate_projects_autumn_svg(fonts_b64: dict[str, str]) -> str:
    """Section 03: AUTUMN // FEATURED PROJECTS (860x305)."""
    pal = SEASON_PALETTES["autumn"]
    quests = [
        ("rsmendes.dev.br", "React • Three.js", "Interactive portfolio w/ ASCII art & 3D room"),
        ("YouTerm", "TS • React", "Open-source Linux YouTube Music terminal player"),
        ("fallen-lobo-driver", "Python • PyQt6", "Linux userspace HID driver, CLI & GUI"),
        ("SDL-2D-Game-Engine", "C++ • SDL", "Custom 2D game engine built from scratch"),
        ("Noctalia Plugins", "QML • Linux", "Quick Alarm & Wallpaper Brightness plugins"),
    ]

    parts: list[str] = []
    y = 62
    for idx, (name, tag, desc) in enumerate(quests, start=1):
        parts.append(
            f'<rect x="20" y="{y}" width="536" height="42" fill="{pal["bg_alt"]}" stroke="{pal["frame_dim"]}" stroke-width="1" shape-rendering="crispEdges"/>'
            f'<text x="30" y="{y + 16}" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="11" fill="{pal["accent"]}">0{idx}. {escape(name)}</text>'
            f'<rect x="388" y="{y + 4}" width="158" height="16" fill="{pal["bg"]}" stroke="{pal["frame"]}" stroke-width="1" shape-rendering="crispEdges"/>'
            f'<text x="467" y="{y + 15}" text-anchor="middle" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="9" fill="{pal["muted"]}">{escape(tag)}</text>'
            f'<text x="30" y="{y + 34}" font-family="\'Silkscreen\', monospace" font-size="10" fill="{pal["text"]}">{escape(desc)}</text>'
        )
        y += 47

    return wrap_season_panel(
        860,
        305,
        "autumn",
        "03 // QUEST_LOG.MD",
        "[AUTUMN]",
        "\n  ".join(parts),
        fonts_b64,
        "AUTUMN // DRIFT  │  CHIMNEY SMOKE",
        rows=27,
        aria_label="Featured Projects - Autumn Section",
    )


def generate_telemetry_winter_svg(
    fonts_b64: dict[str, str],
    telemetry: dict,
    weather: dict,
    today_iso: str,
) -> str:
    """Section 04: WINTER // TELEMETRY & CONNECT (860x275)."""
    pal = SEASON_PALETTES["winter"]
    stats = [
        ("PUBLIC REPOS", str(telemetry["public_repos"]), pal["frame"]),
        ("TOTAL STARS", str(telemetry["total_stars"]), pal["accent"]),
        ("FOLLOWERS", str(telemetry["followers"]), pal["accent2"]),
    ]

    parts: list[str] = []
    # 3 Stat counter pixel boxes
    for idx, (lbl, val, col) in enumerate(stats):
        bx = 20 + idx * 182
        parts.append(
            f'<rect x="{bx}" y="58" width="172" height="50" fill="{pal["bg_alt"]}" stroke="{col}" stroke-width="1.5" shape-rendering="crispEdges"/>'
            f'<text x="{bx + 86}" y="76" text-anchor="middle" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="9.5" fill="{pal["muted"]}">{escape(lbl)}</text>'
            f'<text x="{bx + 86}" y="99" text-anchor="middle" font-family="\'Press Start 2P\', monospace" font-size="15" fill="{col}">{escape(val)}</text>'
        )

    parts.append(
        f'<text x="22" y="129" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="10" fill="{pal["accent2"]}">▸ TOP LANGUAGES (NON-FORK REPOS)</text>'
    )

    # Top 5 languages with segmented 8-bit progress bar
    bar_x = 158
    segments = 16
    seg_w = 15
    seg_gap = 3
    for i, (lang, pct) in enumerate(telemetry["languages"][:5]):
        ry = 148 + i * 21
        lcol = LANGUAGE_COLORS.get(lang, pal["frame"])
        filled = max(1, round((pct / 100.0) * segments))
        parts.append(
            f'<text x="22" y="{ry}" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="10.5" fill="{pal["text"]}">{escape(lang)}</text>'
        )
        for s in range(segments):
            sx = bar_x + s * (seg_w + seg_gap)
            fill = lcol if s < filled else "#132236"
            parts.append(
                f'<rect x="{sx}" y="{ry - 9}" width="{seg_w}" height="10" fill="{fill}" shape-rendering="crispEdges"/>'
            )
        parts.append(
            f'<text x="{bar_x + segments * (seg_w + seg_gap) + 10}" y="{ry}" font-family="\'Silkscreen\', monospace" font-weight="700" font-size="10" fill="{pal["muted"]}">{pct:2d}%</text>'
        )

    status_line = f"SYNC: {today_iso}  │  PELOTAS-RS: {weather['temp_c']}°C {weather['label']}  │  BUILDING"
    if len(status_line) > 56:
        status_line = f"SYNC: {today_iso}  │  PELOTAS: {weather['temp_c']}°C  │  BUILDING"
    parts.append(
        f'<rect x="20" y="242" width="536" height="19" fill="{pal["bg_alt"]}" stroke="{pal["frame_dim"]}" stroke-width="1" shape-rendering="crispEdges"/>'
        f'<text x="30" y="255" font-family="\'Silkscreen\', monospace" font-size="9.5" fill="{pal["muted"]}">{escape(status_line)}</text>'
    )

    return wrap_season_panel(
        860,
        275,
        "winter",
        "04 // TELEMETRY.SYS",
        "[WINTER]",
        "\n  ".join(parts),
        fonts_b64,
        "WINTER // FROST  │  AURORA & SNOW",
        rows=24,
        aria_label="GitHub Telemetry - Winter Section",
    )


def generate_button_svg(
    width: int,
    height: int,
    label: str,
    season: str,
    fonts_b64: dict[str, str],
    aria_label: str,
) -> str:
    """Generate a lightweight clickable pixel-art button SVG."""
    pal = SEASON_PALETTES[season]
    font_css = build_font_css(fonts_b64, include_press=False, include_silk_reg=False, include_silk_bold=True)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(aria_label)}">
  <defs>
    <style>{font_css}</style>
  </defs>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" fill="{pal['bg']}" stroke="{pal['frame']}" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="4" y="4" width="{width - 8}" height="{height - 8}" fill="{pal['bg_alt']}" stroke="{pal['frame_dim']}" stroke-width="1" shape-rendering="crispEdges"/>
  <rect x="6" y="6" width="4" height="{height - 12}" fill="{pal['accent']}" shape-rendering="crispEdges"/>
  <text x="{width / 2 + 2:.1f}" y="{height / 2 + 4:.1f}" text-anchor="middle" font-family="'Silkscreen', monospace" font-weight="700" font-size="10.5" fill="{pal['text']}">{escape(label)}</text>
</svg>
"""


def generate_footer_svg(fonts_b64: dict[str, str]) -> str:
    """Generate 05_footer.svg (860x42) console status strip."""
    w, h = 860, 42
    font_css = build_font_css(fonts_b64, include_press=False, include_silk_reg=True, include_silk_bold=True)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="RDSM243 Console Footer">
  <defs>
    <style>{font_css}</style>
  </defs>
  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" fill="#080d16" stroke="#1e3a5f" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="6" y="6" width="{w - 12}" height="{h - 12}" fill="none" stroke="#38bdf8" stroke-width="1" shape-rendering="crispEdges"/>
  <text x="430" y="25" text-anchor="middle" font-family="'Silkscreen', monospace" font-weight="700" font-size="10" fill="#7dd3fc">RDSM243 // 4-SEASON ASCII PROFILE // GENERATED BY PYTHON + GITHUB ACTIONS</text>
</svg>
"""


def build_readme_markdown(telemetry: dict, live_season: str, weather: dict) -> str:
    """Assemble modular SVG layout and accessible plain-text fallback in README.md."""
    lang_summary = ", ".join(f"{name} ({pct}%)" for name, pct in telemetry["languages"][:5])
    return f"""<div align="center">
  <img src="assets/00_hero_seasons.svg" alt="RDSM243 - Rodrigo Mendes | 4-Season Coastal Lighthouse ASCII Hero" width="860" />
</div>

<div align="center">
  <img src="assets/01_about_spring.svg" alt="01 About Me - Spring Coastal Scene" width="860" />
</div>

<div align="center">
  <img src="assets/02_stack_summer.svg" alt="02 Tech Stack - Summer Coastal Scene" width="860" />
</div>

<div align="center">
  <img src="assets/03_projects_autumn.svg" alt="03 Featured Projects - Autumn Coastal Scene" width="860" />
</div>

<p align="center">
  <a href="https://rsmendes.dev.br"><img src="assets/btn_proj_portfolio.svg" alt="Open rsmendes.dev.br" /></a>
  <a href="https://github.com/RDSM243/YouTerm"><img src="assets/btn_proj_youterm.svg" alt="Open YouTerm repository" /></a>
  <a href="https://github.com/RDSM243/fallen-lobo-driver"><img src="assets/btn_proj_fallen_lobo.svg" alt="Open fallen-lobo-driver repository" /></a>
  <a href="https://github.com/RDSM243/SDL-2D-Game-Engine"><img src="assets/btn_proj_sdl.svg" alt="Open SDL-2D-Game-Engine repository" /></a>
  <a href="https://github.com/RDSM243/community-plugins"><img src="assets/btn_proj_noctalia.svg" alt="Open Noctalia Plugins repository" /></a>
</p>

<div align="center">
  <img src="assets/04_telemetry_winter.svg" alt="04 Telemetry and Connect - Winter Coastal Scene" width="860" />
</div>

<p align="center">
  <a href="https://rsmendes.dev.br"><img src="assets/btn_link_portfolio.svg" alt="Portfolio rsmendes.dev.br" /></a>
  <a href="https://www.linkedin.com/in/rsmendes-dev/"><img src="assets/btn_link_linkedin.svg" alt="LinkedIn" /></a>
  <a href="mailto:contato@rsmendes.dev.br"><img src="assets/btn_link_email.svg" alt="Email contato@rsmendes.dev.br" /></a>
  <a href="https://github.com/RDSM243?tab=repositories"><img src="assets/btn_link_github.svg" alt="All GitHub Repositories" /></a>
</p>

<div align="center">
  <img src="assets/05_footer.svg" alt="RDSM243 4-Season ASCII Profile Footer" width="860" />
</div>

<details>
<summary>Plain-text &amp; accessible version</summary>

### Rodrigo Mendes (`RDSM243`)
**Full Stack Software Developer • Linux & Game Dev Enthusiast**
Location: Pelotas, RS, Brazil (Live telemetry: {live_season.title()}, {weather['temp_c']}°C {weather['label']})

- Currently building public and internal web systems at **COINPEL** with **PHP, Laravel, PostgreSQL, JavaScript, and Docker**.
- Studying **Systems Analysis and Development** at **Unisinos** and **Computer Science** at **UFPel**.
- Focused on clean backend architecture, SQL performance, REST APIs, Linux/Wayland tooling, and hobbyist game development with **Godot** and **C++ / SDL / Raylib**.

#### Tech Stack
- **Backend & Data:** PHP, Laravel, PostgreSQL, Python, C++
- **Frontend & Web:** TypeScript, JavaScript, React, Tailwind CSS, Bootstrap
- **Linux & Game Dev:** Linux/Wayland, Docker, Git, Godot, SDL / Raylib

#### Featured Projects
- [rsmendes.dev.br](https://rsmendes.dev.br) — Interactive personal portfolio with ASCII ocean scenes and 3D room (`React`, `Three.js`)
- [YouTerm](https://github.com/RDSM243/YouTerm) — Open-source YouTube Music player for Linux with a terminal aesthetic (`TypeScript`, `React`)
- [fallen-lobo-driver](https://github.com/RDSM243/fallen-lobo-driver) — Linux userspace HID driver, CLI & PyQt6 GUI for Fallen Lobo Wireless (`Python`, `PyQt6`, `hidraw`)
- [SDL-2D-Game-Engine](https://github.com/RDSM243/SDL-2D-Game-Engine) — Custom 2D game engine built from scratch (`C++`, `SDL`)
- [Noctalia Plugins](https://github.com/RDSM243/community-plugins) — Community desktop shell plugins (`Quick Alarm`, `Wallpaper Brightness`)

#### Telemetry & Contact
- Public Repos: **{telemetry['public_repos']}** | Total Stars: **{telemetry['total_stars']}** | Followers: **{telemetry['followers']}**
- Top Languages: {lang_summary}
- Portfolio: https://rsmendes.dev.br | LinkedIn: https://www.linkedin.com/in/rsmendes-dev/ | Email: contato@rsmendes.dev.br

</details>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 8-bit 4-season SVG profile README.")
    parser.add_argument("--offline", action="store_true", help="Skip external API calls and use defaults.")
    parser.add_argument(
        "--season",
        choices=("spring", "summer", "autumn", "winter"),
        help="Override Pelotas-RS live season for testing.",
    )
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(TIMEZONE)
    live_season = args.season or get_southern_hemisphere_season(now)
    weather = fetch_weather(args.offline)
    telemetry = fetch_github_telemetry(args.offline)

    fonts_b64 = {
        "press": load_font_b64("press-start-2p.woff2"),
        "silk_reg": load_font_b64("silkscreen-regular.woff2"),
        "silk_bold": load_font_b64("silkscreen-bold.woff2"),
    }

    outputs: dict[str, str] = {
        "00_hero_seasons.svg": generate_hero_svg(fonts_b64, live_season, weather),
        "01_about_spring.svg": generate_about_spring_svg(fonts_b64),
        "02_stack_summer.svg": generate_stack_summer_svg(fonts_b64),
        "03_projects_autumn.svg": generate_projects_autumn_svg(fonts_b64),
        "04_telemetry_winter.svg": generate_telemetry_winter_svg(
            fonts_b64, telemetry, weather, now.strftime("%Y-%m-%d")
        ),
        "05_footer.svg": generate_footer_svg(fonts_b64),
        "btn_proj_portfolio.svg": generate_button_svg(166, 34, "▶ rsmendes.dev", "autumn", fonts_b64, "Portfolio"),
        "btn_proj_youterm.svg": generate_button_svg(166, 34, "▶ YouTerm", "autumn", fonts_b64, "YouTerm"),
        "btn_proj_fallen_lobo.svg": generate_button_svg(166, 34, "▶ fallen-lobo", "autumn", fonts_b64, "fallen-lobo-driver"),
        "btn_proj_sdl.svg": generate_button_svg(166, 34, "▶ SDL Engine", "autumn", fonts_b64, "SDL-2D-Game-Engine"),
        "btn_proj_noctalia.svg": generate_button_svg(166, 34, "▶ Noctalia", "autumn", fonts_b64, "Noctalia Plugins"),
        "btn_link_portfolio.svg": generate_button_svg(208, 36, "◆ PORTFOLIO", "winter", fonts_b64, "Portfolio"),
        "btn_link_linkedin.svg": generate_button_svg(208, 36, "◆ LINKEDIN", "winter", fonts_b64, "LinkedIn"),
        "btn_link_email.svg": generate_button_svg(208, 36, "◆ EMAIL", "winter", fonts_b64, "Email"),
        "btn_link_github.svg": generate_button_svg(208, 36, "◆ ALL REPOS", "winter", fonts_b64, "All GitHub Repos"),
    }

    for filename, content in outputs.items():
        (ASSETS_DIR / filename).write_text(content, encoding="utf-8")

    README_PATH.write_text(build_readme_markdown(telemetry, live_season, weather), encoding="utf-8")
    print(f"Generated {len(outputs)} SVGs and README.md (season={live_season}, offline={args.offline}).")


if __name__ == "__main__":
    main()
