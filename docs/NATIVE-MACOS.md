# Capstan programs for Macs, without Apple's developer tools

```sh
capstanc native --macos -o program --rt lib/native/rt.cap program.cap
chmod 755 program
```

makes an executable for a Mac with Apple's own processor (ARM64, macOS 13 or later). The compiler writes the file and
its signature itself: no clang, assembler, linker or `codesign` is involved. It can do so on Linux as well as on a Mac.

**State.** It works on a real Mac: on 27 December 2026 `tests/mac/on_a_mac.zsh` passed on a MacBook Pro (Apple M2, macOS
27.2.1) that has no developer tools. macOS accepts the file and its signature, a changed file is killed, the compiler
built on Linux compiles itself there to the very same file in about 3 seconds, and all 234 test programs, built there, end
as on x86-64. On 28 December 2026 it passed there again, with 235 test programs and with what was added since: 6,278 runs of
actor and network programs, none wrong; shared memory at six offsets; a window that drew 124 frames in four seconds; and the
test of memory order, five times, with no order seen that the runtime forbids, while its two controls, which leave the order
out, were seen to go wrong each time (3 to 16 and 73 to 122 times). That is one Mac and one version of macOS, and evidence,
not a proof. The faults at the start (below) were tried only in the stand-in for
macOS, on an emulated processor, which is also what the automatic tests use (`tests/mac/`).

## How it is made

- `compiler/native.cap` writes the program as for every processor, with the ARM instructions of
  `compiler/native_arm.cap`. So each check the language makes comes from the same place as on x86-64.
- `compiler/native_mac.cap` has the rest: the file (Mach-O), the list of addresses that macOS moves, the signature, the way
  in, and the system calls. Apple keeps only the functions of libSystem stable, so the program calls those. The runtime asks
  as it asks Linux, and one routine turns each request into Apple's and each answer back; one it does not know gets ENOSYS.
- `lib/native/rt_mac.cap` replaces those functions of `lib/native/rt.cap` that differ on a Mac: the checks at the start, and
  how files are opened. It is read as the end of that file, and after it `lib/native/rt_mac_window.cap` ("Windows").

The program is linked twice, for two places, and only the listed addresses may differ, as for Schooner. There are none in
the code. The same sources make the same file, byte for byte.

## Speed

Three things are done for a Mac only (`compiler/native_arm.cap` and `compiler/native.cap`); programs for other targets are as
they were.

- **Variables in registers.** Each function keeps the eleven variables it uses most in registers. A reference is also written
  to the frame every time it changes, because the collector looks for references there and never moves what it finds.
- **Small functions in place.** A call of a small function that does nothing but arithmetic, comparisons, fields, elements and
  loops is replaced by its body. Every check in it stays and names the same line. A function that leads back to itself is
  always called, so the depth of the stack is still checked wherever it could grow without end, and the limit on the
  size of one frame counts the variables that came with the body.
- **Numbers known when the program is built.** A check is left out only where the number itself rules the fault out: dividing by
  8 can be neither a division by zero nor an overflow. A power of two is divided by with shifts.

`tests/mac/registers.cap` tries these against x86-64, `faults.cap` stops 20 programs in the middle of them, and
`collected.cap` runs the collector at every allocation while references are in registers. On the MacBook of 27 December 2026, 10,000 steps of Capstan AI's
training took 73 seconds before any of this was done, 56 after the first change (fewer trips to the stack) and 26 with all
three, and gave the same weights each time.

## Protections, beside those of an x86-64 executable

| | Linux x86-64 | macOS |
|---|---|---|
| Overflow, bounds, slices, conversions, null, stack depth, heap limit | checked, status 101 | the same checks, messages and status |
| Memory both writable and executable | none; the program looks at all its memory before it starts, and refuses (104) | the same |
| Random addresses | stack, heap and buffers; the code and data are at fixed addresses | the code and data too: a program that was not moved refuses to start (104) |
| Libraries | none | libSystem alone. The hardened runtime and a `__RESTRICT` segment keep others out, and the program refuses to start if any image is not part of the system |
| The addresses of libSystem's functions | no such table | read-only once dyld has filled it in |
| Below the stack | the kernel's guard | 64 KiB that nothing may touch, and the same depth check |
| A changed file | runs | its signature no longer fits, and macOS does not run it |
| Seachest's integrity test | the program in memory | the same; an address is compared by what it points at, since it has moved |
| Set-user-ID | no directories or addresses from the command line | the same (`issetugid`) |
| A network connection's socket | made so that it does not wait, closes itself and raises no signal | set at once after it is made, or it is closed again |
| A window | the compositor is another program | so is the part that shows it: AppKit is loaded only in a second process, which cannot touch the program's memory |

The signature is "ad hoc": it says that the file is as it was made, not who made it.

## Shared memory

macOS has no memory without a name, as Linux has. The runtime makes it under a name that nobody can guess (`shm_open`, 80
random bits) and takes the name away at once. It is never a file, and macOS lets its size be set only once, which the
runtime tries before the program gets it: what cannot be shown to keep its size is given back. Pixels are written through
a map of the pages they are in, for as long as that takes.

## Windows

`host_display()` gives a program the same connection as on Linux, and the program speaks the same protocol, Wayland, over
it: `lib/shroud/wayland_client.cap` and programs that use it are the same on both. macOS has no Wayland, so the runtime starts the
same executable once more as its **display part** (`lib/native/rt_mac_window.cap`, in Capstan). That is the other end of the
connection: it does as much of a compositor's work as one window with a pointer needs, and shows each frame through AppKit.

