#!/usr/bin/env python3
"""Procedural Frutiger Aero wallpaper generator for Fruitiger OS.

Generates five original wallpapers in multiple resolutions using numpy, PIL
and SVG overlays rendered with rsvg-convert. All assets are original.
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "wallpapers")
_FONT_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "OpenSans-Bold.ttf")
FONT_BOLD = _FONT_LOCAL if os.path.exists(_FONT_LOCAL) else "/usr/share/fonts/TTF/OpenSans-Bold.ttf"


# ----------------------------------------------------------------------------
# basic helpers
# ----------------------------------------------------------------------------
def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def vgrad(w, h, stops):
    """Vertical gradient. stops = [(pos, '#hex'), ...]."""
    ys = np.linspace(0, 1, h, dtype=np.float32)
    arr = np.zeros((h, 3), dtype=np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i][0], hexc(stops[i][1])
        p1, c1 = stops[i + 1][0], hexc(stops[i + 1][1])
        m = (ys >= p0) & (ys <= p1)
        t = np.clip((ys[m] - p0) / max(p1 - p0, 1e-6), 0, 1)[:, None]
        arr[m] = c0 * (1 - t) + c1 * t
    arr[: int(stops[0][0] * h)] = hexc(stops[0][1])
    arr[int(stops[-1][0] * h):] = hexc(stops[-1][1])
    return np.repeat(arr[:, None, :], w, axis=1).astype(np.float32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(w, h, seed, octaves=5, base_w=6, base_h=4, persistence=0.55, lacunarity=2.0):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    cw, ch = base_w, base_h
    for _ in range(octaves):
        grid = rng.random((ch, cw)).astype(np.float32)
        im = Image.fromarray((grid * 65535).astype(np.uint16)).resize((w, h), Image.BICUBIC)
        layer = np.asarray(im, dtype=np.float32) / 65535.0
        out += layer * amp
        total += amp
        amp *= persistence
        cw = max(2, int(cw * lacunarity))
        ch = max(2, int(ch * lacunarity))
    out /= total
    out = (out - out.min()) / (out.max() - out.min() + 1e-9)
    return out



def blur_mask(mask, radius):
    """Blur float mask (0..1) using PIL 8-bit L mode."""
    if radius <= 0.2:
        return mask
    im = Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), "L")
    im = im.filter(ImageFilter.GaussianBlur(float(radius)))
    return np.asarray(im, dtype=np.float32) / 255.0

def radial(w, h, cx, cy, radius):
    """Normalized radial distance (aspect corrected in pixels)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
    return d


def add_glow(arr, cx, cy, radius, color, strength=1.0, power=2.0):
    h, w, _ = arr.shape
    d = radial(w, h, cx, cy, radius)
    g = np.exp(-(d ** power) * 2.2) * strength
    c = hexc(color) if isinstance(color, str) else np.asarray(color, dtype=np.float32)
    arr += g[..., None] * c[None, None, :] * 0.01
    return arr


def screen_blend(base, layer):
    """base, layer float arrays 0..1 (H,W,3) -> screen."""
    return 1.0 - (1.0 - base) * (1.0 - layer)


def clip01(a):
    return np.clip(a, 0, 1)


def to_img(arr):
    return Image.fromarray((clip01(arr) * 255 + 0.5).astype(np.uint8), "RGB")


def from_img(im):
    return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def blend_rgba(base_arr, rgba_img, opacity=1.0):
    """Alpha-composite RGBA PIL image over float RGB array (H,W,3 0..1)."""
    ov = np.asarray(rgba_img.convert("RGBA"), dtype=np.float32) / 255.0
    a = ov[..., 3:4] * opacity
    return base_arr * (1 - a) + ov[..., :3] * a


def render_svg_to_rgba(svg, w, h):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
        name = f.name
    try:
        png = name + ".png"
        subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), name, "-o", png], check=True)
        return Image.open(png).convert("RGBA")
    finally:
        for p in (name, name + ".png"):
            if os.path.exists(p):
                os.unlink(p)


def add_vignette(arr, strength=0.18):
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2
    ny = (yy / h - 0.5) * 2
    d = np.sqrt(nx * nx + ny * ny) / 1.414
    v = 1.0 - strength * smoothstep(0.45, 1.0, d)
    return arr * v[..., None]


def add_grain(arr, amount=0.012, seed=1):
    rng = np.random.default_rng(seed)
    h, w, _ = arr.shape
    n = rng.normal(0, amount, (h, w, 1)).astype(np.float32)
    return arr + n


def save_image(arr, name, out_dir, quality=94):
    os.makedirs(out_dir, exist_ok=True)
    im = to_img(arr)
    path = os.path.join(out_dir, name)
    im.save(path, quality=quality, subsampling=0, optimize=True)
    return path


# ----------------------------------------------------------------------------
# clouds
# ----------------------------------------------------------------------------
def wispy_clouds(w, h, seed, y0=0.0, y1=0.6, coverage=0.52, sharp=0.18, opacity=0.85):
    """Return float alpha mask of wispy clouds (h,w)."""
    n1 = fbm(w, h, seed, octaves=5, base_w=4, base_h=3, persistence=0.55)
    n2 = fbm(w, h, seed + 7, octaves=4, base_w=7, base_h=5, persistence=0.5)
    n = n1 * 0.72 + n2 * 0.28
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    envelope = smoothstep(y0 - 0.1, y0 + 0.15, yy) * (1 - smoothstep(y1 - 0.18, y1 + 0.12, yy))
    mask = smoothstep(coverage, coverage + sharp, n * (0.55 + 0.55 * envelope)) * envelope
    return blur_mask(mask, w * 0.002)


def cumulus_cloud(w, h, cx, cy, cw, ch, seed, sun_x, sun_y):
    """Fluffy cumulus cluster as RGBA image layer. Returns RGB+alpha float arrays."""
    rng = np.random.default_rng(seed)
    # work in local bbox with padding
    pad = int(max(cw, ch) * 0.6)
    x0 = max(0, int(cx - cw * 0.65 - pad))
    y0 = max(0, int(cy - ch * 0.9 - pad))
    x1 = min(w, int(cx + cw * 0.65 + pad))
    y1 = min(h, int(cy + ch * 0.75 + pad))
    if x1 <= x0 or y1 <= y0:
        return None
    bw, bh = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    px = xx + x0
    py = yy + y0

    # build density from cluster of soft lobes along a base line
    density = np.zeros((bh, bw), dtype=np.float32)
    n_lobes = rng.integers(10, 16)
    for i in range(n_lobes):
        t = rng.random()
        lx = cx + (t - 0.5) * cw * 0.95 + rng.normal(0, cw * 0.03)
        # taller toward the center
        height_factor = math.sin(math.pi * (0.15 + 0.7 * (1 - abs(t - 0.5) * 1.6)))
        height_factor = max(0.25, height_factor)
        ly = cy - ch * 0.15 * height_factor + rng.normal(0, ch * 0.10)
        rx = cw * rng.uniform(0.10, 0.22)
        ry = ch * rng.uniform(0.16, 0.36) * height_factor
        d = ((px - lx) / rx) ** 2 + ((py - ly) / ry) ** 2
        density = np.maximum(density, np.exp(-d * 1.5))
    # a flatter base lobe
    base_d = ((px - cx) / (cw * 0.48)) ** 2 + ((py - (cy + ch * 0.16)) / (ch * 0.16)) ** 2
    density = np.maximum(density, np.exp(-base_d * 1.4) * 0.9)

    # noise erosion / cauliflower detail
    n = fbm(bw, bh, seed + 3, octaves=5, base_w=10, base_h=8, persistence=0.58)
    shape = density * (0.62 + 0.62 * n)
    alpha = smoothstep(0.30, 0.62, shape)
    # soften edges
    alpha = blur_mask(alpha, max(1.5, cw * 0.012))

    # shading: vertical gradient inside cloud, bright top toward sun, blue shadow bottom
    yy_n = (py - (cy - ch * 0.55)) / (ch * 1.15)  # 0 top .. 1 bottom
    sun_dir = (sun_x - px) / (w * 0.5)
    light = 0.62 + 0.38 * (1 - clip01(yy_n + 0.10 * sun_dir + 0.08 * (n - 0.5)))
    light = blur_mask(clip01(light), cw * 0.02)
    # shadow color & light color
    shadow = np.array([0.62, 0.78, 0.94], dtype=np.float32)
    mid = np.array([0.86, 0.94, 0.995], dtype=np.float32)
    bright = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    t = light[..., None]
    col = np.where(t < 0.72, shadow + (mid - shadow) * ((t - 0.35) / 0.37), mid + (bright - mid) * ((t - 0.72) / 0.28))
    col = clip01(col)
    # inner bright rim near sun-side top
    rim = smoothstep(0.55, 1.0, light) * 0.25
    col = col + rim[..., None]
    return x0, y0, x1, y1, col, alpha


