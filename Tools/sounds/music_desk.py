"""Time, notes and the mixing desk for the music.

A piece writes its tunes as text, a player (`Hand`) makes them human, the band in `music_band.py` turns them into sound,
and the `Desk` puts every part in its place: level, tone, side, room, and how loud it is in each bar.
"""
import hashlib
import pickle
import tempfile
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy import ndimage, signal

from kit import RATE, bell, count, db, dice, high, low, room, shelf

CACHE = Path(tempfile.gettempdir()) / "music/cache"
LEAD = 0.5
KEY = {2, 4, 7, 9, 0}
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "G#", "A", "Bb", "B"]


def cached(make, *key):
    """The answer of `make()`, kept on disk under everything it depends on."""
    path = CACHE / (hashlib.sha256(pickle.dumps(key)).hexdigest()[:24] + ".npy")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        rough = path.with_suffix(f".{np.random.randint(1 << 30)}.tmp.npy")
        x = np.asarray(make(), dtype=np.float32)
        assert np.isfinite(x).all(), key[0]
        np.save(rough, x)
        rough.replace(path)
    return np.load(path)


# ---- notes as text ----

class Note(NamedTuple):
    """One tone: where it begins and how long it is in beats, how strong from 0 to 1, and how it is played."""
    beat: float
    pitch: int
    length: float
    force: float = 0.6
    mark: str = ""


def midi(name):
    """'Eb4' is 63."""
    return 12 * (int(name[-1]) + 1) + STEPS[name[0]] + name.count("#") - name[1:].count("b")


def name(pitch):
    return f"{NAMES[int(round(pitch)) % 12]}{int(round(pitch)) // 12 - 1}"


def phrase(text, start=0.0, force=0.6, shift=0, bar=None):
    """Reads 'A4:2 G4:.5* r:1 D3+A3:4': tones, lengths in beats, rests, chords. Marks behind the length: ! strong, ? soft, / slide into it,
    * short tone above before it, , short tone below before it, % a turn, ~ a trill towards its end. With `bar`, every | must stand on a bar line."""
    notes, beat = [], start
    for word in text.split():
        if word == "|":
            assert bar is None or abs((beat - start) / bar - round((beat - start) / bar)) < 1e-6, f"bar line at beat {beat - start}: {text}"
            continue
        names, rest = word.split(":")
        digits = rest.rstrip("!?/*,%~")
        mark = rest[len(digits):]
        length = eval(digits, {}) if "/" in digits else float(digits)
        if names != "r":
            f = force * (1.25 if "!" in mark else 0.75 if "?" in mark else 1)
            notes += [Note(beat, midi(p) + shift, length, f, mark) for p in names.split("+")]
        beat += length
    return notes


def spell(notes):
    """A tune as text again, with its rests, to be looked at."""
    out, end = [], None
    for n in sorted(notes):
        if end is not None and n.beat > end + 0.01:
            out.append(f"({n.beat - end:g})")
        out.append(f"{name(n.pitch)}:{n.length:g}")
        end = n.beat + n.length
    return " ".join(out)


def moved(notes, beats=0.0, tones=0, force=1.0, stretch=1.0):
    """The same tune elsewhere, higher, softer or slower."""
    first = min(n.beat for n in notes)
    return [n._replace(beat=first + (n.beat - first) * stretch + beats, length=n.length * stretch, pitch=n.pitch + tones, force=n.force * force) for n in notes]


def swell(notes, rise=0.55, depth=0.3):
    """Breathes over a phrase: grows towards `rise` of its length and falls again, and higher tones are a little stronger."""
    if not notes:
        return notes
    a, b = min(n.beat for n in notes), max(n.beat + n.length for n in notes)
    mean = np.mean([n.pitch for n in notes])
    out = []
    for n in notes:
        u = (n.beat - a) / max(b - a, 1e-6)
        arc = u / rise if u < rise else (1 - u) / (1 - rise)
        out.append(n._replace(force=n.force * (1 - depth + depth * np.sin(arc * np.pi / 2) + 0.012 * (n.pitch - mean))))
    return out


# ---- figures ----

def steps(text, start, step=0.5, length=None, force=0.5):
    """Reads 'G3 . D4! A4?': one tone or chord for each step, a dot is a rest, ! and ? as in `phrase`."""
    out = []
    for i, w in enumerate(text.replace("|", " ").split()):
        if w != ".":
            out += phrase(f"{w.rstrip('!?*,%')}:{length or step}{w[len(w.rstrip('!?*,%')):]}", start + i * step, force)
    return out


def only(notes, time, *spans):
    """What is played in the given (first, last) bars; the rest is silent."""
    return [n for n in notes if any(time.bar(a) <= n.beat + 0.01 < time.bar(b + 1) for a, b in spans)]


