"""The bench that every sound of the game is made on: noise, filters, ringing bodies, rooms, a recorder and measuring tools.

Everything is mono or stereo float at 48 kHz; mono has the shape (n,), stereo (n, 2).
"""
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy import signal

RATE = 48_000
HERE = Path(__file__).resolve().parent
SOUNDS = HERE.parents[1] / "App/Resources/Sounds"
FLUID = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
GENERAL = "/usr/share/sounds/sf2/MuseScore_General_Full.sf2"


def dice(seed):
    """A source of chance that gives the same take every time."""
    return np.random.default_rng(seed)


def db(x):
    return 10 ** (np.asarray(x) / 20)


def count(seconds):
    return max(int(round(seconds * RATE)), 1)


def clock(seconds):
    return np.arange(count(seconds)) / RATE


# ---- shapes ----

def decay(seconds, t60, attack=0.0005):
    """Rises within `attack` and is 60 dB down after `t60` seconds."""
    t = clock(seconds)
    return np.minimum(1, t / max(attack, 1e-5)) * 10 ** (-3 * t / t60)


def fade(x, begin=0.0, end=0.01):
    """No click at either end."""
    x = np.array(x, dtype=float)
    a, b = min(count(begin), len(x)) if begin else 0, min(count(end), len(x)) if end else 0
    up, down = np.sin(np.linspace(0, np.pi / 2, a)) ** 2, np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    if x.ndim == 2:
        up, down = up[:, None], down[:, None]
    if a:
        x[:a] *= up
    if b:
        x[-b:] *= down
    return x


def put(into, x, at=0.0, gain=1.0):
    """Adds `x` to `into`, `at` seconds after its start. What runs over the end is lost."""
    k = int(round(at * RATE))
    if k < 0:
        x, k = x[-k:], 0
    n = min(len(x), len(into) - k)
    if n > 0:
        into[k:k + n] += x[:n] * gain
    return into


