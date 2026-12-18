#!/usr/bin/env python3
"""Render a fluid, seamless 4-season glowing ASCII shader hero as an animated WebP."""

from __future__ import annotations

import argparse
import math
import time
from pathlib import Path

import cairo
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT_DIR / "assets" / "hero_seasons.webp"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# Default square mosaic geometry (keeps ~864x368 aspect ratio)
SQUARE_GEOMETRIES = {
    6: (144, 61),  # 864 x 366
    7: (124, 53),  # 868 x 371
    8: (108, 46),  # 864 x 368
}
DEFAULT_SQUARE_CELL = 8

# Legacy ASCII canvas & grid geometry: 144 x 46 cells of 6 x 8 px = 864 x 368 px
COLS = 144
ROWS = 46
CELL_W = 6
CELL_H = 8
OUT_W = COLS * CELL_W  # 864
OUT_H = ROWS * CELL_H  # 368

# 2x supersampled Cairo lightfield
SS_W = COLS * 2  # 288
SS_H = ROWS * 2  # 92
HORIZON_Y = 58   # y=0..58 sky/land, y=58..92 optical water reflection

RAMP = " .·:;-~=+*ox#%@"
RAMP_LEN = len(RAMP)

BAYER_4X4 = (
    (0 / 16 - 0.5, 8 / 16 - 0.5, 2 / 16 - 0.5, 10 / 16 - 0.5),
    (12 / 16 - 0.5, 4 / 16 - 0.5, 14 / 16 - 0.5, 6 / 16 - 0.5),
    (3 / 16 - 0.5, 11 / 16 - 0.5, 1 / 16 - 0.5, 9 / 16 - 0.5),
    (15 / 16 - 0.5, 7 / 16 - 0.5, 13 / 16 - 0.5, 5 / 16 - 0.5),
)

# 4 anchor seasons at t = 0.00 (winter), 0.25 (spring), 0.50 (summer), 0.75 (autumn)
SEASON_THEMES = [
    {  # 0: Deep Winter
        "sky_top": (4, 8, 22),
        "sky_mid": (10, 22, 48),
        "sky_hor": (22, 46, 80),
        "ridge_far": (14, 28, 52),
        "ridge_near": (20, 40, 68),
        "cliff_top": (205, 232, 255),
        "cliff_body": (48, 68, 96),
        "grass": (175, 212, 242),
        "trunk": (128, 148, 178),
        "leaf_a": (185, 222, 250),
        "leaf_b": (135, 185, 230),
        "leaf_hi": (240, 250, 255),
        "tower_stripe": (56, 165, 238),
        "beam_col": (175, 226, 255),
        "glow_hor": (60, 138, 218),
        "roof": (225, 242, 255),
        "leaf_scale": 0.0,
    },
    {  # 1: Blooming Spring
        "sky_top": (6, 16, 28),
        "sky_mid": (16, 46, 58),
        "sky_hor": (62, 52, 74),
        "ridge_far": (20, 48, 52),
        "ridge_near": (26, 66, 58),
        "cliff_top": (78, 212, 132),
        "cliff_body": (34, 68, 58),
        "grass": (102, 232, 144),
        "trunk": (142, 102, 74),
        "leaf_a": (64, 218, 126),
        "leaf_b": (255, 118, 192),
        "leaf_hi": (255, 214, 238),
        "tower_stripe": (242, 114, 176),
        "beam_col": (252, 230, 172),
        "glow_hor": (222, 132, 164),
        "roof": (94, 114, 134),
        "leaf_scale": 0.96,
    },
    {  # 2: Luminous Summer
        "sky_top": (6, 12, 30),
        "sky_mid": (22, 38, 70),
        "sky_hor": (96, 52, 30),
        "ridge_far": (28, 36, 58),
        "ridge_near": (36, 46, 56),
        "cliff_top": (126, 178, 78),
        "cliff_body": (64, 58, 52),
        "grass": (168, 216, 92),
        "trunk": (136, 90, 58),
        "leaf_a": (66, 206, 86),
        "leaf_b": (178, 232, 68),
        "leaf_hi": (255, 238, 126),
        "tower_stripe": (246, 128, 52),
        "beam_col": (255, 224, 126),
        "glow_hor": (242, 152, 58),
        "roof": (126, 64, 38),
        "leaf_scale": 1.04,
    },
    {  # 3: Fiery Autumn
        "sky_top": (10, 6, 18),
        "sky_mid": (36, 16, 30),
        "sky_hor": (84, 34, 24),
        "ridge_far": (38, 18, 28),
        "ridge_near": (48, 26, 24),
        "cliff_top": (176, 108, 58),
        "cliff_body": (66, 42, 34),
        "grass": (222, 134, 66),
        "trunk": (122, 76, 52),
        "leaf_a": (255, 118, 32),
        "leaf_b": (242, 52, 48),
        "leaf_hi": (255, 214, 64),
        "tower_stripe": (228, 72, 58),
        "beam_col": (255, 192, 110),
        "glow_hor": (212, 96, 44),
        "roof": (88, 46, 36),
        "leaf_scale": 0.86,
    },
]


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], u: float) -> tuple[float, float, float]:
    return (
        lerp(c1[0], c2[0], u) / 255.0,
        lerp(c1[1], c2[1], u) / 255.0,
        lerp(c1[2], c2[2], u) / 255.0,
    )


