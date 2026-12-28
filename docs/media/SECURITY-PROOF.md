# What Halyard's security proof claims

**Status:** the claims are written; the table at the end says which are proved, and for what. Nothing
is claimed for a decoder that is not in the table.

David, 27 December 2026: "Halyard's the layer that removes the possibility of all of the media
vulnerabilities, we'll prove that too".

A media vulnerability is a file that makes the program opening it do something other than show or
play it: run code, change or reveal memory, reach a file or the network, stop the program, or use up
the machine. The proof is that no file can do any of these through a Halyard decoder, whatever bytes
it holds. The claims below are about every file, not about the ones that were tried.

## The claims

For a decoder D, every byte sequence b, and every allowance A (the longest side, the most pixels and
the work the caller permits):

| Claim | What is proved | What it rules out |
|---|---|---|
| **HP-1, it always answers** | D(b, A) gives a result. None of the checks that Capstan makes as it runs can fail: no position outside its bytes or list, no overflow, no division by zero, no bad shift, no value outside a byte | a file that stops the program (CWE-617, 248); reading or writing out of bounds (CWE-125, 787) even if a run-time check were missing; integer overflow (CWE-190) |
| **HP-2, no more than was agreed** | every buffer D fills stays within a bound worked out from A and the length of b before it is filled; what is unpacked is never longer than the size asked for | a small file that unpacks into a huge one (CWE-409, 789) |
| **HP-3, it ends** | the number of steps D takes is at most a fixed multiple of A's work plus the length of b | a file that never finishes (CWE-835, 400) |
| **HP-4, it reaches nothing** | D and all it calls use only their arguments: no file, directory, network, program, clock, device, random number or printing | a file that opens another file, a link or a program; one that sends anything out |
| **HP-5, all or nothing** | D gives either a whole picture, with exactly 4 x width x height bytes, or a reason and no picture | code that trusts a half-made picture |
| **HP-6, what is kept is clean** | the file Schooner writes after opening one from outside (SF3) is a valid file of the one strict form, and opens to the same picture or sound | passing a hostile file on to another program |

HP-1 matters although Capstan already checks each access as it runs. The run-time checks turn a mistake
into a stop. HP-1 says there is no mistake to stop at.

## What the claims leave out

- **Decoding wrongly without harm.** A decoder could give the wrong colours and meet HP-1 to HP-5. That
  is tested against other decoders and published test files, not proved. HP-6 is the exception: it says
  the rebuilt file opens to the same picture as the one that was decoded.
- **Running out of memory.** HP-2 bounds what a decoder asks for. If the caller allows more than the
  machine has, the program stops at its memory limit. Choosing the allowance is the caller's job, and in
  Schooner the program's memory budget holds in any case.
- **How long it takes in seconds.** HP-3 counts steps. A slow machine takes longer.
- **What a picture says.** A true picture of a false notice, or a sound that speaks a command, is a valid
  file. Schooner's session rules deal with those (D3, D4).
- **What can be learned from timing.** How long a decode takes may reveal something of the picture.
- **Everything underneath.** The proof is about the source, as Schooner's PC-1 to PC-6 are. It relies on:
  - the tool that reads the source into logic;
  - Capstan's compiler and runtime;
  - the C compiler, where one is used;
  - the processor doing what its manual says.

  The compiler has its own proofs in progress (`docs/architecture/HOL-KERNEL.md`).
- **Other people's decoders.** A program that decodes a file with its own code gets nothing from this. On
  Schooner it receives the rebuilt file (HP-6), which is why HP-6 is on the list.
- **Formats Halyard does not open.** They are refused, so they are safe and also of no use.

So what may be said, once every row below is proved for a format: *no file of that format can harm a
program that opens it with Halyard, if Capstan's compiler and the processor are right.* Until then, say
which claims hold and for which decoder.

## How it is proved

1. `tools/hol_halyard_check.py` reads a decoder's source, with the few facts that hold each time round a
   loop written beside it (the lines that begin `//!`). It follows every path. For every operation that
   could fail it writes down one statement: from what is known at that point, the operation cannot fail.
   It refuses any form of code it does not know. The statements are in `lib/hol/halyard_checks.cap`.
2. `lib/hol/halyard.cap` proves every statement with the project's own proof kernel, which can only build
   true theorems. A statement that cannot be proved fails the test.
3. The loop facts are themselves statements, on the way in and each time round. A wrong one cannot pass.
   A note may also set limits on every item a list holds; then each write to that list is shown to keep it.
4. The reading uses 17 laws of arithmetic: how large a product, a quotient, a remainder, a shift or the
   bits of two numbers can be. Each is proved in general form in the same file.
   Arithmetic that is written to wrap round (`wrapping_add`, `wrapping_mul`, `wrapping_shl`) never stops a program. The
   reading takes it to give any number at all, so nothing is claimed of what it gives until its bits are cut.
5. `tests/hol_halyard_mutants.py` breaks the decoders on purpose in 272 ways, one at a time (a check left
   out, a limit one too high, a loop that stands still). Each must be refused, or the test fails.

