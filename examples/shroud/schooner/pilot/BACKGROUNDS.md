# Moving backgrounds, version 1

What Schooner loads behind its home screen, whoever made it: us, the person, a stranger or an AI. A
background is data and never a program. It is a short text list and up to eight pictures. The list
says how each picture may move, in the words below. There is no word for reading, listening,
connecting, waiting or being pressed, so none can be said. `living.cap` reads and draws it, and
refuses the whole list if any line is not exactly as written here.

## The list

At most 4,000 bytes of plain text. The first line is `background 1`. Every line ends with a line
end, the last one too. Words and numbers are one space apart. Numbers are whole, without a `+` or
leading noughts. At most 40 lines beside the first and the pictures.

| Line | Numbers, least to most | What it does |
|---|---|---|
| `picture W H DOTS` | 8 to 4400, 8 to 4400, 1 to 8 | A picture that comes with the list, W by H dots, DOTS halves of a dot to a point. They count from 0, at most 8, and at most 12,000,000 dots together |
| `sea R G B CALM` | 0 to 255 each, 0 to 200 | The water's own colour, and how ruffled it is. Without this line there is no water, and the rest fills the screen |
| `sky P REACH SECONDS` | 0 to 7, 0 to 200, 10 to 900 | Picture P fills the sky. Its clouds drift up to REACH points in SECONDS, and never end |
| `stars N` | 0 to 400 | Stars, where the sky is dark enough |
| `shore P` | 0 to 7 | Picture P stands on the horizon. Its last 3 points are under water |
| `afloat P WIDE TALL LINE SIZE ROLL BOB SECONDS SHEER` | 0 to 7, ±720, ±720, 1 to 300, 10 to 200, 0 to 60, 0 to 60, 2 to 60, 0 to 40 | Something at anchor, WIDE across, SIZE hundredths of its own size. LINE is how far below the horizon its waterline is. TALL replaces WIDE on a screen taller than it is wide |
| `light X Y R RED GREEN BLUE BRIGHT CORE BEAT ON` | ±1080, -200 to 600, 1 to 400, 0 to 255 three times, 0 to 1000, 0 to 60, 0 to 60, -1 to 39 | A sun, moon or lamp with a glow R points wide. BEAT is the seconds it takes to come round, 0 for steady. ON is -1, or the line that carries it: an `afloat` line above it, counting from 0 and leaving out the pictures |
| `frames P N TENTHS` | 0 to 7, 1 to 72, 1 to 50 | Pictures drawn ahead, N of them one under another in picture P, fill the screen, or everything above the horizon if there is a sea, and are shown in turn, each for TENTHS of a second |
| `figure P ACROSS DOWN TENTHS X UP TALL` | 0 to 7, 1 to 16, 1 to 16, 1 to 50, ±1080, -200 to 600, 8 to 600 | Someone or something that moves in one place. Picture P holds ACROSS by DOWN pictures of one size, at most 72, dividing exactly and each at least 8 dots a side; they are shown row by row, each for TENTHS of a second. X is the middle of its bottom edge, UP the height of that edge, TALL its own height |
| `rain N SLANT` | 0 to 400, ±60 | Rain, blown SLANT points across for each 100 it falls |
| `snow N` | 0 to 400 | Snow |

On a screen taller than it is wide a figure is kept wholly on the screen, and at most six tenths as wide as it.

Figures, rain and snow are seen only above the horizon, and are mirrored in the water; without a sea that is
the whole screen. They are drawn at one dot to a point, as the sky is. A shore with one of
them in front of it is drawn that way too, a little softer than usual on a sharp screen.

Places are in points of a view 1,440 across, from its middle and up from the horizon. Lines are drawn
in order, back to front, and whatever is above the horizon is mirrored in the water. A picture must be named
before a line uses it, and cannot be used both as a sky or frames and as something clear in places.

A still picture needs none of this: Schooner shows it as it is.

## The pictures

Rows from the top left. `shore`, `afloat` and `figure` pictures are clear around the edges. In a file, use WebP
or PNG at exactly the size the list says; a program without a decoder takes blue, green, red and alpha
bytes, colour already multiplied by alpha. Schooner has no picture decoder yet. On the trial page the
browser reads them.

## What drawing one costs

Every part is worked out from the time alone, so frames can be skipped, stopped or drawn once: with
the time held at 12 seconds it is the still picture for people who want no movement. The page
draws at most twelve pictures a second and uses at most half of one processor core for it. It stops
when nothing of it can be seen.

`living_test.sh` checks that lists which break these rules are refused, and that the least and most of
every number can be drawn at five picture sizes and four screen sizes without stopping the program.
It is not a proof.
