# Building levels for DarkDelve X16

This is for the built-in dungeon. The random ones make their own levels (see the
main README).

Levels are written in `tools\build_data.py`, in the `LEVELS` list. Each level
is a Python dictionary:

```python
{
    'map': [
        "########################",
        "#@.....#.........#.....#",
        "#......D....r....D..$..#",
        ...
    ],
    'items': [['APPLE'], ['CHEST', 'BREAD', 'WATER'], ...],
    'triggers': [('toggle', 0), ('msg', 'A LEVER IN THE GREAT HALL', 'RAISES THE EASTERN GATE.')],
    'colours': ('BROWN', 'GREY'),          # optional
},
```

Run `build.ps1` after an edit. The build checks the levels and stops with a
message naming the level and the square when something is wrong, then prints
the memory left (see the end of this file). `build.ps1 -Level 5 -Run` starts a new
game on level 5, to try it.

## Level order

- The game always has 12 levels (`TOTAL_LEVELS` in `tools\build_data.py`). All 12
  are hand-made now; for more, raise it (and the title page's `TWELVE` in
  `src\data.asm`). 20 levels fitted when that was tried, before the boss was added.
- Your hand-made levels come first, in the order you list them.
- The level that holds the `HEARTSTONE` is always the last level (12),
  wherever it appears in the list. Exactly one level must hold it.
- With fewer than 12 in the list, generated levels fill the gap before the last
  one. Generated levels have monsters
  and colours that suit their depth, link to your stairs on their own, and
  have **no fountains**.

## The map

- Up to 32 rows of up to 32 characters. Short rows and missing rows are
  filled with wall, so a small level can be written small.
- Columns and rows are counted from 0, starting at the top-left corner. Error
  messages give squares as (column, row).
- Every floor square, item, monster, plate and teleport destination must be
  reachable from the start (level 1) or from the stairs up. Doors, gates and
  fake walls count as passable for this check.

### Squares

| Char    | Square                 | Notes                                                                       |
|---------|------------------------|-----------------------------------------------------------------------------|
| `#`     | wall                   |                                                                             |
| `.`     | floor                  |                                                                             | 
| `@`     | party start            | floor; put one in the whole game, on the first level                        |
| `$`     | item spot              | floor; takes the next entry from `items`                                    |
| `*`     | teleport destination   | floor; see `T`                                                              |
| `D`     | door, closed           | open and close it with SPACE                                                |
| `O`     | door, open             |                                                                             |
| `L`     | locked door, iron key  | the key is used up                                                          |
| `Y`     | locked door, gold key  | the key is used up                                                          |
| `Q`     | locked door, dragon key| the key is used up                                                          |
| `H`     | gate, closed           | opened and closed only by triggers                                          |
| `X`     | fake wall              | looks like wall; the party can walk through                                 |
| `>`     | stairs down            |                                                                             |
| `<`     | stairs up              | needs a floor square (`.`) beside it                                        |
| `P`     | pit                    | drops the party to the level below, with fall damage                        |
| `_`     | pressure plate         | trigger: fires every time the party steps on it                             |
| `!`     | hidden trap            | trigger: looks like floor; goes off once, the first time it is stepped on   |
| `S`     | wall switch            | trigger: fires each time it is used (face it, SPACE)                        |
| `T`     | teleporter             | trigger: fires every time the party steps on it                             |
| `W`     | writing on the wall    | trigger: shows its inscription when used                                    |
| `F`     | fountain               | in a wall: use it to fill the party's water (any number of times)           |
| `A`     | shrine                 | in a wall: use it to heal everyone fully; a dead hero comes back at half HP |
| `a`-`z` | monster                | stands on floor; see Monsters                                               |

`S`, `W`, `F` and `A` are wall squares. The party stands in front of them,
facing them, and presses SPACE (or fire).

### Stairs and pits between levels

- A level's `>` must be on the **same column and row** as the next level's
  `<`. Within one level `<` and `>` can be anywhere.
- The party arrives on a floor square beside the stairs.
- A pit `P` drops the party onto the same column and row of the level below.
  That square must be floor (not wall, door, gate, stairs, fountain, shrine,
  switch, inscription or teleporter).
- Next to a generated level, only your own level's stairs matter: the
  generated level lines up with them.

## Items

Each `$` on the map takes the next entry of `items`, reading the map top to
bottom, left to right. The number of `$` squares and the number of entries
must be equal. Each entry is a list, so one square can hold a pile:

```python
'items': [['APPLE'], ['SWORD', 'TORCH'], ...]
```