A decoder's functions are read one at a time. Each states what it needs and what it gives back; every
caller is shown to give it what it needs. A function that calls itself is refused.

**What is trusted.** The proof kernel checks the statements. It does not check that they are the right
statements: that is the reading, about 1,900 lines of Python. The reading decides which operations can
fail, follows the paths and loops, multiplies out products and puts numbers into the 17 laws. A mistake
there could leave out a statement that is needed. The 272 broken decoders and the damaged files are the
evidence that it does not; they are not a proof.

## Where it stands

"Proved" means as described above, for the source.

| Part | HP-1 | HP-2 | HP-3 | HP-4 | HP-5 | HP-6 |
|---|---|---|---|---|---|---|
| Unpacking (`inflate.cap`) | proved | in part | in part | by the reading | - | - |
| PNG (`png_read.cap`) | proved | in part | in part | by the reading | in part | checked each time |
| JPEG, plain and progressive (`jpeg_read.cap`) | proved | in part | in part | by the reading | in part | checked each time |
| GIF, first picture (`gif_read.cap`) | proved | in part | in part | by the reading | in part | checked each time |
| FLAC music (`flac_read.cap`) | proved | in part | in part | by the reading | in part | checked each time |
| Writing the clean copy (`pack.cap`, `png_write.cap`, `jpeg_write.cap`, `flac_write.cap`, `rebuild.cap`) | proved | in part | in part | by the reading | - | - |
| VP9 film (`video.cap`, `plain_bits.cap`, `deep.cap`, `vp9_*.cap`) | proved | in part | in part | by the reading | in part | not yet |
| AV1 film (`av1_*.cap`, `deep.cap`) | proved | in part | in part | by the reading | in part | not yet |
| Opus, the sound in film (`opus_*.cap`, `voice_*.cap`) | proved | in part | in part | by the reading | - | not yet |
| WebM, in pieces as it arrives (`webm_read.cap`), the player (`film.cap`) and its pace (`pace.cap`) | proved | in part | in part | by the reading | - | not yet |
| The stand-ins for a codec that is left out (`left_out/`) | not yet | not yet | not yet | not yet | not yet | - |
| WAV, BMP, MP4 structure (November's code) | not yet | not yet | not yet | not yet | not yet | not yet |

- **HP-1** covers 1,218 functions, all that `deadeye_still`, `deadeye_still_size`, `halyard_inflate`,
  the three `shanty_flac` functions, the `vp9_`, `av1_`, `opus_`, `webm_`, `film_` and `pace_` calls can reach, and the writers behind
  `halyard_rebuild_picture` and `halyard_rebuild_music`: 14,134 different statements. It takes for granted that there is memory for the lists and buffers.
- **HP-2, in part.** Proved: what is unpacked from a PNG is exactly as long as was agreed, no buffer passes 1 GiB, and
  no picture has more than 67,108,864 pixels. Not proved: that the caller's own smaller limit holds (the
  code checks it), and how long the lists of codes grow.
- **HP-2 for film, in part.** Proved: the reader keeps at most 16 MiB of the file however long the film is, and the
  pictures remembered have at most 16,777,216 samples of brightness each. A film is given no allowance by its caller yet.
- **A film's places are not trusted.** Where a film's index says to fetch from is only given to the caller as a number, below
  2^50. After a skip nothing is shown until a picture that needs no others.
- **A film in two files** (pictures in one, sound in the other) is read by two readers that share nothing. Of each file only
  its own part is used, and whatever is wrong with the sound's file, the pictures go on; a test says so. Nothing checks that
  the two belong together: a sound file from elsewhere plays with the wrong film.
- **HP-3, in part.** Proved: every loop ends, and no function calls itself. Not proved: that the number of
  steps is within a fixed multiple of the allowance.
- **A FLAC file is opened a frame at a time**, so what is true of a file part way through has to hold between
  calls. Its struct is `opaque`: no code outside `flac_read.cap` can make or change one, and the reading
  refuses a struct that anyone could.
- **HP-4** is not a theorem. The reading refuses any call other than to the decoder's own functions and to
  lists and bytes, so it holds if the reading is right.
- **HP-5, in part.** Proved: a picture has exactly 4 x width x height bytes. That there is a picture or a
  reason, never both, is plain from the two functions that make an answer (`picture.cap`), and not proved.
- **HP-6 is checked each time, not proved.** `halyard_rebuild_picture` and `halyard_rebuild_music` open the file
  they have just written and compare it with what they opened first, sample by sample. If it is not the same they
  give a reason and no file. So a copy that differs is never given out, if that comparison is right: it is a few lines
  in `rebuild.cap`, not a theorem. What the comparison allows: a pixel that cannot be seen at all loses its colour.
  The strict forms are set out at the top of `png_write.cap`, `jpeg_write.cap` and `flac_write.cap`. One picture or sound has one
  file, so `halyard_is_rebuilt` can tell a clean file from any other by writing it again and comparing the bytes.

  A photograph that came as JPEG is written as JPEG from its own numbers, so nothing is lost and it stays as small
  (a 3.0 MB photograph became 2.9 MB). What cannot be taken out without loss: a picture's edge blocks may reach up to
  15 dots past the edge, and what a file put there stays. A JPEG whose numbers do not fit the form becomes a PNG.

  What a clean copy costs: colour profiles are not kept either, nor applied (`png_read.cap`), so a picture
  made for a wide range of colours may look a little duller. An animation keeps its first frame.