def sample_theme(t: float) -> dict:
    """Smoothly interpolate seasonal theme across t in [0, 1)."""
    pos = (t % 1.0) * 4.0
    i0 = int(math.floor(pos)) % 4
    i1 = (i0 + 1) % 4
    # Smooth ease so each season lingers slightly near its center and dissolves smoothly
    frac = smoothstep(pos - math.floor(pos))
    a, b = SEASON_THEMES[i0], SEASON_THEMES[i1]
    out: dict = {}
    for k, v in a.items():
        if isinstance(v, tuple):
            out[k] = lerp_rgb(v, b[k], frac)
        else:
            out[k] = lerp(v, b[k], frac)

    # Periodic seasonal weights in [0, 1]
    out["w_winter"] = max(0.0, math.cos(2.0 * math.pi * (t - 0.00))) ** 1.6
    out["w_spring"] = max(0.0, math.cos(2.0 * math.pi * (t - 0.25))) ** 1.6
    out["w_summer"] = max(0.0, math.cos(2.0 * math.pi * (t - 0.50))) ** 1.6
    out["w_autumn"] = max(0.0, math.cos(2.0 * math.pi * (t - 0.75))) ** 1.6
    return out


def hash_u(idx: int, seed: int) -> float:
    n = (idx * 374761393 + seed * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / float(0x1000000)


def bluff_y(x: float) -> float:
    """Organic coastal terrain profile in SS coordinates (horizon at HORIZON_Y=58)."""
    if x < 24:
        return HORIZON_Y + 4.0
    if x < 126:
        # Left coastal bluff supporting the fractal tree
        u = (x - 75.0) / 50.0
        bump = max(0.0, 1.0 - u * u)
        return HORIZON_Y - 7.5 * (bump ** 1.15) - 0.9 * math.sin(x * 0.22)
    if x < 156:
        # Calm central cove
        return HORIZON_Y + 2.5
    # Rising right headland for cottage and lighthouse
    u = min(1.0, (x - 156.0) / 96.0)
    s = u * u * (3.0 - 2.0 * u)
    return HORIZON_Y - 10.5 * s - 0.8 * math.sin(x * 0.19)


def build_glyph_atlas() -> list[Image.Image]:
    """Pre-render crisp 6x8 alpha masks for every character in the ASCII ramp."""
    font = ImageFont.truetype(FONT_PATH, 9)
    masks: list[Image.Image] = []
    for ch in RAMP:
        img = Image.new("L", (CELL_W, CELL_H), 0)
        if ch != " ":
            draw = ImageDraw.Draw(img)
            draw.text((0, -1), ch, font=font, fill=255)
        masks.append(img)
    return masks


def draw_tree(ctx: cairo.Context, t: float, theme: dict) -> None:
    """Draw 5-level recursive wind-swept coastal tree with blooming/shedding foliage."""
    two_pi = 2.0 * math.pi
    base_x = 76.0
    base_y = bluff_y(base_x) + 1.2
    leaf_scale = theme["leaf_scale"]
    foliage_points: list[tuple[float, float, float, int]] = []

    def branch(x: float, y: float, angle: float, length: float, width: float, depth: int, seed: int) -> None:
        sway = (0.016 + 0.011 * depth) * math.sin(two_pi * t + depth * 0.65 + seed * 0.3)
        ang = angle + sway
        nx = x + math.cos(ang) * length
        ny = y + math.sin(ang) * length

        # Trunk/branch stroke
        tr, tg, tb = theme["trunk"]
        ctx.set_source_rgb(tr, tg, tb)
        ctx.set_line_width(width)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(x, y)
        mx = (x + nx) * 0.5 + math.cos(ang + 1.57) * length * 0.07
        my = (y + ny) * 0.5 + math.sin(ang + 1.57) * length * 0.07
        ctx.curve_to(mx, my, mx, my, nx, ny)
        ctx.stroke()

        # Subtle snow rim on upper side of branches during winter
        if theme["w_winter"] > 0.05 and depth <= 3:
            sr, sg, sb = theme["cliff_top"]
            ctx.set_source_rgba(sr, sg, sb, theme["w_winter"] * 0.65)
            ctx.set_line_width(max(0.7, width * 0.45))
            ctx.move_to(x, y - 0.6)
            ctx.line_to(nx, ny - 0.6)
            ctx.stroke()

        if depth >= 3:
            foliage_points.append((nx, ny, (6.8 - depth * 0.6), seed))

        if depth >= 5:
            return

        # Wind-swept asymmetric fork (leaning gently rightward across the cove)
        spread = 0.45 - depth * 0.025
        bias = 0.07
        branch(nx, ny, ang - spread * 0.85 + bias, length * 0.77, max(0.85, width * 0.70), depth + 1, seed * 2 + 1)
        branch(nx, ny, ang + spread * 1.05 + bias, length * 0.73, max(0.85, width * 0.70), depth + 1, seed * 2 + 2)
        if depth <= 2 and (seed % 2 == 0):
            branch(nx, ny, ang + 0.08, length * 0.68, max(0.85, width * 0.65), depth + 1, seed * 2 + 3)

    branch(base_x, base_y, -math.pi / 2 + 0.14, 15.0, 3.5, 0, 1)

    # Render soft volumetric leaf/blossom clusters over outer twigs
    if leaf_scale > 0.02:
        for fx, fy, base_r, seed in foliage_points:
            r = base_r * leaf_scale * (0.90 + 0.28 * hash_u(seed, 19))
            if r < 0.7:
                continue
            pick = hash_u(seed, 37)
            if pick < 0.44:
                col = theme["leaf_a"]
            elif pick < 0.80:
                col = theme["leaf_b"]
            else:
                col = theme["leaf_hi"]
            alpha = min(0.95, 0.56 + 0.40 * leaf_scale)
            pat = cairo.RadialGradient(fx - r * 0.2, fy - r * 0.25, 0.4, fx, fy, r)
            pat.add_color_stop_rgba(0.0, col[0], col[1], col[2], alpha)
            pat.add_color_stop_rgba(0.62, col[0] * 0.90, col[1] * 0.90, col[2] * 0.90, alpha * 0.78)
            pat.add_color_stop_rgba(1.0, col[0] * 0.5, col[1] * 0.5, col[2] * 0.5, 0.0)
            ctx.set_source(pat)
            ctx.arc(fx, fy, r, 0.0, two_pi)
            ctx.fill()


def draw_cottage_and_lighthouse(ctx: cairo.Context, t: float, theme: dict) -> tuple[float, float]:
    """Draw stone cottage & coastal lighthouse with sweeping Fresnel beam."""
    two_pi = 2.0 * math.pi

    # 1. Cozy Stone Cottage on mid headland
    cx = 186.0
    cy = bluff_y(cx) + 1.0
    cw, ch = 17.0, 9.0
    ctx.set_source_rgb(0.32, 0.26, 0.25)
    ctx.rectangle(cx - cw / 2, cy - ch, cw, ch)
    ctx.fill()

    # Pitched roof
    rr, rg, rb = theme["roof"]
    ctx.set_source_rgb(rr, rg, rb)
    ctx.move_to(cx - cw / 2 - 2.2, cy - ch + 0.5)
    ctx.line_to(cx, cy - ch - 5.2)
    ctx.line_to(cx + cw / 2 + 2.2, cy - ch + 0.5)
    ctx.close_path()
    ctx.fill()

    # Chimney + curling periodic smoke (autumn/winter)
    chim_x = cx + 4.5
    chim_y = cy - ch - 4.2
    ctx.set_source_rgb(0.36, 0.30, 0.30)
    ctx.rectangle(chim_x - 1.2, chim_y - 2.0, 2.4, 4.0)
    ctx.fill()

    smoke_w = min(1.0, theme["w_winter"] + theme["w_autumn"] * 0.9)
    if smoke_w > 0.04:
        for i in range(6):
            u = ((i / 6.0) + t) % 1.0
            sx = chim_x + u * 8.0 + math.sin(two_pi * (t + u * 2.0)) * 1.4
            sy = chim_y - 2.5 - u * 11.0
            sr = 1.1 + u * 2.1
            sa = smoke_w * (1.0 - u) * 0.42
            ctx.set_source_rgba(0.75, 0.80, 0.88, sa)
            ctx.arc(sx, sy, sr, 0.0, two_pi)
            ctx.fill()

    # Warm glowing cottage window + light spill
    wx, wy = cx - 2.0, cy - 4.5
    spill = cairo.RadialGradient(wx, wy, 0.5, wx, wy, 11.0)
    spill.add_color_stop_rgba(0.0, 1.0, 0.82, 0.32, 0.72)
    spill.add_color_stop_rgba(1.0, 1.0, 0.55, 0.15, 0.0)
    ctx.set_source(spill)
    ctx.arc(wx, wy, 11.0, 0.0, two_pi)
    ctx.fill()

    ctx.set_source_rgb(1.0, 0.90, 0.45)
    ctx.rectangle(wx - 2.1, wy - 1.8, 4.2, 3.6)
    ctx.fill()

    # Summer shoreline campfire beside cottage
    if theme["w_summer"] > 0.05:
        fx = cx - 15.0
        fy = bluff_y(fx) + 0.5
        fa = theme["w_summer"] * (0.75 + 0.25 * math.sin(two_pi * 3.0 * t))
        fg = cairo.RadialGradient(fx, fy - 1.0, 0.4, fx, fy - 1.0, 9.0)
        fg.add_color_stop_rgba(0.0, 1.0, 0.78, 0.25, fa)
        fg.add_color_stop_rgba(1.0, 1.0, 0.35, 0.08, 0.0)
        ctx.set_source(fg)
        ctx.arc(fx, fy - 1.0, 9.0, 0.0, two_pi)
        ctx.fill()

    # 2. Slender Coastal Lighthouse on right headland
    lx = 232.0
    ly_base = bluff_y(lx) + 1.0
    lh_h = 27.0
    ly_top = ly_base - lh_h

    # Alternating horizontal bands along tapered shaft
    bands = 6
    band_h = lh_h / bands
    sr, sg, sb = theme["tower_stripe"]
    for b in range(bands):
        y0 = ly_base - (b + 1) * band_h
        y1 = ly_base - b * band_h
        w0 = lerp(4.8, 2.5, (b + 1) / bands)
        w1 = lerp(4.8, 2.5, b / bands)
        if b % 2 == 0:
            ctx.set_source_rgb(0.92, 0.95, 0.98)
        else:
            ctx.set_source_rgb(sr, sg, sb)
        ctx.move_to(lx - w1, y1)
        ctx.line_to(lx + w1, y1)
        ctx.line_to(lx + w0, y0)
        ctx.line_to(lx - w0, y0)
        ctx.close_path()
        ctx.fill()

    # Gallery platform & lantern room
    ctx.set_source_rgb(0.85, 0.90, 0.96)
    ctx.rectangle(lx - 4.0, ly_top - 1.2, 8.0, 1.4)
    ctx.fill()

    lan_y = ly_top - 3.4
    # Conical lighthouse cap
    ctx.set_source_rgb(sr, sg, sb)
    ctx.move_to(lx - 3.4, ly_top - 5.2)
    ctx.line_to(lx + 3.4, ly_top - 5.2)
    ctx.line_to(lx, ly_top - 8.4)
    ctx.close_path()
    ctx.fill()

    # Sweeping volumetric Fresnel light beam (smooth periodic sweep)
    sweep_ang = math.pi + 0.12 + 0.15 * math.sin(two_pi * t)
    beam_len = 215.0
    spread = 0.105
    bx1 = lx + math.cos(sweep_ang - spread) * beam_len
    by1 = lan_y + math.sin(sweep_ang - spread) * beam_len
    bx2 = lx + math.cos(sweep_ang + spread) * beam_len
    by2 = lan_y + math.sin(sweep_ang + spread) * beam_len

    br, bg, bb = theme["beam_col"]
    beam_grad = cairo.LinearGradient(lx, lan_y, lx + math.cos(sweep_ang) * beam_len, lan_y + math.sin(sweep_ang) * beam_len)
    beam_grad.add_color_stop_rgba(0.0, 1.0, 0.98, 0.85, 0.44)
    beam_grad.add_color_stop_rgba(0.35, br, bg, bb, 0.17)
    beam_grad.add_color_stop_rgba(1.0, br, bg, bb, 0.0)
    ctx.set_source(beam_grad)
    ctx.move_to(lx, lan_y)
    ctx.line_to(bx1, by1)
    ctx.line_to(bx2, by2)
    ctx.close_path()
    ctx.fill()

    # Lantern halo + glowing core
    lan_halo = cairo.RadialGradient(lx, lan_y, 0.6, lx, lan_y, 18.0)
    lan_halo.add_color_stop_rgba(0.0, 1.0, 0.98, 0.82, 0.95)
    lan_halo.add_color_stop_rgba(0.35, br, bg, bb, 0.42)
    lan_halo.add_color_stop_rgba(1.0, br, bg, bb, 0.0)
    ctx.set_source(lan_halo)
    ctx.arc(lx, lan_y, 18.0, 0.0, two_pi)
    ctx.fill()

    ctx.set_source_rgb(1.0, 1.0, 0.92)
    ctx.rectangle(lx - 2.3, ly_top - 5.2, 4.6, 4.0)
    ctx.fill()

    return lx, lan_y


def draw_particles(ctx: cairo.Context, t: float, theme: dict) -> None:
    """Render seamless periodic 3-depth seasonal particles (snow, petals, fireflies, leaves)."""
    two_pi = 2.0 * math.pi

    # Snowflakes (Winter)
    if theme["w_winter"] > 0.03:
        w = theme["w_winter"]
        for i in range(95):
            x0 = hash_u(i, 101) * SS_W
            y0 = hash_u(i, 102) * HORIZON_Y
            vy = 1 + int(hash_u(i, 103) * 2)
            vx = -1 if i % 3 else 0
            x = (x0 + vx * SS_W * 0.25 * t + math.sin(two_pi * t + i) * 3.0) % SS_W
            y = (y0 + vy * HORIZON_Y * t) % HORIZON_Y
            r = 0.65 + 0.85 * hash_u(i, 104)
            ctx.set_source_rgba(0.88, 0.96, 1.0, w * (0.45 + 0.5 * hash_u(i, 105)))
            ctx.arc(x, y, r, 0.0, two_pi)
            ctx.fill()

    # Floating sakura/ipe petals & golden pollen (Spring)
    if theme["w_spring"] > 0.03:
        w = theme["w_spring"]
        for i in range(85):
            x0 = hash_u(i, 201) * SS_W
            y0 = hash_u(i, 202) * HORIZON_Y
            x = (x0 + 36.0 * t + math.sin(two_pi * t + i * 0.7) * 5.0) % SS_W
            y = (y0 + HORIZON_Y * t + math.cos(two_pi * 2.0 * t + i) * 2.0) % HORIZON_Y
            r = 0.75 + 0.75 * hash_u(i, 203)
            if i % 3 == 0:
                ctx.set_source_rgba(1.0, 0.85, 0.52, w * 0.78)
            else:
                ctx.set_source_rgba(1.0, 0.62, 0.82, w * 0.85)
            ctx.arc(x, y, r, 0.0, two_pi)
            ctx.fill()

    # Pulsing golden fireflies (Summer)
    if theme["w_summer"] > 0.03:
        w = theme["w_summer"]
        for i in range(90):
            x0 = hash_u(i, 301) * SS_W
            y0 = 14.0 + hash_u(i, 302) * (HORIZON_Y - 14.0)
            x = (x0 + math.sin(two_pi * t + i * 1.1) * 8.0) % SS_W
            y = max(4.0, min(HORIZON_Y - 1.5, y0 + math.cos(two_pi * 2.0 * t + i * 0.9) * 4.5))
            pulse = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(two_pi * 2.0 * t + i * 1.7))
            alpha = w * pulse
            r = 1.6 + 1.2 * hash_u(i, 303)
            fg = cairo.RadialGradient(x, y, 0.2, x, y, r * 2.2)
            fg.add_color_stop_rgba(0.0, 1.0, 0.98, 0.65, alpha)
            fg.add_color_stop_rgba(1.0, 1.0, 0.72, 0.15, 0.0)
            ctx.set_source(fg)
            ctx.arc(x, y, r * 2.2, 0.0, two_pi)
            ctx.fill()

    # Swirling crimson & amber autumn leaves (Autumn)
    if theme["w_autumn"] > 0.03:
        w = theme["w_autumn"]
        for i in range(90):
            x0 = hash_u(i, 401) * SS_W
            y0 = hash_u(i, 402) * HORIZON_Y
            x = (x0 - 65.0 * t + math.sin(two_pi * t + i * 0.6) * 6.0) % SS_W
            y = (y0 + HORIZON_Y * t + math.sin(two_pi * 2.0 * t + i) * 3.0) % HORIZON_Y
            r = 0.85 + 0.8 * hash_u(i, 403)
            col = (1.0, 0.45, 0.16) if i % 2 == 0 else ((0.96, 0.24, 0.22) if i % 3 == 0 else (1.0, 0.80, 0.22))
            ctx.set_source_rgba(col[0], col[1], col[2], w * 0.86)
            ctx.arc(x, y, r, 0.0, two_pi)
            ctx.fill()


