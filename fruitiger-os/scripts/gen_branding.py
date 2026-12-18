#!/usr/bin/env python3
"""Generate branded derivatives (GRUB/Syslinux splashes, Plymouth, SDDM,
Calamares artwork, icons, wallpaper packages) for Fruitiger OS."""
import json
import math
import os
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")
CFG = os.path.join(ROOT, "config")
CHROOT = os.path.join(CFG, "includes.chroot")
BOOT = os.path.join(CFG, "bootloaders")
WP = os.path.join(ASSETS, "wallpapers")
FONT_DIR = os.path.join(ASSETS, "fonts")


def _font_path(name):
    local = os.path.join(FONT_DIR, name)
    return local if os.path.exists(local) else os.path.join("/usr/share/fonts/TTF", name)


F_BOLD = _font_path("OpenSans-Bold.ttf")
F_SEMI = _font_path("OpenSans-SemiBold.ttf")
F_REG = _font_path("OpenSans-Regular.ttf")

BLUE_DEEP = (8, 48, 104)
BLUE = (24, 124, 220)
CYAN = (120, 226, 255)
WHITE = (255, 255, 255)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def mk(p):
    os.makedirs(p, exist_ok=True)
    return p


def rsvg(svg_path, out_png, w, h=None):
    cmd = ["rsvg-convert", "-w", str(w)]
    if h:
        cmd += ["-h", str(h)]
    cmd += [svg_path, "-o", out_png]
    subprocess.run(cmd, check=True)


def wp_path(key, size="1920x1080"):
    names = {
        "daylight": "fruitiger-daylight-aero",
        "ocean": "fruitiger-ocean-glass",
        "nature": "fruitiger-green-nature",
        "sky": "fruitiger-blue-sky",
        "aqua": "fruitiger-aqua-dream",
    }
    return os.path.join(WP, f"{names[key]}-{size}.jpg")


def font_center(draw, xy, text, fnt, fill, anchor="mm", shadow=None, shadow_off=(0, 3)):
    if shadow:
        x, y = xy
        draw.text((x + shadow_off[0], y + shadow_off[1]), text, font=fnt, fill=shadow, anchor=anchor)
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor)


def paste_logo(base, size, center, shadow=True, glow=True):
    logo = Image.open(os.path.join(ASSETS, "logo-mark.png")).convert("RGBA").resize((size, size), Image.LANCZOS)
    x = int(center[0] - size / 2)
    y = int(center[1] - size / 2)
    if glow:
        gl = Image.new("RGBA", base.size, (0, 0, 0, 0))
        a = logo.split()[3]
        tint = Image.new("RGBA", logo.size, (140, 236, 255, 255))
        tint.putalpha(a.point(lambda v: int(v * 0.55)))
        gl.paste(tint, (x, y), tint)
        gl = gl.filter(ImageFilter.GaussianBlur(size * 0.10))
        base.alpha_composite(gl)
    if shadow:
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
        a = logo.split()[3].point(lambda v: int(v * 0.45))
        dark = Image.new("RGBA", logo.size, (0, 20, 50, 255))
        dark.putalpha(a)
        sh.paste(dark, (x, y + int(size * 0.05)), dark)
        sh = sh.filter(ImageFilter.GaussianBlur(size * 0.05))
        base.alpha_composite(sh)
    base.alpha_composite(logo, (x, y))


