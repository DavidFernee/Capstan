# RFC: several programs on one desktop

**Status:** 28 December 2026. Built, and proved for the source: the plan's rules and the memory maps for windows (W-1, §6), and
the time for the window in front (W-4, §5). Windows have their pages, and a test desktop shows what test apps draw there (W-2), also when an app runs on another processor core than the desktop (§5.1). The
real desktop is still one program (W-3).
**Builds on:** the [session RFC](RFC-schooner-session.md) (SE-D1 to SE-D4), the
[kernel core RFC](RFC-schooner-kernel-core.md) §6.4 (shared windows, never shared pointers) and the
[robot RFC](RFC-schooner-robot.md) (the start plan; RB-D8, one call at a time; RB-D9, only the kernel arranges memory).

Today the whole desktop is one program (robot RFC §9.2). It is kept from the rest of the machine, but its windows are not
kept from each other. This says how each becomes a program of its own, so that a fault in Letters gives nobody Anchor's
code.

## 1. Who does what

| Program | Role | It has | It can never |
|---|---|---|---|
| The desktop | `Screen`, one of them | the screen; the pointer and the keyboard; every window's pixels, to read | be drawn over, or run another program's code |
| Letters, Anchor, Aldis and the others | `App`, a new role | its own window's pixels, to write; what the person does inside that window | see another window, know where its own is, or draw outside it |
| The kernel | | which page belongs to whom, fixed as the system starts | be asked to change that |

The desktop program draws the reserved strip, the shelf, the home screen, the sheets that ask the person something, and
round each window its frame, name, flag and classification. The name and the flag come from the plan, not from the program.
An app that draws a sheet of its own draws it inside its own frame, under its own name, and never on the strip.

## 2. A window is written in the plan

`PlanProgram` gets one more number, `window`: how many pages of pixels the program has to show. As with `memory`, it must be
said, there is no default, and a plan in which it does not fit is refused. Only an `App` can have one, and a plan with a window
and no desktop is refused.

There is no field for who may look at it. Its owner can write those pages and the desktop can read them; neither can run
them, and nobody else has them at all. So a plan cannot say "Letters may see Anchor's window": there are no words for it.
Two apps never share memory.

The largest window of the design is 1120 by 760 points. At two pixels to a point that is 3,325 pages (13 MiB).

**Reading what another program is changing.** Checking a shared value and then reading it again is a known kind of fault,
since its owner can change it in between. A pixel needs no check: each of its values is some colour, the desktop keeps 24
bits of it, and it uses it only as a colour. The size of a window and which part has changed do need checks. They come in a
message, which is copied and cannot change afterwards, and are never read from the window's pages. The worst that an app can do
to its picture while it is read is to spoil its own picture.

## 3. What they say to each other

One new door, `Window`: the desktop serves it, and only an `App` may use it. The badge on a message, which the kernel sets,
says which app sent it.

An app calls with "this part of my window has changed", and is answered with what the person has done inside it since:
keys, if its window is in front, and the pointer in the window's own coordinates. Then it draws, and calls again. The desktop
always answers at once and never calls an app, so an app that hangs or crashes holds up nobody. Its window
stays where it was, and the desktop says on the frame that it has stopped.

In the first version an app asks once in each of its turns. Later the desktop can signal it when something has happened (a
`Notification`, which the kernel has already, but which needs a place in the plan). A signal carries no words.

How late the desktop answers must not show what it was drawing for somebody else. So it first answers every app that is
waiting, then draws, and goes on with unfinished drawing in its next turn. The files service (§4) needs the same care.

An app is not told where its window is, what else is open, or what was pressed elsewhere. It cannot come to the front by
itself. It can ask to be noticed, and then its flag on the shelf is marked.

## 4. Files

An app does not open files, and there is no name or path that it could ask for. The person chooses in a sheet that the
desktop draws, and the app is told that it has been given item 7. After that it asks for item 7. The files service keeps
which items each app has been given, and knows from the badge who asks. "Until you close the letter" is a record that the
service removes. This needs no new kernel permission: what a started system can reach still only shrinks (robot RFC §6.1).

## 5. Time