def cells(book, time, codes, first=1):
    """One figure out of a book for each bar, by its letter; a dot is an empty bar."""
    return [n for i, c in enumerate(codes.replace(" ", "")) if c != "." for n in phrase(book[c], time.bar(first + i))]


def loosen(notes, rng, drop=0.1, grace=0.08, strong=1.0, keep=0.99):
    """The same figure is never played twice alike: weak tones are left out at times, others get a grace. Tones on every `strong`th beat are leant on."""
    out = []
    for n in notes:
        on = abs(n.beat / strong - round(n.beat / strong)) < 0.01
        if not on and rng.random() < drop and n.length < keep:
            continue
        out.append(n._replace(force=n.force * (1.12 if on else 0.86) * rng.uniform(0.88, 1.1), mark=n.mark + ("," if rng.random() < grace else "")))
    return out


def ripple(beat, beats, low, top, each, rng, force=0.4):
    """Runs up and down through the five tones like water over steps, swelling once."""
    ladder = [p for p in range(low, top + 1) if p % 12 in KEY]
    place, way, out = rng.uniform(0, 2), 1, []
    for i in range(int(beats / each)):
        u = i * each / beats
        out.append(Note(beat + i * each, ladder[int(np.clip(round(place), 0, len(ladder) - 1))], each * 2.5, force * (0.45 + 0.55 * np.sin(np.pi * u)) * rng.uniform(0.85, 1.1)))
        place += way * (1 if rng.random() < 0.82 else 2)
        if place >= len(ladder) - 1 or (way > 0 and rng.random() < 0.05):
            way = -1
        if place <= 0:
            way = 1
    return out


# ---- time ----

class Time:
    """Beats to seconds. `tempo` are (bar, factor) for slowing down, `feel` how late each part of a beat comes, in seconds; `unit` is the beat in quarters."""

    def __init__(self, bpm, beats, tempo=((1, 1.0),), feel=(0, 0, 0, 0), unit=1.0):
        self.bpm, self.beats, self.feel, self.unit = bpm, beats, np.array(feel), unit
        self.grid = np.arange(0, 300 * beats, 1 / 32)
        factor = np.interp(self.grid, [(b - 1) * beats for b, _ in tempo], [f for _, f in tempo])
        self.seconds = LEAD + np.concatenate([[0], np.cumsum(60 / bpm / 32 / factor)[:-1]])

    def bar(self, n):
        return (n - 1) * self.beats

    def at(self, beat):
        """Seconds of a beat, exact."""
        return np.interp(beat, self.grid, self.seconds)

    def groove(self, beat):
        """Seconds of a beat as this band feels it."""
        part = (beat % 1) * len(self.feel)
        k = int(round(part))
        return float(self.at(beat)) + (self.feel[k % len(self.feel)] if abs(part - k) < 0.02 else 0)


class Hand:
    """A player: a little ahead or behind, drifting slowly, never exact."""

    def __init__(self, time, seed, late=0.0, loose=0.005):
        self.time, self.rng, self.late, self.loose, self.drift = time, dice(seed), late, loose, 0.0

    def when(self, beat):
        self.drift = 0.85 * self.drift + self.rng.normal(0, self.loose * 0.45)
        return max(self.time.groove(beat) + self.late + self.drift + self.rng.normal(0, self.loose * 0.4), 0.0)

    def touch(self, force, spread=0.08):
        return float(np.clip(force * (1 + self.rng.normal(0, spread)), 0.03, 1.0))


# ---- loudness of a whole piece ----

BREATH = dice(0).standard_normal((4099, 2)) * 1e-9


def awake(x):
    """Lays the faintest hiss (-180 dB) under silence: filters slow down twentyfold on numbers that shrink to nothing."""
    return x + (np.resize(BREATH, x.shape) if x.ndim == 2 else np.resize(BREATH[:, 0], len(x)))


def round_off(x, top):
    """Rounds off peaks above `top`, so that a sharp stroke does not eat up the room of all others."""
    knee = top * 0.6
    over = np.abs(x) > knee
    x[over] = np.sign(x[over]) * (knee + (top - knee) * np.tanh((np.abs(x[over]) - knee) / (top - knee)))
    return x


EAR = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, 0.73248077421585], [1, -2, 1, 1, -1.99004745483398, 0.99007225036621]])


def moments(x):
    """Power of every 0.4 s, four times as often, weighed as ITU-R BS.1770 wants it."""
    x = x if x.ndim == 2 else np.stack([x, x], axis=1)
    y = signal.sosfilt(EAR, np.ascontiguousarray(awake(x).T), axis=1)
    c = np.concatenate([[0], np.cumsum(np.einsum("ij,ij->j", y, y))])
    n, hop = count(0.4), count(0.1)
    k = np.arange(0, len(c) - n, hop)
    return (c[k + n] - c[k]) / n


