- **What is computed from input may only be compared (decision 14b).** What arithmetic, a byte's value or a
  digest without a key makes of something input gave can no longer be printed, written to a file, sent, passed
  to a command or used as the exit status; `compiler/checker.cap` refuses it with CWE-916, through variables,
  fields, collections, closures, calls and the messages, spawns and answers of actors. What stands at a computed place or under a computed key is computed
  too, so a digest cannot be written out through a table of digits. Compare it, or use `seachest_cmac()` to store or send a digest. A
  program that prints a number it read plus one is refused too. Two libraries, known by their content, compute
  for a program: Shroud, whose pictures may be shown and saved, and the new counting type (`lib/std/count.cap`),
  which adds to and takes from a stock or a balance. A text that is taken apart into letters and put together again is still
  input. Encrypting a computed value and opening it again does not take the mark off. `docs/SPEC.md` says what counts and what the
  rule does not see.
- **Shroud** has `draw_text()`, `draw_centred()`, `event_on()` and, in `lib/shroud/picture.cap`, `set_pixel()` and pictures that are
  stretched, tinted, enlarged and dragged. The demos (Aldis, Chartroom, Horizon, Last Light, Purser, Windward) and
  the gallery use them in place of sums of their own. Purser's journal format is unchanged.
- **Bosun's Locker** keeps numbers, lengths and positions in decimal, so that a program may show the rows and positions that it reads
  back. This is format 2 of its log: a log of format 1 is refused. Its files are named by ten decimal digits. A program that uses it
  now also needs `lib/std/count.cap`.
