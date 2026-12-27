"""Generate ForwardForge app icons: colorful gradient forge mark.

Diagonal blue -> violet -> pink -> orange gradient (same identity as the
web UI), bold white "F" with a spark, rounded corners. Writes every PWA
size plus a maskable 512 (extra padding for Android adaptive icons).
Run: python scripts/make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "forwardforge" / "static" / "icons"
STOPS = [(37, 99, 235), (124, 58, 237), (219, 39, 119), (249, 115, 22)]
SIZES = (72, 96, 128, 144, 152, 192, 384, 512)


def _lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _gradient(size):
    small = 64  # build tiny, upscale smooth — identical look, instant
    img = Image.new("RGB", (small, small))
    px = img.load()
    for y in range(small):
        for x in range(small):
            t = (x + y) / (2 * (small - 1))
            seg = min(int(t * (len(STOPS) - 1)), len(STOPS) - 2)
            local = t * (len(STOPS) - 1) - seg
            px[x, y] = _lerp(STOPS[seg], STOPS[seg + 1], local)
    return img.resize((size, size), Image.BICUBIC)


def _font(size):
    for name in ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        for base in ("/usr/share/fonts/truetype/dejavu/",
                     "/usr/share/fonts/truetype/liberation/"):
            p = Path(base) / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def make(size, maskable=False):
    scale = 4  # supersample for crisp edges
    s = size * scale
    img = _gradient(s).convert("RGBA")
    pad = int(s * (0.20 if maskable else 0.06))
    if not maskable:  # rounded corners on transparent background
        mask = Image.new("L", (s, s), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=255)
        img.putalpha(mask)
    d = ImageDraw.Draw(img)
    font = _font(int(s * (0.52 if maskable else 0.62)))
    d.text((s / 2, s / 2 - s * 0.02), "F", font=font, fill=(255, 255, 255, 255),
           anchor="mm", stroke_width=max(2, s // 90),
           stroke_fill=(255, 255, 255, 255))
    # spark: small white 4-point star top-right of the F
    cx, cy, r = s * 0.72, s * 0.26, s * 0.075
    d.polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
               (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
               (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
               (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)],
              fill=(255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for size in SIZES:
        make(size).save(OUT / f"icon-{size}.png")
    make(512, maskable=True).save(OUT / "icon-maskable-512.png")
    print(f"icons written to {OUT}: {sorted(p.name for p in OUT.glob('*.png'))}")


if __name__ == "__main__":
    main()
