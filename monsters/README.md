# Monsters

**On the X16 the pictures come from `art\monsters\*.png` (see the main README).**
The picture in a text file is only used while there is no PNG file for it. The rest
of this page is from the C64 version; what it says about stats and sounds holds.

Each `.txt` file here is one monster type. The build reads them in file-name
order: `01_rat.txt` is type 1, `02_slime.txt` type 2, and so on, up to 26
types. Names, colours and stats stay in memory.

## Making your own

1. Copy one of the files, for example `15_troll.txt` to `21_ogre.txt`
   (the next free number: there are 20 now).
2. Change `name`, `letter` (a lower-case letter no other monster uses),
   `colour` and the stats.
3. Draw the picture: 21 rows of exactly 24 characters.
   - `.` see-through
   - `k` black (outlines)
   - `c` the monster's own colour (`colour:`)
   - `w` white (eyes, teeth, highlights)
4. Run `build.ps1`. It checks the file and stops with a clear message if
   something is wrong (a short row, an unknown character, a stat over 255).
5. Draw its real picture as `art\monsters\21_ogre.png` (the main README has the
   layout) and build again. `gen\art_preview.png` shows all the pictures.

Things to know:

- Each pixel is a C64 multicolour pixel, two screen dots wide, so the
  picture looks twice as wide as it does in the text file. Up close it is
  also drawn twice as tall.
- Short monsters leave empty rows at the top: row 21 stands on the floor.
- Black outlines vanish against the dark dungeon, so give a monster a bright
  enough `colour`. The C64 colours are 0 black, 1 white, 2 red, 3 cyan,
  4 purple, 5 green, 6 blue, 7 yellow, 8 orange, 9 brown, 10 light red,
  11 dark grey, 12 grey, 13 light green, 14 light blue, 15 light grey.
- `speed` is the number of frames between actions (50 a second), plus a
  random 0-15: smaller is faster. An action is a step, or an attack when the
  monster is next to the party, so speed sets both. For reference: bat 15,
  rat 22, skeleton 40, golem 60, slime 80.
- A level can use any of the monster types.

## Adjusting the stats

`tools\monster_lab.py` lists every monster with its stats; click a heading
to sort. Pick one and move the sliders (or type the numbers) for hit points,
attack, defence, speed and experience, or choose its colour, and it works out
what they mean in a fight: how often it attacks and for how much, how fast it
wears down a hero, and how many hits each of the starting heroes needs to
kill it. It also says which levels use it (as of the last build). "Save to
monster file" writes the numbers here; then run `build.ps1`. Names and map
letters are only shown: levels refer to monsters by them.

## Drawing in a paint program

Paint over `art\monsters\NN_<name>.png`, then run `build.ps1`. The file holds
the close-up, the attack picture and the two far views side by side; see the
main README.

## Attack sound

On an X16 with 1 MB of RAM a monster's attack is a recording, if there is one:
`sounds\<name>.wav` (see *Recorded sounds* in the main README). This line, after the
stats, is what a machine with 512K plays, and a monster without a recording:

```
sound:   noise 50 0 6
```

That is the waveform, the starting pitch, the sweep and the length:

- waveform: `triangle` (soft, hollow), `saw` (buzzing), `pulse` (reedy,
  squeaky) or `noise` (hiss, rattle, roar)
- pitch: 1-255, low to high. For noise a low number rumbles and a high one
  hisses.
- sweep: how much the pitch changes every frame: minus falls, plus rises,
  0 stays put. Small numbers (1-4) slide gently, 8 or more swoops.
- length: in frames, 50 a second.

The sound fades out over its length. For a different shape add two more
numbers, attack and decay, 0-15 each, as for the SID chip:
`sound: saw 7 0 30 4 9` swells in before it fades.

When the monster dies, `sounds\<name>_death.wav` plays, or its attack recording
slowed down (see *Recorded sounds* in the main README).

The sound plays whenever the monster attacks, hit or miss, in place of the
swing and hurt sounds. Leave the line out and the monster makes those
instead. Each sound costs 5 bytes of memory.

Some of the current sounds: rat `pulse 80 15 12 0 9`, slime
`triangle 10 -1 18`, skeleton `noise 52 -9 14`, troll `noise 4 0 11`,
wraith `noise 13 20 40`. To try sounds out, run `tools\sound_lab.py`
in the C64 project (not included here; it changes that project's files, so copy the
`sound:` line over here): pick a monster, move the
sliders and it plays the sound each time you let go (Space plays it again).
"Save to monster file" writes the `sound:` line there. The lab plays the game's own effects (swing, hurt,
door...) too, for comparison. It works the sound out the way the SID chip
plays it, but VICE or a real C64 will sound a little different.

To hear them exactly as the C64 plays them, use its sound test, also in that project:
`tools\build_soundtest.py --run` builds `build\soundtest.prg` from the
monster files and starts it in VICE (the `.prg` also runs on a real C64).
Cursor up/down chooses a line (which sound, wave, pitch, sweep, length,
attack, decay, and whether it fades over its length), cursor left/right
changes it by 1 and `+`/`-` by 10, Space plays it again and `R` goes back to
the file's sound. It shows the `sound:` line to copy into the monster's file
(the C64 shows the file name's `_` as an arrow). The game's own effects come
after the monsters, marked `*`. Run it again after changing a file.

## Attack picture

When the monster straight ahead of the party attacks, it lunges three lines
forward and shows its attack picture for about a third of a second: the second
box of its PNG file.

## Using a monster in a level

Hand-made levels in `tools\build_data.py` place monsters with their
`letter` on the map. The generated filler levels pick from the `bands` list
in `_dummy()`: one group of four letters per stretch of levels, tougher
further down. The troll, shade, ice goblin, ice lice and ice mosquito are
in none of the groups, so they only appear where your own levels place them,
and in the random dungeons, which use every monster (sorted by `xp`) but the boss.