def render_cairo_scene(t: float) -> Image.Image:
    """Render supersampled 288x92 RGB lightfield including optical water reflection."""
    two_pi = 2.0 * math.pi
    theme = sample_theme(t)

    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, SS_W, SS_H)
    ctx = cairo.Context(surf)

    # 1. Multi-stop sky gradient
    sky_grad = cairo.LinearGradient(0.0, 0.0, 0.0, HORIZON_Y)
    sky_grad.add_color_stop_rgb(0.0, *theme["sky_top"])
    sky_grad.add_color_stop_rgb(0.55, *theme["sky_mid"])
    sky_grad.add_color_stop_rgb(1.0, *theme["sky_hor"])
    ctx.set_source(sky_grad)
    ctx.rectangle(0, 0, SS_W, HORIZON_Y + 2)
    ctx.fill()

    # Soft horizon sun/moon atmospheric glow
    gx = SS_W * 0.46
    gy = HORIZON_Y - 4.0
    hr, hg, hb = theme["glow_hor"]
    hor_glow = cairo.RadialGradient(gx, gy, 2.0, gx, gy, 115.0)
    hor_glow.add_color_stop_rgba(0.0, hr, hg, hb, 0.42)
    hor_glow.add_color_stop_rgba(0.55, hr, hg, hb, 0.16)
    hor_glow.add_color_stop_rgba(1.0, hr, hg, hb, 0.0)
    ctx.set_source(hor_glow)
    ctx.rectangle(0, 0, SS_W, HORIZON_Y)
    ctx.fill()

    # 2. Twinkling stars (strongest in Winter & Autumn twilight)
    star_vis = min(1.0, theme["w_winter"] * 0.95 + theme["w_autumn"] * 0.65 + theme["w_summer"] * 0.45 + theme["w_spring"] * 0.35)
    for i in range(65):
        sx = hash_u(i, 11) * SS_W
        sy = hash_u(i, 12) * (HORIZON_Y * 0.68)
        twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(two_pi * 2.0 * t + i * 1.3))
        ctx.set_source_rgba(0.92, 0.96, 1.0, star_vis * twinkle * 0.82)
        ctx.arc(sx, sy, 0.55 + 0.45 * hash_u(i, 13), 0.0, two_pi)
        ctx.fill()

    # 3. Seasonal sky phenomena
    # Winter: Aurora curtains + Crescent Moon
    if theme["w_winter"] > 0.03:
        w = theme["w_winter"]
        for band in range(2):
            base_y = 14.0 + band * 7.0
            for k in range(36):
                x = (k / 35.0) * SS_W
                y = base_y + math.sin(x * 0.045 + two_pi * t + band) * 5.0
                h = 11.0 + 4.5 * math.cos(x * 0.07 - two_pi * t)
                ag = cairo.LinearGradient(x, y - h, x, y + h * 0.4)
                if band == 0:
                    ag.add_color_stop_rgba(0.0, 0.25, 0.92, 0.85, 0.0)
                    ag.add_color_stop_rgba(0.55, 0.22, 0.86, 0.98, w * 0.36)
                    ag.add_color_stop_rgba(1.0, 0.42, 0.45, 0.98, 0.0)
                else:
                    ag.add_color_stop_rgba(0.0, 0.62, 0.38, 0.98, 0.0)
                    ag.add_color_stop_rgba(0.55, 0.45, 0.62, 1.0, w * 0.28)
                    ag.add_color_stop_rgba(1.0, 0.20, 0.82, 0.92, 0.0)
                ctx.set_source(ag)
                ctx.rectangle(x - 6.0, y - h, 14.0, h * 1.4)
                ctx.fill()

        # Crescent Moon top-left-center
        mx, my = 36.0, 13.0
        mg = cairo.RadialGradient(mx, my, 1.0, mx, my, 16.0)
        mg.add_color_stop_rgba(0.0, 0.92, 0.97, 1.0, w * 0.72)
        mg.add_color_stop_rgba(1.0, 0.45, 0.72, 1.0, 0.0)
        ctx.set_source(mg)
        ctx.arc(mx, my, 16.0, 0.0, two_pi)
        ctx.fill()
        ctx.set_source_rgba(0.95, 0.98, 1.0, w * 0.95)
        ctx.arc(mx, my, 4.2, 0.0, two_pi)
        ctx.fill()
        ctx.set_source_rgb(*theme["sky_top"])
        ctx.arc(mx + 1.8, my - 0.9, 3.6, 0.0, two_pi)
        ctx.fill()

    # Spring: 4 Diagonal Volumetric Dawn God-Rays
    if theme["w_spring"] > 0.03:
        w = theme["w_spring"]
        for r_idx in range(4):
            rx = 52.0 + r_idx * 42.0 + math.sin(two_pi * t + r_idx) * 6.0
            rg = cairo.LinearGradient(rx + 25.0, 0.0, rx - 30.0, HORIZON_Y)
            rg.add_color_stop_rgba(0.0, 1.0, 0.92, 0.76, w * 0.26)
            rg.add_color_stop_rgba(0.7, 0.56, 0.96, 0.82, w * 0.14)
            rg.add_color_stop_rgba(1.0, 0.56, 0.96, 0.82, 0.0)
            ctx.set_source(rg)
            ctx.move_to(rx + 18.0, 0.0)
            ctx.line_to(rx + 36.0, 0.0)
            ctx.line_to(rx - 14.0, HORIZON_Y)
            ctx.line_to(rx - 40.0, HORIZON_Y)
            ctx.close_path()
            ctx.fill()

    # 4. Two Distant Misty Coastal Mountain Ridges
    for layer_idx, (col_key, base_h, freq, phase) in enumerate(
        [("ridge_far", 46.0, 0.032, 0.4), ("ridge_near", 51.0, 0.048, 2.1)]
    ):
        ctx.set_source_rgb(*theme[col_key])
        ctx.move_to(0.0, HORIZON_Y + 2)
        for x in range(0, SS_W + 4, 4):
            y = base_h - 6.5 * math.sin(x * freq + phase) - 3.2 * math.cos(x * freq * 2.1)
            ctx.line_to(float(x), y)
        ctx.line_to(float(SS_W), HORIZON_Y + 2)
        ctx.close_path()
        ctx.fill()

    # 5. Foreground Organic Rocky Cliff & Headland
    ctx.set_source_rgb(*theme["cliff_body"])
    ctx.move_to(0.0, HORIZON_Y + 4)
    for x in range(0, SS_W + 2, 2):
        ctx.line_to(float(x), bluff_y(float(x)))
    ctx.line_to(float(SS_W), HORIZON_Y + 4)
    ctx.close_path()
    ctx.fill()

    # Lit top rim along bluff (snow / moss / sunlit heather)
    ctx.set_source_rgb(*theme["cliff_top"])
    ctx.set_line_width(2.0)
    ctx.move_to(0.0, bluff_y(0.0))
    for x in range(2, SS_W + 2, 2):
        ctx.line_to(float(x), bluff_y(float(x)))
    ctx.stroke()

    # Delicate swaying grass blades along bluff crest
    gr, gg, gb = theme["grass"]
    ctx.set_source_rgb(gr, gg, gb)
    ctx.set_line_width(0.85)
    for i in range(28):
        gx = 28.0 + hash_u(i, 501) * 88.0 if i < 16 else 164.0 + hash_u(i, 502) * 105.0
        gy = bluff_y(gx)
        sway = math.sin(two_pi * t + gx * 0.15) * 1.4
        bh = 2.6 + 2.2 * hash_u(i, 503)
        ctx.move_to(gx, gy + 0.5)
        ctx.line_to(gx + sway, gy - bh)
        ctx.stroke()

    # 6. Hero Subjects: Fractal Tree, Cottage & Coastal Lighthouse
    draw_tree(ctx, t, theme)
    lx, lan_y = draw_cottage_and_lighthouse(ctx, t, theme)

    # 7. Seasonal Particles
    draw_particles(ctx, t, theme)

    surf.flush()
    full_img = Image.frombuffer("RGB", (SS_W, SS_H), surf.get_data(), "raw", "BGRX").copy()

    # 8. True Optical Mirrored & Rippled Water Reflection (y = HORIZON_Y..SS_H)
    top_band = full_img.crop((0, 0, SS_W, HORIZON_Y))
    flipped = ImageOps.flip(top_band)

    water_h = SS_H - HORIZON_Y  # 34 rows
    water_img = Image.new("RGB", (SS_W, water_h))
    src_px = flipped.load()
    dst_px = water_img.load()

    for wy in range(water_h):
        depth = wy / max(1.0, water_h - 1.0)
        # Compress reflection slightly & wobble vertically with foreground wave steepness
        sy = min(HORIZON_Y - 1, int((wy * 1.18) + math.sin(wy * 0.55 - two_pi * 2.0 * t) * (0.4 + depth * 1.1)))
        x_shift = math.sin(wy * 0.72 + two_pi * 2.0 * t) * (0.6 + depth * 2.8) + math.cos(wy * 1.35 - two_pi * t) * 0.8
        # Fresnel darkening + subtle cool water tint
        atten = 0.78 - 0.36 * depth
        shimmer = 1.0 + 0.20 * math.sin(wy * 0.9 - two_pi * 3.0 * t)
        for wx in range(SS_W):
            sx = int((wx + x_shift) % SS_W)
            r, g, b = src_px[sx, sy]
            # Extra sparkle column under lighthouse lantern
            dist_lh = abs(wx - lx)
            if dist_lh < (2.5 + depth * 4.5) and math.sin(wy * 1.4 + two_pi * 3.0 * t + wx * 0.4) > 0.35:
                r = min(255, int(r * atten + 115 * (1.0 - depth * 0.45)))
                g = min(255, int(g * atten + 108 * (1.0 - depth * 0.45)))
                b = min(255, int(b * atten + 78 * (1.0 - depth * 0.45)))
            else:
                r = min(255, int(r * atten * shimmer))
                g = min(255, int(g * atten * shimmer + 6))
                b = min(255, int(b * atten * shimmer + 14))
            dst_px[wx, wy] = (r, g, b)

    full_img.paste(water_img, (0, HORIZON_Y))
    return full_img


