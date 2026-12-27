# RFC: more than one processor core

**Status:** 28 December 2026. David chose a kernel on each core (CR-D1) on 27 December 2026. Built: two cores on QEMU's ARM
board, each with a kernel and memory of its own (MC-1); a program's core in the start plan, and services that programs on another
core can ask (MC-3, §4.1); CR-3 (§7.2); CR-1 (§7.1); and windows between cores on ARM (MC-5, §4.2).
**Builds on:** the [kernel core RFC](RFC-schooner-kernel-core.md), the [robot RFC](RFC-schooner-robot.md) §6 (what is proved),
the [windows RFC](RFC-schooner-windows.md) §5 (time) and D3 of the [security theorem](S0-SECURITY-THEOREM.md), uniprocessor first.

## 1. What it is for

Everything in Schooner shares one core today. A desktop, a mail program and an AI program that is being trained would each get
a part of it. Machines have four cores and more, robots' computers too. The aim is to use them without giving up a proof.

What is proved now rests on one thing at a time happening: the kernel handles a request to its end before the next one begins. Two
cores inside one kernel at once would end that.

## 2. Three ways

| Way | Gain | Cost |
|---|---|---|
| A. One kernel, one lock | small change; the proofs about the kernel's records still hold if the lock is right | a core waits while another is in the kernel. Programs can time each other by that, and a motor's deadline depends on what an AI program asks for |
| B. One kernel, many small locks | the quickest | every proof about the kernel starts again, now with ARM's memory order in it |
| **C. A whole Schooner on each core** | nothing is shared, so what is proved of one core stays as it is, and no core waits for another | a program stays on its core, and one core's idle time cannot help another |

**C is chosen.** Each core starts its own copy of the kernel, at its own random place, in its own part of the memory, with its own
timetable and its own programs. No copy has another's memory in its map. A machine with four cores is then four small Schooners
that can hand each other messages, and in one place only.

It is also the choice that leaves the least to go wrong: there is no lock to forget, and no record that two cores change.

## 3. What a plan says

One number more for each program: its core. The start plan is still one plan, and is checked as a whole before anything starts, so
what may reach what does not depend on the cores. A program never moves. A plan says how many cores it needs, and does not start on
a machine with another number of them. `cores_fault` in `kernel/helm/plan.cap` holds the rules below.

- **A robot:** the gate, the motors, the sensors, the stop and the controller on one core; planning, AI and the network on others. The plan
  is refused if it is otherwise. Then an AI program that uses all of its core takes nothing from the motors' core but
  what §6 names.
- **Devices:** the screen, the storage and the network card are on the first core, whose kernel sets their devices up.
- **A desktop:** the desktop and storage on one core, other programs on the others. An app with a window may be on either (§4.2).
- **Training an AI:** a core of its own, or several (§5).

Not offered: programs that move to whichever core is idle. How busy one program is would show in the time another gets.

## 4. Messages between cores

A door (`plan.cap`) can have its service on one core and a program that uses it on another. For each such pair there are two
boxes in memory, one for each direction. A box has **one writer and one reader**, which is the rule that windows have already
(`lib/hol/space.cap`, `apart` and `writer`). Here they are the two kernels: no program has a box in its map.

1. The program asks its own kernel to send. That kernel checks the permission as it does now, and puts the words, the
   length and the badge into the box. The badge comes from the kernel's records, never from the program.
2. It then writes the box's number, one higher than the last. On ARM that write is one that no earlier write can overtake (`stlr`).
3. The other kernel looks at its boxes at the start of each round of its own timetable, reads the number first (`ldar`), which also says what door it is for, copies the message
   out, checks its length, and gives it to the service as if it had come from its own core.
4. The answer goes back the same way.

So no core interrupts another, and a program cannot slow a kernel down by sending more: a box holds one message, and the
sender waits for the answer, or is told that it cannot send yet. The price is delay: up to a round there and a round back, 20 ms with a
desktop's rounds of 10 ms. That is why programs that talk much belong on one core, and why a robot's motor programs all do.

### 4.1 As built

`kernel/helm/boxes.cap` has the exchange, and `kernel/helm/live.cap` calls it.

- **Every kernel starts the whole plan, and runs its own core's programs.** So all have the same records of who may do what. The
  service's kernel does what is asked in its own records, in the name of the thread that the asking program has there. The right to ask and the badge come from
  those records; the box says neither.
- **A box is per program, not per pair.** A program waits for its answer before it asks again, so one page for its question is enough, and one
  on the service's core for the answer. The box has no room for permissions: none can be passed on across cores.
- **The numbers in a box are looked at as if a stranger had written them**, though only a kernel can write there: the door, the length and each
  number are held against their bounds before use, and each is read once.
