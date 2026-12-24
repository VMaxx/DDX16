# DarkDelve X16 v1.1

A dragon guards the Heartstone, the floors are no longer safe, and good weapons have to be earned.

> **Saved games from v1 do not work in v1.1.** Please start a new game. If you have already unlocked the random dungeons, they stay unlocked as long as you keep the file `DDUNLOCK`.

## New

- **A boss.** A dragon, half again as big as any other monster, waits on level 12. The Heartstone is now locked in a chest, and you can't get to it without a fight.
- **Traps.** Some plates in the floor fire arrows or release poison gas, and a few traps can't be seen at all. Quick heroes may dodge an arrow. Poisoned heroes have green HP that doesn't come back by itself: use a red vial, a healing spell or a shrine.
- **New starting weapons.** Haldor and Skara start with daggers, Elwen with a sling and Zorian with a wand. The sling and the wand both work from the back row.
- **Death sounds.** Every monster has its own when it dies (needs 1 MB of RAM).

## Changed

- **Better gear comes later.** The best weapon and armour in the game used to be on level 1. Now they are spread over levels 1 to 10, so the early levels are harder.
- **New pictures** for the golem, gargoyle, shade, skull key and gate, and touch-ups to several other monsters.
- **New colours** on levels 4 and 5.
- **Inventory:** moving up from the top goes to the bottom of the list, and the other way round.

## Installing

Download `DarkDelve-X16-v1.1.zip` and unpack it. Copy **all** the files over the old ones: the program and the sound file have to be from the same version.

In the emulator, from its own folder:

```powershell
.\x16emu.exe -ram 1024 -fsroot "C:\DarkDelve" -startin "C:\DarkDelve" -prg "C:\DarkDelve\DARKDELVE.PRG" -run
```

The game runs on a standard 512K X16. The recorded sounds need 1 MB; without it you get simpler ones. So far it has only been tested in the emulator (r49), so if you try it on a real X16, please let me know how it goes.

## For level builders

- New trigger actions `('arrow', n)` and `('poison', n)`, and the map square `!` for a hidden trap.
- A level can have a boss, and `'boss_drops'` says what it leaves behind.
- Several monsters can share one sound file, which is stored only once.
- About 11K of the first 512K is free for new monsters, items and levels, up from about 4K.

`src\MAPS.md` explains the levels, the README the pictures and sounds.
