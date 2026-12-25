"""The music: five pieces in two stems each, and the loop that comes when patience runs out.

    python3 music.py                 everything
    python3 music.py nile tension    only these
    python3 music.py nile --check    also numbers and a picture in the folder for scratch files
"""
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor

from kit import SOUNDS, count, save_loop, write
from music_desk import CACHE

MUSIC = SOUNDS.parent / "Music"
PIECES = {"overture": [], "nile": ["giza"], "terraces": ["babylon"], "marble": ["ephesus", "olympia"], "harbour": ["halicarnassus", "rhodes"], "lighthouse": ["alexandria"]}


def record(title, check=False):
    """Plays one piece, writes its two stems, equally long to the sample, and gives back its line of the list."""
    if title == "tension":
        from music_tension import make
        save_loop("tension", make(), to=MUSIC)
        return {}
    d = importlib.import_module(f"music_{title}").make()
    bed, beat = d.master()
    assert len(bed) == len(beat) == count(d.seconds)
    write(MUSIC / f"{title}_bed.m4a", bed, "-c:a", "aac", "-b:a", "160k")
    write(MUSIC / f"{title}_beat.m4a", beat, "-c:a", "aac", "-b:a", "128k")
    if check:
        import music_check
        music_check.report(d, bed, beat)
        music_check.picture(d, bed, beat, CACHE.parent / f"{title}.png")
    return {title: {"seconds": round(d.seconds, 3), "bpm": round(d.time.bpm * d.time.unit, 1), "wonders": PIECES[title], "bed": f"{title}_bed.m4a", "beat": f"{title}_beat.m4a"}}


def main():
    """Records what is asked for, two pieces at a time, and brings the list up to date."""
    wanted = [a for a in sys.argv[1:] if not a.startswith("-")] or [*PIECES, "tension"]
    sheet = MUSIC / "music.json"
    book = json.loads(sheet.read_text()) if sheet.exists() else {}
    with ProcessPoolExecutor(2) as hands:
        for line in hands.map(record, wanted, ["--check" in sys.argv] * len(wanted)):
            book |= line
    MUSIC.mkdir(parents=True, exist_ok=True)
    sheet.write_text(json.dumps({k: book[k] for k in PIECES if k in book}, indent=2) + "\n")


if __name__ == "__main__":
    main()