def lightfield_to_glowing_ascii(lightfield: Image.Image, atlas: list[Image.Image]) -> Image.Image:
    """Convert 288x92 lightfield into 864x368 glowing ASCII frame with 2-pass Gaussian Bloom."""
    small = lightfield.resize((COLS, ROWS), Image.Resampling.BILINEAR)
    px = small.load()

    ascii_img = Image.new("RGB", (OUT_W, OUT_H), (4, 7, 13))

    for row in range(ROWS):
        bayer_row = BAYER_4X4[row & 3]
        cy = row * CELL_H
        for col in range(COLS):
            r, g, b = px[col, row]
            lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
            dithered = max(0.0, min(1.0, lum + bayer_row[col & 3] * (1.15 / RAMP_LEN)))
            idx = int(dithered * (RAMP_LEN - 1) + 0.35)
            if idx <= 0:
                continue

            # Boost color vibrancy to compensate for sub-pixel character mask coverage
            gain = 1.42 if lum > 0.25 else 1.25
            cr = min(255, int(r * gain + 8))
            cg = min(255, int(g * gain + 8))
            cb = min(255, int(b * gain + 10))
            ascii_img.paste((cr, cg, cb), (col * CELL_W, cy, col * CELL_W + CELL_W, cy + CELL_H), atlas[idx])

    # 2-pass additive Gaussian Bloom (xinh.ascii luminous CRT/shader feel)
    highlights = ascii_img.point(lambda p: max(0, int((p - 58) * 1.25)))
    bloom_tight = highlights.filter(ImageFilter.GaussianBlur(radius=2.6))
    bloom_wide = highlights.filter(ImageFilter.GaussianBlur(radius=8.5))
    bloom_wide = bloom_wide.point(lambda p: int(p * 0.55))

    out = ImageChops.add(ascii_img, bloom_tight)
    out = ImageChops.add(out, bloom_wide)
    return out


