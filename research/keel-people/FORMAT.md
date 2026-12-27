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