def pan(x, side):
    """Mono to stereo; -1 is left and 1 is right, with equal power."""
    a = (np.clip(side, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1)


# ---- noise and filters ----

def noise(seconds, rng, slope=0.0):
    """White noise, or with so many dB per octave: -3 is pink, -6 is brown."""
    n = count(seconds)
    x = rng.standard_normal(n)
    if slope:
        s = np.fft.rfft(x)
        f = np.maximum(np.fft.rfftfreq(n, 1 / RATE), 20)
        x = np.fft.irfft(s * (f / 1000) ** (slope / 6.0206), n)
    return x / max(np.std(x), 1e-9)


def _sos(kind, f, order):
    return signal.butter(order, np.clip(np.asarray(f) / (RATE / 2), 1e-4, 0.999), kind, output="sos")


def low(x, f, order=2):
    return signal.sosfilt(_sos("low", f, order), x, axis=0)


def high(x, f, order=2):
    return signal.sosfilt(_sos("high", f, order), x, axis=0)


def band(x, lo, hi, order=2):
    return high(low(x, hi, order), lo, order)


def _biquad(x, b, a):
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


def bell(x, f, gain, q=1.0):
    """Lifts or cuts the neighbourhood of `f` by `gain` dB."""
    A, w = 10 ** (gain / 40), 2 * np.pi * f / RATE
    k = np.sin(w) / (2 * q)
    return _biquad(x, [1 + k * A, -2 * np.cos(w), 1 - k * A], [1 + k / A, -2 * np.cos(w), 1 - k / A])


def shelf(x, f, gain, above=True):
    """Lifts or cuts everything above (or below) `f` by `gain` dB."""
    A, w = 10 ** (gain / 40), 2 * np.pi * f / RATE
    c, k = np.cos(w), np.sin(w) / np.sqrt(2)
    s = 1 if above else -1
    r = 2 * np.sqrt(A) * k
    b = [A * ((A + 1) + s * (A - 1) * c + r), -2 * s * A * ((A - 1) + s * (A + 1) * c), A * ((A + 1) + s * (A - 1) * c - r)]
    a = [(A + 1) - s * (A - 1) * c + r, 2 * s * ((A - 1) - s * (A + 1) * c), (A + 1) - s * (A - 1) * c - r]
    return _biquad(x, b, a)


def drive(x, amount=1.0):
    """Soft saturation: thickens a sound and rounds its peaks."""
    return np.tanh(x * amount) / np.tanh(amount)


# ---- ringing bodies ----

def modal(freqs, gains, t60s, seconds, rng=None):
    """A body that rings: one damped wave for each of its modes, started in phase by a blow (or anywhere, with `rng`)."""
    t = clock(seconds)
    out = np.zeros(len(t))
    for f, g, d in zip(freqs, gains, t60s):
        if f < RATE * 0.46 and abs(g) > 1e-6:
            n = min(len(t), count(d * 1.4))
            p = 0 if rng is None else rng.uniform(0, 2 * np.pi)
            out[:n] += g * np.sin(2 * np.pi * f * t[:n] + p) * 10 ** (-3 * t[:n] / d)
    return out


def blow(x, contact):
    """Strikes a body: smooths its answer by a contact of that many seconds. Hard on hard is 0.1 to 0.4 ms, heavy or soft 1 to 5 ms."""
    n = max(count(contact), 2)
    h = np.sin(np.linspace(0, np.pi, n + 2)[1:-1])
    return signal.fftconvolve(x, h / h.sum())[:len(x)]


# ---- rooms ----

def room(seconds, rng, bright=6000, wide=1.0, early=8, first=0.011, dark=0.45):
    """The answer of a space, stereo: some early echoes and a tail that dies away in `seconds`, high tones sooner than low ones."""
    n = count(seconds * 1.15)
    out = np.zeros((n, 2))
    edges = [90, 250, 600, 1400, 3200, 7000, 14000]
    for lo, hi in zip(edges, edges[1:]):
        t60 = seconds * (1 if hi < 700 else dark ** (np.log2(hi / 700) / 3))
        for c in range(2):
            out[:, c] += band(rng.standard_normal(n), lo, hi) * 10 ** (-3 * np.arange(n) / RATE / t60)
    out *= np.minimum(1, np.arange(n) / RATE / 0.02)[:, None]
    mid = out.mean(axis=1, keepdims=True)
    out = mid + (out - mid) * wide
    out /= np.sqrt((out ** 2).sum(axis=0)).mean()
    for i in range(early):
        k = int((first + 0.045 * (i / early) ** 1.3 + rng.uniform(0, 0.004)) * RATE)
        if k < n:
            out[k] += np.array([rng.uniform(0.2, 1), rng.uniform(0.2, 1)]) * 0.35 * (1 - i / early / 1.4) * rng.choice([-1, 1])
    return low(out, bright, 1)


def ring_in(x, space, wet=0.2, tail=None):
    """`x` heard in `space`, stereo. `tail` keeps no more than so many seconds after the end of `x`."""
    dry = x if x.ndim == 2 else np.stack([x, x], axis=1)
    out = np.stack([signal.fftconvolve(dry[:, c], space[:, c]) for c in range(2)], axis=1) * wet
    out[:len(dry)] += dry * (1 - wet * 0.5)
    return out if tail is None else fade(out[:len(dry) + count(tail)], 0, tail * 0.6)


# ---- sampled instruments ----

def play(notes, program=0, bank=0, font=GENERAL, seconds=None, drums=False, controls=()):
    """Plays (time, midi pitch, velocity 1...127, length) on a real, sampled instrument, without any room. Stereo.
    `controls` are (time, controller, value) or (time, 'bend', semitones -2...2)."""
    import tempfile
    import mido
    channel = 9 if drums else 0
    events = [(0, mido.Message("control_change", channel=channel, control=0, value=bank)), (0, mido.Message("program_change", channel=channel, program=program))]
    for at, pitch, velocity, length in notes:
        whole = int(round(pitch))
        events.append((at, mido.Message("note_on", channel=channel, note=whole, velocity=int(np.clip(velocity, 1, 127)))))
        events.append((at + max(length, 0.01), mido.Message("note_off", channel=channel, note=whole)))
    for at, what, value in controls:
        if what == "bend":
            events.append((at, mido.Message("pitchwheel", channel=channel, pitch=int(np.clip(value / 2 * 8191, -8192, 8191)))))
        else:
            events.append((at, mido.Message("control_change", channel=channel, control=what, value=int(np.clip(value, 0, 127)))))
    end = seconds or max(n[0] + n[3] for n in notes) + 3
    events.sort(key=lambda e: e[0])
    f, track, now = mido.MidiFile(ticks_per_beat=9600), mido.MidiTrack(), 0
    track.append(mido.MetaMessage("set_tempo", tempo=1_000_000))
    for at, m in events:
        tick = int(round(at * 9600))
        track.append(m.copy(time=max(0, tick - now)))
        now = max(now, tick)
    track.append(mido.MetaMessage("end_of_track", time=max(0, int(end * 9600) - now)))
    f.tracks.append(track)
    with tempfile.TemporaryDirectory() as d:
        f.save(f"{d}/a.mid")
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.6", "-r", str(RATE), "-O", "float", "-T", "wav", "-F", f"{d}/a.wav", font, f"{d}/a.mid"],
                       check=True, capture_output=True)
        out = load(f"{d}/a.wav")
    n = count(end)
    return out[:n] if len(out) >= n else np.pad(out, ((0, n - len(out)), (0, 0)))