| Item | What it is |
|---|---|
| `DAGGER` 4, `MACE` 6, `SWORD` 7, `AXE` 10, `STAFF` 3 | weapons (the number is the damage) |
| `SLING` 4, `WAND` 3, `BOW` 6 | ranged weapons: work from the back row |
| `LEATHER` 2, `CHAINMAIL` 4 | armour (taken off each hit) |
| `TORCH` | light |
| `APPLE` 40, `BREAD` 90 | food |
| `WATER` 100 | water (a waterskin) |
| `REDPOTION` 35 | heals |
| `BLUEPOTION` 25 | restores magic |
| `LIFESCROLL` | brings a dead hero back at a quarter of full HP |
| `IRONKEY`, `GOLDKEY` | open `L` and `Y` doors, and chests locked with them |
| `DRAGONKEY` | opens `Q` doors; not for chests |
| `SKULLKEY` | only for chests locked with it |
| `HEARTSTONE` | the goal: its level is always the last |

The heroes start with a dagger (Haldor and Skara), the sling (Elwen) and the wand
(Zorian): `hi_weapon` in `src\data.asm`. Better gear is spread over the levels:

| Level | Weapon or armour |
|---|---|
| 1 | leathers; mace (gold chest, its key is on level 2) |
| 3 | sword (in the chest with the iron key) |
| 4 | bow |
| 5 | leathers |
| 6 | axe |
| 8 | chainmail |
| 10 | axe |

`build.ps1 -Level n` gives its party what there is to find before that level
(`try_party` in `src\game.asm`): change that too when you move things.

### Chests

`CHEST` first in a list makes the square a closed chest; the rest of the
list is inside it, hidden until the chest is opened (G).

```python
['CHEST', 'BREAD', 'WATER']              # opens with G
['CHEST:GOLDKEY', 'REDPOTION', 'AXE']    # locked: needs the gold key (used up)
```

The lock can be `IRONKEY`, `GOLDKEY` or `SKULLKEY`. An open chest stays on
the square.

## Monsters

Put a monster's letter on a floor square. Each monster type is a file in
`monsters\` (stats, letter, pictures); see `monsters\README.md`.

| Letr|  Monster | HP  | Att| Def|Sped| XP  |
|-----|----------|-----|----|----|----|-----|
| `b` | bat      | 20  | 2  | 10 | 15 | 4   |
| `r` | rat      | 20  | 3  | 5  | 22 | 5   |
| `k` | skeleton | 30  | 7  | 15 | 40 | 20  |
| `p` | spider   | 30  | 6  | 10 | 30 | 15  |
| `s` | slime    | 30  | 20 | 0  | 80 | 8   |
| `e` | beetle   | 37  | 5  | 20 | 31 | 12  |
| `f` | fungoid  | 40  | 6  | 20 | 25 | 18  |
| `i` | imp      | 40  | 9  | 15 | 40 | 30  |
| `a` | shade    | 45  | 12 | 10 | 50 | 50  |
| `z` | zombie   | 50  | 10 | 5  | 70 | 25  |
| `l` | icelice  | 55  | 10 | 20 | 27 | 40  |
| `m` | icemosq  | 55  | 12 | 20 | 27 | 45  |
| `n` | serpent  | 55  | 11 | 10 | 40 | 40  |
| `c` | icegoblin| 65  | 14 | 20 | 45 | 50  |
| `w` | wraith   | 70  | 13 | 30 | 24 | 60  |
| `y` | gargoyle | 75  | 14 | 35 | 55 | 75  |
| `d` | demon    | 100 | 18 | 25 | 40 | 110 |
| `t` | troll    | 100 | 18 | 25 | 40 | 110 |
| `g` | golem    | 120 | 16 | 25 | 60 | 100 |
| `o` | dragon   | 255 | 34 | 30 | 45 | 250 |

(This table was correct when written; the files in `monsters\` are what
counts.) Speed is frames between moves, 50 a second: smaller is faster.

A level can have at most **32 monsters**, of any types but the dragon, which can
only be on one level.

Monsters do not get stronger with depth: a level is as hard as the monsters
you place. Heroes gain HP, STR, DEX and WIS as they level up.

### The boss

The dragon (`o`) is a boss: a monster whose picture has 96x96 dots for each view
(the main README has the layout). There can be one kind of boss, on one level only;
the build stops if it finds another. Its pictures are loaded from the SD card
(`BOSS.BIN`) on the way into that level, in the place of 24K of pictures the level
does not need. So the level cannot use every kind of monster: if too many are in the
way, the build says so. Place it once.

The level can also say what the boss leaves where it dies, which can be any item:

```python
'boss_drops': 'SKULLKEY',
```

The item is counted as one of the level's items, but needs no `$` square.

### The quest on level 12

As an example, this is how the last level is made:

1. The dragon key lies on the `$` in the north-east room.
2. It opens the `Q` door to the north-west room, where the dragon (`o`) is.
3. The dragon drops the skull key (`'boss_drops'`).
4. That opens the chest in the same room, `['CHEST:SKULLKEY', 'HEARTSTONE']`.

The chest makes sure the party cannot run past the dragon and take the Heartstone.
The build does not check that a key can be reached before its door or chest: take
care that it is not behind the door it opens.

## Triggers

`triggers` has one entry for each `S`, `_`, `!`, `T` and `W` square, in reading
order (top to bottom, left to right). An entry is one action, or a list of
actions that all happen together, in order.

| Action | What it does |
|---|---|
| `('toggle', g)` | flips gate `g`: closed opens, open closes |
| `('open', g)` | opens gate `g` (nothing if already open) |
| `('close', g)` | closes gate `g` (nothing if already closed) |
| `('tele', n)` | moves the party to the n-th `*` on this level |
| `('msg', 'LINE ONE', 'LINE TWO')` | shows two lines of text |
| `('arrow', n)` | an arrow hits a hero in front for n/2 to 1.5 n, less armour (n: 1-100) |
| `('poison', n)` | gas: every hero loses n HP, 1 every 2 seconds (n: 1-255) |

- Gates are numbered by the `H` squares in reading order, from 0. `g` can be
  one number or a list: `('close', [0, 1, 2])`.
- Teleport destinations are the `*` squares in reading order, from 0.
- Text: capitals, digits and punctuation only, at most 40 characters a line.
- A gate will not close on a monster or the party standing in it.
- Gates are saved with the game and stay as they are when you leave a level.

Examples:

```python
('toggle', 0)                                   # a lever that works gate 0
[('open', 1), ('close', 0)]                     # plate: opens the way ahead, shuts the way back
('close', [0, 1, 2])                            # reset switch for a plate puzzle
[('close', 0), ('tele', 2)]                     # shuts a gate and moves the party
('msg', 'THE GUARDIAN NEVER SLEEPS.',            # an inscription
        'ONLY THE DRAGON KEY OPENS ITS DOOR.')
