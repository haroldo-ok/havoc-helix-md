# HAVOC HELIX (Sega Master System)
An original stunt racer. Every circuit view and car sprite is pre-rendered from 3D polygon models.

## Play
Load `havoc_helix.sms` (4 MB, Sega mapper) in an emulator that accepts 4 MB Master System ROMs.

- 1: accelerate / confirm. 2: Volt boost / back. Left, Right: steer. Down: brake. Pause: pause (then hold 1+2 to quit, or press Up to swap the third music voice for an engine sound).
- Stay near the centre line in loops and helixes to charge Volt. Ramming also charges it.
- Stretches without side walls: you can fall off. Ramps: keep your speed above about 130 km/h or you drop into the gap.
- Hull empties when you hit walls or rivals. Crossing the line repairs some of it.

## Rebuild
Needs SDCC 4.2+, devkitSMS in `~/.devkitsms`, gcc, Python 3 with numpy.
`make` renders the circuits and sprites, encodes them and links the ROM. `make test` runs the scripted playtest.

- `tools/track.py` circuits and scenery; `tools/cars.py` car models; `tools/art.py` title and menus
- `tools/rast.c` polygon renderer; `tools/enc.c`, `tools/build.py` tile-stream encoder and ROM data
- `tools/music.py` the original soundtrack and its offline synth; `src/sound.c` the player; `tools/ost.py` renders it to audio
- `src/` game code (C and Z80 assembly)
