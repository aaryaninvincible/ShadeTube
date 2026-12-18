#!/usr/bin/env python3
"""Draws the AaryanTube launcher icon (dark rounded square, gradient 'A' + play badge)."""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
S = 2048  # supersampled canvas

def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

def gradient(size, c1, c2, diagonal=True):
    w, h = size
    g = Image.new("RGB", (w, h))
    px = g.load()
    for y in range(h):
        for x in range(w):
            t = ((x / w) + (y / h)) / 2 if diagonal else y / h
            px[x, y] = lerp(c1, c2, t)
    return g

def fill_mask_with_gradient(mask, c1, c2):
    grad = gradient(mask.size, c1, c2)
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out

def rounded_mask(size, radius, box=None):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle(box or (0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return m

# --- background: rounded square, dark gradient with a faint glow
bg = fill_mask_with_gradient(rounded_mask((S, S), 460), (12, 15, 19), (27, 36, 48))
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((S * 0.42, -S * 0.22, S * 1.15, S * 0.55), fill=(90, 230, 170, 70))
glow = glow.filter(ImageFilter.GaussianBlur(180))
glow.putalpha(Image.composite(glow.getchannel("A"), Image.new("L", (S, S), 0), rounded_mask((S, S), 460)))
icon = Image.alpha_composite(bg, glow)

# --- the "A" monogram in a lime -> cyan gradient
font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 1250)
mask = Image.new("L", (S, S), 0)
md = ImageDraw.Draw(mask)
box = md.textbbox((0, 0), "A", font=font)
tw, th = box[2] - box[0], box[3] - box[1]
md.text(((S - tw) / 2 - box[0] - 70, (S - th) / 2 - box[1] - 40), "A", font=font, fill=255)
a_layer = fill_mask_with_gradient(mask, (221, 255, 71), (46, 226, 214))
icon = Image.alpha_composite(icon, a_layer)

# --- play badge bottom-right: dark disc with gradient ring and gradient triangle
cx, cy, r = int(S * 0.745), int(S * 0.755), int(S * 0.165)
ring = Image.new("L", (S, S), 0)
ImageDraw.Draw(ring).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
disc = Image.new("L", (S, S), 0)
ImageDraw.Draw(disc).ellipse((cx - r + 34, cy - r + 34, cx + r - 34, cy + r - 34), fill=255)
# dark disc with soft shadow
shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
shadow.paste((0, 0, 0, 140), (0, 0), disc.filter(ImageFilter.GaussianBlur(26)))
icon = Image.alpha_composite(icon, ImageChops.offset(shadow, 0, 18))
ring_grad = fill_mask_with_gradient(ring, (221, 255, 71), (46, 226, 214))
icon = Image.alpha_composite(icon, ring_grad)
dark_fill = Image.new("RGBA", (S, S), (0, 0, 0, 0))
dark_fill.paste((13, 17, 22, 255), (0, 0), disc)
icon = Image.alpha_composite(icon, dark_fill)
tri = Image.new("L", (S, S), 0)
tri_size = r * 0.62
pts = [(cx - tri_size * 0.52, cy - tri_size * 0.86), (cx - tri_size * 0.52, cy + tri_size * 0.86), (cx + tri_size * 0.92, cy)]
ImageDraw.Draw(tri).polygon(pts, fill=255)
tri_grad = fill_mask_with_gradient(tri, (221, 255, 71), (46, 226, 214))
icon = Image.alpha_composite(icon, tri_grad)

# --- subtle inner border
border = Image.new("RGBA", (S, S), (0, 0, 0, 0))
bd = ImageDraw.Draw(border)
bd.rounded_rectangle((10, 10, S - 11, S - 11), radius=452, outline=(255, 255, 255, 26), width=10)
icon = Image.alpha_composite(icon, border)

out = ROOT / "assets/branding"
out.mkdir(parents=True, exist_ok=True)
icon1024 = icon.resize((1024, 1024), Image.LANCZOS)
icon1024.save(out / "icon-1024.png")
for size, folder in ((256, "mipmap-xxxhdpi"), (128, "mipmap-xxhdpi")):
    d = ROOT / "android/app/src/main/res" / folder
    d.mkdir(parents=True, exist_ok=True)
    icon.resize((size, size), Image.LANCZOS).save(d / "ic_launcher.png")
print("icon written")
