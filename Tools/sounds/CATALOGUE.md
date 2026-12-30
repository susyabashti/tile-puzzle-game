# The sounds of Wonders Reborn

Everything here is made by the scripts in this folder (`python3 stone.py`, `matches.py`, `runes.py`, `yard.py`, `music.py`) and lands in
`App/Resources/Sounds` and `App/Resources/Music`. The game never plays a sound that is not listed here.

## How it should feel

A real place, close by: dry limestone, bronze, gold, glazed faience, sand, rope and timber, under a big sky. Then a little magic on top of it.
Weight and texture before sparkle. Nothing beeps. Somebody plays this for hours, with hundreds of swaps, so nothing may tire the ear:
no naked sine tones, no sharp peaks between 2.5 and 5 kHz, frequent sounds dark, short and quiet, and only rare ones big and wide.

- **Layers.** Every important sound has a transient (the first 1 to 10 ms), a body (what it is made of), a sub (weight, 45 to 110 Hz, short) and a tail
  (dust, pebbles, shimmer). The transient is broadband and never a click of one sample.
- **Takes.** The game picks another take each time and shifts its pitch by up to 4 % and its level by up to 1.5 dB. Takes must really differ
  (other pieces, other timing, for whatever has a melody another figure), but match in loudness within 1.5 dB and in character.
- **Key.** Everything with a pitch belongs to the old Egyptian five tones on D: **D E G A C**. The music keeps these five free of clashes in every piece,
  so a match may ring at any moment. D4 = 293.66 Hz.
- **Dry.** Short sounds are made dry or with a very small room; the game adds one shared space to all of them. Stingers bring their own hall.
- **Level.** The number is the loudest 0.4 s in LUFS (`kit.level`). Peaks stay below 0.89.

- **Two layers.** A match is magic and stone. The magic comes first, by itself, and its strings arrive when the stone gives way 0.13 s later. The magic has the tones, the
  light (1.5 to 2.4 kHz, and above 4.6 kHz) and the width; the stone has the crunch, the low part and the middle. Together they are within 3 dB of each other.

Mono unless it says stereo: the game places mono sounds left and right by where they happen.

## Stone and yard work: `stone.py`

| name | takes | seconds | LUFS | what it is |
|---|---|---|---|---|
| crack | 12 | 0.5-0.9 | -20 | a thick tile takes the first of two hits: a deep dry crack runs through limestone, grit trickles, but it holds |
| break | 18 | 0.9-1.4 | -18 | **the most important sound.** A 40 cm tile of glazed limestone bursts: snap, crunch of the breaking body, thump, brittle glaze, then pieces falling on pieces and dust |
| rubble | 9 | 1.2-2.0 | -24 | the slide and trickle after several tiles at once, no attack |
| pebble | 24 | 0.08-0.3 | -33 | one shard of stone or glaze lands on paving, some bounce |
| stone_fall | 14 | 0.3-0.7 | -22 | a block of limestone the size of a loaf crate drops on sandy paving: thud, knock, a little roll |
| stone_set | 12 | 0.4-0.7 | -28 | workers lower a block on its bed: short gritty scrape, then a snug heavy knock |
| lift | 9 | 0.3-0.5 | -34 | the same block scraped off the ground |
| boulder | 8 | 0.8-1.4 | -17 | a huge slab comes down: felt in the chest, ground answers, grit |
| keystone_free | 6 | 1.0-1.6 | -19 | a heavy carved slab grinds loose out of its niche and drops free, with a breath of gold |
| chisel | 20 | 0.1-0.25 | -34 | copper chisel on limestone, struck by a wooden mallet, with a few chips |
| slide | 16 | 0.15-0.25 | -29 | two polished stone tiles in gold frames glide past each other and click home; heard more than anything else, so gentle and satisfying |
| refuse | 8 | 0.25-0.4 | -27 | the same, but they bump, and slide back: a dull double knock |
| land | 24 | 0.06-0.15 | -33 | one tile settles on the one below: a soft heavy tock, ceramic on stone, no click |
| shuffle | 4 | 1.0-1.4 | -22 | all 64 tiles rattle and slide into new places |
| body_fall | 5 | 0.4-0.7 | -28 | somebody faints: a soft body and cloth on sand |
| step | 24 | 0.1-0.2 | -41 | bare foot or sandal on sand over stone |
| creak | 9 | 0.6-1.4 | -36 | rope under load and dry timber |

## Runes, powers, signals and buttons: `runes.py`

