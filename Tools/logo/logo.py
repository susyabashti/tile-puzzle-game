"""logo.py <the logo as PNG> <logo.ktx>: packs the logo so that the graphics chip can use it as it is.

The colours are multiplied by the opacity as light, not as the numbers in the file, because that is how the game lays one picture
over another (flatFragment in App/Shaders/Interface.metal). All sizes are in the file, so nothing is worked out when the game
starts. Needs numpy, Pillow and astcenc.
"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

BLOCK = 5  # pixels across a block of 16 bytes
SRGB8_ALPHA8_ASTC_5x5, RGBA = 0x93D2, 0x1908


def to_light(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def read(path):
    p = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
    a = np.clip((p[..., 3:] - 0.02) / 0.96, 0, 1)  # the file has a faint haze around the logo and is nowhere quite solid
    p = np.concatenate([to_light(p[..., :3]) * a, a], 2)
    # A clear edge, or the sides would smear when the picture is drawn small. The size can be halved four times without a rest.
    h, w = (-(-(n + 8) // 16) * 16 for n in p.shape[:2])
    y, x = (h - p.shape[0]) // 2, (w - p.shape[1]) // 2
    return np.pad(p, ((y, h - p.shape[0] - y), (x, w - p.shape[1] - x), (0, 0)))


def halve(p):
    h, w = (max(n // 2, 1) for n in p.shape[:2])
    p = p[: h * 2, : w * 2]
    return p.reshape(h, p.shape[0] // h, w, p.shape[1] // w, 4).mean((1, 3))


def compress(p, folder):
    c = np.concatenate([to_srgb(p[..., :3]), p[..., 3:]], 2)
    Image.fromarray((c * 255 + 0.5).astype(np.uint8), "RGBA").save(folder / "level.png")
    subprocess.run(["astcenc", "-cs", folder / "level.png", folder / "level.astc", f"{BLOCK}x{BLOCK}", "-thorough", "-silent"], check=True)
    return (folder / "level.astc").read_bytes()[16:]


def main(source, target):
    levels, p = [], read(source)
    h, w = p.shape[:2]
    with tempfile.TemporaryDirectory() as folder:
        while True:
            levels.append(compress(p, Path(folder)))
            if p.shape[:2] == (1, 1):
                break
            p = halve(p)
    head = struct.pack("<12s13I", b"\xabKTX 11\xbb\r\n\x1a\n", 0x04030201, 0, 1, 0, SRGB8_ALPHA8_ASTC_5x5, RGBA, w, h, 0, 0, 1, len(levels), 0)
    Path(target).write_bytes(head + b"".join(struct.pack("<I", len(l)) + l for l in levels))
    print(f"{w} x {h}, {len(levels)} sizes, {Path(target).stat().st_size / 1e6:.2f} MB")


main(*sys.argv[1:])
