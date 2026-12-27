- Schooner on 64-bit ARM: a processor without a random number instruction can take its random numbers from the firmware
  (ARM's DEN0098 call), and a bad answer stops the start. Maps need numbers of 8 bits only.
- Schooner starts in a virtual machine on an Apple Silicon Mac (`tools/schooner_mac`), for development and tests.
- Schooner: a first desktop on 64-bit ARM (`kernel/desktop_program.cap`), drawn with Shroud from the Harbour at dusk design, with
  pointer and keyboard, in a window on a Mac. It is a program in memory of its own; the kernel draws nothing.
- Schooner: the kernel can give a program a larger heap and a screen of its own. A part of a program can have 131,072 pages, not 256.
- Schooner on 64-bit ARM, in a virtual machine: a timer that ran out while the kernel worked no longer stops the next program at
  once, and no longer keeps the processor busy when the kernel rests.
- Schooner: programs share all memory from 512 MiB up, to 8 GiB, instead of 192 MiB. A start plan states each program's memory; one that
  does not is refused, and if the programs do not all fit in the machine, none starts.
- Schooner: the desktop has Anchor's window. How several programs will share one desktop is proposed in
  `docs/schooner/RFC-schooner-windows.md`.
- Schooner: a program can have a window, which only it can write and only the desktop can read (`schooner_see_run`), and a plan with windows
  starts. The desktop itself does not use this yet. `tests/helm/windows.py` tries it with hostile programs on both processors.
- Schooner: `docs/schooner/HARDWARE-APPLE-M2.md` sets out what running directly on an M2 MacBook Pro would take. Nothing has been tried.
- Schooner: the desktop has the design's menu, its icons and its photographs. Escape or the right button opens the menu, and all of
  it can be used from the keyboard. A card on the home screen can be put away.
- Schooner's virtual machine on a Mac can have storage (`board -d FILE`): the two flash chips that its driver knows, kept in one file.
  They say that they are busy until macOS has the changes on the disk. Tried on Linux, not yet on a Mac. Where the key should come
  from is proposed in `docs/schooner/RFC-schooner-mac-key.md`; none of that is built.
- Schooner's virtual machine on a Mac can have up to eight processor cores (`board -c CORES`), each with a kernel and 2 GiB of its own. Its own
  part is tried on Linux with a stand-in for macOS (`tests/helm/board_cores.py`), not yet on a Mac.
- Schooner: the desktop answers every press at once, also on a slow processor without a graphics chip. It draws in small pieces, takes
  what was pressed between any two, and draws ahead while nothing happens. `tests/helm/desktop_quick.py` holds it to limits.
- Schooner: programs have `schooner_show_run` and `schooner_lay_run`, which copy and blend many pixels at a time and check every end first, and
  `schooner_tidy`, which collects garbage when the program has nothing to do. With `schooner_room` it can then leave room, so that
  nothing is collected in the middle of an answer. Large lists no longer make its collections rarer and longer.
- Schooner: the harbour behind the desktop moves, as the design has it: clouds, water, ships at anchor and a lighthouse. It is drawn a
  few rows at a time when nothing else is to be done, and stands still on a machine that is too slow for it. The desktop also has the
  tall ship fact of the day, which can be turned off.
- Schooner on ARM: programs keep variables in registers and have small functions in place of their calls, as programs for a Mac do.
  `tests/helm/quick_code.py` holds made-up programs against x86-64.
