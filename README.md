# DarkDelve X16

A real-time, first-person dungeon crawler for the Commander X16, in 65C02 assembly.

> Far below the ruined keep of Varghul, the Heartstone burns in the Deep Forge.
> Lead four heroes down through twelve levels of darkness and claim it.

It has 12 levels, 19 kinds of monster and a dragon, rune magic, chests, levers and gates, an
auto-map and saved games. Win it, and it makes new random dungeons. It is the X16
version of DarkDelve 64, a Commodore 64 cartridge game. The code was written by
Claude, an AI, working with the game's designer.

The original motivation was to make a C64 Dungeon Master like game I tried to keep
it within 1 disk or 1 cartridge so that's the original limits.  Then I decided to 
have Claude port it to X16 so to make things go quicker I used a bunch of AI
services to make sprites and bought a sound pack and had to edit them some 
to get what I was wanting to see.  I stumbled on the Raycaster demo and had 
Claude change out the character based rendering walls to graphics.  It has been
an interesting venture into my AI learning experience.

## Playing

The finished game is in `game`; nothing needs to be built.

| File | |
| --- | --- |
| `DARKDELVE.PRG` | the program |
| `DDDATA.BIN` | everything that lives in banked RAM |
| `SPLASH.BIN` | the splash picture, and the floor and ceiling for gliding; with an older one the game does not glide |
| `TITLE.BIN` | the title music and the splash picture's colours |
| `BOSS.BIN` | the dragon's pictures, loaded on level 12 |
| `BOSSOUT.BIN` | the monsters they take the place of there, for the way out |
| `DDSOUND.BIN` | the recorded sounds, for a machine with 1 MB (optional) |
| `AUTOBOOT.X16` | the program again, under the name the X16 starts by itself |

