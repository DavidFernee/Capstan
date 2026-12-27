# Schooner's Game Library

One place, on the desktop and on the television, to find and open the games and simulators made in
Capstan: eleven to play and eight to watch.

| File | What it does |
|---|---|
| `library.cap` | The list, in one place: each game's name, what it is, how it is worked, how it was made |
| `covers.webp`, `covers.py` | The covers, cut from pictures of the games themselves |
| `../pilot/games.cap`, `../tv/games.cap` | The two screens |
| `package.cap` | How a game is packaged, and the only way to open a package |
| `package_tests.cap`, `test.sh` | Tests of that, most of them hostile |

## What works, and what doesn't yet

The screens work. **No game is packaged yet, and none runs inside Schooner.** Choosing one opens its web
page in a new tab. The addresses are private, so they are not in the repository: both builds read
them from the file named by `GAME_PAGES` (a list of 19 addresses, in the list's order). Without it a
game's page says that it isn't linked.

## How a game is packaged

A manifest fixes the length and SHA-384 of every part, so one digest stands for the whole game.
Schooner opens a manifest only if that digest is on the list it was given, and compares it before
reading a byte. `package.cap` begins with the layout. What follows from it:

- **There is nowhere to ask for anything.** A package has no field for the network, the camera, the
  microphone or a person's files, so neither a mistake nor a maker can turn one on.
- **What was checked is what is used.** The bytes are copied before they are measured, and the type
  that says "checked" can be made only in that file.
- **One game has one manifest.** Parts are in a fixed order with plain names, nothing may follow
  the last, and a name can't hold a character that hides, joins or turns text round.
- **Credits travel with the game,** in the manifest, for the screen to show.

`test.sh` turns over every bit of a manifest, cuts it short at every byte, and tries 6,000 damaged
ones whose digests *are* on the list, to see that the reader holds even if the list is wrong.

## Limits

- Who signs the list, and how a system gets a new one, waits for Schooner's signing scheme.
- Refusing the network is only as good as the walls round a running game. Those are the kernel's, and
  nothing here is joined to them yet. The memory limit is stated here and enforced nowhere.
- A part can be 64 MiB at most, as Seachest measures no more at once. Some of the games are larger
  and would need to be cut into parts. Measuring goes through a list of whole numbers, which takes
  several times the part's own size in memory.
- Saved games, and playing between two machines, need designs of their own.
- Not in the test suite.