# ---- recorder ----

def load(path):
    """Any sound file as stereo float."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(float)


def write(path, x, *options):
    """A sound file of the kind that its name says."""
    x = np.asarray(x, dtype="<f4")
    channels = 1 if x.ndim == 1 else 2
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", str(channels), "-i", "-", *options, str(path)], input=x.tobytes(), check=True)


def save(name, takes, to=SOUNDS, steps=None):
    """All takes of one sound behind each other in one lossless file, and where each begins and how long it is in a small sheet beside it.
    `steps` says how many of them belong to each step of a chain, for a sound that has steps."""
    assert steps is None or sum(steps) == len(takes), name
    wide = any(t.ndim == 2 for t in takes)
    takes = [np.stack([t, t], axis=1) if wide and t.ndim == 1 else t for t in takes]
    peak = max(np.abs(t).max() for t in takes)
    assert peak <= 1.0, f"{name} clips at {peak:.2f}"
    whole = np.concatenate(takes)
    write(Path(to) / f"{name}.flac", whole, "-sample_fmt", "s16", "-compression_level", "12")
    at, sheet = 0, []
    for t in takes:
        sheet.append([at, len(t)])
        at += len(t)
    (Path(to) / f"{name}.json").write_text(json.dumps({"channels": 2 if wide else 1, "takes": sheet} | ({"steps": steps} if steps else {})) + "\n")


# ---- measuring ----

def loudness(x, window=0.4):
    """The loudest moment in LUFS (ITU-R BS.1770 weighting) over `window` seconds. A sound shorter than that is measured as if silence followed."""
    y = x if x.ndim == 2 else x[:, None]
    y = np.pad(y, ((0, max(0, count(window) - len(y))), (0, 0)))
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], y, axis=0)
    y = signal.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y, axis=0)
    power = (y ** 2).sum(axis=1)
    c = np.concatenate([[0], np.cumsum(power)])
    n = count(window)
    return float(-0.691 + 10 * np.log10(max(((c[n:] - c[:-n]) / n).max(), 1e-12)))


def level(x, lufs, ceiling=0.89, window=0.4):
    """Brings the loudest moment of `x` to `lufs`; peaks above the ceiling are rounded off, not cut."""
    x = np.asarray(x) * db(lufs - loudness(x, window))
    over = np.abs(x) > ceiling * 0.75
    if over.any():
        knee = ceiling * 0.75
        x = np.where(over, np.sign(x) * (knee + (ceiling - knee) * np.tanh((np.abs(x) - knee) / (ceiling - knee))), x)
    return x


def measure(x):
    """What an ear would notice, in numbers."""
    m = x if x.ndim == 1 else x.mean(axis=1)
    m = m + 1e-12
    e = np.convolve(m ** 2, np.ones(96) / 96, "same")
    top, crest = int(np.argmax(e)), np.abs(m).max() / np.sqrt((m ** 2).mean())
    f, s = np.fft.rfftfreq(len(m), 1 / RATE), np.abs(np.fft.rfft(m)) ** 2
    whole = s.sum()

    def share(a, b):
        return round(float(10 * np.log10(max(s[(f >= a) & (f < b)].sum() / whole, 1e-9))), 1)

    def falls(by):
        later = np.nonzero(e[top:] < e[top] * 10 ** (-by / 10))[0]
        return round(float(later[0] / RATE), 3) if len(later) else None

    begins = np.nonzero(e > e[top] * 0.01)[0][0]
    return {
        "seconds": round(len(m) / RATE, 3), "peak": round(float(np.abs(x).max()), 3), "lufs": round(loudness(x), 1), "crest_db": round(float(20 * np.log10(crest)), 1),
        "attack_ms": round((top - begins) / RATE * 1000, 1), "falls_20db_s": falls(20), "falls_40db_s": falls(40), "centre_hz": round(float((f * s).sum() / whole)),
        "below_120": share(0, 120), "120_500": share(120, 500), "500_2k": share(500, 2000), "2k_5k": share(2000, 5000), "5k_10k": share(5000, 10000), "above_10k": share(10000, RATE),
    }


def picture(sounds, path, floor=-90):
    """Waves above, spectrograms below, side by side, for a look at what the ear cannot tell here. `sounds` is a dict of name to samples."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(sounds)
    fig, axes = plt.subplots(2, n, figsize=(3.4 * n, 5.2), squeeze=False, gridspec_kw={"height_ratios": [1, 2.4]})
    for i, (name, x) in enumerate(sounds.items()):
        m = x if x.ndim == 1 else x.mean(axis=1)
        axes[0][i].plot(np.arange(len(m)) / RATE, m, lw=0.4)
        axes[0][i].set(title=name, ylim=(-1, 1), xlim=(0, len(m) / RATE))
        f, t, s = signal.spectrogram(np.pad(m, (0, 512)), RATE, nperseg=512, noverlap=448, scaling="spectrum")
        p = 10 * np.log10(s + 1e-14)
        axes[1][i].pcolormesh(t, f[1:], p[1:], vmin=max(p.max(), floor) - 80, vmax=p.max(), cmap="magma", shading="auto")
        axes[1][i].set(yscale="log", ylim=(60, 20000))
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    plt.close(fig)


def save_loop(name, x, to=SOUNDS, rate="128k"):
    """A sound that goes round and round without a seam, compressed. `x` must already join up with its own beginning (see `close_loop`).
    Half a second of the other end is kept at both ends: any stretch of the right length then loops, wherever the decoder begins."""
    assert np.abs(x).max() <= 0.95, f"{name} is too loud"
    n = count(0.5)
    write(Path(to) / f"{name}.m4a", np.concatenate([x[-n:], x, x[:n]]), "-c:a", "aac", "-b:a", rate)
    (Path(to) / f"{name}.json").write_text(json.dumps({"channels": 1 if x.ndim == 1 else 2, "loop": [n, len(x)]}) + "\n")


def close_loop(x, seconds, over=1.0):
    """Cuts `seconds` out of a longer sound so that its end runs into its beginning, crossing over for `over` seconds."""
    n, k = count(seconds), count(over)
    assert len(x) >= n + k, "make it longer than the loop by the time it crosses over"
    out = np.array(x[:n])
    u = np.linspace(0, np.pi / 2, k)
    up, down = np.sin(u), np.cos(u)
    if x.ndim == 2:
        up, down = up[:, None], down[:, None]
    out[:k] = x[:k] * up + x[n:n + k] * down
    return out