This is where the secure choice costs most. The schedule gives every program fixed time, and time that one leaves over goes to
nobody, because a program that got it could tell how busy the others are. With seven programs, each would have about a
seventh of the processor. The desktop's longest answer on an M2 took 0.45 s with nearly all of it, so that would take about three seconds.

| Way | Gain | Cost |
|---|---|---|
| A. Equal fixed parts | nothing leaks | far too slow on one core |
| B. Time left over goes to whoever wants it | quick | programs can time each other, and two of them can talk that way |
| **C. One extra part, for the window in front** | the window in front gets most of the time | the others are slow until they are brought forward |

**C is chosen, and built.** There is one fixed timetable. Every program has a small part of its own in it, and there is one large part
marked "front". The person bringing a window to the front, which the desktop tells the kernel, is the only thing that changes
who has that part, and it changes at the end of a round. A plan's deadlines never count on it, so the check that every
program gets its time stays as it is. A program that has to go on in the background, such as a call in Aldis, gets a larger
part of its own.

A program cannot cause the change. It can learn from it that it is not in front, which it knows already. If the program in
front ends, the part stays empty until the person presses something: if the next one came forward by itself, a program could
tell another something by ending.

This is one step away from "a fixed sequence of time slices" (kernel core RFC §7.1), so it was **David's decision** (WN-2), and the
first version uses A with two apps. **David said yes to C on 27 December 2026: only the person's switching changes who has it.** More cores help every way, and quicker drawing helps too: only what has changed has to be drawn.

**As built.** A plan has one number for this, `front_time`, in microseconds of each round; none is 0, and a plan without apps
cannot have any, so no robot can. The desktop asks with `bring_forward(badge)`, or badge 0 for nobody. The kernel refuses
everyone else, and refuses the desktop unless the person has pressed something since its last change: whatever passes a press on to
the desktop calls `live_pressed`. So a desktop that somebody has taken over can switch only as often as the person presses. It
could still switch to the wrong window, as it could draw the wrong one. What runs in the front part is charged to nobody, and the
time it leaves over goes to nobody (`kernel/helm/sched.cap`). `tests/helm/front.py` starts a desktop and two apps that never rest,
on both processors: the one in front has its own time and the front part, the other has its own, neither can bring itself
forward, and when the one in front ends nobody gets its place.

**What this costs the desktop, and what comes before W-3.** The desktop answers in time today because it has nearly all of one core. On
the slowed machine of the tests (robot RFC §9.2) its menu is whole after 249 ms, against a limit of 250. With the timetable above, on one core,
it would have only its own part: with half of the time the same menu would take about twice as long. David asked on 27 December 2026 that it be
responsive "on even the worst hardware", so W-3 must not take time from the desktop. The way that costs neither speed nor
separation is to give the desktop a core of its own and to run the apps on another, which works since 28 December 2026 (§5.1). A machine
with one core would keep the desktop as one program, or be slower: that choice is David's, and is not needed before the first app is moved.

**What can still leak.** The app in front can tell that it is, and for how long, so whoever chooses the window sends the
apps something: with a sound desktop that is the person. A message from the app in front to a service reaches it sooner than
one from the back.

### 5.1 Apps on another core than the desktop

Each core has a kernel and memory of its own (cores RFC), and a window is the one thing that two of them share: its app writes it on one, the
desktop reads it on the other.

- **Where it lies follows from the plan alone** (`window_place`): at the end of its core's part of the memory. Each kernel works that out for itself.
  Neither tells the other an address, so there is none to believe. The app's kernel starts nothing if the window is elsewhere, and the
  desktop's looks nowhere else (`windows_fault`).
- **Who is in front** is one number in a box that the desktop's kernel writes, with the checks of §5. The kernels of the other cores read it once in a round
  and hold it against their bounds. If the program in front runs elsewhere, a core's front part stays empty. So the front time comes a round or two after the press.
- **The apps' messages** to the desktop go through the boxes, as every call between cores does, and take up to three rounds.

`tests/helm/windows_cores.py` runs it on QEMU's ARM board: one app beside the desktop that floods it, and on the other core an app whose pictures arrive whole
and in order, the hostile ones of §6, and one that the desktop brings forward. QEMU runs the two cores in turns, so it does not say how quick a real machine is.
There is no second core on the PC board yet, and none in the Mac's virtual machine.

## 6. What is proved