- AppKit is large and not ours, so it is loaded in that second process only. The program itself still has no library but
  libSystem. The display part gets one end of a socket and standard error, no other file and no `CAPSTAN_` variable.
  A program with rights that its starter lacks (set-user-ID) has no display, and does not act as a display part either.
- It checks each request as if a stranger had sent it: sizes, offsets, numbers of objects, and that a pool is no
  larger than its memory. For anything unexpected it sends the protocol's error and ends. A frame is copied before it
  is shown, so the program cannot change it afterwards.
- What it can call is a fixed list in `compiler/native_mac.cap` (`MX_WINDOW`). Each function is looked up by name when it
  is called, so no address of a function is ever in memory that can be written.
- A program that does not ask for `host_display()` has none of this in it.

On a Retina screen a program that calls `wayland_follow_scale` before it opens its window draws two pixels for each point,
and is told when the window moves to another kind of screen. Without that call macOS enlarges the frame, which looks
soft. Colours are sRGB.

Not there yet: the keyboard (nor has the Linux client one) and more than one window. Command-Q and Command-W close the window. While the
user drags an edge, the last frame is stretched. On a Mac it has
been opened and closed, drawn at a Retina screen's full detail (28 December 2026), clicked in, and its slider moved; the
wheel, a new size and another screen were tried only in the stand-in.

## Actors

A program with actors runs on as many threads as the Mac has processors, as on Linux (`docs/NATIVE-BACKEND.md`, "Actors",
which also says what order of memory accesses it relies on). It needs macOS 14.4, which brought the functions that let
a thread sleep until a word changes. Each thread has two stacks, as the first one has: its own with a guard below it, and
the one macOS gives it, for libSystem. `x26` holds the address of the thread's fixed words, so ten variables of a function
are kept in registers there, not eleven. The worker that waits in `poll` is woken through a `kqueue`.

## Starting a program

A Capstan program opens no path from its command line; what starts it opens the directories and passes them on
(decision 18). A Mac has no Python for `bin/capstan-launch`, so `bin/capstan-launch.zsh` does the same with zsh, which every
Mac has. A program that takes no file names can be started by itself.

```sh
bin/capstan-launch.zsh ./capstanc native --macos -o program --rt lib/native/rt.cap program.cap
```

## Installing it on a Mac

`make mac-pack`, on any machine that builds Capstan, makes two files in `build/mac/`: `capstan-macos-arm64.tar.gz` (the
compiler, the formatter, the language server, the standard library and the commands) and `install.zsh`, which holds the
pack's SHA-256 and takes no other. On the Mac, with both files in one folder:

```sh
zsh install.zsh capstan-macos-arm64.tar.gz
~/.capstan/bin/capstan run hello.cap
```

Everything goes into `~/.capstan`; it needs no administrator's password and changes nothing else. A pack that does not
work on the Mac is not installed, and an older one is replaced only by one that does. `capstan` has `run`, `build`,
`test`, `check`, `fmt`, `lsp` and `version` there.

`capstan test` makes its program with `--tests`: it lists the tests' names, or with `CAPSTAN_TEST=N` runs test N and ends
with 0 if it passes. Each test runs in a process of its own, where the C backend runs them all in one, so constants that
hold state begin afresh for each. Files without a test are an error, where the C backend says "0 test(s)".

With `make mac-pack MAC_ADDRESS=https://...` the script fetches the pack from there itself. Nothing is published yet, so
there is no such address. The SHA-256 is worth as much as the way the script itself came.

On the same MacBook, on the same day, a pack made there was installed, installed again over itself, and refused with one
byte changed; `run`, `build`, `check` and `fmt` worked from it. `capstan run` of a small program takes 0.7 seconds.

## Tests

- `tests/mac/mac.py`: every program of `tests/runtime` and `tests/accept` that builds for x86-64 must say the same and end
  the same as there; each file and fingerprint is read again; 13 faults must each be refused at the start. With
  `--compiler`, the compiler for a Mac compiles itself to the very same file.
- `tests/mac/made_up.py`: 64 made-up programs, aimed at what is done only for speed, end the same as on x86-64.
- `tests/mac/actors.py`: every program of `tests/actors` does as on x86-64, with 1, 2, 4 and 16 workers, and has the same trace
  with the same seed. `tests/mac/as_native.py` runs other tests of native programs, unchanged, with programs for a Mac: those
  of the actors' heaps and of their network operations.
- `tests/mac/litmus.py`: the order of memory accesses that actors rely on. It shows something only on a real Mac.
- `tests/mac/net.py`: the network clients of `tests/net` end as on Linux, against the same peers.
- `tests/mac/window.py`: a Shroud program's frames reach AppKit pixel for pixel as they reach a compositor on Linux; a click,
  the wheel, a new size and closing arrive; 18 wrong requests each end the display part, for the right reason; and shared
  memory holds what was written, at offsets on both sides of a page's edge. AppKit is a stand-in too (`tests/mac/window.h`).
- `tests/mac/launch.py`: the two launchers pass the same.
- `tests/mac/install.py`: the install script and `capstan`, with programs for this machine in place of the Mac's.
- `tests/helm/arm_words.py`: every hand-written instruction is what the assembler makes of its text.
- `tests/mac/bundle.py` packs the check for a real Mac, `tests/mac/on_a_mac.zsh`. For actors and the network it runs the plan
  that `tests/mac/threads_and_network.py` makes, with peers in Perl, which macOS has; that script also runs it on Linux.

The stand-in, `tests/mac/loader.c`, is our own reading of Apple's headers. Only a Mac can show that we read them rightly.