# ----------------------------------------------------------------------------
# 1. icons & logos
# ----------------------------------------------------------------------------
def gen_icons():
    svg = os.path.join(ASSETS, "logo-mark.svg")
    for s in (16, 22, 24, 32, 48, 64, 128, 256, 512):
        d = mk(os.path.join(CHROOT, f"usr/share/icons/hicolor/{s}x{s}/apps"))
        rsvg(svg, os.path.join(d, "fruitiger-os-logo.png"), s, s)
    d = mk(os.path.join(CHROOT, "usr/share/pixmaps"))
    rsvg(svg, os.path.join(d, "fruitiger-os-logo.png"), 256, 256)
    d = mk(os.path.join(CHROOT, "usr/share/fruitiger-os"))
    rsvg(svg, os.path.join(d, "logo.svg"), 512, 512)
    shutil.copy(os.path.join(ASSETS, "logo-mark.png"), os.path.join(d, "logo.png"))
    shutil.copy(os.path.join(ASSETS, "logo-wordmark.png"), os.path.join(d, "logo-wordmark.png"))
    # scalable app icon
    d = mk(os.path.join(CHROOT, "usr/share/icons/hicolor/scalable/apps"))
    shutil.copy(svg, os.path.join(d, "fruitiger-os-logo.svg"))
    # custom launcher / menu icon (Kickoff button)
    d = mk(os.path.join(CHROOT, "usr/share/icons/hicolor/48x48/apps"))
    rsvg(svg, os.path.join(d, "fruitiger-menu.png"), 48, 48)
    d = mk(os.path.join(CHROOT, "usr/share/icons/hicolor/64x64/apps"))
    rsvg(svg, os.path.join(d, "fruitiger-menu.png"), 64, 64)

    # user avatar face icon (.face.icon)
    d = mk(os.path.join(CHROOT, "usr/share/sddm/faces"))
    face = make_avatar(256)
    face.save(os.path.join(d, "fruitiger.face.icon"), "PNG")
    shutil.copy(os.path.join(d, "fruitiger.face.icon"), os.path.join(d, ".face.icon"))