def build_square_tile_grid_mask(
    cols: int,
    rows: int,
    cell_size: int,
    half_extent: float = 0.89,
    corner_radius: float = 0.28,
    edge_feather: float = 0.18,
    min_alpha: float = 0.16,
) -> Image.Image:
    """Build an 8x supersampled SDF rounded-square tile mask tiled across the grid."""
    sub = 8
    tile = Image.new("L", (cell_size, cell_size), 0)
    t_px = tile.load()
    inner = half_extent - corner_radius

    for py in range(cell_size):
        for px in range(cell_size):
            acc = 0.0
            for sy in range(sub):
                v = ((py + (sy + 0.5) / sub) / cell_size) * 2.0 - 1.0
                qy = max(abs(v) - inner, 0.0)
                for sx in range(sub):
                    u = ((px + (sx + 0.5) / sub) / cell_size) * 2.0 - 1.0
                    qx = max(abs(u) - inner, 0.0)
                    d = math.hypot(qx, qy) - corner_radius
                    alpha = max(min_alpha, min(1.0, 0.5 - d / edge_feather))
                    acc += alpha
            t_px[px, py] = int(round((acc / (sub * sub)) * 255.0))

    grid_mask = Image.new("L", (cols * cell_size, rows * cell_size), 0)
    for r in range(rows):
        y = r * cell_size
        for c in range(cols):
            grid_mask.paste(tile, (c * cell_size, y))
    return grid_mask