**In the emulator** ([x16-emulator](https://github.com/X16Community/x16-emulator),
with its `rom.bin`), from the emulator's folder:

```powershell
.\x16emu.exe -ram 1024 -fsroot "C:\DarkDelve\game" -startin "C:\DarkDelve\game" -prg "C:\DarkDelve\game\DARKDELVE.PRG" -run
```

The game needs the X16's standard 512K of RAM; `-ram 1024` is for the recorded sounds.

**On a real X16**, copy the files to the SD card. Leave out `AUTOBOOT.X16` if the card
should not start the game by itself, and use `LOAD"DARKDELVE.PRG"` and `RUN`. So far
the game has only been tried in the emulator (r49).

The game writes `DDSAVE`, your saved game, and `DDUNLOCK`, when the Heartstone is
taken: it opens the random dungeons.

### Controls

| Key | Action |
| --- | --- |
| `W` / `S`, cursor up/down | step forward / back |
| `A` / `D` | step left / right |
| `Q` / `E`, cursor left/right | turn left / right |
| `SPACE` | open or close a door, pull a lever, drink, pray at a shrine, read |
| `1`-`4` | a hero attacks the square ahead (3 and 4 need a sling, bow or wand, or the hero in front of them to be dead) |
| `F1` `F3` `F5` `F7` | choose the caster (hero 1-4) |
| `Z X C V B N` | runes: Ember, Tide, Stone, Gale, Dawn, Mend |
| `RETURN` / `DEL` | cast the spell / clear the runes |
| `G` | pick up an item; open a chest you stand on |
| `I` | inventory: `W/S` select, `U` use, `E` equip, `D` drop, `T` take, `I` leave |
| `R` | rest (any key wakes) |
| `K` / `L` | save / load |
| `H` | help and the list of spells |
| `P` | gliding off / on: smooth steps and turns, or straight to the next square |

Walk into stairs to use them. A red dot on the map is a monster that is attacking you.

Watch your step: some plates in the floor set off arrows or poison gas, and a few traps
cannot be seen. Poisoned heroes have green HP, which does not heal by itself: use a red
vial, a healing spell or a shrine.

A SNES controller in port 1 works too (in the emulator: `-joy1`):

| Button | Exploring | Inventory | Which hero? |
| --- | --- | --- | --- |
| Up, down | step | select | select |
| Left, right | turn | | |
| L, R | step left, right | | |
| B | open/use | use | choose |
| A | all ready heroes attack | equip | choose |
| Y | pick up | take | cancel |
| X | rest | drop | cancel |
| START | inventory | leave | cancel |
| SELECT | help | | cancel |

On the title page B starts a new game and X a random dungeon. Casting, saving
and loading need the keyboard.

### Spells

| Spell | Runes | Mana | Effect |
| --- | --- | --- | --- |
| Firebolt | Z V | 6 | fire damage to the first monster in line |
| Firestorm | Z V C | 15 | heavy fire damage |
| Frost Shard | X V | 5 | cold damage, slows the target |
| Glow | B | 4 | full magical light |
| Mend | N | 5 | heals the most wounded hero |
| Great Mend | N B | 12 | heals the whole party |
| Stoneward | C N | 8 | halves damage taken for 60 seconds |
| Nourish | N X | 10 | +60 food for the party |

## Building

On Windows, with Python 3 and numpy (`pip install numpy`),
[64tass](https://sourceforge.net/projects/tass64/) and the X16 emulator:

```powershell
.\build.ps1 -Run -Tass C:\path\64tass.exe -Emulator C:\path\x16emu.exe
```

The last two can be left out if the programs are in the `PATH`. The build goes to
`build\sd`; `game` stays as it is. If PowerShell will not run the script, use
`powershell -ExecutionPolicy Bypass -File .\build.ps1`.

**A build from here has the simple sounds**, not the recorded ones, except for one
monster: the recordings may not be passed on as files (see *Credits*). To have them,
copy `game\DDSOUND.BIN` to `build\sd` after building, or put your own WAV files in
`sounds`.

How to edit levels is in `src\MAPS.md`, the monsters' stats and simple sounds in
`monsters\README.md`, pictures and recordings below.

To try a level without playing up to it:

```powershell
.\build.ps1 -Level 12 -Run
```

A new game then starts beside that level's stairs up, with a party about as
strong as one that walked there. This build is in `build\sdlevel` and has its own
saved game, so the normal one in `build\sd` stays as it is.

## Random dungeons

Once the Heartstone has been taken, the title page offers `R: RANDOM DUNGEON`:
as many levels as the built-in dungeon has, new every time, with the Heartstone
on the last one. The game makes them itself (`src\random.asm`) from a 16-bit
number that is kept in the save. Deleting `DDUNLOCK` closes them again; a
`build.ps1 -Level n` build always offers them. They start on level 1 with a new
party in every build.

- Monsters come from the files in `monsters\`, sorted by `xp`: each level picks
  from 5 types, stronger ones further down. New monsters join in by themselves.
- Each level has food, water, a torch, a red vial, one more item and a chest
  (`RD_GEAR` in `tools\build_data.py` has what it may hold), 9 to 12 monsters (2
  more guard the Heartstone), up to 8 doors, perhaps a fountain, a shrine and
  false walls. There are no locked doors, gates, levers, pits, traps or teleporters.
- After a change to the generator, the monsters' order or xp, `RD_GEAR` or the
  number of levels, a dungeon comes out differently: raise `RD_VER` in
  `src\random.asm`, and saves of older random dungeons are refused.

## How it works

The game code still writes its text into a character screen, and its sounds
into copies of the SID registers, all in ordinary RAM. `src\x16.asm` shows and
plays them:

- **3D view**: textured walls, floor and ceiling, ray cast; see below.
- **Auto-map**: VERA layer 0, beside the view. A red dot is a monster that is attacking
  (`mark_attackers` in `src\render.asm`).
- **Text**: VERA layer 1, copied from the character screen every frame.
- **Monsters and items**: VERA sprites in 256 colours; see below.
- **Sound effects**: recordings on a machine with 1 MB, see *Recorded sounds*.
  Otherwise SID registers are translated to three PSG voices, with the volume
  envelopes done in software.
- **Music**: see below.
- **Splash**: `splash.jpg` as a 320x240 bitmap (`tools\build_splash.py`),
  loaded straight into video memory behind the credits (`src\intro.asm`). Its
  colours and the title music are in `TITLE.BIN`. They are loaded into the bank that
  saving uses later, so they take no memory from the game.
- **Walking pace**: a step or turn takes at least 12/50 s, as long as the C64
  needs to draw the view (`STEP_TIME` in `src\main.asm`; more is slower).
- **Speed**: the X16 has 60 frames a second; every 6th is skipped, so the
  game runs at the C64's 50 ticks.

`src\x16.inc` has the memory map. `src\save.asm` (new) saves to the SD card
and reads the file back to check it. `tools\split_geom.py` and
`tools\pack_data.py` lay out the banked RAM. The build prints the memory left.

## The 3D view

The view uses the raycasting method from JeffreyH's X16 raycaster demo, posted on
the [Commander X16 forum](https://cx16forum.com/forum/viewtopic.php?p=8443): a ray
for each column of the screen, followed from square to square to the first wall,
and a ready-made drawing routine for each height a wall can have. The code and the
textures here are DarkDelve's own.

Unlike in the demo, the party still moves a square and turns 90 degrees at a time.
Between moves it stands in the middle of a square, so
`tools\build_cast.py` works all the rays out beforehand. The game
(`src\cast.asm`) follows each of the 192 rays to the first solid square and
draws that column of its texture. The floor and ceiling are a finished picture,
restored where the walls leave it free.

**Gliding**: each step and turn is shown with pictures on the way (`src\glide.asm`,
`src\glide2.asm`; tables from `tools\build_glide.py`). `P` switches that off and on.
The pace is the same either way. For these pictures:

- the rays are worked out on the spot, one for every 2 columns;
- the floor and ceiling are drawn by VERA's "FX" functions, from 8x8 squares of small
  tiles in video memory, which makes them coarser than in the still picture;
- monsters and items are scaled to their distance while they are drawn;
- which picture is next depends on the time, so a slow one only means fewer of them:
  about 5 in a move, 4 with several monsters in view (42 and 56 ms each).

It takes no banked RAM beyond the 512K. A real X16 needs VERA firmware with the FX
functions for it.

As on the C64, the view ends in darkness 3 squares ahead, 2 when half the torch
is gone and 1 when it is out (`light`, set by `calc_light` in `src\game.asm`).

A switch is a lever: up while the gate it works is raised, down while it is
closed (the first gate, if it works several; `set_levers` in `src\game.asm`).

- **Textures** are the PNG files in `art\walls`; see *Walls and floors*.
- **Colours**: 32 (`RAMPS`, `FIXED`), each in 6 shades of distance. Far shades that look
  the same on every level share a palette entry, which leaves room for the monsters and items. `TINT` is
  what a level's `colours` look like as stone; `FULL` and `OUT` are how
  bright each distance is with a full torch and a burnt-out one. The view goes
  from one to the other in 7 steps, starting when a quarter of the torch is gone.
- **Speed**: about 45 ms for a new view with several monsters and items in
  it, at worst about 110 ms (in the emulator, 8 MHz). Two pictures are kept in video memory and
  swapped, so a new view appears all at once.
- **Memory**: the view uses 42 banks of the banked RAM. The game as a whole
  needs the X16's standard 512K, of which about 11K is free for more data; only
  the recorded sounds go beyond that.

## Walls and floors

Their pictures are 64x64 PNG files in `art\walls`. Paint over one in any program
and build; `gen\cast_preview.png` shows them all as the game does.

| How it is painted | What the game shows |
| --- | --- |
| Greys | stone, in the level's wall colour |
| Greens (as in `stairs_down.png`) | stone in the level's floor colour |
| Other colours | the nearest of 14: 5 browns, 3 blue-greys (steel), 2 golds, red, blue, light blue, off-white |
| Pure black | black |
| Transparent | what is behind: `wall.png`, or `floor.png` for the plate and teleporter. In `open_door.png`: the opening, which you see through |

So a change to `wall.png` also shows round the fountain, the levers and so on.
`floor.png` and `ceiling.png` only have shades: colours count as greys. Those two,
`plate.png` and `teleporter.png` are seen from above, the far side at the top.

`open_door.png` is an opened door and a raised gate alike. It is drawn over what
is behind it, leaving out the transparent part, with VERA's transparent writes
(`cast_arch` in `src\cast.asm`). A real X16 needs VERA firmware with the "FX"
functions for that; an older one would show the opening black.

The fountain, shrine and teleporter move: while one is in view, the game changes
between `fountain.png` and `fountain2.png` and so on every half second
(`ANIM_TIME` in `src\main.asm`). Without its second file a picture stands still.

The pit is drawn by `flat_pictures` in `tools\build_cast.py`.

`tools\draw_walls.py` drew the originals. It makes only the missing files, or
the ones you name (`draw_walls.py door gate`), which **writes over** what you
painted there. The colours are in `tools\walls.py`.
`art\walls\DarkDelve X16 walls.txt` has them as a paint.net palette; run
`tools\walls.py` to make it again after changing them.

## Monsters and items

Their pictures are PNG files with a transparent background, one for each
monster (`art\monsters`, 192x64) and item (`art\items`, 128x32). To change one,
paint over it in any program and build.

| | Boxes, left to right | Width of each |
| --- | --- | --- |
| Monster | 1 square away, attacking, 2 away, 3 away | 64, 64, 32, 32 |
| Item | on your own square, 1 away, 2 away, 3 away | 64, 32, 16, 16 |

Each picture stands on the last line, in the middle of its box. Use any
colours: `tools\build_art.py` picks the 80 that suit all the pictures best (they
can also use some of the doors' colours), and darkens the ones further away.
`gen\art_preview.png` shows them as the game does.

The originals are little sculptures, made of shaded balls, tubes and flat
pieces in `tools\figures.py`. `tools\draw_art.py` turns those into the PNG
files: only the missing ones, or the ones you name (`draw_art.py RAT SWORD`),
which **writes over** what you painted there.

A new monster (`monsters\NN_name.txt`) without a PNG file gets the C64 picture
from its text file. The pictures of the others in `monsters\*.txt` have no
effect here. About 11K of the first 512K is left, enough for two more monsters of
average size; the build prints what is left, and stops if it is not enough.

**The boss** is a monster whose PNG file is 384x96: four boxes of 96x96, standing
and three pictures of its attack. The build makes the smaller ones for 2 and 3
squares away. Up close it is four sprites side by side (`src\boss.asm`). Its
pictures are only in memory on its own level, in the place of monsters that level
does not have; they come from `BOSS.BIN`, and `BOSSOUT.BIN` puts the others back. So
it takes none of the 11K. There can be one boss, on one level, and it is never in the
random dungeons. `'boss_drops'` in its level (`tools\build_data.py`) is what it
leaves behind when it dies.

`src\things.asm` draws them. It shows the nearest monster and items ahead, to
the left and to the right, up to 3 squares away, and leaves out the columns
where a wall is nearer. A monster that is hit flashes white.

A chest keeps its full size, with up to three of the items on its square in a
heap in front of it (`heap_dx`, `heap_dy`). Without a chest, two are shown.

## Recorded sounds

On an X16 with 1 MB of RAM or more the monsters' attacks and the other effects
are recordings, from the WAV files in `sounds`. With the standard 512K, or
without `DDSOUND.BIN`, the game plays the C64's sounds: the `sound:` lines in
`monsters\*.txt` and the `sfx_` tables in `src\data.asm`. So does anything that
has no recording.
`build.ps1 -Run` starts the emulator with 1 MB; `-Ram 512` tries the other. To
start it by hand, add `-ram 1024`.

- Name a file after its monster: `rat.wav` (or `01_rat.wav`). A monster without
  a file keeps its `sound:` line.
- Or keep a file's own name and say in `sounds\names.txt` what it is for:
  `gate = chain-mechanism-rattle.wav`. That file lists all the effects: `step`,
  `bump`, `swing`, `hit`, `hurt`, `spell`, `door`, `pick`, `die`, `tele`,
  `click`, `switch`, `locked`, `lockedchest`, `openchest`, `gate`, `unlock`,
  `drop`, `fountain`, `shrine`, `arrow`, `gas` (the traps). The build names any WAV that is not used.
- Any uncompressed WAV will do (8 to 32 bit, mono or stereo, any rate).
  `tools\build_sound.py` makes it 8 bit mono at 16 kHz and equally loud, and
  cuts silence off the ends. For a quieter one put a volume in `names.txt`:
  `step = step.wav, 25%`. There is room for 32 seconds in all; with more, the
  rate of all of them goes down to 12 or 8 kHz. One sound can last 4 seconds. The
  build prints the rate and the room taken.
- One recording plays at a time: a new one cuts off the last, so a `step.wav`
  would cut off a spell. Only a gate waits for the switch, and a door or chest for
  its lock, and a new level for the death that brought it (`sfx_next`).
- **Death sounds:** `rat_death.wav`, or in `names.txt` a line such as
  `demon_death, troll_death = roar.wav`; a file with several uses is stored only
  once. A monster without one plays its attack sound at 70% speed (`DYING` in
  `build_sound.py`), fading out within 1.3 seconds (`FADE_LEN` in `src\x16.asm`).
  When room gets short, the deaths go down to 12 or 8 kHz before the rest does.
  With 512K every death has the same simple sound.
- An attack sound should not be longer than the time between two attacks,
  `speed:` / 50 seconds or a little more.
- `tools\make_sounds.py` made a first set: the monsters, `door`, `openchest` and
  `tele`. It makes only the files that are missing.
- `SND_VOL` in `src\x16.asm` is their volume against the other effects.

## Music

The three songs are arranged from the MIDI files again, not taken from the
SID versions. Every part of the score plays, with its own instrument, volume
and place in stereo: 8 FM voices on the YM2151, using the instruments in the
X16's ROM, and up to 16 PSG voices for strings and choir.

`SONGS` at the top of `tools\build_music.py` is the mix. Each line is a MIDI
channel: instrument (a ROM patch number, or one of the `PSG` ones), number of
voices, side (`L`, `R`, `C` centre, `W` wide, `M` as in the MIDI) and
loudness in dB. Change it and build. A new FM instrument should have its
loudness measured first (`tools\music_levels.py`; the results are in
`music_levels.txt`), or it is taken to be at the target level.

## Testing

`.\build.ps1 -Test`, then `tools\test.ps1 -Keys 'SPACE wait:50 SPACE wait:50 SPACE wait:50 W snap'` plays
keys in the emulator and saves screenshots; `tools\sheet.ps1` puts them on one
sheet. (The first SPACE skips the credits, the second leaves the splash
picture, the third starts a game.) `glide:4` stops every move at its picture 4 (1-9), to
look at it; `glide:0` ends that. `-Wav` records the sound. See the notes at the top of `test.ps1`.

## Licence

Copyright (c) 2026 Shane Bumpurs. The [MIT License](LICENSE) covers this project,
**except** the music, the recorded sounds and the public domain parts:

| Part | Terms |
| --- | --- |
| Code, tools, levels and pictures | MIT |
| Music (`music`, and the arrangements in the built game) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); the funeral march is public domain |
| Recorded sounds (`game\DDSOUND.BIN`) | only as part of this game; they may not be taken out and passed on (see *Credits*) |
| Font, and the two pictures the skull key was made from | public domain / CC0 |

## Credits

Raycasting method: JeffreyH's
[raycaster demo for the X16](https://cx16forum.com/forum/viewtopic.php?p=8443) (2021).

Recorded sounds: [Outta This World Audio](https://moneywithjjcom.itch.io/), from this
[itch.io bundle](https://itch.io/s/221343/christmas-sale-30-off-sound-effects-libraries-and-packs);
all but `icemosq.wav`, which `tools\make_sounds.py` made. They are royalty-free for use
in a game ([licence](https://sounds.moneywithjj.net/licensing/)), but the files
**may not be passed on by themselves**. So they
are only in the built game (`DDSOUND.BIN`), not in `sounds`. The maker
says they were generated with AI (ElevenLabs) and edited by hand.

Music: title music *Opening 03* and victory music *Opening 02* from
**Fantasy Musica** by [Beau Buckley](https://opengameart.org/users/fantasy-musica),
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), arranged from the MIDI
files for the X16's sound chips; the arrangements are under the same licence. Funeral
march by Chopin (public domain).

Font: [Intrepid Monochrome 8-bit Font](https://opengameart.org/content/intrepid-monochrome-8-bit-font)
from OpenGameArt ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).

Pictures: nearly all were made with AI tools, then most were edited by hand.

- [Sprite AI](https://www.sprite-ai.art/): rat, spider, imp, golem, bat, beetle, zombie,
  fungoid, serpent, gargoyle, demon, troll, shade, the dragon
  and the dragon key.
- Google's generative AI (Nano Banana in Gemini): slime, skeleton, wraith, ice goblin, ice lice and ice
  mosquito; the walls, floor, ceiling, doors, gate, stairs, switches, fountain,
  shrine and teleporter; and the splash picture.
- Skull key: put together by the game's designer from two pictures on rawpixel.com, a
  [skull](https://www.rawpixel.com/image/2301019) drawn by D.K. Winter (public
  domain) and a [key](https://www.rawpixel.com/image/7739759) from the Cooper Hewitt museum (CC0).
- Claude: the wall inscription and most of the items.