def composite_cumulus(arr, cx, cy, cw, ch, seed, sun_x, sun_y, opacity=1.0):
    h, w, _ = arr.shape
    res = cumulus_cloud(w, h, cx, cy, cw, ch, seed, sun_x, sun_y)
    if res is None:
        return arr
    x0, y0, x1, y1, col, alpha = res
    a = alpha[..., None] * opacity
    arr[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * (1 - a) + col * a
    return arr


# ----------------------------------------------------------------------------
# sun, rays, flare, bokeh
# ----------------------------------------------------------------------------
def add_sun(arr, cx, cy, radius, core="#ffffff", halo="#c8f4ff", strength=1.0):
    h, w, _ = arr.shape
    d = radial(w, h, cx, cy, radius)
    # layered glow
    g1 = np.exp(-d * 5.0) * 0.65
    g2 = np.exp(-d * 1.7) * 0.26
    g3 = np.exp(-d * 0.55) * 0.09
    c_core = hexc(core) / 255.0
    c_halo = hexc(halo) / 255.0
    glow = (g1[..., None] * c_core[None, None, :] + (g2[..., None] + g3[..., None]) * c_halo[None, None, :]) * strength
    arr[:] = 1.0 - (1.0 - clip01(arr)) * (1.0 - clip01(glow))
    return arr


def add_rays(arr, cx, cy, n=9, length_frac=1.15, seed=3, strength=0.18, color="#e8fdff", spread=0.55):
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = xx - cx
    dy = yy - cy
    ang = np.arctan2(dy, dx)
    dist = np.sqrt(dx * dx + dy * dy) / (max(w, h) * length_frac)
    out = np.zeros((h, w), dtype=np.float32)
    base_a = rng.uniform(0, 2 * math.pi)
    for i in range(n):
        a0 = base_a + rng.uniform(-spread, spread) + (i - n / 2) * 0.08
        width = rng.uniform(0.012, 0.045)
        wgt = rng.uniform(0.35, 1.0)
        da = np.abs(np.arctan2(np.sin(ang - a0), np.cos(ang - a0)))
        ray = np.exp(-(da / width) ** 2) * wgt
        out += ray
    out *= np.exp(-dist * 1.4) * smoothstep(0.02, 0.12, dist)
    c = hexc(color) / 255.0
    layer = clip01(out[..., None] * c[None, None, :] * strength)
    arr[:] = screen_blend(clip01(arr), layer)
    return arr


def add_bokeh(arr, circles, seed=0, blend="screen"):
    """circles: list of (x_frac, y_frac, r_frac_of_w, color_hex, opacity, softness)."""
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed)
    layer = np.zeros((h, w, 3), dtype=np.float32)
    for (xf, yf, rf, color, op, soft) in circles:
        cx, cy, r = xf * w, yf * h, rf * w
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
        disk = smoothstep(1.0, 1.0 - soft, d) * smoothstep(0.0, 0.10, 1 - d) * 0.65 + smoothstep(1.0, 0.86, d) * (d < 1.0) * 0.25
        c = hexc(color) / 255.0
        layer += disk[..., None] * c[None, None, :] * op
    layer = clip01(layer)
    if blend == "screen":
        arr[:] = screen_blend(clip01(arr), layer)
    else:
        arr[:] = 1 - (1 - clip01(arr)) * (1 - layer)
    return arr


def add_lens_flare(arr, sun_x, sun_y, seed=5, intensity=0.5):
    """Small ghost circles along line from sun through center."""
    h, w, _ = arr.shape
    cx, cy = w / 2, h / 2
    dx, dy = cx - sun_x, cy - sun_y
    rng = np.random.default_rng(seed)
    ghosts = [(0.35, 0.025, "#9ff5ff", 0.20), (0.62, 0.045, "#b8ffd9", 0.16),
              (1.05, 0.02, "#ffffff", 0.12), (1.35, 0.07, "#8fe0ff", 0.12),
              (1.75, 0.03, "#d6c8ff", 0.10)]
    for t, r, col, op in ghosts:
        gx = sun_x + dx * t
        gy = sun_y + dy * t
        R = r * w
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt((xx - gx) ** 2 + (yy - gy) ** 2) / R
        ring = np.exp(-((d - 0.86) / 0.11) ** 2) * 0.8 + np.exp(-(d / 0.8) ** 4) * 0.25
        ring *= op * intensity
        c = hexc(col) / 255.0
        arr[:] = screen_blend(clip01(arr), clip01(ring[..., None] * c[None, None, :]))
    return arr


