"""Says how smoothly a series of pictures runs: python3 steady.py <folder> [<folder> ...], each made with `--film`

What moves evenly, or changes its colour evenly, is in the middle between where it was before and where it is after. So for every picture
this holds the mean of its two neighbours against it. `mean` is that difference over the whole picture (of 255), `patch` the largest
mean of any square of 16 by 16 pixels, `jumps` the share of the picture that is off by more than 8. All three are the average over
the series, `worst` is the worst single picture and which one that is. Then the same by height, from the top of the picture to the bottom."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)


for folder in sys.argv[1:]:
    files = sorted(Path(folder).glob("film-*.png"))
    rows, parts, a, b = [], [], load(files[0]), load(files[1])
    for i in range(2, len(files)):
        c = load(files[i])
        d = np.abs((a + c) / 2 - b).max(axis=2)
        h, w = (n // 16 * 16 for n in d.shape)
        rows.append((d.mean(), d[:h, :w].reshape(h // 16, 16, w // 16, 16).mean(axis=(1, 3)).max(), (d > 8).mean() * 100))
        parts.append([p.mean() for p in np.array_split(d, 8)])
        a, b = b, c
    r, k = np.array(rows), int(np.argmax([x[2] for x in rows]))
    print(f"{folder}: {len(files)} pictures, mean {r[:, 0].mean():.3f}, patch {r[:, 1].mean():.1f}, jumps {r[:, 2].mean():.3f} %")
    print(f"  worst: picture {k + 1}, mean {r[k, 0]:.3f}, patch {r[k, 1]:.1f}, jumps {r[k, 2]:.3f} %")
    print("  from top to bottom:", " ".join(f"{x:.3f}" for x in np.array(parts).mean(axis=0)))
