"""
image_utils.py
--------------
Utilities for loading, resizing, and generating placeholder images
for use in the Tkinter-based GUI.

All functions return tkinter.PhotoImage or PIL.ImageTk.PhotoImage objects
and handle missing/corrupt files gracefully.
"""

import os
import tkinter as tk
from typing import Optional, Tuple

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


# ── Internal helpers ──────────────────────────────────────────────────────────

def _make_placeholder_pil(width: int, height: int, text: str,
                           bg_color: str = "#2a2a3e",
                           text_color: str = "#888899") -> "Image":
    """
    Create a PIL Image placeholder with centered text.

    Parameters:
        width (int): Image width in pixels.
        height (int): Image height in pixels.
        text (str): Text to display in the center.
        bg_color (str): Background hex color.
        text_color (str): Text hex color.

    Returns:
        PIL.Image: Generated placeholder image.
    """
    img = Image.new("RGB", (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Draw a subtle border
    draw.rectangle([4, 4, width - 5, height - 5], outline="#444466", width=2)

    # Draw a simple person silhouette icon
    cx, cy = width // 2, height // 2 - 20
    draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill="#444466")
    draw.rectangle([cx - 28, cy + 20, cx + 28, cy + 55], fill="#444466")

    # Draw centered text
    lines = text.split("\n")
    line_height = 16
    y_start = cy + 65
    for i, line in enumerate(lines):
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
        except Exception:
            font = None

        if font:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_w = bbox[2] - bbox[0]
        else:
            text_w = len(line) * 7

        x = (width - text_w) // 2
        draw.text((x, y_start + i * line_height), line,
                  fill=text_color, font=font if font else None)
    return img


def _make_placeholder_tkinter(width: int, height: int) -> tk.PhotoImage:
    """
    Create a minimal tkinter PhotoImage placeholder (no PIL fallback).

    Parameters:
        width (int): Image width in pixels.
        height (int): Image height in pixels.

    Returns:
        tk.PhotoImage: A solid-color placeholder.
    """
    img = tk.PhotoImage(width=width, height=height)
    img.put("#2a2a3e", to=(0, 0, width, height))
    return img


# ── Public API ────────────────────────────────────────────────────────────────

def load_image(path: str, size: Tuple[int, int],
               placeholder_text: str = "No Photo") -> object:
    """
    Load an image from disk, resize it, and return a PhotoImage.

    Falls back to a generated placeholder if the file is missing or corrupt.

    Parameters:
        path (str): Absolute path to the image file.
        size (tuple): (width, height) to resize to.
        placeholder_text (str): Text shown in placeholder if file is missing.

    Returns:
        PIL.ImageTk.PhotoImage or tk.PhotoImage: Ready-to-use image object.
    """
    width, height = size

    if PIL_AVAILABLE:
        try:
            if path and os.path.isfile(path):
                img = Image.open(path).convert("RGB")
                img = img.resize((width, height), Image.LANCZOS)
                return ImageTk.PhotoImage(img)
        except Exception as e:
            print(f"[ImageUtils] Could not load image '{path}': {e}")

        # Return a PIL-based placeholder
        placeholder = _make_placeholder_pil(width, height, placeholder_text)
        return ImageTk.PhotoImage(placeholder)

    # PIL not available — use raw Tkinter placeholder
    try:
        if path and os.path.isfile(path):
            # Tkinter can only open GIF/PGM/PPM natively
            img = tk.PhotoImage(file=path)
            # Note: can't resize without PIL; just return as-is
            return img
    except Exception as e:
        print(f"[ImageUtils] Tkinter could not load image '{path}': {e}")

    return _make_placeholder_tkinter(width, height)


def load_genie_image(path: str, size: Tuple[int, int] = (200, 220)) -> object:
    """
    Load the professor/genie image with circular crop and decorative border.

    Falls back gracefully if PIL is unavailable or file is missing.

    Parameters:
        path (str): Absolute path to the genie/professor image.
        size (tuple): (width, height) of the output image.

    Returns:
        PIL.ImageTk.PhotoImage or tk.PhotoImage: Ready-to-use image object.
    """
    width, height = size

    if PIL_AVAILABLE:
        try:
            if path and os.path.isfile(path):
                img = Image.open(path).convert("RGBA")

                # Resize to fill square
                min_side = min(img.size)
                img = img.resize((min_side, min_side), Image.LANCZOS)

                # Circular crop mask
                mask = Image.new("L", img.size, 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse([0, 0, img.size[0], img.size[1]], fill=255)

                # Apply mask
                output = Image.new("RGBA", img.size, (0, 0, 0, 0))
                output.paste(img, mask=mask)
                output = output.resize((width, height), Image.LANCZOS)

                # Add glowing ring
                ringed = Image.new("RGBA", (width + 12, height + 12), (0, 0, 0, 0))
                ring_draw = ImageDraw.Draw(ringed)
                ring_draw.ellipse([0, 0, width + 11, height + 11],
                                  outline="#7c6af7", width=4)
                ringed.paste(output, (6, 6), output)

                return ImageTk.PhotoImage(ringed)

        except Exception as e:
            print(f"[ImageUtils] Could not load genie image '{path}': {e}")

        # Genie placeholder
        placeholder = _make_placeholder_pil(width, height, "Professor\nGenie",
                                            bg_color="#1e1e2e",
                                            text_color="#7c6af7")
        return ImageTk.PhotoImage(placeholder)

    return _make_placeholder_tkinter(width, height)


def load_person_result_image(path: str, size: Tuple[int, int] = (220, 220)) -> object:
    """
    Load a person's photo for the result/guess screen with rounded corners.

    Parameters:
        path (str): Absolute path to the person's photo.
        size (tuple): (width, height) for the result display.

    Returns:
        PIL.ImageTk.PhotoImage or tk.PhotoImage: Ready-to-use image object.
    """
    width, height = size

    if PIL_AVAILABLE:
        try:
            if path and os.path.isfile(path):
                img = Image.open(path).convert("RGB")

                # Crop to square from center
                w, h = img.size
                side = min(w, h)
                left = (w - side) // 2
                top = (h - side) // 2
                img = img.crop((left, top, left + side, top + side))
                img = img.resize((width, height), Image.LANCZOS)

                # Rounded corner mask
                radius = 18
                mask = Image.new("L", (width, height), 0)
                draw = ImageDraw.Draw(mask)
                draw.rounded_rectangle([0, 0, width, height], radius=radius, fill=255)

                output = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                output.paste(img.convert("RGBA"), mask=mask)
                return ImageTk.PhotoImage(output)

        except Exception as e:
            print(f"[ImageUtils] Could not load person image '{path}': {e}")

        placeholder = _make_placeholder_pil(width, height, "No Photo Available")
        return ImageTk.PhotoImage(placeholder)

    return load_image(path, size, "No Photo")


def load_thumbnail(path: str, size: Tuple[int, int] = (64, 64)) -> object:
    """
    Load a small square thumbnail for the roster/gallery view.

    Parameters:
        path (str): Absolute path to the image file.
        size (tuple): (width, height) for the thumbnail.

    Returns:
        PIL.ImageTk.PhotoImage or tk.PhotoImage: Ready-to-use thumbnail.
    """
    return load_image(path, size, "?")


def check_pil_available() -> bool:
    """
    Return whether Pillow (PIL) is installed and available.

    Returns:
        bool: True if PIL/Pillow is importable.
    """
    return PIL_AVAILABLE