# ----------------------------------------------------------------------------
# glass spheres / droplets (numpy optical-ish rendering)
# ----------------------------------------------------------------------------
def draw_glass_sphere(arr, cx, cy, r, tint="#9fefff", strength=1.0, shadow=True,
                      opacity=1.0, refraction=0.46, highlight_scale=1.0, glow=True):
    """Refracting glass bubble drawn onto float array arr (H,W,3)."""
    h, w, _ = arr.shape
    R = int(r * 1.45) + 8
    x0, x1 = max(0, int(cx - R)), min(w, int(cx + R))
    y0, y1 = max(0, int(cy - R)), min(h, int(cy + R))
    if x1 <= x0 or y1 <= y0:
        return arr
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx - cx) / r
    dy = (yy - cy) / r
    r2 = dx * dx + dy * dy
    mask = r2 <= 1.0
    dist = np.sqrt(r2)

    # outer glow / drop shadow
    if shadow:
        sy = cy + r * 0.95
        sd = np.sqrt(((xx - cx) / (r * 0.95)) ** 2 + ((yy - sy - r * 0.22) / (r * 0.17)) ** 2)
        sh = np.exp(-(sd ** 2) * 2.0) * 0.38 * (yy > cy + r * 0.6)
        arr[y0:y1, x0:x1] *= (1 - sh[..., None])

    if glow:
        halo = np.exp(-((dist - 1.0) / 0.16) ** 2) * (dist > 0.92) * 0.35
        tc = hexc(tint) / 255.0
        arr[y0:y1, x0:x1] = screen_blend(arr[y0:y1, x0:x1], clip01(halo[..., None] * tc[None, None, :] * strength))

    # refracted background inside sphere
    # zoom: sample compressed region around center, shifted upward to fake lens
    sx = cx + dx * (r * refraction)
    sy_src = cy + dy * (r * refraction) + r * 0.06
    sxi = np.clip(sx, 0, w - 1.001)
    syi = np.clip(sy_src, 0, h - 1.001)
    ix = sxi.astype(np.int32)
    iy = syi.astype(np.int32)
    fx = (sxi - ix)[..., None]
    fy = (syi - iy)[..., None]
    c00 = arr[iy, ix]
    c10 = arr[iy, ix + 1]
    c01 = arr[iy + 1, ix]
    c11 = arr[iy + 1, ix + 1]
    refr = (c00 * (1 - fx) + c10 * fx) * (1 - fy) + (c01 * (1 - fx) + c11 * fx) * fy

    # slight color tint & brightening in the glass
    tc = hexc(tint) / 255.0
    refr = refr * (1.05 + 0.10 * (1 - r2[..., None])) + tc[None, None, :] * 0.055
    # inner edge darkening (total internal reflection rim) at top-right
    edge = smoothstep(0.62, 1.0, dist)
    rim_light = np.clip((-dx * 0.45 + dy * 0.55), 0, 1)
    refr *= (1 - edge[..., None] * (0.30 * (1 - rim_light[..., None]) + 0.05))
    # bright rim crescent on bottom-right
    rim = (edge ** 3) * np.clip((dx * 0.55 + dy * 0.65), 0, 1) * 0.85
    refr += rim[..., None] * (0.8 * tc + 0.2) * 0.75

    # combine inside sphere with antialias
    aa = clip01((1.0 - dist) * r / 1.6)
    inside = refr
    # specular highlights
    # big soft crescent top-left
    hx, hy = -0.38, -0.42
    el = ((dx - hx) / 0.36) ** 2 + ((dy - hy) / 0.21) ** 2
    spec1 = np.exp(-(el * 1.5)) * 0.78 * highlight_scale
    # curved arc highlight top-left
    arc = np.exp(-(((dist - 0.78) / 0.06) ** 2)) * smoothstep(-0.1, 0.5, (-dx * 0.7 - dy * 0.7)) * 0.55 * highlight_scale
    # small bottom bounce light dot
    bx, by = 0.30, 0.42
    el2 = ((dx - bx) / 0.16) ** 2 + ((dy - by) / 0.10) ** 2
    spec2 = np.exp(-(el2 * 2.0)) * 0.42 * highlight_scale
    # tiny sparkle
    el3 = ((dx + 0.30) / 0.055) ** 2 + ((dy + 0.58) / 0.055) ** 2
    spec3 = np.exp(-(el3 * 2.5)) * 0.65 * highlight_scale
    hl = clip01(spec1 + arc + spec2 + spec3)
    inside = inside + (1 - inside) * hl[..., None]
    # inner soft glow tint
    inside = clip01(inside)

    a = (aa * opacity)[..., None]
    arr[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * (1 - a) + inside * a
    return arr


def draw_droplet(arr, cx, cy, rx, ry, angle_deg=0.0, shadow=True, highlight=True, opacity=1.0):
    """Water droplet lens effect (elliptical)."""
    h, w, _ = arr.shape
    pad = int(max(rx, ry) * 1.9) + 6
    x0, x1 = max(0, int(cx - pad)), min(w, int(cx + pad))
    y0, y1 = max(0, int(cy - pad)), min(h, int(cy + pad))
    if x1 <= x0 or y1 <= y0:
        return arr
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    lx = ((xx - cx) * ca + (yy - cy) * sa) / rx
    ly = (-(xx - cx) * sa + (yy - cy) * ca) / ry
    r2 = lx * lx + ly * ly
    dist = np.sqrt(r2)
    inside = dist < 1.0

    # drop shadow below-right
    if shadow:
        sdx = lx - 0.12
        sdy = ly - 0.35
        sd = np.sqrt(sdx * sdx + sdy * sdy)
        sh = np.exp(-((sd - 0.95) / 0.22) ** 2) * (sd > 0.78) * 0.36
        arr[y0:y1, x0:x1] *= (1 - sh[..., None])

    # refracted bg: flip/zoom inside droplet like real water drop (inverted, brightened)
    sx = cx + (lx * rx * 0.78 - lx * rx * 0.30 * (1 - r2).clip(0, 1)) * ca - (ly * ry * 0.78) * sa
    sy = cy + (lx * rx * 0.78) * sa + (ly * ry * 0.78) * ca + ry * 0.10
    # simpler: sample zoomed near center, shifted up
    sx = cx + lx * rx * 0.55
    sy = cy + ly * ry * 0.55 + ry * 0.18
    sxi = np.clip(sx, 0, w - 1.001)
    syi = np.clip(sy, 0, h - 1.001)
    ix, iy = sxi.astype(np.int32), syi.astype(np.int32)
    fx, fy = (sxi - ix)[..., None], (syi - iy)[..., None]
    refr = (arr[iy, ix] * (1 - fx) + arr[iy, ix + 1] * fx) * (1 - fy) + \
           (arr[iy + 1, ix] * (1 - fx) + arr[iy + 1, ix + 1] * fx) * fy
    refr = refr * 1.12 + 0.04

    # dark edge + bright rim at bottom (light exiting)
    edge = smoothstep(0.55, 1.0, dist)
    dark = (1 - smoothstep(-0.8, 0.2, ly)) * 0.55 + 0.12  # darker at top
    refr *= (1 - edge[..., None] * dark[..., None])
    # bottom-right caustic bright rim
    caustic = (edge ** 4) * smoothstep(0.0, 0.9, ly + lx * 0.35) * 0.85
    refr += caustic[..., None] * 0.9

    if highlight:
        # specular highlight top-left
        hx, hy = -0.34, -0.40
        el = ((lx - hx) / 0.28) ** 2 + ((ly - hy) / 0.20) ** 2
        spec = np.exp(-el * 2.2) * 0.95
        refr += spec[..., None] * (1 - refr)
        # tiny secondary
        el2 = ((lx + 0.05) / 0.10) ** 2 + ((ly + 0.55) / 0.07) ** 2
        refr += (np.exp(-el2 * 2.5) * 0.6)[..., None] * (1 - refr)

    aa = clip01((1.0 - dist) * min(rx, ry) / 1.5)
    a = (aa * opacity)[..., None]
    arr[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * (1 - a) + clip01(refr) * a
    return arr


def add_leaf_shape(arr, pts, color_a="#0c6b35", color_b="#8de04c", opacity=1.0, blur=0.0,
                   vein=True, width=None):
    """Draw a leaf as SVG path polygon defined by list of (x,y) points; arr float RGB."""
    h, w, _ = arr.shape
    # pts define closed smooth path via quadratic midpoint technique
    def smooth_path(points):
        n = len(points)
        d = f"M {points[0][0]:.1f} {points[0][1]:.1f} "
        for i in range(n):
            p0 = points[i]
            p1 = points[(i + 1) % n]
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            d += f"Q {p0[0]:.1f} {p0[1]:.1f} {mx:.1f} {my:.1f} "
        d += "Z"
        return d
    path = smooth_path(pts)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    minx = min(p[0] for p in pts)
    maxx = max(p[0] for p in pts)
    miny = min(p[1] for p in pts)
    maxy = max(p[1] for p in pts)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">
      <defs>
        <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="{color_b}"/>
          <stop offset="0.55" stop-color="{color_b}" stop-opacity="0.95"/>
          <stop offset="1" stop-color="{color_a}"/>
        </linearGradient>
        <filter id="bl" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="{blur}"/></filter>
      </defs>
      <g filter="url(#bl)" opacity="{opacity}">
        <path d="{path}" fill="url(#lg)"/>
        <path d="{path}" fill="none" stroke="#eaffd0" stroke-opacity="0.35" stroke-width="{max(1.0, (maxx-minx)*0.006) if width is None else width}"/>
        {"" if not vein else f'<path d="M {pts[0][0]:.1f} {pts[0][1]:.1f} L {pts[len(pts)//2][0]:.1f} {pts[len(pts)//2][1]:.1f}" stroke="#eaffd6" stroke-opacity="0.5" stroke-width="{max(1.0, (maxx-minx)*0.005)}" stroke-linecap="round" fill="none"/>'}
      </g>
    </svg>'''
    im = render_svg_to_rgba(svg, w, h)
    return blend_rgba(arr, im)


def grass_blades(arr, base_y_fn, n=120, seed=2, color_a="#0b5c30", color_b="#9bea55",
                 height_range=(0.05, 0.16), x_range=(0, 1), width_px=None, fine=True, sway=0.25):
    """Draw grass blades as SVG paths along a base line function y(x_px)."""
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed)
    paths_front, paths_back = [], []
    for i in range(n):
        xf = rng.uniform(*x_range)
        bx = xf * w
        by = base_y_fn(bx)
        bh = rng.uniform(*height_range) * h
        bend = rng.normal(0, sway) * bh
        bw = (width_px or max(1.6, w * 0.0022)) * rng.uniform(0.6, 1.4)
        tip_x = bx + bend
        tip_y = by - bh
        mid_x = bx + bend * 0.35
        mid_y = by - bh * 0.55
        d = f"M {bx - bw:.1f} {by:.1f} Q {mid_x - bw*0.5:.1f} {mid_y:.1f} {tip_x:.1f} {tip_y:.1f} Q {mid_x + bw*0.8:.1f} {mid_y:.1f} {bx + bw:.1f} {by:.1f} Z"
        (paths_back if rng.random() < 0.45 else paths_front).append((d, rng.uniform(0.75, 1.0)))

    def mk(paths, c1, c2, op):
        if not paths:
            return ""
        body = "".join(f'<path d="{d}" fill="url(#gg)" opacity="{o*op:.2f}"/>' for d, o in paths)
        return f'''<defs><linearGradient id="gg" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="{c2}"/><stop offset="1" stop-color="{c1}"/></linearGradient></defs>{body}'''
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">
      {mk(paths_back, color_a, color_b, 0.85)}
      {mk(paths_front, color_a, color_b, 1.0)}
    </svg>'''
    im = render_svg_to_rgba(svg, w, h)
    return blend_rgba(arr, im)


def hill_layer(arr, y_base_fn, color_top, color_bottom, seed=1, texture=True, rim_light=0.35,
               rim_color="#f2ffd8", noise_amp=0.0, depth_fade=None):
    """Filled hill silhouette with vertical gradient, top rim light and subtle texture."""
    h, w, _ = arr.shape
    xs = np.arange(w, dtype=np.float32)
    ys = y_base_fn(xs).astype(np.float32)
    if noise_amp > 0:
        n = fbm(w, 1, seed, octaves=4, base_w=8, base_h=1)[0]
        ys = ys + (n - 0.5) * noise_amp * h
    yy = np.arange(h, dtype=np.float32)[:, None]
    d = yy - ys[None, :]
    mask = clip01(d / 1.5 + 0.5)  # 1 below line
    # gradient inside hill based on depth relative to max depth
    maxd = max(1.0, float((h - ys.min())))
    t = clip01(d / maxd)
    ctop = hexc(color_top) / 255.0
    cbot = hexc(color_bottom) / 255.0
    col = ctop[None, None, :] * (1 - t[..., None]) + cbot[None, None, :] * t[..., None]
    if texture:
        n1 = fbm(w, h, seed + 11, octaves=4, base_w=40, base_h=22, persistence=0.6)
        n2 = fbm(w, h, seed + 12, octaves=3, base_w=150, base_h=80, persistence=0.5)
        col = col * (0.86 + 0.20 * n1[..., None] + 0.12 * (n2[..., None] - 0.5))
        # sunlit patches
        patches = smoothstep(0.52, 0.78, n1) * smoothstep(0.2, 0.75, t)
        col += patches[..., None] * np.array([0.10, 0.13, 0.02], dtype=np.float32)
    # rim light along top edge
    if rim_light > 0:
        rim = np.exp(-((d / (h * 0.008)) ** 2)) * (d > -2)
        rc = hexc(rim_color) / 255.0
        col = col + rim[..., None] * rc[None, None, :] * rim_light
    col = clip01(col)
    a = mask[..., None]
    arr[:] = arr * (1 - a) + col * a
    return arr


# ----------------------------------------------------------------------------
# common scene elements
# ----------------------------------------------------------------------------
def make_sky(w, h, stops, sun=None, wisps=True, seed=0, wisp_opacity=0.8):
    arr = vgrad(w, h, stops) / 255.0
    if wisps:
        wm = wispy_clouds(w, h, seed + 20, y0=0.0, y1=0.55, coverage=0.50, sharp=0.16, opacity=0.8)
        arr = screen_blend(clip01(arr), clip01(wm[..., None] * 0.55 * wisp_opacity))
    if sun:
        sx, sy, sr = sun
        add_sun(arr, sx * w, sy * h, sr * w)
    return arr


def finish(arr, name, out_dir, seed=1, vignette=0.16, grain=0.010):
    arr = add_vignette(clip01(arr), vignette)
    arr = add_grain(clip01(arr), grain, seed)
    arr = np.clip(arr, 0, 1)
    return save_image(arr, name, out_dir)


# ----------------------------------------------------------------------------
# Wallpaper 1: Daylight Aero
# ----------------------------------------------------------------------------
def wp_daylight_aero(w, h, out_dir):
    S = w / 1920.0
    sunx, suny = 0.79 * w, 0.15 * h
    arr = make_sky(w, h, [(0.0, "#0a56b8"), (0.28, "#1e86e0"), (0.58, "#5cc4f4"), (0.80, "#b8eeff"), (1.0, "#e8fcff")],
                   sun=(0.79, 0.15, 0.34), seed=11)
    add_rays(arr, sunx, suny, n=11, strength=0.20, seed=4, length_frac=1.1)

    # distant cumulus
    composite_cumulus(arr, 0.22 * w, 0.50 * h, 0.42 * w, 0.20 * h, 101, sunx, suny, 0.92)
    composite_cumulus(arr, 0.62 * w, 0.56 * h, 0.34 * w, 0.16 * h, 102, sunx, suny, 0.90)
    composite_cumulus(arr, 0.92 * w, 0.42 * h, 0.30 * w, 0.17 * h, 103, sunx, suny, 0.88)
    composite_cumulus(arr, 0.44 * w, 0.33 * h, 0.20 * w, 0.10 * h, 104, sunx, suny, 0.72)
    composite_cumulus(arr, 0.08 * w, 0.30 * h, 0.22 * w, 0.11 * h, 105, sunx, suny, 0.78)

    add_lens_flare(arr, sunx, suny, seed=7, intensity=0.5)

    # far hazy hills
    def far_hill(xs):
        t = xs / w
        return h * (0.745 + 0.020 * np.sin(t * 6.5 + 0.4) + 0.012 * np.sin(t * 15.0 + 1.2))
    hill_layer(arr, far_hill, "#67c9a5", "#3a9bd0", seed=31, texture=False, rim_light=0.30,
               rim_color="#e8ffe8")
    # light haze between layers
    yy = np.arange(h, dtype=np.float32)[:, None]
    haze = np.exp(-((yy - 0.745 * h) / (h * 0.03)) ** 2) * 0.20
    arr = screen_blend(clip01(arr), clip01(haze[..., None] * np.array([0.85, 0.97, 1.0])[None, None, :]))

    # mid green hill
    def mid_hill(xs):
        t = xs / w
        return h * (0.775 - 0.035 * np.sin(t * 4.0 - 0.7) + 0.012 * np.sin(t * 10.0 + 0.3))
    hill_layer(arr, mid_hill, "#8fe050", "#1e8f4e", seed=32, texture=True, rim_light=0.45,
               rim_color="#f4ffd0", noise_amp=0.006)

    # foreground lush hill
    def fg_hill(xs):
        t = xs / w
        return h * (0.84 + 0.05 * np.cos(t * 3.3 + 0.4) - 0.025 * t + 0.010 * np.sin(t * 9 + 2))
    hill_layer(arr, fg_hill, "#63c93f", "#0d5e35", seed=33, texture=True, rim_light=0.40,
               rim_color="#f0ffc8", noise_amp=0.008)

    # grass blades on foreground hill ridge
    grass_blades(arr, lambda bx: 0.84 * h + 0.05 * h * math.cos((bx / w) * 3.3 + 0.4) - 0.025 * h * (bx / w)
                 + 0.010 * h * math.sin((bx / w) * 9 + 2) + 2,
                 n=int(170), seed=21, color_a="#0a5a32", color_b="#b4f25c",
                 height_range=(0.035, 0.085), width_px=max(1.5, 2.2 * S), fine=True, sway=0.35)

    # bokeh foreground circles
    add_bokeh(arr, [(0.08, 0.72, 0.035, "#ffffff", 0.10, 0.5), (0.16, 0.80, 0.028, "#d6ffb0", 0.10, 0.5),
                    (0.90, 0.74, 0.045, "#ffffff", 0.09, 0.5), (0.71, 0.86, 0.025, "#c8f7ff", 0.10, 0.5),
                    (0.32, 0.90, 0.030, "#f4ffd0", 0.08, 0.5), (0.56, 0.93, 0.020, "#ffffff", 0.09, 0.5)], seed=3)

    # floating glass spheres
    draw_glass_sphere(arr, 0.735 * w, 0.49 * h, 0.085 * w, tint="#a9f4ff", strength=1.0)
    draw_glass_sphere(arr, 0.565 * w, 0.34 * h, 0.036 * w, tint="#c6fbff", strength=0.9)
    draw_glass_sphere(arr, 0.86 * w, 0.67 * h, 0.048 * w, tint="#b6ffd9", strength=0.9)
    draw_glass_sphere(arr, 0.63 * w, 0.72 * h, 0.024 * w, tint="#e6ffff", strength=0.8)
    draw_glass_sphere(arr, 0.46 * w, 0.58 * h, 0.017 * w, tint="#d6ffff", strength=0.8)
    draw_glass_sphere(arr, 0.16 * w, 0.62 * h, 0.021 * w, tint="#d0ffff", strength=0.8)
    draw_glass_sphere(arr, 0.90 * w, 0.25 * h, 0.020 * w, tint="#e6ffff", strength=0.8)
    draw_glass_sphere(arr, 0.52 * w, 0.16 * h, 0.013 * w, tint="#ffffff", strength=0.7)

    # dewdrops on foreground grass/air
    draw_droplet(arr, 0.20 * w, 0.885 * h, 0.010 * w, 0.012 * w)
    draw_droplet(arr, 0.38 * w, 0.905 * h, 0.007 * w, 0.008 * w)
    draw_droplet(arr, 0.84 * w, 0.90 * h, 0.011 * w, 0.013 * w)
    draw_droplet(arr, 0.66 * w, 0.94 * h, 0.006 * w, 0.007 * w)

    # soft light leak from top right
    add_glow(arr, sunx, suny, 0.5 * w, "#fff4d8", strength=0.22, power=2.5)

    return finish(arr, f"fruitiger-daylight-aero-{w}x{h}.jpg", out_dir, seed=1)


# ----------------------------------------------------------------------------
# Wallpaper 2: Ocean Glass
# ----------------------------------------------------------------------------
def wp_ocean_glass(w, h, out_dir):
    S = w / 1920.0
    horizon = 0.46
    sunx, suny = 0.24 * w, 0.16 * h
    arr = make_sky(w, h, [(0.0, "#064ca8"), (0.22, "#1a7fdc"), (0.40, "#63c7f4"), (0.46, "#d6f8ff"), (1.0, "#d6f8ff")],
                   sun=(0.24, 0.16, 0.30), seed=22)
    add_rays(arr, sunx, suny, n=8, strength=0.16, seed=9)
    composite_cumulus(arr, 0.18 * w, 0.40 * h, 0.34 * w, 0.13 * h, 201, sunx, suny, 0.92)
    composite_cumulus(arr, 0.55 * w, 0.42 * h, 0.40 * w, 0.12 * h, 202, sunx, suny, 0.88)
    composite_cumulus(arr, 0.88 * w, 0.34 * h, 0.32 * w, 0.14 * h, 203, sunx, suny, 0.85)
    composite_cumulus(arr, 0.72 * w, 0.14 * h, 0.25 * w, 0.10 * h, 204, sunx, suny, 0.65)

    # distant islands on horizon
    def island(xs):
        t = xs / w
        base = horizon + 0.020 + 0.006 * np.sin(t * 13.0)
        peaks = (0.060 * np.exp(-((t - 0.17) / 0.055) ** 2)
                 + 0.085 * np.exp(-((t - 0.50) / 0.045) ** 2)
                 + 0.050 * np.exp(-((t - 0.60) / 0.035) ** 2)
                 + 0.040 * np.exp(-((t - 0.83) / 0.060) ** 2))
        return h * (base - peaks)
    hill_layer(arr, island, "#63c2b0", "#3a9aa4", seed=41, texture=False, rim_light=0.2, rim_color="#eafff8")

    # ocean base
    y0 = int(horizon * h)
    oh = h - y0
    ocean = vgrad(w, oh, [(0.0, "#a8f4ee"), (0.06, "#57dbe2"), (0.28, "#1398d0"), (0.62, "#0a63ae"), (1.0, "#043a82")]) / 255.0
    # horizontal ripple modulation
    n = fbm(w, oh, 51, octaves=5, base_w=10, base_h=30, persistence=0.55)
    yy, xx = np.mgrid[0:oh, 0:w].astype(np.float32)
    v = yy / oh
    # perspective-scaled sine ripples
    ripple = np.sin(yy * (0.08 / S) * (0.4 + 0.9 * v) + n * 8.0 + np.sin(xx * 0.004 / S + v * 6) * 2.0)
    ripple = smoothstep(0.55, 0.98, ripple) * (0.25 + 0.75 * v) * smoothstep(0.02, 0.16, v)
    caust = smoothstep(0.62, 0.86, n) * (1 - v) * 0.35 * smoothstep(0.0, 0.08, v)
    ocean = ocean + ripple[..., None] * np.array([0.55, 0.85, 0.95])[None, None, :] * 0.30
    ocean = ocean + caust[..., None] * np.array([0.65, 0.95, 0.98])[None, None, :]
    # sun reflection path
    sun_col = int((sunx / w) * w)
    col_x = np.exp(-((xx - sun_col) / (w * (0.04 + 0.12 * v))) ** 2)
    glitter = np.zeros((oh, w), dtype=np.float32)
    rng = np.random.default_rng(77)
    for i in range(140):
        gy = rng.uniform(0.02, 0.85) ** 1.6
        gx = sun_col + rng.normal(0, w * (0.025 + 0.09 * gy))
        gw = rng.uniform(0.004, 0.022) * w * (0.4 + gy)
        gh = rng.uniform(0.0012, 0.0035) * h * (0.5 + gy)
        cyy, cxx = gy * oh, gx
        g = np.exp(-(((xx - cxx) / gw) ** 2 + ((yy - cyy) / gh) ** 2))
        glitter = np.maximum(glitter, g * rng.uniform(0.35, 0.95))
    ocean = screen_blend(clip01(ocean), clip01(glitter[..., None] * np.array([1.0, 0.98, 0.88])[None, None, :] * 0.9))
    # horizon glow
    hg = np.exp(-(yy / (oh * 0.035)) ** 2) * 0.75
    ocean = screen_blend(clip01(ocean), clip01(hg[..., None] * np.array([0.85, 0.99, 1.0])[None, None, :]))
    arr[y0:, :, :] = ocean

    # soft reflection of clouds near horizon (blurry vertical streaks)
    refl = np.asarray(to_img(arr).filter(ImageFilter.GaussianBlur(w * 0.01)), dtype=np.float32) / 255.0
    refl_band = np.exp(-((yy - 0) / (oh * 0.16)) ** 2) * 0.35
    arr[y0:, :, :] = screen_blend(clip01(arr[y0:, :, :]), clip01(refl[y0:, :, :] * refl_band[..., None]))

    add_lens_flare(arr, sunx, suny, seed=12, intensity=0.4)

    # floating glass spheres above sea
    draw_glass_sphere(arr, 0.69 * w, 0.40 * h, 0.095 * w, tint="#a4f6ff", strength=1.0)
    draw_glass_sphere(arr, 0.83 * w, 0.56 * h, 0.055 * w, tint="#b8ffee", strength=0.9)
    draw_glass_sphere(arr, 0.50 * w, 0.30 * h, 0.038 * w, tint="#d0fbff", strength=0.9)
    draw_glass_sphere(arr, 0.60 * w, 0.60 * h, 0.030 * w, tint="#c8ffff", strength=0.8)
    draw_glass_sphere(arr, 0.40 * w, 0.47 * h, 0.020 * w, tint="#e0ffff", strength=0.8)
    draw_glass_sphere(arr, 0.90 * w, 0.24 * h, 0.018 * w, tint="#e8ffff", strength=0.7)
    draw_glass_sphere(arr, 0.12 * w, 0.58 * h, 0.028 * w, tint="#d8ffff", strength=0.8)
    draw_glass_sphere(arr, 0.86 * w, 0.14 * h, 0.012 * w, tint="#ffffff", strength=0.7)

    # bubbles rising from water
    for i, (xf, yf, rf) in enumerate([(0.32, 0.52, 0.011), (0.35, 0.56, 0.007), (0.29, 0.60, 0.005),
                                       (0.74, 0.70, 0.014), (0.77, 0.74, 0.009), (0.72, 0.78, 0.006),
                                       (0.55, 0.76, 0.008), (0.92, 0.66, 0.012), (0.08, 0.72, 0.010)]):
        draw_glass_sphere(arr, xf * w, yf * h, rf * w, tint="#d8ffff", strength=0.55, shadow=False, glow=False, opacity=0.9)

    # foreground bokeh
    add_bokeh(arr, [(0.06, 0.86, 0.05, "#8ff4ff", 0.10, 0.5), (0.94, 0.82, 0.06, "#9fffe0", 0.08, 0.5),
                    (0.25, 0.92, 0.035, "#ffffff", 0.08, 0.5), (0.68, 0.88, 0.04, "#a8f0ff", 0.09, 0.5)], seed=8)
    add_glow(arr, 0.24 * w, 0.16 * h, 0.45 * w, "#fff6da", strength=0.20, power=2.4)

    return finish(arr, f"fruitiger-ocean-glass-{w}x{h}.jpg", out_dir, seed=2)


# ----------------------------------------------------------------------------
# Wallpaper 3: Green Nature
# ----------------------------------------------------------------------------
def wp_green_nature(w, h, out_dir):
    S = w / 1920.0
    sunx, suny = 0.68 * w, 0.12 * h
    arr = make_sky(w, h, [(0.0, "#0d67c4"), (0.25, "#2e9ae4"), (0.50, "#7fd4f6"), (0.68, "#d2f4ff"), (1.0, "#eafdf0")],
                   sun=(0.68, 0.12, 0.30), seed=33)
    add_rays(arr, sunx, suny, n=10, strength=0.17, seed=14)
    composite_cumulus(arr, 0.20 * w, 0.36 * h, 0.32 * w, 0.14 * h, 301, sunx, suny, 0.88)
    composite_cumulus(arr, 0.80 * w, 0.44 * h, 0.36 * w, 0.14 * h, 302, sunx, suny, 0.86)
    composite_cumulus(arr, 0.48 * w, 0.18 * h, 0.26 * w, 0.11 * h, 303, sunx, suny, 0.68)
    add_lens_flare(arr, sunx, suny, seed=15, intensity=0.35)

    # distant hills (hazy blue-green)
    hill_layer(arr, lambda xs: h * (0.68 + 0.03 * np.sin(xs / w * 5.0 + 1.0) + 0.012 * np.sin(xs / w * 13 + 0.4)),
               "#6fc8a8", "#3d9cc2", seed=61, texture=False, rim_light=0.30, rim_color="#ecffea")

    # mid hills lush green
    hill_layer(arr, lambda xs: h * (0.72 - 0.045 * np.sin(xs / w * 3.6 - 0.5) + 0.01 * np.sin(xs / w * 9 + 1.1)),
               "#9ae35a", "#25944a", seed=62, texture=True, rim_light=0.45, rim_color="#f4ffd0", noise_amp=0.007)
    # foreground deep green meadow
    hill_layer(arr, lambda xs: h * (0.80 + 0.045 * np.sin(xs / w * 2.7 + 1.6) - 0.03 * xs / w + 0.012 * np.sin(xs / w * 11)),
               "#5ec53e", "#0a4f2a", seed=63, texture=True, rim_light=0.42, rim_color="#f0ffd0", noise_amp=0.009)

    # grass blades on foreground
    grass_blades(arr, lambda bx: 0.80 * h + 0.045 * h * math.sin((bx / w) * 2.7 + 1.6) - 0.03 * h * (bx / w)
                 + 0.012 * h * math.sin((bx / w) * 11) + 2,
                 n=int(220), seed=25, color_a="#084c2a", color_b="#c6f768",
                 height_range=(0.045, 0.11), width_px=max(1.6, 2.4 * S), sway=0.35)
    grass_blades(arr, lambda bx: 0.80 * h + 0.045 * h * math.sin((bx / w) * 2.7 + 1.6) - 0.03 * h * (bx / w)
                 + 0.012 * h * math.sin((bx / w) * 11) + 4,
                 n=int(70), seed=26, color_a="#0c5f30", color_b="#e0ff8a",
                 height_range=(0.10, 0.19), width_px=max(1.8, 2.6 * S), x_range=(0.0, 0.45), sway=0.45)

    # foreground leaves framing corners (soft bokeh leaves)
    arr = add_leaf_shape(arr, [(0, 0.10 * h), (0.09 * w, 0.0), (0.24 * w, 0.02 * h), (0.31 * w, 0.13 * h),
                               (0.20 * w, 0.18 * h), (0.08 * w, 0.15 * h)], "#0a5a2c", "#7fdc4a", opacity=0.92, blur=w * 0.004)
    arr = add_leaf_shape(arr, [(0.0, 0.04 * h), (0.11 * w, 0.05 * h), (0.18 * w, 0.16 * h), (0.10 * w, 0.24 * h),
                               (0.02 * w, 0.19 * h)], "#106b31", "#a4e95a", opacity=0.85, blur=w * 0.004)
    arr = add_leaf_shape(arr, [(w, 0.06 * h), (0.90 * w, 0.0), (0.74 * w, 0.03 * h), (0.68 * w, 0.12 * h),
                               (0.80 * w, 0.17 * h), (0.93 * w, 0.14 * h)], "#0b5f2e", "#93e455", opacity=0.85, blur=w * 0.005)
    arr = add_leaf_shape(arr, [(w, 0.26 * h), (0.91 * w, 0.22 * h), (0.82 * w, 0.30 * h), (0.86 * w, 0.41 * h),
                               (0.97 * w, 0.40 * h)], "#0a5a2c", "#78d448", opacity=0.70, blur=w * 0.006)

    # big foreground leaf with dewdrops bottom-left
    arr = add_leaf_shape(arr, [(0.02 * w, 0.98 * h), (-0.02 * w, 0.74 * h), (0.10 * w, 0.66 * h),
                               (0.27 * w, 0.72 * h), (0.34 * w, 0.86 * h), (0.22 * w, 0.96 * h)],
                         "#0c6a34", "#9bea58", opacity=0.95, blur=w * 0.0025)
    draw_droplet(arr, 0.12 * w, 0.775 * h, 0.016 * w, 0.022 * w, 20)
    draw_droplet(arr, 0.20 * w, 0.82 * h, 0.010 * w, 0.013 * w, 10)
    draw_droplet(arr, 0.07 * w, 0.86 * h, 0.008 * w, 0.010 * w, 30)

    # floating glass spheres / bubbles
    draw_glass_sphere(arr, 0.74 * w, 0.52 * h, 0.080 * w, tint="#b4ffd8", strength=0.95)
    draw_glass_sphere(arr, 0.60 * w, 0.38 * h, 0.033 * w, tint="#d0ffee", strength=0.9)
    draw_glass_sphere(arr, 0.86 * w, 0.66 * h, 0.042 * w, tint="#c8ffd0", strength=0.9)
    draw_glass_sphere(arr, 0.46 * w, 0.54 * h, 0.020 * w, tint="#e6ffff", strength=0.8)
    draw_glass_sphere(arr, 0.35 * w, 0.28 * h, 0.018 * w, tint="#e8ffff", strength=0.8)
    draw_glass_sphere(arr, 0.91 * w, 0.32 * h, 0.022 * w, tint="#dcffe8", strength=0.8)
    draw_glass_sphere(arr, 0.55 * w, 0.84 * h, 0.016 * w, tint="#f0ffe8", strength=0.8)

    # small floating leaves
    arr = add_leaf_shape(arr, [(0.40 * w, 0.30 * h), (0.43 * w, 0.26 * h), (0.48 * w, 0.27 * h),
                               (0.47 * w, 0.32 * h), (0.43 * w, 0.33 * h)], "#167a3a", "#b8f060", opacity=0.9, blur=w * 0.0015)
    arr = add_leaf_shape(arr, [(0.89 * w, 0.78 * h), (0.93 * w, 0.74 * h), (0.97 * w, 0.77 * h),
                               (0.95 * w, 0.83 * h), (0.91 * w, 0.84 * h)], "#167a3a", "#a8e85a", opacity=0.85, blur=w * 0.002)

    # bokeh circles
    add_bokeh(arr, [(0.14, 0.62, 0.035, "#f4ffb8", 0.11, 0.5), (0.30, 0.75, 0.025, "#ffffff", 0.09, 0.5),
                    (0.90, 0.70, 0.035, "#e8ffc0", 0.10, 0.5), (0.64, 0.88, 0.028, "#ffffff", 0.08, 0.5),
                    (0.48, 0.22, 0.022, "#d8fff8", 0.10, 0.5)], seed=6)
    add_glow(arr, sunx, suny, 0.45 * w, "#fff6d8", strength=0.18, power=2.4)
    return finish(arr, f"fruitiger-green-nature-{w}x{h}.jpg", out_dir, seed=3)


# ----------------------------------------------------------------------------
# Wallpaper 4: Blue Sky (clean signature)
# ----------------------------------------------------------------------------
def wp_blue_sky(w, h, out_dir):
    S = w / 1920.0
    sunx, suny = 0.72 * w, 0.16 * h
    arr = vgrad(w, h, [(0.0, "#053f9c"), (0.22, "#0f6fd4"), (0.48, "#2fa3ea"), (0.72, "#74cdf5"),
                       (0.90, "#b8ebff"), (1.0, "#dcf8ff")]) / 255.0
    # sweeping wispy cirrus across sky
    wm = wispy_clouds(w, h, 501, y0=0.02, y1=0.72, coverage=0.53, sharp=0.20)
    arr = screen_blend(clip01(arr), clip01(wm[..., None] * np.array([1.0, 1.0, 1.0])[None, None, :] * 0.42))
    # subtle diagonal high-altitude streaks
    n = fbm(w, h, 502, octaves=5, base_w=3, base_h=9, persistence=0.6)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    streak = np.sin((xx * 0.4 + yy * 1.0) * 0.0016 / S + n * 7.0) * 0.5 + 0.5
    streak_mask = smoothstep(0.55, 0.95, streak) * smoothstep(0.0, 0.2, yy / h) * (1 - smoothstep(0.55, 0.9, yy / h))
    arr = screen_blend(clip01(arr), clip01(streak_mask[..., None] * 0.16))

    add_sun(arr, sunx, suny, 0.30 * w)
    add_rays(arr, sunx, suny, n=12, strength=0.12, seed=19, length_frac=1.2)

    # cumulus clouds
    composite_cumulus(arr, 0.20 * w, 0.68 * h, 0.44 * w, 0.22 * h, 401, sunx, suny, 0.95)
    composite_cumulus(arr, 0.62 * w, 0.74 * h, 0.42 * w, 0.20 * h, 402, sunx, suny, 0.94)
    composite_cumulus(arr, 0.92 * w, 0.60 * h, 0.34 * w, 0.18 * h, 403, sunx, suny, 0.9)
    composite_cumulus(arr, 0.44 * w, 0.42 * h, 0.20 * w, 0.09 * h, 404, sunx, suny, 0.72)
    composite_cumulus(arr, 0.08 * w, 0.26 * h, 0.20 * w, 0.10 * h, 405, sunx, suny, 0.78)
    composite_cumulus(arr, 0.86 * w, 0.34 * h, 0.24 * w, 0.12 * h, 406, sunx, suny, 0.75)

    # low soft cloud bank / horizon haze
    hb = smoothstep(0.80, 1.0, np.linspace(0, 1, h, dtype=np.float32))[:, None]
    arr = screen_blend(clip01(arr), clip01(np.ones((h, w, 3), dtype=np.float32) * hb[..., None] * 0.16))

    add_lens_flare(arr, sunx, suny, seed=21, intensity=0.45)

    # glass spheres cluster right-center
    draw_glass_sphere(arr, 0.74 * w, 0.46 * h, 0.105 * w, tint="#a8f2ff", strength=1.0)
    draw_glass_sphere(arr, 0.62 * w, 0.31 * h, 0.045 * w, tint="#c8fbff", strength=0.9)
    draw_glass_sphere(arr, 0.87 * w, 0.63 * h, 0.060 * w, tint="#b8ffe6", strength=0.9)
    draw_glass_sphere(arr, 0.56 * w, 0.56 * h, 0.030 * w, tint="#e0ffff", strength=0.85)
    draw_glass_sphere(arr, 0.89 * w, 0.29 * h, 0.024 * w, tint="#e8ffff", strength=0.8)
    draw_glass_sphere(arr, 0.36 * w, 0.22 * h, 0.020 * w, tint="#e8ffff", strength=0.8)
    draw_glass_sphere(arr, 0.66 * w, 0.65 * h, 0.018 * w, tint="#f0ffff", strength=0.8)
    draw_glass_sphere(arr, 0.49 * w, 0.12 * h, 0.012 * w, tint="#ffffff", strength=0.7)
    draw_glass_sphere(arr, 0.93 * w, 0.48 * h, 0.015 * w, tint="#ffffff", strength=0.7)

    # tiny sparkle stars
    rng = np.random.default_rng(9)
    for _ in range(16):
        x = rng.uniform(0.25, 0.95) * w
        y = rng.uniform(0.12, 0.82) * h
        r = rng.uniform(0.002, 0.005) * w
        add_glow(arr, x, y, r * 2.2, "#ffffff", strength=0.9, power=1.6)

    add_bokeh(arr, [(0.10, 0.86, 0.05, "#ffffff", 0.10, 0.5), (0.32, 0.90, 0.035, "#d6f8ff", 0.10, 0.5),
                    (0.92, 0.90, 0.05, "#e8ffff", 0.08, 0.5)], seed=11)
    add_glow(arr, sunx, suny, 0.5 * w, "#fff6dc", strength=0.15, power=2.4)
    return finish(arr, f"fruitiger-blue-sky-{w}x{h}.jpg", out_dir, seed=4)


# ----------------------------------------------------------------------------
# Wallpaper 5: Aqua Dream (abstract glass / water)
# ----------------------------------------------------------------------------
def wp_aqua_dream(w, h, out_dir):
    S = w / 1920.0
    # diagonal-ish underwater gradient
    base = vgrad(w, h, [(0.0, "#042a6b"), (0.25, "#075ca6"), (0.52, "#0b9dc4"), (0.78, "#43d7d6"), (1.0, "#a6f9e8")]) / 255.0
    # add horizontal luminous radial from upper-right
    sunx, suny = 0.70 * w, 0.18 * h
    add_glow(clip01(base), sunx, suny, 0.65 * w, "#c8fff4", strength=0.45, power=2.2)

    # caustic light pattern via fbm warped
    n1 = fbm(w, h, 601, octaves=5, base_w=7, base_h=5, persistence=0.6)
    n2 = fbm(w, h, 602, octaves=4, base_w=12, base_h=8, persistence=0.55)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # underwater caustic web
    wav = np.sin((xx / w) * 18 + n1 * 9 + (yy / h) * 8) + np.sin((yy / h) * 22 + n2 * 8 - (xx / w) * 6)
    caust = (smoothstep(1.15, 1.95, wav) * 0.8 + smoothstep(0.55, 0.9, n1) * 0.25)
    caust *= 1 - smoothstep(0.35, 1.0, yy / h) * 0.65
    base = base + caust[..., None] * np.array([0.42, 0.95, 0.92])[None, None, :] * 0.42
    arr = clip01(base)

    # light rays from top-right underwater
    add_rays(arr, sunx, suny, n=14, strength=0.30, seed=31, length_frac=1.35, spread=0.9, color="#d6fff8")

    # flowing translucent glass wave ribbons (SVG, blurred + crisp)
    def ribbon(y_offset, amp, freq, phase, opacity, stroke_w, colors):
        pts_top, pts_bot = [], []
        for i in range(0, 61):
            x = i / 60 * w
            y = y_offset * h + amp * h * math.sin(i / 60 * freq * math.pi * 2 + phase) \
                + 0.025 * h * math.sin(i / 60 * freq * 4.2 * math.pi + phase * 1.7)
            pts_top.append((x, y))
            pts_bot.append((x, y + stroke_w * h * (0.55 + 0.45 * math.sin(i / 60 * 6.28 + phase))))
        d = f"M {pts_top[0][0]:.1f} {pts_top[0][1]:.1f} "
        for p in pts_top[1:]:
            d += f"L {p[0]:.1f} {p[1]:.1f} "
        for p in reversed(pts_bot):
            d += f"L {p[0]:.1f} {p[1]:.1f} "
        d += "Z"
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">
        <defs>
          <linearGradient id="rg" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stop-color="{colors[0]}" stop-opacity="0"/>
            <stop offset="0.2" stop-color="{colors[0]}" stop-opacity="0.85"/>
            <stop offset="0.6" stop-color="{colors[1]}" stop-opacity="0.9"/>
            <stop offset="0.85" stop-color="{colors[2]}" stop-opacity="0.7"/>
            <stop offset="1" stop-color="{colors[2]}" stop-opacity="0"/>
          </linearGradient>
          <filter id="bl" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="{w*0.004}"/></filter>
        </defs>
        <path d="{d}" fill="url(#rg)" opacity="{opacity}" filter="url(#bl)"/>
        </svg>'''
        return svg

    for (yo, amp, freq, phase, op, sw, cols) in [
        (0.58, 0.075, 1.15, 0.4, 0.55, 0.085, ("#b8fff8", "#57e0ea", "#0c7fc4")),
        (0.68, 0.060, 1.45, 2.1, 0.45, 0.065, ("#ffffff", "#8ff5e8", "#169acb")),
        (0.47, 0.050, 0.9, 3.8, 0.32, 0.055, ("#d6ffff", "#7ce8f0", "#0a6db8")),
        (0.82, 0.045, 1.7, 1.2, 0.50, 0.075, ("#d8fff8", "#5fe6d8", "#0b63ab")),
    ]:
        svg = ribbon(yo, amp, freq, phase, op, sw, cols)
        arr = blend_rgba(arr, render_svg_to_rgba(svg, w, h))

    # glow bokeh particles
    add_bokeh(arr, [(0.10, 0.22, 0.045, "#8ff4ff", 0.12, 0.55), (0.22, 0.68, 0.06, "#9ffff0", 0.10, 0.55),
                    (0.86, 0.34, 0.05, "#c8fff8", 0.12, 0.55), (0.74, 0.84, 0.055, "#7fe8ff", 0.10, 0.55),
                    (0.40, 0.16, 0.03, "#ffffff", 0.12, 0.55), (0.52, 0.90, 0.04, "#a8fff0", 0.10, 0.55),
                    (0.30, 0.44, 0.025, "#d8ffff", 0.12, 0.55), (0.90, 0.62, 0.028, "#e0ffff", 0.10, 0.55)], seed=13)

    # glossy glass spheres / bubbles
    draw_glass_sphere(arr, 0.76 * w, 0.36 * h, 0.120 * w, tint="#a8fff4", strength=1.0)
    draw_glass_sphere(arr, 0.63 * w, 0.67 * h, 0.070 * w, tint="#c8fff0", strength=0.95)
    draw_glass_sphere(arr, 0.87 * w, 0.66 * h, 0.050 * w, tint="#b8f6ff", strength=0.9)
    draw_glass_sphere(arr, 0.18 * w, 0.50 * h, 0.060 * w, tint="#c0ffff", strength=0.9)
    draw_glass_sphere(arr, 0.32 * w, 0.27 * h, 0.030 * w, tint="#d6ffff", strength=0.85)
    draw_glass_sphere(arr, 0.46 * w, 0.36 * h, 0.018 * w, tint="#eaffff", strength=0.8)
    draw_glass_sphere(arr, 0.92 * w, 0.24 * h, 0.022 * w, tint="#eaffff", strength=0.8)
    draw_glass_sphere(arr, 0.70 * w, 0.18 * h, 0.014 * w, tint="#ffffff", strength=0.75)
    draw_glass_sphere(arr, 0.50 * w, 0.48 * h, 0.012 * w, tint="#ffffff", strength=0.75)
    # bubbles
    for (xf, yf, rf) in [(0.26, 0.36, 0.010), (0.29, 0.41, 0.006), (0.85, 0.80, 0.012), (0.82, 0.85, 0.007),
                         (0.12, 0.75, 0.009), (0.42, 0.75, 0.012), (0.45, 0.80, 0.006), (0.94, 0.45, 0.008)]:
        draw_glass_sphere(arr, xf * w, yf * h, rf * w, tint="#e0ffff", strength=0.5, shadow=False,
                          glow=False, opacity=0.9)

    # sparkles
    rng = np.random.default_rng(17)
    for _ in range(22):
        x = rng.uniform(0.05, 0.95) * w
        y = rng.uniform(0.05, 0.9) * h
        r = rng.uniform(0.0018, 0.0045) * w
        add_glow(arr, x, y, r * 2.4, "#ffffff", strength=0.85, power=1.5)

    add_glow(arr, sunx, suny, 0.45 * w, "#fffce0", strength=0.16, power=2.2)
    return finish(arr, f"fruitiger-aqua-dream-{w}x{h}.jpg", out_dir, seed=5, vignette=0.22)


# ----------------------------------------------------------------------------
SIZES = [
    (1920, 1080),
    (2560, 1440),
    (1920, 1200),
    (3440, 1440),
]
WALLPAPERS = {
    "daylight": wp_daylight_aero,
    "ocean": wp_ocean_glass,
    "nature": wp_green_nature,
    "sky": wp_blue_sky,
    "aqua": wp_aqua_dream,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--sizes", nargs="*", default=None, help="e.g. 1920x1080 2560x1440")
    ap.add_argument("--small", action="store_true", help="fast 1280x720 previews into preview dir")
    args = ap.parse_args()
    names = args.only or list(WALLPAPERS.keys())
    if args.small:
        sizes = [(1280, 720)]
        args.out = os.path.join(args.out, "preview")
    elif args.sizes:
        sizes = [tuple(int(v) for v in s.split("x")) for s in args.sizes]
    else:
        sizes = SIZES
    os.makedirs(args.out, exist_ok=True)
    for n in names:
        for (w, h) in sizes:
            p = WALLPAPERS[n](w, h, args.out)
            print("wrote", p, flush=True)


if __name__ == "__main__":
    main()
