"""Looks at a piece in place of an ear: loudness, balance, tones outside the game's five notes, colour, width, and a picture of everything."""
import subprocess

import numpy as np
from scipy import signal

from kit import RATE
from music_desk import KEY, NAMES, integrated, name, true_peak

OCTAVES = [40, 80, 160, 320, 640, 1280, 2560, 5120, 10240, 20480]


def spread(x):
    """Quiet to loud in LU, from ffmpeg's meter."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                         input=x.astype("<f4").tobytes(), capture_output=True).stderr.decode()
    tail = err[err.rfind("Integrated loudness"):]
    return float(tail.split("I:")[1].split()[0]), float(tail.split("LRA:")[1].split()[0])


def colour(x):
    """Density of each octave in dB against a warm curve that falls by 4.5 dB an octave from 100 Hz on; 0 at 160 to 640 Hz."""
    f, p = signal.welch(x.mean(axis=1), RATE, nperseg=8192)
    out = []
    for a, b in zip(OCTAVES, OCTAVES[1:]):
        k = (f >= a) & (f < b)
        out.append(10 * np.log10(p[k].mean() + 1e-20) + 4.5 * np.log2(max(np.sqrt(a * b), 100) / 100))
    out = np.array(out)
    return np.round(out - out[2:4].mean(), 1)


def outside(desk, longest=0.4):
    """Tones that are not D E G A C: how much of the playing they are, and the long ones between C4 and E6."""
    whole = sum((b - a) * f for a, b, p, f, _ in desk.notes)
    odd = [n for n in desk.notes if n[2] % 12 not in KEY]
    share = sum((b - a) * f for a, b, p, f, _ in odd) / max(whole, 1e-9)
    long = [f"{part} {name(p)} {b - a:.1f}s at {a:.0f}s force {f:.2f}" for a, b, p, f, part in odd if b - a > longest and 60 <= p <= 88]
    return share, long


def standing_out(desk, x, parts):
    """How clearly the tune is heard: for every longer tone of the given parts its strongest overtone of the first two against the strongest
    other tone from Eb4 to D7, in dB. Per section: how many tones, the middle, and the share that is covered by something else."""
    m, tones = x.mean(axis=1), []
    f = np.fft.rfftfreq(1 << 16, 1 / RATE)
    for a, b, p, _, part in desk.notes:
        if part not in parts or b - a < 0.25:
            continue
        y = m[int((a + 0.04) * RATE):][:int(min(b - a, 0.6) * RATE)]
        s = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 16))
        level = {q: s[np.abs(f - 440 * 2 ** ((q - 69) / 12)) < 440 * 2 ** ((q - 69) / 12) * 0.015].max() + 1e-9 for q in {*range(63, 99), p, p + 12}}
        tones.append((a, *(20 * np.log10(max(level[p], level[p + 12]) / max(level[q] for q in range(63, 99) if (q - p) % 12 not in own)) for own in ((0,), (0, 7)))))
    marks = [float(desk.time.at(desk.time.bar(b))) for _, b in desk.form] + [desk.seconds]
    for (title, _), a, b in zip(desk.form, marks, marks[1:]):
        v = np.array([g for t, *g in tones if a - 0.1 <= t < b])
        if len(v):
            (m, own), (c, less) = np.median(v, axis=0), 100 * np.mean(v < 0, axis=0)
            print(f"   {title:24} {len(v):3} tones, middle {m:5.1f} dB, covered {c:3.0f} %; without its own fifths {own:5.1f} dB, {less:3.0f} %")


def chroma(x, step=1.0):
    """How much of the sound between 110 and 2500 Hz lies on each of the twelve tones, second by second. Shape (seconds, 12), rows add up to 1."""
    m, n = x.mean(axis=1), 16384
    f = np.fft.rfftfreq(n, 1 / RATE)
    k = (f > 110) & (f < 2500)
    tone = 69 + 12 * np.log2(f[k] / 440)
    near, where = np.abs(tone - np.round(tone)) < 0.36, np.round(tone).astype(int) % 12
    out, w = [], np.hanning(n)
    for i in range(0, len(m) - n, int(step * RATE)):
        s = np.abs(np.fft.rfft(m[i:i + n] * w)[k]) ** 2
        row = np.bincount(where[near], s[near], 12)
        out.append(row)
    out = np.array(out)
    whole = out.sum(axis=1, keepdims=True)
    return np.where(whole > whole.max() * 0.002, out / (whole + 1e-12), 0)


def report(desk, bed, beat):
    """Prints everything that can be told in numbers."""
    both = bed + beat
    print(f"== {desk.title}: {desk.seconds:.0f} s, {desk.time.bpm * desk.time.unit:g} bpm")
    print("form   " + "  ".join(f"{n} {int(desk.time.at(desk.time.bar(a))) // 60}:{int(desk.time.at(desk.time.bar(a))) % 60:02}" for n, a in desk.form))
    for label, x in (("bed", bed), ("beat", beat), ("both", both)):
        i, lra = spread(x)
        c = np.corrcoef(x[:, 0], x[:, 1])[0, 1]
        print(f"{label:5} {integrated(x):6.1f} LUFS (meter {i}), range {lra:4.1f} LU, true peak {20 * np.log10(true_peak(x) + 1e-9):5.1f} dB, left/right {c:.2f}, colour {colour(x)}")
    for part, stem, loud, env, peak in sorted(desk.sheet, key=lambda s: (s[1], -s[2])):
        print(f"   {stem:4} {part:12} {loud:6.1f} LUFS  peak {20 * np.log10(peak + 1e-9):5.1f}  plays {np.mean(env > env.max() * 0.03) * 100:3.0f} %")
    share, long = outside(desk)
    print(f"outside the five tones: {share * 100:.1f} % of the playing; long ones in the middle: {long[:8]}")
    c = chroma(bed)
    mean = c.mean(axis=0) / c.mean(axis=0).sum()
    print("where the sound lies: " + " ".join(f"{NAMES[i]} {mean[i] * 100:.0f}%" for i in np.argsort(-mean)))
    odd = np.convolve(c[:, [i for i in range(12) if i not in KEY]].sum(axis=1), np.ones(3) / 3, "same")
    print("most outside the key: " + ", ".join(f"{k} s ({odd[k] * 100:.0f}% {NAMES[int(np.argmax(np.where([i in KEY for i in range(12)], 0, c[k])))]})" for k in np.argsort(-odd)[:6]))


def picture(desk, bed, beat, path):
    """Both stems as spectrograms with the form marked, loudness over time, and which part plays when."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(5, 1, figsize=(17, 19), gridspec_kw={"height_ratios": [2.2, 1.6, 0.9, 2.2, 2.6]})
    for ax, x, label in ((axes[0], bed, "bed"), (axes[1], beat, "beat")):
        f, t, s = signal.spectrogram(x.mean(axis=1), RATE, nperseg=4096, noverlap=1024, scaling="spectrum")
        p = 10 * np.log10(s + 1e-14)
        ax.pcolormesh(t, f[1:], p[1:], vmin=p.max() - 75, vmax=p.max(), cmap="magma", shading="auto", rasterized=True)
        ax.set(yscale="log", ylim=(40, 16000), ylabel=label)
    hop = RATE // 2
    for x, c in ((bed, "tab:blue"), (beat, "tab:orange"), (bed + beat, "k")):
        e = 10 * np.log10((x[:len(x) // hop * hop] ** 2).mean(axis=1).reshape(-1, hop).mean(axis=1) + 1e-9)
        axes[2].plot(np.arange(len(e)) / 2, e, c=c, lw=1)
    axes[2].set(ylim=(-60, -10), xlim=(0, desk.seconds))
    rows = np.array([20 * np.log10(e + 1e-7) for _, _, _, e, _ in desk.sheet])
    axes[3].imshow(rows, aspect="auto", extent=(0, rows.shape[1] / 2, len(rows), 0), vmin=-65, vmax=-20, cmap="viridis", interpolation="nearest")
    axes[3].set_yticks(np.arange(len(rows)) + 0.5, [s[0] for s in desk.sheet])
    for i, part in enumerate(sorted({n[4] for n in desk.notes})):
        mine = [n for n in desk.notes if n[4] == part]
        axes[4].hlines([n[2] + i * 0.1 for n in mine], [n[0] for n in mine], [n[1] for n in mine], colors=f"C{i}", lw=2.5, label=part)
    axes[4].set(xlim=(0, desk.seconds), yticks=[p for p in range(24, 96) if p % 12 in (2, 9)], yticklabels=[name(p) for p in range(24, 96) if p % 12 in (2, 9)])
    axes[4].legend(loc="upper right", fontsize=8, ncols=8)
    axes[4].grid(alpha=0.3)
    for ax in axes[:4]:
        for n, b in desk.form:
            at = float(desk.time.at(desk.time.bar(b)))
            ax.axvline(at, c="w" if ax is not axes[2] else "gray", lw=0.8)
            ax.text(at + 0.4, ax.get_ylim()[1] if ax is not axes[3] else 0, n, fontsize=8, va="top" if ax is not axes[3] else "bottom", color="w" if ax in axes[:2] else "k")
    fig.tight_layout()
    fig.savefig(path, dpi=75)
    plt.close(fig)