def integrated(x):
    """Loudness of a whole piece in LUFS, with both gates; silence and far softer passages do not count."""
    p = moments(x)
    p = p[p > 10 ** ((-70 + 0.691) / 10)]
    if not len(p):
        return -99.0
    p = p[p > p.mean() / 10]
    return float(-0.691 + 10 * np.log10(p.mean()))


# ---- shaping ----

def squeeze(x, over=-24.0, ratio=2.0, attack=0.02, release=0.25):
    """A gentle compressor for a whole bus; the loudest side rules both. `over` in dB full scale of the short-time level."""
    hop = 96
    n = len(x) // hop
    p = (x[:n * hop] ** 2).max(axis=1) if x.ndim == 2 else x[:n * hop] ** 2
    lev = 10 * np.log10(p.reshape(n, hop).mean(axis=1) + 1e-12)
    want = np.minimum(0, (over - lev) * (1 - 1 / ratio))
    a, r = np.exp(-hop / RATE / attack), np.exp(-hop / RATE / release)
    out, g = np.empty(n), 0.0
    for i, w in enumerate(want):
        g = (a if w < g else r) * g + (1 - (a if w < g else r)) * w
        out[i] = g
    gain = db(np.interp(np.arange(len(x)), np.arange(n) * hop + hop / 2, out))
    return x * (gain[:, None] if x.ndim == 2 else gain)


def true_peak(x):
    """The highest point between the samples, too."""
    return max(np.abs(signal.resample_poly(x[a:a + RATE * 10], 4, 1, axis=0)).max() for a in range(0, len(x), RATE * 10))


def limit(x, ceiling=-3.2):
    """Bends the volume down just before a peak instead of cutting it."""
    top, hop = db(ceiling), 48
    n = len(x) // hop + 1
    y = np.abs(np.pad(x, ((0, n * hop - len(x)), (0, 0)))).max(axis=1).reshape(n, hop).max(axis=1)
    need = ndimage.minimum_filter1d(np.minimum(1, top / np.maximum(y, 1e-9)), 13)
    soft = signal.windows.hann(13)
    gain = np.minimum(np.convolve(np.pad(need, 6, mode="edge"), soft / soft.sum(), "valid"), 1)
    return x * np.interp(np.arange(len(x)), np.arange(n) * hop + hop / 2, gain)[:, None]


def even(x, share=0.5, over=9.0, last=16.0):
    """The gain, sample by sample, that takes `share` of the way out of slow swells, over about `over` seconds: a soft beginning
    must still be heard under breaking stone. The end is left alone, so that it can fade."""
    p = ndimage.gaussian_filter1d(moments(x), over / 0.1 / 2.355, mode="nearest")
    lev = -0.691 + 10 * np.log10(p + 1e-12)
    keep = max(len(lev) - int(last / 0.1), 1)
    gain = np.clip((np.percentile(lev[:keep], 70) - lev) * share, -3, 6)
    gain[keep:] = gain[keep - 1]
    return db(np.interp(np.arange(len(x)) / RATE, np.arange(len(gain)) * 0.1 + 0.2, gain))[:, None]