def lightfield_to_square_mosaic(
    lightfield: Image.Image,
    grid_mask: Image.Image,
    mortar_bg: Image.Image,
    cols: int,
    rows: int,
    cell_size: int,
) -> Image.Image:
    """Convert 288x92 lightfield into a glowing rounded-square pixel-mosaic frame."""
    small = lightfield.resize((cols, rows), Image.Resampling.BILINEAR)
    px = small.load()

    quant_step = 8.0
    for row in range(rows):
        bayer_row = BAYER_4X4[row & 3]
        for col in range(cols):
            r, g, b = px[col, row]
            lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
            dither = bayer_row[col & 3] * quant_step
            qr = max(0, min(255, int(round((r + dither) / quant_step) * quant_step)))
            qg = max(0, min(255, int(round((g + dither) / quant_step) * quant_step)))
            qb = max(0, min(255, int(round((b + dither) / quant_step) * quant_step)))

            gain = 1.08 if lum > 0.25 else 1.04
            cr = min(255, int(qr * gain + 4))
            cg = min(255, int(qg * gain + 5))
            cb = min(255, int(qb * gain + 6))
            px[col, row] = (cr, cg, cb)

    upscaled = small.resize((cols * cell_size, rows * cell_size), Image.Resampling.NEAREST)
    tile_img = Image.composite(upscaled, mortar_bg, grid_mask)

    highlights = tile_img.point(lambda p: max(0, int((p - 72) * 1.05)))
    bloom_tight = highlights.filter(ImageFilter.GaussianBlur(radius=2.0))
    bloom_wide = highlights.filter(ImageFilter.GaussianBlur(radius=7.0)).point(lambda p: int(p * 0.38))

    out = ImageChops.add(tile_img, bloom_tight)
    out = ImageChops.add(out, bloom_wide)
    return out


