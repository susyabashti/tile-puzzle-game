"""Holds the pictures of two builds against each other: python3 compare.py <folder before> <folder after>

For every picture: the mean difference and the largest one (of 255), and how much of the picture differs by more than 2 and by more
than 8. Differences up to 2 cannot be seen; those above 8 can, if there are enough of them next to each other. `patch` is the
largest mean difference of any square of 16 by 16 pixels, which finds a small thing that has changed in a large picture. `light` is how
bright the new picture is (of 255), and `where` the box, in pixels from the top left, that holds everything that differs by more than 8.
Where something large has changed, a map follows: how much each part of the picture differs, from . (not at all) over 1 to 9."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

before, after = Path(sys.argv[1]), Path(sys.argv[2])
print(f"{'picture':44} {'mean':>7} {'max':>5} {'>2':>8} {'>8':>8} {'patch':>7} {'light':>6}  where")
for a in sorted(before.rglob("*.png")):
    name = a.relative_to(before)
    b = after / name
    if not b.exists():
        print(f"{str(name):44} is missing")
        continue
    x, y = (np.asarray(Image.open(p).convert("RGB"), dtype=np.int16) for p in (a, b))
    d = np.abs(x - y).max(axis=2)
    h, w = (n // 16 * 16 for n in d.shape)
    patch = d[:h, :w].reshape(h // 16, 16, w // 16, 16).mean(axis=(1, 3)).max()
    rows, columns = np.nonzero(d > 8)
    where = f"{columns.min()},{rows.min()} to {columns.max()},{rows.max()}" if rows.size else ""
    print(f"{str(name):44} {d.mean():7.3f} {d.max():5d} {(d > 2).mean():8.3%} {(d > 8).mean():8.3%} {patch:7.2f} {y.mean():6.1f}  {where}")
    if patch > 50:
        rows, columns = 24, round(24 * 2 * w / h)
        part = [[d[i * h // rows:(i + 1) * h // rows, j * w // columns:(j + 1) * w // columns].mean() for j in range(columns)] for i in range(rows)]
        print("\n".join("    " + "".join("." if p < 1 else str(min(9, 1 + int(p / 16))) for p in row) for row in part))
