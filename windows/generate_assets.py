#!/usr/bin/env python3
"""
Generate placeholder installer assets (icon + wizard images) when real
assets are not yet provided. Uses only the Python standard library.
"""

import struct
from pathlib import Path

DIR = Path(__file__).parent


def _write_bmp(path: Path, width: int, height: int, rgb: tuple[int, int, int]) -> None:
    """Write a solid-colour BMP file (24-bit, no compression)."""
    row_size = (width * 3 + 3) & ~3
    pixel_data_size = row_size * height
    file_size = 54 + pixel_data_size

    with open(path, "wb") as f:
        # BMP header
        f.write(b"BM")
        f.write(struct.pack("<I", file_size))
        f.write(struct.pack("<HH", 0, 0))
        f.write(struct.pack("<I", 54))
        # DIB header (BITMAPINFOHEADER)
        f.write(struct.pack("<I", 40))
        f.write(struct.pack("<i", width))
        f.write(struct.pack("<i", height))
        f.write(struct.pack("<HH", 1, 24))
        f.write(struct.pack("<I", 0))  # no compression
        f.write(struct.pack("<I", pixel_data_size))
        f.write(struct.pack("<i", 2835))
        f.write(struct.pack("<i", 2835))
        f.write(struct.pack("<I", 0))
        f.write(struct.pack("<I", 0))
        # Pixel data (bottom-to-top, BGR)
        row = bytes([rgb[2], rgb[1], rgb[0]] * width)
        padding = b"\x00" * (row_size - width * 3)
        for _ in range(height):
            f.write(row + padding)


def _write_ico(path: Path, size: int, rgb: tuple[int, int, int]) -> None:
    """Write a minimal ICO file with a single BMP entry."""
    row_size = (size * 3 + 3) & ~3
    pixel_data_size = row_size * size
    mask_row = (size + 31) // 32 * 4
    mask_size = mask_row * size
    image_size = 40 + pixel_data_size + mask_size

    with open(path, "wb") as f:
        # ICO header
        f.write(struct.pack("<HHH", 0, 1, 1))
        # Entry
        f.write(struct.pack("BB", size if size < 256 else 0, size if size < 256 else 0))
        f.write(struct.pack("BB", 0, 0))
        f.write(struct.pack("<H", 1))
        f.write(struct.pack("<H", 24))
        f.write(struct.pack("<I", image_size))
        f.write(struct.pack("<I", 22))
        # DIB header (height doubled for ICO)
        f.write(struct.pack("<I", 40))
        f.write(struct.pack("<i", size))
        f.write(struct.pack("<i", size * 2))
        f.write(struct.pack("<HH", 1, 24))
        f.write(struct.pack("<I", 0))
        f.write(struct.pack("<I", pixel_data_size + mask_size))
        f.write(struct.pack("<i", 0))
        f.write(struct.pack("<i", 0))
        f.write(struct.pack("<I", 0))
        f.write(struct.pack("<I", 0))
        # Pixel data
        row = bytes([rgb[2], rgb[1], rgb[0]] * size)
        padding = b"\x00" * (row_size - size * 3)
        for _ in range(size):
            f.write(row + padding)
        # AND mask (all transparent)
        for _ in range(size):
            f.write(b"\x00" * mask_row)


def main() -> None:
    green = (76, 153, 76)
    dark = (34, 34, 34)

    ico_path = DIR / "setup_icon.ico"
    if not ico_path.exists():
        _write_ico(ico_path, 48, green)
        print(f"Created {ico_path}")

    wizard_path = DIR / "wizard_image.bmp"
    if not wizard_path.exists():
        _write_bmp(wizard_path, 164, 314, dark)
        print(f"Created {wizard_path}")

    small_path = DIR / "wizard_small_image.bmp"
    if not small_path.exists():
        _write_bmp(small_path, 55, 58, green)
        print(f"Created {small_path}")


if __name__ == "__main__":
    main()