- **A kernel looks once in each round, at the start of the network programs' time**, so what this takes is never a robot's. A call takes up to three
  rounds: one until the question is seen, one until the service has run and its answer is written, one until that is seen.
- **Asking without waiting** ("only if the service is ready") is answered the same way, so a program rests for a round or two even then.
- **A mixed machine does not start.** Before any program starts, each kernel writes the whole plan into its boxes, with a number worked out from
  each program, and compares what the others wrote. Two kernels made from different plans start nothing. That matters because a kernel takes
  the role of a program on another core from its own plan. It then waits until all others have their programs in place, for five
  seconds at most.

`tests/helm/across.py` runs it on QEMU's ARM board: a service, an honest program and a hostile one on each of two cores. Every answer came
back right and under the name of who asked; the hostile ones reached one service, which their plan names, or none.

What is still open: if the kernel of one core stops, whoever waits for a service there waits for ever. A service that stops by itself is
another matter: its kernel closes its doors, and whoever waits for it, on any core, learns that it has gone (`tests/helm/gone.py`). So does whoever waits too long
for a service that runs and does not answer (robot RFC §9.6). And the processor work for a message takes a few microseconds from the network programs of the core that
handles it, so those can tell that somebody asked.

### 4.2 Windows

Windows need more than a message: an app's picture is read by a desktop on another core. That is one page in two maps, with
one writer, as on one core. The desktop copies what it is told has changed, and may see a picture that is half drawn, as it may
on one core. This is built (MC-5; windows RFC §5.1): the window lies at the end of its core's part of the memory, at a place that both kernels work out
from the plan. Which app is in front goes the other way, as one number in a box of the desktop's core.