def encode_webp(frames: list[Image.Image], out_path: Path, duration_ms: int, quality: int) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        out_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        quality=quality,
        method=4,
        minimize_size=True,
    )
    return out_path.stat().st_size


def main() -> None:
    parser = argparse.ArgumentParser(description="Render fluid 4-season glowing WebP hero.")
    parser.add_argument("--style", choices=("squares", "ascii"), default="squares", help="Tile rendering style.")
    parser.add_argument("--cell-size", type=int, choices=tuple(SQUARE_GEOMETRIES.keys()), default=DEFAULT_SQUARE_CELL, help="Square cell size in pixels (for --style squares).")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output animated WebP path.")
    parser.add_argument("--frames", type=int, default=96, help="Total animation frames (default 96 @ 12fps = 8s).")
    parser.add_argument("--fps", type=int, default=12, help="Frames per second (default 12).")
    parser.add_argument("--quality", type=int, default=72, help="Initial WebP quality (auto-tuned if > 3.6 MB).")
    parser.add_argument("--save-keyframes", type=Path, help="Optional directory to save 4 seasonal PNG keyframes.")
    args = parser.parse_args()

    t0 = time.perf_counter()
    if args.style == "ascii":
        atlas = build_glyph_atlas()
        out_w, out_h = OUT_W, OUT_H
    else:
        cols, rows = SQUARE_GEOMETRIES[args.cell_size]
        out_w, out_h = cols * args.cell_size, rows * args.cell_size
        grid_mask = build_square_tile_grid_mask(cols, rows, args.cell_size)
        mortar_bg = Image.new("RGB", (out_w, out_h), (2, 4, 8))

    frames: list[Image.Image] = []

    key_indices = {
        0: "winter",
        args.frames // 4: "spring",
        args.frames // 2: "summer",
        (3 * args.frames) // 4: "autumn",
    }
    if args.save_keyframes:
        args.save_keyframes.mkdir(parents=True, exist_ok=True)

    for idx in range(args.frames):
        t = idx / float(args.frames)
        lf = render_cairo_scene(t)
        if args.style == "ascii":
            frame = lightfield_to_glowing_ascii(lf, atlas)
        else:
            frame = lightfield_to_square_mosaic(lf, grid_mask, mortar_bg, cols, rows, args.cell_size)
        frames.append(frame)
        if args.save_keyframes and idx in key_indices:
            frame.save(args.save_keyframes / f"{key_indices[idx]}.png")

    duration_ms = max(20, round(1000 / args.fps))
    quality = args.quality
    size_bytes = encode_webp(frames, args.out, duration_ms, quality)

    # Ensure GitHub-friendly < 3.6 MB file size
    while size_bytes > 3_600_000 and quality > 46:
        quality = max(46, quality - 4)
        size_bytes = encode_webp(frames, args.out, duration_ms, quality)

    elapsed = time.perf_counter() - t0
    print(
        f"Rendered {len(frames)} frames ({out_w}x{out_h} @ {args.fps}fps, style={args.style}) to {args.out} "
        f"({size_bytes / (1024 * 1024):.2f} MB, q={quality}) in {elapsed:.1f}s."
    )


if __name__ == "__main__":
    main()