def make_avatar(size=256):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    # background circle gradient
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cx = cy = size / 2
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (size / 2)
    t = np.clip((yy / size), 0, 1)
    r_c = 0.25 + 0.75 * (1 - t)
    g_c = 0.62 + 0.30 * (1 - t)
    b_c = 0.95 + 0.05 * (1 - t)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0] = (r_c * 255).astype(np.uint8)
    arr[..., 1] = (g_c * 255).astype(np.uint8)
    arr[..., 2] = (b_c * 255).astype(np.uint8)
    arr[..., 3] = np.where(r <= 1.0, 255, 0).astype(np.uint8)
    bg = Image.fromarray(arr, "RGBA")
    im.alpha_composite(bg)
    d = ImageDraw.Draw(im)
    # head
    hr = size * 0.17
    d.ellipse((cx - hr, cy - size * 0.30 - hr, cx + hr, cy - size * 0.30 + hr), fill=(245, 252, 255, 245))
    # shoulders
    d.ellipse((cx - size * 0.30, cy + size * 0.02, cx + size * 0.30, cy + size * 0.62), fill=(245, 252, 255, 245))
    # mask to circle
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    im.putalpha(Image.composite(im.split()[3], Image.new("L", (size, size), 0), mask))
    # glass ring
    ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ring)
    dr.ellipse((3, 3, size - 4, size - 4), outline=(255, 255, 255, 200), width=max(3, size // 40))
    dr.arc((10, 10, size - 11, size - 11), 200, 320, fill=(255, 255, 255, 150), width=max(2, size // 60))
    im.alpha_composite(ring)
    return im


# ----------------------------------------------------------------------------
# 2. wallpapers into chroot + KDE wallpaper packages
# ----------------------------------------------------------------------------
WALLPAPER_META = [
    ("daylight", "Daylight Aero", "FruitigerDaylightAero", "Glass spheres over sunny green hills and clouds"),
    ("ocean", "Ocean Glass", "FruitigerOceanGlass", "Turquoise glass ocean with islands and bubbles"),
    ("nature", "Green Nature", "FruitigerGreenNature", "Lush green meadow, leaves and glass bubbles"),
    ("sky", "Blue Sky", "FruitigerBlueSky", "Clean signature blue sky with cumulus clouds and glass"),
    ("aqua", "Aqua Dream", "FruitigerAquaDream", "Abstract underwater glass ribbons and glowing spheres"),
]


def gen_wallpapers():
    bgdir = mk(os.path.join(CHROOT, "usr/share/backgrounds/fruitiger"))
    for key, title, pid, desc in WALLPAPER_META:
        base = wp_path(key).rsplit("-", 1)[0]
        for size in ("1920x1080", "2560x1440", "1920x1200", "3440x1440"):
            src = os.path.join(WP, f"{base}-{size}.jpg")
            shutil.copy(src, os.path.join(bgdir, os.path.basename(src)))
        # KDE wallpaper package
        wdir = mk(os.path.join(CHROOT, "usr/share/wallpapers", pid, "contents/images"))
        for size in ("1920x1080", "2560x1440", "1920x1200", "3440x1440"):
            src = os.path.join(WP, f"{base}-{size}.jpg")
            img = Image.open(src).convert("RGB")
            img.save(os.path.join(wdir, f"{size}.jpg"), quality=92, optimize=True)
        meta = {
            "KPlugin": {
                "Authors": [{"Name": "Fruitiger OS Team"}],
                "Description": desc,
                "Id": pid,
                "License": "CC-BY-SA-4.0",
                "Name": title,
            },
            "X-KDE-PluginInfo-Name": pid,
        }
        with open(os.path.join(CHROOT, "usr/share/wallpapers", pid, "metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
    # default wallpaper symlink target (copy)
    shutil.copy(wp_path("daylight", "2560x1440"), os.path.join(bgdir, "default.jpg"))


# ----------------------------------------------------------------------------
# 3. GRUB splash + theme assets
# ----------------------------------------------------------------------------
def make_grub_background(w=1920, h=1080):
    src = Image.open(wp_path("sky", "1920x1080")).convert("RGB").resize((w, h), Image.LANCZOS)
    base = src.filter(ImageFilter.GaussianBlur(2)).convert("RGBA")
    # deep blue gradient overlay (stronger at left and bottom)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    gx = 0.55 + 0.35 * (1 - xx / w)
    gy = np.clip((yy / h - 0.25) / 0.75, 0, 1)
    alpha = np.clip(0.38 + 0.34 * (1 - xx / w) + 0.30 * gy, 0, 0.92)
    ov = np.zeros((h, w, 4), dtype=np.uint8)
    ov[..., 0] = 6
    ov[..., 1] = 42 + (1 - gy) * 30
    ov[..., 2] = 96 + (1 - gy) * 60
    ov[..., 3] = (alpha * 210).astype(np.uint8)
    base.alpha_composite(Image.fromarray(ov, "RGBA"))
    # glass highlights: soft diagonal light streaks
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.polygon([(0, 0), (w * 0.55, 0), (w * 0.25, h), (0, h)], fill=(140, 225, 255, 28))
    gd.polygon([(w * 0.62, 0), (w * 0.78, 0), (w * 0.45, h), (w * 0.30, h)], fill=(255, 255, 255, 16))
    gl = gl.filter(ImageFilter.GaussianBlur(18))
    base.alpha_composite(gl)
    # logo + titles
    paste_logo(base, 190, (w * 0.135, h * 0.24), shadow=True, glow=True)
    d = ImageDraw.Draw(base)
    f_title = font(F_BOLD, 70)
    f_sub = font(F_SEMI, 30)
    f_tag = font(F_REG, 24)
    font_center(d, (w * 0.135, h * 0.40), "Fruitiger OS", f_title, (255, 255, 255, 255), shadow=(0, 50, 100, 180))
    font_center(d, (w * 0.135, h * 0.475), "1.0 AERO EDITION", f_sub, (190, 244, 255, 255), shadow=(0, 40, 90, 160))
    font_center(d, (w * 0.135, h * 0.94), "Frutiger Aero Desktop • Debian 13 Trixie base", f_tag, (220, 245, 255, 215))
    # decorative glass bubbles on right
    for (xf, yf, rf, a) in [(0.86, 0.20, 0.07, 60), (0.93, 0.58, 0.11, 40), (0.71, 0.72, 0.05, 55), (0.78, 0.11, 0.03, 80)]:
        cx, cy, r = xf * w, yf * h, rf * h
        b = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(160, 235, 255, a // 2), outline=(255, 255, 255, a + 80), width=max(2, int(r * 0.06)))
        bd.arc((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7), 200, 290, fill=(255, 255, 255, a + 120), width=max(2, int(r * 0.08)))
        base.alpha_composite(b)
    return base.convert("RGB")


def gen_grub():
    gd = mk(os.path.join(BOOT, "grub-pc"))
    gd_theme = mk(os.path.join(gd, "live-theme"))
    bg = make_grub_background()
    bg.save(os.path.join(gd, "splash.png"), optimize=True)
    # also include via includes.chroot for installed GRUB theme
    inst = mk(os.path.join(CHROOT, "usr/share/grub/themes/fruitiger"))
    bg.save(os.path.join(inst, "background.png"), optimize=True)
    shutil.copy(os.path.join(ASSETS, "logo-mark.png"), os.path.join(inst, "logo.png"))
    shutil.copy(os.path.join(ASSETS, "logo-mark.png"), os.path.join(gd_theme, "logo.png"))

    theme_txt = """# Fruitiger OS GRUB theme
desktop-image: "../splash.png"
title-text: ""
message-font: "Unifont Regular 16"
terminal-font: "Unifont Regular 16"

# brand label (top-left, next to logo drawn in background)
+ label {
    left = 31%
    top = 13%
    width = 66%
    height = 8%
    text = "Fruitiger OS  •  1.0 Aero Edition"
    align = "left"
    color = "#e8fbff"
    font = "Unifont Regular 16"
}

# boot menu panel
+ boot_menu {
    left = 31%
    top = 30%
    width = 50%
    height = 44%
    item_color = "#d7f3ff"
    selected_item_color = "#ffffff"
    item_font = "Unifont Regular 16"
    selected_item_font = "Unifont Regular 16"
    item_height = 34
    item_padding = 6
    item_spacing = 6
    icon_width = 0
    icon_height = 0
    item_icon_space = 0
    # glass-like selection highlight
    selected_item_pixmap_style = "select_*.png"
    scrollbar = false
}

# progress / timeout bar
+ progress_bar {
    id = "__timeout__"
    left = 31%
    top = 80%
    height = 14
    width = 42%
    font = "Unifont Regular 16"
    text_color = "#eafcff"
    fg_color = "#7fe4ff"
    bg_color = "#0b3d72"
    border_color = "#bfefff"
    text = "@TIMEOUT_NOTIFICATION_SHORT@"
}

# help bar
+ label {
    top = 92%
    left = 31%
    width = 50%
    height = 5%
    text = "@KEYMAP_SHORT@"
    align = "left"
    color = "#c7ebfa"
    font = "Unifont Regular 16"
}
"""
    with open(os.path.join(gd_theme, "theme.txt"), "w") as f:
        f.write(theme_txt)
    # installed-system theme.txt (different relative paths: background in same dir)
    inst_txt = theme_txt.replace('desktop-image: "../splash.png"', 'desktop-image: "background.png"')
    with open(os.path.join(inst, "theme.txt"), "w") as f:
        f.write(inst_txt)

    # selection highlight pixmaps (9-slice style: simple glass bar)
    sel = Image.new("RGBA", (160, 40), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sel)
    for y in range(40):
        t = y / 39
        r = int(120 + 60 * (1 - t))
        g = int(215 + 30 * (1 - t))
        b = 255
        a = int(140 + 70 * (1 - abs(t - 0.35) * 1.4))
        sd.line([(0, y), (160, y)], fill=(r, g, b, max(0, min(255, a))))
    # rounded mask
    mask = Image.new("L", (160, 40), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 159, 39), radius=9, fill=255)
    sel.putalpha(Image.composite(sel.split()[3], Image.new("L", (160, 40), 0), mask))
    for name, box in [("select_c.png", (40, 0, 120, 40)), ("select_w.png", (0, 0, 24, 40)),
                      ("select_e.png", (136, 0, 160, 40)), ("select_n.png", (40, 0, 120, 10)),
                      ("select_s.png", (40, 30, 120, 40))]:
        sel.crop(box).save(os.path.join(gd_theme, name))
    for name, box in [("select_c.png", (40, 0, 120, 40)), ("select_w.png", (0, 0, 24, 40)),
                      ("select_e.png", (136, 0, 160, 40)), ("select_n.png", (40, 0, 120, 10)),
                      ("select_s.png", (40, 30, 120, 40))]:
        sel.crop(box).save(os.path.join(inst, name))


def make_syslinux_splash(w=1024, h=768):
    bg = make_grub_background(w, h)
    # make left area darker for menu text contrast
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ov = np.zeros((h, w, 4), dtype=np.uint8)
    ov[..., 2] = 70
    ov[..., 3] = (np.clip(0.55 - (xx / w) * 0.25, 0, 1) * 255).astype(np.uint8)
    bg = Image.alpha_composite(bg.convert("RGBA"), Image.fromarray(ov, "RGBA")).convert("RGB")
    return bg


def gen_syslinux():
    sd = mk(os.path.join(BOOT, "syslinux_common"))
    make_syslinux_splash().save(os.path.join(sd, "splash.png"), optimize=True)
    # menu title/colors
    with open(os.path.join(sd, "menu.cfg"), "w") as f:
        f.write("""menu hshift 1
menu width 78

menu title Fruitiger OS 1.0 Aero Edition
include stdmenu.cfg
include live.cfg
@OPTIONAL_INSTALLER_INCLUDE@
menu begin utilities
	menu label ^Utilities
	menu title Utilities
	include stdmenu.cfg
	label mainmenu
		menu label ^Back..
		menu exit
	include utilities.cfg
menu end

menu clear
""")
    with open(os.path.join(sd, "stdmenu.cfg"), "w") as f:
        f.write("""menu background splash.png
menu color title	* #ffffffff #00000000 *
menu color border	* #00000000 #00000000 none
menu color sel		* #ffffffff #ff2a9df4 *
menu color hotsel	1;7;37;40 #ffffffff #ff2a9df4 *
menu color tabmsg	* #ffffffff #00000000 *
menu color help		37;40 #ffd9f4ff #00000000 none
menu vshift 14
menu rows 10
menu helpmsgrow 20
menu cmdlinerow 21
menu timeoutrow 21
menu tabmsgrow 23
menu tabmsg Press ENTER to boot or TAB to edit a menu entry
""")
    with open(os.path.join(sd, "live.cfg.in"), "w") as f:
        f.write("""label live-@FLAVOUR@
	menu label ^Boot Fruitiger OS 1.0 Aero Edition (Live)
	menu default
	linux @LINUX@
	initrd @INITRD@
	append @APPEND_LIVE@

label live-@FLAVOUR@-failsafe
	menu label Fruitiger OS (^fail-safe graphics mode)
	linux @LINUX@
	initrd @INITRD@
	append @APPEND_LIVE_FAILSAFE@
""")
    # timeouts
    for name, content in [("syslinux", "include menu.cfg\ndefault vesamenu.c32\nprompt 0\ntimeout 60\n"),
                          ("isolinux", "include menu.cfg\ndefault vesamenu.c32\nprompt 0\ntimeout 60\n")]:
        d = mk(os.path.join(BOOT, name))
        with open(os.path.join(d, f"{name}.cfg"), "w") as f:
            f.write(content)


# ----------------------------------------------------------------------------
# 4. SDDM background + theme images
# ----------------------------------------------------------------------------
def gen_sddm():
    td = mk(os.path.join(CHROOT, "usr/share/sddm/themes/FruitigerAero/assets"))
    src = Image.open(wp_path("daylight", "1920x1080")).convert("RGB")
    # Slight cool blue tint + soft vignette for readability
    arr = np.asarray(src, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2
    ny = (yy / h - 0.5) * 2
    vig = 1 - 0.28 * np.clip((nx ** 2 + ny ** 2) / 2, 0, 1)
    arr = arr * vig[..., None] * np.array([0.94, 0.98, 1.04])[None, None, :]
    arr = np.clip(arr, 0, 1)
    out = Image.fromarray((arr * 255).astype(np.uint8))
    out.save(os.path.join(td, "background.jpg"), quality=92, optimize=True)
    # logo
    shutil.copy(os.path.join(ASSETS, "logo-mark.png"), os.path.join(td, "logo.png"))
    shutil.copy(os.path.join(ASSETS, "logo-wordmark.png"), os.path.join(td, "wordmark.png"))


# ----------------------------------------------------------------------------
# 5. Plymouth assets
# ----------------------------------------------------------------------------
def gen_plymouth():
    td = mk(os.path.join(CHROOT, "usr/share/plymouth/themes/fruitiger-aero"))
    src = Image.open(wp_path("aqua", "1920x1080")).convert("RGB").filter(ImageFilter.GaussianBlur(10))
    arr = np.asarray(src, dtype=np.float32) / 255.0
    arr = arr * 0.42 + np.array([0.02, 0.13, 0.30])[None, None, :] * 0.58
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2
    ny = (yy / h - 0.5) * 2
    vig = 1 - 0.35 * np.clip((nx ** 2 + ny ** 2) / 2, 0, 1)
    arr = np.clip(arr * vig[..., None], 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8)).save(os.path.join(td, "background.png"), optimize=True)

    # logo with transparent bg from SVG at 220px
    rsvg(os.path.join(ASSETS, "logo-mark.svg"), os.path.join(td, "logo.png"), 220, 220)

    # progress box (glass track) and progress bar (glossy aqua fill) 560x16
    W, H = 560, 16
    box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle((0, 0, W - 1, H - 1), radius=H // 2, fill=(8, 40, 84, 150), outline=(190, 240, 255, 200), width=2)
    bd.rounded_rectangle((3, 3, W - 4, H // 2), radius=H // 4, fill=(255, 255, 255, 30))
    box.save(os.path.join(td, "progress_box.png"))
    bar = Image.new("RGBA", (W - 6, H - 6), (0, 0, 0, 0))
    bh = H - 6
    px = bar.load()
    for y in range(bh):
        t = y / max(bh - 1, 1)
        if t < 0.42:
            c = (int(220 + 35 * t / 0.42), 250, 255)
        else:
            k = (t - 0.42) / 0.58
            c = (int(120 - 80 * k), int(235 - 70 * k), 255)
        for x in range(W - 6):
            px[x, y] = (*c, 235)
    mask = Image.new("L", bar.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bar.size[0] - 1, bar.size[1] - 1), radius=bh // 2, fill=255)
    bar.putalpha(mask)
    bar.save(os.path.join(td, "progress_bar.png"))

    # optional droplet glow sprite
    d = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    dd = ImageDraw.Draw(d)
    dd.ellipse((10, 10, 54, 54), fill=(140, 230, 255, 90), outline=(255, 255, 255, 200), width=3)
    dd.ellipse((20, 17, 34, 29), fill=(255, 255, 255, 180))
    d.save(os.path.join(td, "bubble.png"))


# ----------------------------------------------------------------------------
# 6. Calamares branding images
# ----------------------------------------------------------------------------
def gen_calamares_images():
    td = mk(os.path.join(CHROOT, "etc/calamares/branding/fruitiger"))
    shutil.copy(os.path.join(ASSETS, "logo-mark.png"), os.path.join(td, "logo.png"))
    rsvg(os.path.join(ASSETS, "logo-mark.svg"), os.path.join(td, "productLogo.png"), 96, 96)

    # welcome.png 800x360: gradient glass banner with logo + wordmark
    W, H = 800, 360
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = yy / H
    arr[..., 0] = (12 + 40 * (1 - t)).astype(np.uint8)
    arr[..., 1] = (75 + 110 * (1 - t)).astype(np.uint8)
    arr[..., 2] = (145 + 90 * (1 - t)).astype(np.uint8)
    arr[..., 3] = 255
    im = Image.fromarray(arr, "RGBA")
    # bubble glows
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.ellipse((520, -60, 900, 320), fill=(160, 235, 255, 70))
    gd.ellipse((640, 180, 860, 400), fill=(200, 255, 240, 50))
    gl = gl.filter(ImageFilter.GaussianBlur(45))
    im.alpha_composite(gl)
    paste_logo(im, 170, (105, H // 2), shadow=True, glow=True)
    d = ImageDraw.Draw(im)
    d.text((210, 108), "Fruitiger OS", font=font(F_BOLD, 56), fill=(255, 255, 255, 255))
    d.text((214, 178), "1.0 Aero Edition", font=font(F_SEMI, 30), fill=(198, 246, 255, 255))
    d.text((215, 228), "Glass • Sky • Water • Nature", font=font(F_REG, 20), fill=(226, 248, 255, 230))
    # glass border
    d.rounded_rectangle((1, 1, W - 2, H - 2), radius=0, outline=(190, 240, 255, 200), width=3)
    im.convert("RGB").save(os.path.join(td, "welcome.png"), optimize=True)

    # slides 640x360: use wallpapers + overlay caption
    slides = [
        ("slide1.png", "daylight", "Fruitiger OS 1.0 Aero Edition", "A bright glassy desktop built on Debian 13 Trixie and KDE Plasma 6"),
        ("slide2.png", "ocean", "Fruitiger Aero design", "Original wallpapers, glass effects, custom sounds, icons and themes"),
        ("slide3.png", "nature", "Calamares installer", "Guided partitioning, user creation, timezone and bootloader setup"),
    ]
    for fname, key, title, sub in slides:
        base = Image.open(wp_path(key, "1920x1080")).convert("RGB").resize((640, 360), Image.LANCZOS).convert("RGBA")
        ov = Image.new("RGBA", (640, 360), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for y in range(360):
            a = int(210 * max(0.0, (y - 150) / 210) ** 1.2)
            od.line([(0, y), (640, y)], fill=(4, 34, 74, a))
        base.alpha_composite(ov)
        paste_logo(base, 56, (48, 44), shadow=True, glow=False)
        d = ImageDraw.Draw(base)
        d.text((84, 24), "Fruitiger OS", font=font(F_BOLD, 24), fill=(255, 255, 255, 255))
        d.text((84, 52), "1.0 Aero Edition", font=font(F_REG, 14), fill=(200, 244, 255, 255))
        d.text((30, 286), title, font=font(F_BOLD, 26), fill=(255, 255, 255, 255))
        d.text((30, 322), sub, font=font(F_REG, 15), fill=(220, 248, 255, 240))
        base.convert("RGB").save(os.path.join(td, fname), optimize=True)

    # product icon for app launcher / desktop
    d = mk(os.path.join(CHROOT, "usr/share/applications"))
    with open(os.path.join(d, "fruitiger-installer.desktop"), "w") as f:
        f.write("""[Desktop Entry]
Type=Application
Name=Install Fruitiger OS
Name[ru]=Установить Fruitiger OS
Comment=Install Fruitiger OS 1.0 Aero Edition to your computer
Comment[ru]=Установка Fruitiger OS 1.0 Aero Edition на компьютер
Exec=pkexec calamares
Icon=fruitiger-os-logo
Terminal=false
Categories=System;Settings;
StartupNotify=true
""")


def main():
    for fn in (gen_icons, gen_wallpapers, gen_grub, gen_syslinux, gen_sddm, gen_plymouth, gen_calamares_images):
        print("==", fn.__name__, flush=True)
        fn()
    print("branding assets done")


if __name__ == "__main__":
    main()