| name | takes | seconds | LUFS | what it is |
|---|---|---|---|---|
| match_sun, match_eye, match_scarab, match_ankh, match_lotus, match_moon | 33 each: 6, 5, 4, 3, 3, then 2 for every step | 1.1-1.8 | -17.5 to -15.9 | **the reward of the game**, by `matches.py`. Every rune has a voice of its own: the sun is trumpet, santur and gold; the eye a drop of water that a glass goes on singing; the scarab marimba, thumb piano and wings; the ankh bronze bowls, a temple bell and a heartbeat; the lotus harp and flute among petals; the moon celesta, cold glass and frost. The voice runs up to the tone of the step in a tenth of a second (D4 E4 G4 A4 C5 D5 E5 G5 A5 C6 D6) and answers after the stone has burst, with one of six little figures that are its own. Air and light open to both sides over a warm push. Every step is higher and bigger: a breath of voices from the third match on, a deep drum and a longer run from the fourth, bronze, horns and a rising sweep from the sixth, a cymbal and a whole choir from the ninth (stereo) |
| flourish | 8 | 1.0-1.4 | -19 | on top of a match of four or more: the run races on, up two octaves, and arrives at 0.44 s, when the new rune locks into gold (stereo) |
| pop_sun, pop_eye, pop_scarab, pop_ankh, pop_lotus, pop_moon | 8 each | 0.65-1.0 | -21 | the magic of one kind of rune, together with the breaking stone, 0.13 s after the match: a flare of golden fire; a drop that opens into singing water; a glittering rush of wings; a heartbeat with a bronze ring; petals that open like a harp, with breath; cold glass and moonlight. On D and A, so that they fit every step (stereo) |
| born | 6 | 1.2-1.4 | -19 | a rune of power comes into being: light gathers for 0.27 s and locks into gold (stereo) |
| born_star | 4 | 1.8-2.0 | -17 | the same for the strongest one, 0.4 s, wider and richer, with a choir (stereo) |
| beam | 7 | 1.6-2.0 | -14 | light tears along a whole row and column: a deep blast, a tearing rush to both sides, and a burning chord inside it (stereo) |
| star | 4 | 2.4-3.0 | -14 | every rune of a colour is called at once: a blow, a great bronze and glass chord opens, strings race up through it (stereo) |
| arc | 12 | 0.4-0.5 | -26 | one bridge of light springs across: a white spark and a string of gold; up to sixteen follow each other within 0.3 s |
| gem_1 ... gem_4 | 4 each | 1.1-1.6 | -21 | one of the four rubies in the sill fills up, D A D' G' and richer each time; the fourth hums with power (stereo) |
| wrath | 3 | 2.6-3.2 | -12 | the sun god answers: 0.45 s of gathering light, then a colossal blow at exactly 0.45 s, thunder, a brass and choir swell in D under a rain of gold (stereo) |
| bolt | 12 | 0.4-0.7 | -19 | one of nine rays strikes a tile, about 0.1 s apart, after the blow: a whip of light, a short deep hit, a string of gold |
| last_tile | 3 | 2.4-3.0 | -16 | the board is clear: a wave of blue light runs over it, stone falls silent, a held breath (stereo) |
| hint | 5 | 0.8-1.0 | -30 | a soft glint: look here |
| level_start | 4 | 2.0-3.0 | -23 | a small call in the morning: harp and a flute or a reed (stereo) |
| level_clear | 4 | 3.5-4.5 | -16 | a short, proud, warm tune: harp, flute, frame drum, low brass, small choir (stereo) |
| capstone | 2 | 3.0-4.0 | -17 | the golden tip is set: bronze gong, choir, sparks (stereo) |
| wonder_done | 1 | 8-10 | -14 | the wonder stands: the same tune, grown up, with everybody (stereo) |
| warning | 1 | 2.4-3.0 | -20 | a ram's horn from the scaffold: the workers lose patience (stereo) |
| walkout | 1 | 3.5-4.5 | -16 | the workers strike: horns fall, drums stop, a last low hit. Rueful, not cruel (stereo) |
| ui_press | 4 | 0.08-0.15 | -31 | a button of carved stone and gold gives way under the finger |
| ui_back | 3 | 0.08-0.15 | -32 | the same, letting go |
| ui_hover | 4 | 0.04-0.08 | -44 | hardly there |
| ui_open, ui_close | 2 each | 0.3-0.5 | -31 | a stone panel slides in, or away |
| ui_on, ui_off | 2 each | 0.1-0.2 | -31 | a switch of gold on stone, up and down |
| ui_tick | 4 | 0.03-0.06 | -36 | a bead on the slider's string |

## Voices and air: `yard.py`

| name | takes | seconds | LUFS | what it is |
|---|---|---|---|---|
| cheer | 8 | 1.4-2.2 | -27 | a dozen workers are glad, some way off (stereo) |
| cheer_big | 3 | 4-6 | -20 | the whole site cheers, with clapping (stereo) |
| gasp | 7 | 0.5-0.9 | -33 | they look up |
| grumble | 8 | 1.2-2.2 | -31 | they have waited too long (stereo) |
| protest | loop | 12-16 | -24 | the crowd on strike, with fists and staffs on the ground (stereo) |
| effort | 14 | 0.2-0.5 | -38 | one man lifts a block |
| air_day | loop | 30-40 | -40 | warm wind over sand, now and then a far bird (stereo) |
| air_night | loop | 30-40 | -40 | crickets, a frog, cool still air (stereo) |
| river | loop | 24-32 | -41 | the Nile laps at reeds (stereo) |
| sea | loop | 30-40 | -39 | slow waves in a harbour (stereo) |
| town | loop | 30-40 | -44 | a market far away: voices without words, a hammer, an animal (stereo) |
| fire | loop | 16-24 | -38 | a bowl of burning oil and wood, close by |
| wheel | loop | 8-12 | -38 | the tread wheel of the crane: timber, rope, slow |

## Music: `music.py`

Five original pieces of 2:30 to 3:30 that begin and end in silence. Two files each, exactly as long as each other: `<piece>_bed.m4a` (pads, plucked strings, melody, bass)
and `<piece>_beat.m4a` (hand drums, shakers, claps), which the game brings in and out. `music.json` lists them.

| piece | for | colour |
|---|---|---|
| nile | Giza, title and map | Egypt |
| terraces | Babylon | Mesopotamia |
| marble | Ephesus, Olympia | Greece, bright |
| harbour | Halicarnassus, Rhodes | Greece, the sea and evening |
| lighthouse | Alexandria | Egypt and Greece meet |

`tension` is a loop of 20 to 30 s without a melody that comes over any piece when patience runs out.
