#!/usr/bin/env python3
"""Draws the AaryanTube launcher icon assets:
- legacy ic_launcher.png (rounded square, dark bg, lime->cyan 'A' + play badge)
- adaptive icon layers: foreground / background / monochrome (108dp canvas, 432px xxxhdpi)
"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
S = 2048  # supersampled canvas
LIME = (221, 255, 71)
CYAN = (46, 226, 214)
BG_TOP = (12, 15, 19)
BG_BOTTOM = (27, 36, 48)
DARK = (13, 17, 22)
FONT = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 1250)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def gradient(size, c1, c2):
    w, h = size
    g = Image.new("RGB", (w, h))
    px = g.load()
    for y in range(h):
        for x in range(w):
            t = ((x / w) + (y / h)) / 2
            px[x, y] = lerp(c1, c2, t)
    return g


def fill_with_gradient(mask, c1, c2):
    grad = gradient(mask.size, c1, c2)
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out


def rounded_mask(size, radius, box=None):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box or (0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return m


def glyph_masks(size=S):
    """Returns (a_mask, ring_mask, inner_disc_mask, tri_mask) on a size x size canvas."""
    a = Image.new("L", (size, size), 0)
    ad = ImageDraw.Draw(a)
    box = ad.textbbox((0, 0), "A", font=FONT)
    tw, th = box[2] - box[0], box[3] - box[1]
    ad.text(((size - tw) / 2 - box[0] - size * 0.034, (size - th) / 2 - box[1] - size * 0.02), "A", font=FONT, fill=255)

    cx, cy, r = int(size * 0.745), int(size * 0.755), int(size * 0.165)
    ring = Image.new("L", (size, size), 0)
    ImageDraw.Draw(ring).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    disc = Image.new("L", (size, size), 0)
    ImageDraw.Draw(disc).ellipse((cx - r + 34, cy - r + 34, cx + r - 34, cy + r - 34), fill=255)
    tri = Image.new("L", (size, size), 0)
    ts = r * 0.62
    ImageDraw.Draw(tri).polygon(
        [(cx - ts * 0.52, cy - ts * 0.86), (cx - ts * 0.52, cy + ts * 0.86), (cx + ts * 0.92, cy)], fill=255
    )
    return a, ring, disc, tri


def compose_full():
    bg = fill_with_gradient(rounded_mask((S, S), 460), BG_TOP, BG_BOTTOM)
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((S * 0.42, -S * 0.22, S * 1.15, S * 0.55), fill=(90, 230, 170, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    glow.putalpha(Image.composite(glow.getchannel("A"), Image.new("L", (S, S), 0), rounded_mask((S, S), 460)))
    icon = Image.alpha_composite(bg, glow)

    a, ring, disc, tri = glyph_masks()

    icon = Image.alpha_composite(icon, fill_with_gradient(a, LIME, CYAN))

    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 140), (0, 0), disc.filter(ImageFilter.GaussianBlur(26)))
    icon = Image.alpha_composite(icon, ImageChops.offset(shadow, 0, 18))

    icon = Image.alpha_composite(icon, fill_with_gradient(ring, LIME, CYAN))
    dark_fill = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dark_fill.paste(DARK + (255,), (0, 0), disc)
    icon = Image.alpha_composite(icon, dark_fill)
    icon = Image.alpha_composite(icon, fill_with_gradient(tri, LIME, CYAN))

    border = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle((10, 10, S - 11, S - 11), radius=452, outline=(255, 255, 255, 26), width=10)
    return Image.alpha_composite(icon, border)


def compose_foreground(mono=False):
    """Glyph + badge scaled into the adaptive icon's safe zone (central ~63% of a 108dp canvas)."""
    a, outer, disc, tri = glyph_masks()
    if mono:
        # themed icon: white silhouette; A + badge disc with the play triangle punched out
        alpha = ImageChops.subtract(ImageChops.lighter(a, outer), tri)
        glyph = Image.new("RGBA", (S, S), (255, 255, 255, 0))
        glyph.putalpha(alpha)
    else:
        glyph = Image.alpha_composite(fill_with_gradient(a, LIME, CYAN), fill_with_gradient(outer, LIME, CYAN))
        inner = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        inner.paste(DARK + (255,), (0, 0), disc)
        glyph = Image.alpha_composite(glyph, inner)
        glyph = Image.alpha_composite(glyph, fill_with_gradient(tri, LIME, CYAN))

    bbox = glyph.getbbox()
    content = glyph.crop(bbox)
    cw, ch = content.size
    # fit content within 60% of the 108dp canvas so nothing is clipped by any launcher mask
    target = int(S * 0.60)
    scale = target / max(cw, ch)
    nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
    content = content.resize((nw, nh), Image.LANCZOS)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.alpha_composite(content, ((S - nw) // 2, (S - nh) // 2))
    return out


def compose_background():
    bg = fill_with_gradient(Image.new("L", (S, S), 255), BG_TOP, BG_BOTTOM)
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((S * 0.42, -S * 0.22, S * 1.15, S * 0.55), fill=(90, 230, 170, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    return Image.alpha_composite(bg, glow)


def main():
    out_brand = ROOT / "assets/branding"
    out_brand.mkdir(parents=True, exist_ok=True)

    full = compose_full()
    full.resize((1024, 1024), Image.LANCZOS).save(out_brand / "icon-1024.png")

    res = ROOT / "android/app/src/main/res"
    legacy = {"mipmap-xxxhdpi": 256, "mipmap-xxhdpi": 128, "mipmap-xhdpi": 96, "mipmap-hdpi": 72, "mipmap-mdpi": 48}
    layers = {"mipmap-xxxhdpi": 432, "mipmap-xxhdpi": 324, "mipmap-xhdpi": 216, "mipmap-hdpi": 162, "mipmap-mdpi": 108}

    fg = compose_foreground(False)
    mono = compose_foreground(True)
    bg = compose_background()

    for folder, size in legacy.items():
        d = res / folder
        d.mkdir(parents=True, exist_ok=True)
        full.resize((size, size), Image.LANCZOS).save(d / "ic_launcher.png")
        lsize = layers[folder]
        fg.resize((lsize, lsize), Image.LANCZOS).save(d / "ic_launcher_foreground.png")
        bg.resize((lsize, lsize), Image.LANCZOS).save(d / "ic_launcher_background.png")
        mono.resize((lsize, lsize), Image.LANCZOS).save(d / "ic_launcher_monochrome.png")

    # notification small icon: 24dp white silhouette, 108px xxhdpi
    d = res / "drawable-xxhdpi"
    d.mkdir(parents=True, exist_ok=True)
    mono.resize((108, 108), Image.LANCZOS).save(d / "ic_notification.png")
    print("icon assets written")


if __name__ == "__main__":
    main()
