# The light person's file, version 1

`NAME.klp`, the least byte first:

1. `KLP1`, then how long the header is (4 bytes), then the header, JSON padded with spaces to a multiple of four.
2. The corners, `stride` (24) bytes each. The corners that the smallest size needs come first, then those the next one adds, and so on.
3. The triangles, three 2-byte numbers each, the smallest size first.

Header: `version`; `corners` and `triangles`, how many each size needs, the largest size first; `stride`; `level`, how high the eyes are, mm; `mid`, the middle of the head; `tall`, mm.

| Bytes | What |
| --- | --- |
| 0 to 5 | place at rest, three signed numbers, 1/16 mm: x backwards, y up, z to their left |
| 6 | kind: 0 cloth, 1 skin, 2 hair, 3 shoe, 4 eye, 5 a single lock, 6 something hard. 128 more: this corner has its own colour |
| 7 | how many mm farther off to draw it than it is: more than nought for skin and under layers that clothes hid, so that they never show through as somebody moves |
| 8 to 10 | which way it looks, three signed bytes |
| 12 to 15 | where in the pictures (two numbers, 65535 is one); or, with its own colour, red, green, blue as a screen has them, and the dye |
| 16 to 19 | four bones, of the 66 in keel-athletes' `lib/borne` |
| 20 to 23 | how much each has of it, 255 in all |

`NAME.webp` is the colour, with the light that reaches into each hollow already in it; its alpha is how much hair there is. `NAME-slope.webp`, half the size, is which way each point looks at rest; its alpha is the dye: 255 keeps its own colour, 170 waits for the first colour that a team or a seat gives, 85 for the second.

The two largest sizes wear the pictures. The two smallest have a colour in each corner, so they need no picture and can be drawn before one has come.

A size or a field that a file doesn't have is left out, and a reader does without it. A change that an old reader would get wrong raises `version`.

# How people move, version 2

`NAME.kll` holds many people, the least byte first. Gzip takes about a sixth off it.

1. `KLL1`, then how long the header is (4 bytes), then the header, JSON padded with spaces to a multiple of four.
2. Each person's numbers, one after another, from where the header says (`at`).

Header: `version`; `many`, how many sums tell a moment (32), and `close`, how many of those have two bytes (12); `laps`, how many moments `go` runs on past the landing it ends with; `bones` (66); `people`, each with `of` (their number), `tall`, `at`, `n` (how many moments), and `pieces`: name, how many moments, how many ms from one to the next.

A person's numbers, with W the turns and slides that are told (three for each) and K `many`:

| What | Kind |
| --- | --- |
| where each bone begins at rest, metres | 66 x 3 floats |
| their middle | W floats |
| the ways they move from it | K x W floats |
| each moment's step from the one before: ahead and to the left (1/32000 m), round to the left (1/1000 degree) | n x 3, two bytes, signed |
| each moment's first `close` sums, as the change from the moment before | n x close, two bytes, signed, going round |
| and the others | n x (K - close), one byte, signed, going round |

After a multiple of four bytes, from where the header says (`hands`), what their arms do as they stand. The arms are told from the chest outwards, so a gesture goes with however they happen to be breathing, swaying or turning. The header has `hand_sums` (16) and `hand_close` (6), and each person `gestures`: name, how many moments, how many ms from one to the next, and the two moments between which it goes round for as long as it is held.

| What | Kind |
| --- | --- |
| what the ways below are multiplied by | float |
| the middle of the arms' turns, three for each bone, then the slides of both shoulder joints | A floats |
| the ways they move from it | `hand_sums` x A, two bytes, signed |
| each moment's first `hand_close` sums, in 1/32767 | n x `hand_close`, two bytes, signed |
| the others, in 1/127, and how far the head goes down, half degrees | n x (`hand_sums` - `hand_close` + 1), one byte, signed |

Pieces: `stand` goes round and round; `walk`, `slow`, `left` and `right` are one stride each, from a landing of the left foot to the next, with the right one's half way; `go`, `stop_l`, `stop_r`, `up` (one step forward) and `turn N` (N degrees to the left) are gone through once.