Withdrawing a permission across cores is not needed at first: nothing is withdrawn after the start (RB-D8 is about one
kernel's records). A program that is started again keeps its permissions (robot RFC §9.3).

## 5. One program on several cores

Not at first. A program that needs more than a core is written as several, which pass messages or share pages that one of them
writes. Training fits that: each helper reads the model, which the leader writes, and writes its own results, which the leader reads.
It needs a use for pages like the window's, between programs of one plan, and proofs like the window's.

Capstan's actors (the concurrency work) run on several threads of one program. For that, one program's map would be in use
on two cores at once. It can be added to C later, for the memory of that program alone.

## 6. What still leaks

- **The shared cache.** Cores share a large cache, and how full it is can be timed. Programs have no fine clock (only storage, the network program and
  the approver have one), but a program can count its own work. The answer is to give each core its own colours of memory pages, so that they never share a
  part of the cache. It needs to know how the processor maps memory to its cache, which a virtual machine may hide.
- **The memory's own speed.** Two cores that both read much slow each other. Nothing we know of closes that on common processors. For a
  robot it means that the motor core's times have to be measured with the other cores as busy as they can be.
- **Two threads of one core** (Intel's Hyper-Threading and others alike) share nearly everything. Schooner uses one of them
  and leaves the other stopped. There is no setting for it.

## 7. What has to be proved

| | What | How |
|---|---|---|
| CR-1 | The cores' parts of memory do not meet, and boxes and windows are the only pages in two parts | as `lib/hol/space.cap` and `home.cap` do for one |
| CR-2 | Each kernel alone keeps every theorem that is proved now | nothing new, given CR-1 and that a kernel reads a box as untrusted input |
| CR-3 | A message comes out as it went in, once, with the sender's badge, whatever order the memory shows the writes in | a new proof about the box, with ARM's rules for `stlr` and `ldar` as its assumption |
| CR-4 | What can be reached across cores is what the plan's doors say | `lib/hol/plan_start.cap`, with a door in two kernels |

### 7.1 CR-1, as far as it is proved

Each kernel is compiled for one core (`capstanc native --kernel --arm64 --core=K/N/GIB`): its memory begins after K parts of GIB GiB and is no
more than one part. So a kernel has no number to read from the outside that says which part is its own. `scripts/join-cores.py`
puts the kernels into one file, and refuses it if one of them lies outside its part. The first core has the firmware start the others,
and none starts if the machine has too little memory for all.

Before any program starts, each kernel reads its own map back and holds it against its part (`kernel/helm/home.cap`). `within` in
`lib/hol/home.cap` says of every map that passes: each page that it gives is a device's, lies in the kernel's part, or is one of the
cores' boxes. One part ends where the next one's boxes begin, so **no page of memory is in the maps of two kernels but the boxes**. `alone` says that no
page that a kernel can write is one of another core's boxes, so **each box has one core that writes it**. No kernel can run any of them (`dep`). `tools/hol_home_check.py` checks that the source of the
check, and the places in the compiler that work out a part, are the ones that this is about.

**Programs' maps** have a theorem of their own (`lib/hol/cores.cap`), about two systems of maps that both pass their kernel's check
and whose parts of the memory lie one behind the other. If a program of each reaches the same page, the program of the earlier core has it in a part
for looking at windows, or it is a device's page for both (`between`). In the first case that program can neither write nor run it (`looks`). It is said for two
cores, and so for each pair of them. `tools/hol_space_check.py` holds the source to it: where a part begins and ends is worked out in one place, from the core's
number and the size of a part (`this_machine` in `kernel/helm/start.cap`), and a view is the only part of a program that may lie beyond its own core's.

What none of this says:

- **Whose window it is.** That a page seen across cores is the window that the plan names, and that the desktop is who looks, is checked on both cores before
  anything starts (`windows_fault`), and tested, not proved.
- **Devices.** The serial line is in every kernel's map, and nothing stops two kernels from writing at once. Only messages for people go
  there. A device that a program uses must be given to one core, which the plan sees to: the first.
- **The start.** Before it has a map, each kernel reads the board's description, which lies in front of the first kernel's code.
  Nobody writes it afterwards.
- The proof is about the source, not the compiled code, as for the rest of Schooner.

### 7.2 CR-3 and CR-4

**CR-4** needs little more than what is proved: `lib/hol/plan_start.cap` is about every system that a plan starts and all that any of its threads
ask for, in whatever order. The service's kernel is such a system, in which programs of other cores ask when their questions arrive. What
is not proved is that each question it takes from a box is one that the program there asked: that is CR-3.

**CR-3 is proved for the source** (`lib/hol/across.cap`), for one program and one other core whose services it asks, while it may ask those of further cores in between.
Whatever order the two kernels' steps come in:

- while the service's kernel reads a question, there lies the question that was asked last, whole (`question`);
- while the program's kernel reads an answer, there lies the answer to that question, whole (`answer`);
- each question is taken once, answered once and heard once, and all of that is over before the program asks again (`once`).

`tools/hol_box_check.py` holds the functions of `kernel/helm/boxes.cap` to the steps that the theorem is about, and the separate checker re-derives it. It rests on
the processor's promise that whoever sees a word written with `stlr`, by reading it with `ldar`, sees all that was written before it, and on `alone`. That an answer
comes at all is not proved.

**What writing the proof found.** With three or more cores a question could have been read while the next one was being written. Every
core saw a new number and then read which door the question was for, in a second look. A core that was not asked, held up between the two looks for as long as
the asked one took to answer, could then have read the door of the next question, half written, and done it twice. No test had seen it: they ran
two cores (now three as well), and the delay is rare. The number now says the door too, so one look settles it. And the page with the last program's answers was also used at the start; it now
has a page of its own.

A fault in one kernel copy is a fault in all, since they are the same program. C does not protect the cores from the kernel itself.

## 8. Order of work

| Step | What |
|---|---|
| MC-1 | Start a second core on both of QEMU's boards, with a kernel of its own in its own part of the memory, and one program on each. Done on ARM (`tests/helm/cores.py`); the PC board is next, and then the hostile programs on one core with honest ones on the other |
| MC-2 | CR-1, and the second part of the check of the kernel's map. Done, for the kernels' own maps and for programs' (§7.1) |
| MC-3 | A program's core in the plan, and boxes, with CR-3 and CR-4. Done, but CR-4 has no theorem of its own (§4.1, §7.2) |
| MC-4 | The robot with its motor programs on a core of their own, and its times with the others busy. The plan refuses any other arrangement (`cores_fault`). It cannot be timed in QEMU, which runs two cores in turns of milliseconds when it counts time by instructions, and at the mercy of the host when it does not: tried on 28 December 2026, a robot misses its cycles there and stays without power. It needs a real processor, or a virtual machine with real cores |
| MC-5 | Windows between cores. Done on ARM (`tests/helm/windows_cores.py`) |
| MC-6 | Pages with one writer between programs, for training |

On x86-64 a second core starts in the processor's oldest mode and has to be brought up from there; on ARM the firmware starts it
(PSCI), and in the Mac's virtual machine our own host program does.

## 9. Decisions

| ID | Decision | State |
|---|---|---|
| CR-D1 | A whole kernel on each core, nothing shared but boxes and windows (C). | decided by David, 27 December 2026: "A kernel on each core" |
| CR-D2 | A program states its core and never moves. | follows from CR-D1 |
| CR-D3 | A robot with several cores has its motor programs on one that no other program is on. | built; proposed by us |
| CR-D4 | Never two threads of one core; no setting. | proposed; the driver RFC §6.2 already asks for it |