The theorem about memory (PC-5, `lib/hol/space.cap`) said that two programs that reach the same page are the same program.
Windows make that untrue, so it was replaced, not dropped. It is now proved, of every map that passes the check:

1. two programs that reach the same page are the same program, or the page is a window: one has it as its window, and the
   other in a part for looking at windows (`apart`);
2. only one program in the system has parts for looking at windows, so two apps share nothing (`viewer`);
3. two programs that can write the same page are the same program, so the desktop cannot write a window (`writer`);
4. if any program can write a page, no program can run it, and nobody can turn that off (`dep`);
5. no program reaches a table or the kernel's memory, as before (`fixed`).

The memory maps know programs by number only. That the one that looks is the desktop, and that each app has the one window
that its plan gives it, is checked by `windows_fault` (`kernel/helm/windows.cap`) on the pages as they were given out, and
`kernel/helm/live.cap` checks that the desktop knows each window by the badge of the program that draws it. Otherwise nothing
starts. Both are tested, not proved.

Between two cores (`lib/hol/cores.cap`), of any two systems of maps that pass the check, whose parts of the memory lie one behind the other: if a program
of each reaches the same page, the first core's has it in a part for looking at windows, or it is a device's page for both (`between`); and if it is no
device's, that program can neither write nor run it (`looks`). So of two cores one can only look, and the other cannot look back.

And for the plan (PC-1 to PC-3, `lib/hol/plan_start.cap`): whoever can send on the door `Window` is an `App`, with its own
badge; only the screen program can receive there; and a robot that starts has no apps. An app may use no other door at all, by
the table of `may_use`.

And for time (WN-2, `lib/hol/front_time.cap`): wherever the timetable comes to, with anybody in front at any time, it would have
come to the same slot, at the same time and with the same time left for everyone, if nobody had ever been in front (`kept`). So no program
gets less, or at another time, because of who is in front, and the promises that a plan was checked for still hold. This is
proved for whatever a domain's own slot does, as long as that does not ask who is in front; `tools/hol_sched_check.py` holds the source
to that, by comparing the functions that give time with a text that a person has read. It is about the source and the kernel's decisions, not
about how long the kernel itself takes.

**As built.** The kernel lays out a window's pages beside its program's, and gives the desktop a view of each at places drawn by chance.
An app draws with `schooner_show` and `schooner_show_run`, as a program with a screen does. The desktop reads with one instruction,
`schooner_see_run(to, at, badge, from, words)`: it copies a run of a window into a list, and makes every pixel solid. Each
word is read once, so it does not matter that the app may be writing. A run that is not all in the window and in the list stops the
desktop before anything is copied; so does a badge without a window. The desktop has no instruction that writes to a window, and an app
has none that names another. These instructions are machine code that is tested, not proved (`compiler/native_schooner.cap`).

`tests/helm/windows.py` tries it on both emulated processors: an app whose pictures arrive whole and in order; one that writes past its window;
one that would read another's; one that floods the door, with numbers that make no sense, and draws while it is read; one that never asks;
16 runs beyond an end; and programs that no Capstan compiler writes, in which the processor itself has to stop a desktop that
writes to a window or runs it, an app that runs its own, and one that reads where the desktop has another's.

Still to come, with W-3: an app that draws a false strip or a false sheet.

## 7. Order of work

| Step | What | Who |
|---|---|---|
| W-1, done | The plan's `window`, the role and the door; the page's new use in `space.cap`; the proofs of §6. Source and proof change together | with the microkernel's work |
| W-2, done | Placing the pages, the instruction that reads a window, and an image with a small desktop, an app and the hostile ones of §6 | here |
| W-3 | The design's windows moved out one at a time, Anchor first, each with a drawing library of its own | here, with the design's authors |
| W-4, done | The front part of §5, with a proof that every program keeps its own time | with the microkernel's work |

## 8. Decisions

| ID | Decision | State |
|---|---|---|
| WN-1 | Only the desktop can read a window, and only its owner can write it; two apps never share memory. | proposed; it follows from SE-D3 and RB-D9 |
| WN-2 | The program in front gets most of the time, from one part of a fixed timetable, and only the person changes who has that part (§5, C). | decided by David, 27 December 2026: yes, only when the person switches |