```

### Traps

```python
('arrow', 12)                       # on a plate _ (fires each time) or hidden ! (once)
[('arrow', 12), ('close', 0)]       # an ambush: the gate shuts as well
```

- An arrow can be dodged, with a chance of 2 in 100 for each point of DEX. When
  both heroes in front are dead it goes for the back row.
- Poison does not kill: it stops at 1 HP. Until it wears off the hero's HP is green
  and does not come back by itself. A red vial, a healing spell or a new level cures one hero, a
  shrine everyone. A second dose does not add to the first; the larger one counts.
- A plate looks the same whether it is a trap or part of a puzzle.
- Random dungeons have no traps.

The traps there are now:

| Level | Column, row | Trap |
|---|---|---|
| 3 | 18, 14 | plate, arrow 10 |
| 5 | 11, 10 | plate, poison 15 |
| 7 | 10, 8 | hidden, arrow 14 |
| 9 | 9, 3 | hidden, poison 20 |
| 10 | 18, 9 | plate, arrow 18 |
| 11 | 10, 8 | plate, arrow 20 |
| 11 | 18, 9 | hidden, poison 25 |

### A plate puzzle

```
A: [('open', 0), ('close', 1)]     B: [('open', 1), ('close', 2)]
C: ('close', 0)                    D: ('open', 2)
reset switch: ('close', [0, 1, 2])
```

Walking A, B, D opens the three gates in turn; stepping on C shuts gate 0
again. Toggles depend on how often a plate was stepped on, so use `open` and
`close` when the pattern must always work the same way. Put the reset switch
where a trapped party can still reach it.

## Colours

```python
'colours': ('BROWN', 'GREY'),       # walls, then floor and ceiling
```

Colour names: BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE,
BROWN, LIGHT RED, DARK GREY, GREY, LIGHT GREEN, LIGHT BLUE, LIGHT GREY (or
numbers 0-15). Without the line a level is DARK GREY / GREY. Walls cannot be
black. Doors, monsters, items and the map keep their own colours.

## Food and water

The party drinks 1 water every 4 seconds (15 a minute) and eats 1 food every
6 seconds, and resting to heal uses them up at the same rate per HP. Water
and food each go up to 255. Without water or food the party stops healing
and loses HP.

NOURISH (a spell) makes food, but nothing makes water except fountains and
waterskins. A party spending 3-5 minutes a level needs a fountain every 2-3
levels; one beside the stairs is the most useful.

## Memory

The maps are in banked RAM, about 400 bytes a level. What else there is a limit to:

| Thing | Limit | Cost in low memory |
|---|---|---|
| items (each item in a pile or chest, each chest lock, and what the boss drops) | 144 in the whole game (`NOBJ` less 16 for dropping) | |
| monsters | 200 in the whole game (`NMON`), 32 on a level (`LVMON`) | |
| doors and gates | | 1 byte for every level, for each one more on the level with the most |
| trigger actions | | 6 bytes each |
| inscriptions | | their text |
| explored squares | | 1 bit for each square the party can see |

`NOBJ`, `NMON` and `LVMON` are in `src\main.asm`. The build stops with a message when
there is too much of something. At the end it prints how much low memory is free and
the last bank the data reaches; 62 is the last it can have.

On 23 December 2026 the 12 levels had 59 of the 144 items and 142 of the 200 monsters,
with 5.3K of low memory and 11.9K of banked RAM free. Pictures of new monsters and items,
and more levels, all come out of those 11.9K.
