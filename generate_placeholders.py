"""
generate_placeholders.py
------------------------
Utility script to generate sample placeholder images for testing.

Run once to populate assets/people/ with placeholder images
so the app has something to display during development.

Usage:
    python generate_placeholders.py
"""

import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("Pillow not installed. Run: pip install Pillow")
    sys.exit(1)


COLORS_LIST = [
    ("#3a1c71", "#d76d77"),
    ("#1a3a5c", "#2d9cdb"),
    ("#1c3a1c", "#52b788"),
    ("#3a2c1c", "#f4a261"),
    ("#2c1c3a", "#9b59b6"),
    ("#1c2c3a", "#e74c3c"),
    ("#3a3a1c", "#f39c12"),
    ("#1c3a3a", "#1abc9c"),
]

PEOPLE = [
    "alex_rivera",
    "jordan_kim",
    "morgan_chen",
    "sam_patel",
    "taylor_brooks",
    "casey_martinez",
    "drew_thompson",
    "riley_johnson",
]


def generate_person_placeholder(name: str, bg1: str, bg2: str,
                                 size: tuple = (300, 300)) -> Image:
    """
    Generate a colorful gradient placeholder portrait for a person.

    Parameters:
        name (str): Person's filename (used to derive display name).
        bg1 (str): Top gradient color.
        bg2 (str): Bottom gradient color.
        size (tuple): Image dimensions.

    Returns:
        PIL.Image: Generated placeholder image.
    """
    w, h = size
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)

    # Simple vertical gradient
    r1, g1, b1 = int(bg1[1:3], 16), int(bg1[3:5], 16), int(bg1[5:7], 16)
    r2, g2, b2 = int(bg2[1:3], 16), int(bg2[3:5], 16), int(bg2[5:7], 16)
    for y in range(h):
        t = y / h
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Head circle
    cx, cy = w // 2, h // 2 - 20
    draw.ellipse([cx - 55, cy - 65, cx + 55, cy + 55],
                 fill=(255, 255, 255, 60))

    # Body
    draw.rectangle([cx - 65, cy + 50, cx + 65, cy + 130],
                   fill=(255, 255, 255, 40))

    # Name text
    display = name.replace("_", " ").title()
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), display, font=font)
    text_w = bbox[2] - bbox[0]
    draw.text(((w - text_w) // 2, h - 40), display,
              fill=(255, 255, 255), font=font)

    return img


def main():
    """Generate placeholder images for all sample people."""
    out_dir = os.path.join(os.path.dirname(__file__), "assets", "people")
    os.makedirs(out_dir, exist_ok=True)

    for i, person in enumerate(PEOPLE):
        bg1, bg2 = COLORS_LIST[i % len(COLORS_LIST)]
        img = generate_person_placeholder(person, bg1, bg2)
        path = os.path.join(out_dir, f"{person}.jpg")
        img.save(path, "JPEG", quality=90)
        print(f"  Created: {path}")

    # Also generate a professor genie placeholder
    genie_out = os.path.join(os.path.dirname(__file__), "assets", "professor_genie.png")
    if not os.path.exists(genie_out):
        genie = generate_person_placeholder(
            "professor_genie", "#0f0c29", "#302b63", size=(280, 280))
        genie.save(genie_out, "PNG")
        print(f"  Created: {genie_out}")
    else:
        print(f"  Skipped (exists): {genie_out}")

    print("\nDone! Run `python main.py` to launch ClassMind.")


if __name__ == "__main__":
    main()
