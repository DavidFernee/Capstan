# RFC: more than one processor core

**Status:** 27 December 2026. David chose a kernel on each core (CR-D1) on 27 December 2026. Built: two cores on QEMU's ARM
board, each with a kernel and memory of its own (MC-1), and CR-1 for the kernels' own maps (§7.1). Programs on different cores cannot
reach each other yet, and the start plan does not know of cores.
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
a machine with fewer.

- **A robot:** the gate, the motors, the sensors, the stop and the controller on one core; planning, AI and the network on others. The plan
  is refused if it is otherwise. Then an AI program that uses all of its core takes nothing from the motors' core but
  what §6 names.
- **A desktop:** the desktop and storage on one core, apps on the others. Front time (windows RFC §5) works on each core by itself.
- **Training an AI:** a core of its own, or several (§5).

Not offered: programs that move to whichever core is idle. How busy one program is would show in the time another gets.

## 4. Messages between cores

A door (`plan.cap`) can have its service on one core and a program that uses it on another. For each such pair there are two
boxes in memory, one for each direction. A box has **one writer and one reader**, which is the rule that windows have already
(`lib/hol/space.cap`, `apart` and `writer`). Here they are the two kernels: no program has a box in its map.

1. The program asks its own kernel to send. That kernel checks the permission as it does now, and puts the words, the
   length and the badge into the box. The badge comes from the kernel's records, never from the program.
2. It then writes the box's number, one higher than the last. On ARM that write is one that no earlier write can overtake (`stlr`).
3. The other kernel looks at its boxes at the start of each round of its own timetable, reads the number first (`ldar`), copies the message
   out, checks its length, and gives it to the service as if it had come from its own core.
4. The answer goes back the same way.

So no core interrupts another, and a program cannot slow a kernel down by sending more: a box holds one message, and the
sender waits for the answer, or is told that it cannot send yet. The price is delay: up to a round there and a round back, 20 ms with a
desktop's rounds of 10 ms. That is why programs that talk much belong on one core, and why a robot's motor programs all do.

Windows need more than a message: an app's picture is read by a desktop on another core. That is one page in two maps, with
one writer, as now. The desktop copies what it is told has changed, and may see a picture that is half drawn, as it may
on one core.

Withdrawing a permission across cores is not needed at first: nothing is withdrawn after the start (RB-D8 is about one
kernel's records). A supervisor that restarts programs would need it.

## 5. One program on several cores

Not at first. A program that needs more than a core is written as several, which pass messages or share pages that one of them
writes. Training fits that: each helper reads the model, which the leader writes, and writes its own results, which the leader reads.
It needs a use for pages like the window's, between programs of one plan, and proofs like the window's.

Capstan's actors (the concurrency work) run on several threads of one program. For that, one program's map would be in use
on two cores at once. It can be added to C later, for the memory of that program alone.

## 6. What still leaks

- **The shared cache.** Cores share a large cache, and how full it is can be timed. Programs have no fine clock (only storage has
  one), but a program can count its own work. The answer is to give each core its own colours of memory pages, so that they never share a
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
`lib/hol/home.cap` says of every map that passes: each page that it gives is a device's or lies in the kernel's part. One part ends
where the next begins, so **no page of memory is in the maps of two kernels**. `tools/hol_home_check.py` checks that the source of the
check, and the places in the compiler that work out a part, are the ones that this is about.

What it does not say:

- **Programs' maps.** The pages that a program gets come from its kernel's list of free pages, whose length the compiled start of the kernel
  works out. `lib/hol/space.cap` proves that programs of one kernel share nothing, not that the list ends with the part.
- **Devices.** The serial line is in every kernel's map, and nothing stops two kernels from writing at once. Only messages for people go
  there. A device that a program uses must be given to one core, which the plan has to say (MC-3).
- **The start.** Before it has a map, each kernel reads the board's description, which lies in front of the first kernel's code.
  Nobody writes it afterwards.
- The proof is about the source, not the compiled code, as for the rest of Schooner.

A fault in one kernel copy is a fault in all, since they are the same program. C does not protect the cores from the kernel itself.

## 8. Order of work

| Step | What |
|---|---|
| MC-1 | Start a second core on both of QEMU's boards, with a kernel of its own in its own part of the memory, and one program on each. Done on ARM (`tests/helm/cores.py`); the PC board is next, and then the hostile programs on one core with honest ones on the other |
| MC-2 | CR-1, and the second part of the check of the kernel's map. Done for the kernels' own maps (§7.1); programs' maps are left |
| MC-3 | A program's core in the plan, and boxes, with CR-3 and CR-4 |
| MC-4 | The robot with its motor programs on a core of their own, and its times with the others busy |
| MC-5 | Windows between cores |
| MC-6 | Pages with one writer between programs, for training |

On x86-64 a second core starts in the processor's oldest mode and has to be brought up from there; on ARM the firmware starts it
(PSCI), and in the Mac's virtual machine our own host program does.

## 9. Decisions

| ID | Decision | State |
|---|---|---|
| CR-D1 | A whole kernel on each core, nothing shared but boxes and windows (C). | decided by David, 27 December 2026: "A kernel on each core" |
| CR-D2 | A program states its core and never moves. | follows from CR-D1 |
| CR-D3 | A robot's motor programs are on a core that no AI or network program is on. | proposed |
| CR-D4 | Never two threads of one core; no setting. | proposed; the driver RFC §6.2 already asks for it |
