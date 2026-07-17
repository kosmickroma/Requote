"""Draw the fictional brand logo and flat-style product images with Pillow.

Everything is generated — no downloaded or third-party imagery anywhere.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from requote.branding import (ACCENT, DARK, PRIMARY, WORDMARK_MAIN,
                              WORDMARK_SUB)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()


def make_logo(out: Path):
    img = Image.new("RGBA", (900, 170), "white")
    d = ImageDraw.Draw(img)
    # ridge glyph: amber back peak, cyan front peaks
    d.polygon([(40, 130), (110, 45), (180, 130)], fill=ACCENT)
    d.polygon([(90, 130), (160, 30), (230, 130)], fill=PRIMARY)
    d.polygon([(180, 130), (230, 70), (280, 130)], fill=DARK)
    d.text((310, 40), WORDMARK_MAIN, font=font(56), fill=DARK)
    d.text((312, 108), " ".join(WORDMARK_SUB), font=font(28), fill=PRIMARY)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)


def make_device(out: Path, label: str, accent: str, ports: int = 3):
    w, h = 420, 300
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([40, 60, w - 40, h - 55], radius=18,
                        fill="#e5e7eb", outline="#9ca3af", width=3)
    d.rounded_rectangle([60, 82, w - 60, 140], radius=10, fill=DARK)
    d.text((72, 96), WORDMARK_MAIN, font=font(24), fill="white")
    d.rectangle([60, 148, w - 60, 158], fill=accent)
    for i in range(ports):
        d.ellipse([72 + i * 44, h - 115, 102 + i * 44, h - 85], fill="#374151",
                  outline="#111827", width=2)
    d.text((72, h - 48), label, font=font(22), fill=DARK)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)


PRODUCTS = [
    ("pr-aom.png",  "AOM 1550/200",  PRIMARY, 2),
    ("pr-rfd.png",  "RF DRIVER 200", ACCENT,  3),
    ("pr-edfa1.png","EDFA C 1W",     PRIMARY, 4),
    ("pr-edfa5.png","EDFA C/Y 5W",   DARK,    4),
    ("pr-pm.png",   "POWER METER",   ACCENT,  2),
    ("pr-es.png",   "ENERGY SENSOR", PRIMARY, 1),
    ("pr-wm.png",   "WAVEMETER",     DARK,    2),
    ("pr-bp.png",   "BEAM PROFILER", ACCENT,  2),
    ("pr-spec.png", "NIR SPEC",      PRIMARY, 3),
    ("pr-ldd.png",  "LD DRIVER 10A", DARK,    3),
    ("pr-tec.png",  "TEC CTRL 5A",   ACCENT,  3),
    ("pr-fsl.png",  "FS LASER 1030", PRIMARY, 4),
]

if __name__ == "__main__":
    make_logo(ROOT / "assets" / "brand" / "logo.png")
    for name, label, accent, ports in PRODUCTS:
        make_device(ROOT / "assets" / "products" / name, label, accent, ports)
    print(f"logo + {len(PRODUCTS)} product images written")
