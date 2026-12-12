"""Generate the app icon assets from a simple vector-like drawing."""

from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SIZE = 1024
RADIUS = 250

ICNS_TYPES = [
    (b"icp4", 16),
    (b"icp5", 32),
    (b"icp6", 64),
    (b"ic07", 128),
    (b"ic08", 256),
    (b"ic09", 512),
    (b"ic10", 1024),
    (b"ic11", 32),
    (b"ic12", 64),
    (b"ic13", 256),
    (b"ic14", 512),
]


def _gradient(size: int) -> Image.Image:
    image = Image.new("RGBA", (size, size))
    pixels = image.load()
    start = (141, 112, 255)
    end = (33, 212, 180)
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * (size - 1))
            pixels[x, y] = (
                int(start[0] + (end[0] - start[0]) * t),
                int(start[1] + (end[1] - start[1]) * t),
                int(start[2] + (end[2] - start[2]) * t),
                255,
            )
    return image


def build_icon() -> Image.Image:
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle(
        (50, 62, SIZE - 50, SIZE - 38), radius=RADIUS, fill=(5, 7, 12, 170)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(36))
    canvas.alpha_composite(shadow)

    background = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    bg_draw = ImageDraw.Draw(background)
    bg_draw.rounded_rectangle((42, 34, SIZE - 42, SIZE - 58), radius=RADIUS, fill=(17, 21, 33, 255))
    canvas.alpha_composite(background)

    gradient = _gradient(SIZE)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (82, 74, SIZE - 82, SIZE - 98), radius=RADIUS - 44, fill=255
    )
    canvas.paste(gradient, (0, 0), mask)

    draw = ImageDraw.Draw(canvas)
    triangle = [(430, 310), (720, 490), (430, 670)]
    draw.polygon(triangle, fill=(255, 255, 255, 255))
    draw.rounded_rectangle((388, 748, 636, 780), radius=16, fill=(255, 255, 255, 190))
    return canvas


def write_icns(icon: Image.Image, path: Path) -> None:
    chunks: list[bytes] = []
    for icon_type, size in ICNS_TYPES:
        buffer = io.BytesIO()
        icon.resize((size, size), Image.Resampling.LANCZOS).save(buffer, format="PNG")
        payload = buffer.getvalue()
        chunks.append(icon_type + struct.pack(">I", len(payload) + 8) + payload)
    body = b"".join(chunks)
    path.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    icon = build_icon()
    icon.save(ASSETS / "app_icon.png")
    icon.save(
        ASSETS / "app_icon.ico",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    write_icns(icon, ASSETS / "app_icon.icns")
    print(f"Wrote {ASSETS / 'app_icon.png'}")
    print(f"Wrote {ASSETS / 'app_icon.ico'}")
    print(f"Wrote {ASSETS / 'app_icon.icns'}")


if __name__ == "__main__":
    main()
