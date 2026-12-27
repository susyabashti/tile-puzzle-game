# The music of Wonders Reborn

**Real pieces of music, not ambient sound: with a tune one hums afterwards, a groove one nods to, and a band that plays from the first bar.** All of it
is original.

## The spirit

World music of a mythical past, played by a warm, slightly modern band. A riff on a plucked string and hand drums (tabla, frame drum) carry the piece
at a walking to trotting pace. A round bass with a figure of its own locks in with the drums. Over it a strong tune on flute, reed, voice or strings, in clear
phrases of 4 and 8 bars that come back, answered by a second instrument. Real harmony that moves every bar or two. Then a second tune that opens
the sky, with horns and choir. A quiet middle with one solo voice. And a return in which everybody plays.

- **It begins at once.** The riff and the drums are there in the first bar, the bass by bar 3, the first tune by bar 5 to 9. No slow fades from nothing.
- **A tune is a tune.** Singable, a range of about a tenth, one rhythmic idea that is repeated and answered, a clear highest tone, question and answer,
  steps with a few well placed leaps, an ending on the root. Play it at least twice in a piece. If it could not be whistled after two hearings, write a better one.
- **It moves.** Something new every 4 to 8 bars: an instrument, a counter tune, a turn of the drums, a stop. Fills lead into every new part.
- **It is a piece.** 2:10 to 3:00 minutes, with a beginning, a high point at about three quarters, and a real ending (the game plays pieces one after another).
- **One family.** The main theme lives in `music_overture.py`: `THEME` ("D E A", three tones that climb and a long way down) and `SKY`. Every piece has its
  own riff and own first tune, and brings the theme back once, in its own metre and colours, as the high point or as an answer.
- **Rhythm first.** Drums and bass are felt, not suggested. Tabla and frame drum in front, great drums for weight, shakers and claps for drive.

## Rules of the game

- Key: D (dorian, aeolian or pentatonic). The game rings D E G A C over it at any moment, so Eb, F#, C#, G#, long and loud, are out; F, B and Bb are welcome
  in tunes and chords, best not longer than two beats in the lead.
- Two stems of the same length. `beat` holds the drums, `bed` everything else. In the pause menu the drums step back, so the bed must make sense alone.
- Loudness is set by `Desk.master`. Colour (`music_check`): between 160 Hz and 5 kHz within about 4 dB of 0, above that no more than 8 dB down, in `both`.
- The tune must stand out: `standing_out` in `music_check` gives a middle of at least +3 dB and less than 25 % covered for the lead in each section.
- Nothing whistles or scratches for minutes: solo flutes stay below E6 most of the time.

## Tools

- `music_desk.py`: `phrase` (tunes as text), `Time`, `Hand`, `Desk`. `music_band.py`: oud, santur, harp, bass, solo voices (ney, duduk, aulos, aah), pads.
- `music_hall.py`: recorded instruments (`sing`, `strokes`), recorded drums (`beaten`, letters in `DRUMS`), `groove`, `boom`, `riser`. `fetch.sh` brings the recordings.
- `music_drums.py`: made drums (`drum`): frame drum D T K, seeds H, bronze J and R, claps C.
- `music_overture.py` is the example to follow and to surpass.
- `python3 music.py nile --check` writes the game's files, numbers and a picture.