Tested so far: PNG against 208 made pictures of every colour type, depth and interlacing, each exact,
and 18.3 million damaged copies of them, none of which stopped the decoder. JPEG against libjpeg-turbo on
148 made pictures (grey and colour, plain and progressive, seven layouts of the colour detail,
restarts, all eight ways up): no number more than 4 of 255 away, but for colour stored at a quarter of the
detail across and half down, which Halyard draws more smoothly (up to 14 away). 3.4 million damaged copies,
none of which stopped the decoder. GIF against 74 made pictures, each exact, and 10.7 million damaged copies,
none of which stopped the decoder. Where a GIF's picture does not cover its screen Halyard leaves clear dots,
as browsers do, and not the file's background colour. FLAC against 57 made pieces from two encoders (1 to 8
channels, 8 to 24 bits), each exact, and 285,000 damaged copies, most of them with the checks for damage taken
out of the decoder so that the damage reached the rest of it; none stopped it.

VP9 against libvpx on about 120 made clips (one and two directions, hidden pictures, tiles, sizes that change, segments,
lossless), every sample exact, and about 15,000 damaged clips decoded side by side. None stopped the decoder. About one in a
thousand came out different: numbers that pass 16 bits, which the format forbids and where decoders may differ. When the
guessing and smoothing were rewritten to be faster, 134 of these clips and 1,500 damaged ones gave the same pictures as before, byte for byte.

VP9 is read with 8 or 10 bits a sample (profiles 0 and 2). For 10 bits, 46 more made clips and one film that changes between the two
gave the same samples as libvpx, and about 1,600 films put together from damaged 8 and 10 bit packets did not stop the decoder.
The makers of libvpx publish test films with sums for each picture. Of the 305 tried, 293 agree in every picture; only one of those has
10 bits. The other 12 are refused: 11 have pictures above Halyard's limit on size, and one has 12 bits a sample. These films found a
mistake that the made clips had not: after a picture was shown a second time, the next one could be put together wrongly. It is
mended, and has a test. The films are not kept here. That is not a full conformance suite, and none was run. When guessing, smoothing and colours were
made faster again, for several samples at once, all of these clips and films gave the same pictures as before.

AV1 against dav1d on 78 made clips from three encoders (libaom, SVT-AV1 and rav1e): one and two directions, pictures bent, scaled,
mended and restored, film grain, screens with few colours, tiles, sizes that change, and grey film. Every sample was exact. About 2,000 damaged
clips were decoded one after another, and none stopped the decoder.

AV1 is read with 8 or 10 bits a sample. For 10 bits, 25 more made clips and one film that changes between the two gave the
same samples as dav1d. So did 244 test films published by the makers of libaom, whose own sums for the 627 pictures in them all agree
(8 and 10 bits, grey film, film grain and layers among them). They are not kept here. That is not a full conformance suite, and none was run.
2,478 damaged 10 bit clips did not stop the decoder. A film made for bright screens (HDR) is
shown with its numbers cut to 8 bits and its brightness curve not applied, so it may look flat.

WebM against
FFmpeg's reader on nine files, handed over in three sizes of piece: every packet the same, in the same order; times differ by the sound's
7 ms lead, which FFmpeg takes off. Of 6 million damaged WebM files, none stopped the reader.

Opus against libopus on 47 made pieces (one and two speakers, every length of frame from 2.5 to 120 ms, 24 to 500 kbit/s):
no number more than 1 of 65,536 away. About 500,000 damaged sound packets were given to one decoder after another,
and about 20,000 damaged films with sound were played with skipping. None stopped the decoder.

Opus has a second way of carrying sound, made for speech at low rates, and can use both at once or change from one to the other
inside a film. How a voice is brought from 8,000, 12,000 or 16,000 moments a second to 48,000 is left open by the
standard, so decoders differ there. Before that step, on 48 made pieces, Halyard's numbers were on average about 0.1 of 65,536 away
from the standard's own decoder once its rounding was replaced by exact arithmetic. After it, on made pieces that keep
changing between the two ways, the difference from libopus stayed near 1.5% of the loudness where the sender wrote a
bridge between the two. Where there is no bridge, each decoder makes up its own few milliseconds: Halyard fades from the last moment
it heard. About 777,000 damaged packets of these kinds were given to one decoder after another, and about 5,800 damaged
films with a voice were played. None stopped the decoder.

Clean copies: about 600 made files were rebuilt. Python's zlib, libpng (through Pillow) and libFLAC opened each PNG and FLAC
copy to exactly what Halyard had opened; libjpeg-turbo opened 262 JPEG files and their JPEG copies to the same
pixels. Rebuilding a copy gave the same bytes again. Of 14 million damaged files, 140,000
still opened and were rebuilt, the rest were refused, and none stopped the program or came out different.