def wide(x, amount):
    """More or less than its own width; what lies below 150 Hz stays in the middle."""
    mid, side = x.mean(axis=1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2
    side = high(side, 150, 1) * amount
    return np.concatenate([mid + side, mid - side], axis=1)


class Desk:
    """Takes in the parts of a piece and gives out its two stems."""

    def __init__(self, title, time, bars, form, seed=1, hall=3.2, wood=0.55, echo=0.75, tail=5.0):
        self.title, self.time, self.bars, self.form = title, time, bars, form
        self.seconds = float(np.ceil(time.at(time.bar(bars + 1)) + tail))
        self.n = count(self.seconds)
        r = dice(seed)
        self.spaces = {"hall": low(high(room(hall, r, bright=4200, wide=1.2, early=5, first=0.03, dark=0.42), 140), 5000, 1),
                       "wood": high(room(wood, r, bright=6500, wide=0.9, early=10, first=0.006, dark=0.6), 110, 1)}
        self.echo = echo * 60 / time.bpm
        self.buses = {(stem, bus): np.zeros((self.n, 2)) for stem in ("bed", "beat") for bus in ("dry", "hall", "wood", "echo")}
        self.sheet, self.notes = [], []
        self.arc, self.light, self.sparkle, self.tune = ((1, 0),), 5.0, 1.4, []

    def log(self, part, notes, scale=True):
        """Remembers which tones were played, for the checks: (seconds, seconds, pitch, force, part)."""
        if scale:
            self.notes += [(float(self.time.at(n.beat)), float(self.time.at(n.beat + n.length)), n.pitch, n.force, part) for n in notes]

    def curve(self, points):
        """A line through (bar, dB) for every sample."""
        t = [float(self.time.at(self.time.bar(b))) for b, _ in points]
        return db(np.interp(np.arange(0, self.n + 960, 480) / RATE, t, [g for _, g in points]))

    def add(self, part, x, lufs, stem="bed", cut=None, top=None, eq=(), side=None, width=1.0, hall=0.0, wood=0.0, echo=0.0, ride=None, crest=19.0):
        """Puts a part into the mix. `cut` and `top` are its lowest and highest frequency, `eq` (Hz, dB, q), `ride` (bar, dB).
        Peaks more than `crest` dB above its loudness are rounded off."""
        x = np.asarray(x, dtype=float)
        x = awake(np.pad(x[:self.n], ((0, max(0, self.n - len(x))),) + ((0, 0),) * (x.ndim - 1)))
        x = high(x, cut) if cut else x
        x = low(x, top) if top else x
        for f, g, q in eq:
            x = bell(x, f, g, q)
        if x.ndim == 1:
            x = np.stack([x, x], axis=1)
        if width != 1:
            x = wide(x, width)
        if side:
            x = x * np.array([np.cos((side + 1) * np.pi / 4), np.sin((side + 1) * np.pi / 4)]) * np.sqrt(2)
        x = round_off(x * db(lufs - integrated(x)), db(lufs + crest))
        if ride:
            c = self.curve(ride)
            x = x * np.interp(np.arange(self.n), np.arange(len(c)) * 480, c)[:, None]
        for bus, amount in (("dry", 1.0), ("hall", hall), ("wood", wood), ("echo", echo)):
            if amount:
                self.buses[stem, bus] += x * amount
        hop = RATE // 2
        env = np.sqrt((x[:self.n // hop * hop] ** 2).mean(axis=1).reshape(-1, hop).mean(axis=1))
        self.sheet.append((part, stem, integrated(x) if ride else lufs, env, float(np.abs(x).max())))

    def stem(self, which):
        """Everything of one stem in its rooms, softly glued together."""
        dry = self.buses[which, "dry"]
        out = dry.copy()
        e, k = self.buses[which, "echo"], count(self.echo)
        if e.any():
            e = awake(e)
            turn = np.zeros_like(e)
            for i in range(1, 5):
                back = low(high(e[:self.n - i * k], 250, 1), 3200 / i ** 0.4, 1) * 0.5 ** i
                turn[i * k:] += back[:, ::-1] if i % 2 else back
            out += turn
            self.buses[which, "hall"] = self.buses[which, "hall"] + turn * 0.35
        for bus, space in self.spaces.items():
            s = self.buses[which, bus]
            if s.any():
                out += np.stack([signal.fftconvolve(s[:, c], space[:, c])[:self.n] for c in range(2)], axis=1)
        return high(awake(out), 28)

    def master(self, bed=-23.0, both=-21.0, glue=2.0, warmth=0.6):
        """The two finished stems: glued, warmed, at their loudness, without peaks above -2 dB, and silent at both ends.
        `arc` (bar, dB) shapes the whole piece, `light` is how much is added above 1500 Hz, in dB,
        and `sparkle` how much of a new octave is made on top of what lies above 2300 Hz, for the air that samples lack."""
        a, b = self.stem("bed"), self.stem("beat")
        ends = np.ones(self.n)
        ends[:count(0.05)] = np.linspace(0, 1, count(0.05))
        ends[-count(3.5):] = np.cos(np.linspace(0, np.pi / 2, count(3.5))) ** 2

        arc = np.interp(np.arange(self.n), np.arange(self.n // 480 + 2) * 480, self.curve(self.arc)[:self.n // 480 + 2])[:, None]

        def finish(x, lufs, light=0.0):
            x = x * db(-20 - integrated(x))
            x = squeeze(x, -20, glue)
            x = np.tanh(x * warmth) / warmth
            if light:
                x = shelf(x, 1500, light)
                x = x + high(np.abs(high(x, 2300)), 4600, 3) * self.sparkle
            x = x * ends[:, None] * arc
            return x * db(lufs - integrated(x))
        a, b = finish(a, bed, self.light), finish(b, -25.0)
        ride = even(a + b)
        a, b = a * ride, b * ride
        a = limit(a * db(bed - integrated(a)))
        lo, hi = -14.0, 10.0
        for _ in range(9):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if integrated(a + b * db(mid)) < both else (lo, mid)
        b = b * db((lo + hi) / 2)
        for _ in range(3):
            peak = np.abs(a + b).max()
            b = limit(b, 20 * np.log10(np.abs(b).max()) - max(0, 20 * np.log10(peak) + 3.2)) if peak > db(-3.2) else b
        return a, limit(b)
