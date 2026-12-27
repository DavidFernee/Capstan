# RFC: Schooner for Robots, and Schooner's Editions

**Status:** draft; David settled the decisions in §10 on 25 and 26 December 2026. The processor schedule (§4),
the motion gate (§5), the checked plan a system starts from (§6) and the kernel's objects and messages
(§9, RB-1) are written and tested. In QEMU, on emulated x86-64 and 64-bit ARM processors, each of the robot's eight
programs runs in memory of its own and for its own time, and moves a simulated arm (§8).
Four things are proved of the source: authority never grows, no insecure plan starts, a stopped
robot has no power or is lowered gently, and programs are kept apart in memory, where nothing that can be
written can be run (§6.1 says what that rests on). Nothing else is proved, and
nothing has run on a real processor or on a robot.
**Date:** 2026-12-25
**Programme:** Schooner / Helm
**Builds on:** [kernel core](RFC-schooner-kernel-core.md) (domains, scheduling contexts, badges),
[processes](RFC-schooner-processes.md) (supervision, admission control),
[driver model](RFC-schooner-driver-model.md), [networking](RFC-schooner-networking.md)

## 1. Summary

Schooner is the experimental Capstan operating system whose design goal is to prove, via HOL, that it can never enter
an insecure configuration. Its edition for robots is called Schooner for Robots. The goal is not reached yet: §6.1
says what is proved, and §6.3 where a vulnerability can still be expressed.

David asked on 25 December 2026 for the microkernel to be finished, and for Schooner to serve robots
as well as devices and smart televisions:

> let's make it not only for devices and smart TVs, let's have a robot operating system as well,
> specifically designed for a robot. Because they're running Linux at the moment.

This RFC proposes one kernel with three **editions** (§2), and designs the robot edition. Its central
idea is that **no program that thinks can reach a motor**. Planning, balance, vision and AI programs
send requests to one small program, the motion gate, which moves a joint only while every safety rule
holds, and otherwise stops the robot. A second idea applies to every edition: **an insecure
configuration cannot be started** (§6).

## 2. One kernel, three editions

An edition is a signed plan (§6): which services are present, the domain schedule, and the budgets.
It is not a fork. Every edition runs the same Helm kernel, so a proof about the kernel holds for all.

| | Devices | Television | Robot |
|---|---|---|---|
| Must never fail at | keeping its owner's data and authority | playing without a stutter; staying out of the owner's network | stopping safely |
| Frame (§4) | as long as the battery needs | one picture, for example 16.7 ms | one control cycle, for example 1 ms |
| Services present | Shroud session, files, network, identity | Halyard media, a small Shroud session, network | motion gate, motor and sensor drivers, network |
| Left out | motion gate | motion gate, general files | desktop session; a screen is optional |
| If a service fails | restart it; the rest carries on | restart it; the picture holds | stop the robot, then restart |

The device and television columns are only outlines. Each needs its own RFC.

## 3. What robots run today, and what goes wrong

- **Linux with real-time changes.** Menlo Research describes its Asimov humanoid running Linux with
  the PREEMPT_RT option: a 200 Hz motor loop pinned to one core, and a stock kernel able to delay a
  high-priority thread by several milliseconds ([Arm community blog][menlo]). Red Hat sells Linux for
  the same purpose, and says a missed deadline at kilohertz rates means the robot falls
  ([Red Hat][redhat]). Timing there is tuned and measured. It is not guaranteed.
- **One hole takes the whole robot.** In 2025 researchers showed that Unitree's Go2, B2, G1 and H1
  robots could be taken over by Bluetooth. The Wi-Fi set-up accepted a fixed key, then ran the network
  name as a command with full privileges. They say it could spread from robot to robot
  ([IEEE Spectrum][unipwn], [CVE-2025-35027][cve]). On Linux the program that joins the Wi-Fi and the
  program that moves the legs can share one authority.
- **Cutting the power is not always safe.** Machine safety standards take "no power" as the safe
  state. A standing humanoid without power falls. A 2026 feasibility study calls this the fail-passive
  gap, and found no certified way for a humanoid to hold a safe standstill ([arXiv 2608.02809][gap]).
- **The rules are arriving.** The EU Machinery Regulation applies from 20 January 2027 and requires
  that corruption cannot compromise safety functions ([Pilz][pilz]). ISO 10218-1:2025 added
  cybersecurity requirements for industrial robots ([ANSI][ansi]). ISO 25785-1, for robots that must
  balance, was a committee draft in July 2026 ([ISO][iso]).

This RFC claims conformity with none of these. They are what a certifier would ask about.

## 4. Timing: a schedule that keeps its promises

`kernel/helm/sched.cap` implements KC-D4 as decisions, and `kernel/helm/live.cap` acts on them with the
processor's clock and timer.

- **A fixed frame of slots.** Each domain has its own slots, repeated for ever. A domain runs at the
  same moments whatever another domain does.
- **Budgets inside a domain.** A thread that uses its budget waits for its next period.
- **Admission.** A thread is accepted only if every thread in its domain is certain to receive its
  budget before its deadline. The check is response-time analysis against the least time the domain's
  slots can supply in any window, including the cost of switching domains.

A starting frame for a robot, used by the boot image:

| Domain | Slot, of 1,000 µs | Runs |
|---|---|---|
| Safety | 150 µs | motion gate, motor drivers, joint sensors, emergency stop |
| Control | 350 µs | balance and joint control |
| Planning | 350 µs | vision, planning, AI agents |
| Network | 150 µs | network and update |

These numbers are assumptions. On hardware they come from measured costs. In particular, the
predictor flush on every domain switch (AC-D4) happens four times per cycle here, and could be too dear
at 1 kHz. A second processor core for planning is the likely answer, and waits for the multiprocessor
model (S0 D3).

**Memory.** A thread with a deadline must not wait for Capstan's garbage collector. The kernel takes no
memory while it runs programs, so it has no collection to wait for. Both robot images check that to the byte,
since running one for longer showed on 27 December that it had not been so: messages used up a little, and
after five seconds the kernel stopped for 28 ms to tidy it. Each program has a heap of its own, and what it collects
costs only its own budget. It collects after every 8 KiB that it takes, so that each collection is short. The
motion gate still creates objects for its answers, so its budget has to have room for one, and nothing refuses a
plan in which it has not (§9, RB-4).

**Measured** on the emulated processor, where an instruction is counted as one nanosecond: a slot is
entered at most 3 µs late (the plan sets 10 µs aside for it), and a program that never gives up the
processor is stopped 60 to 90 µs after a budget of 2,000 µs in a run timed by the host's clock. A request
to the kernel that begins just before a budget ends can run up to about 11 µs over it.

## 5. The motion gate

`kernel/robot/motion_gate.cap` is the only holder of the motor drivers' capabilities. It runs in the
safety domain. A joint moves only while all of these hold:

| Rule | If it fails |
|---|---|
| A person has reset the robot since the last stop | nothing moves |
| The caller holds a lease on the joint | the command is refused |
| Its last accepted command is recent | the robot stops |
| Position, speed, gain in speed and torque are within the joint's limits and the lease's | the whole command is refused |
| Nobody is near, or the lower limits for that are kept. Silence from the people sensor counts as somebody near | the output is lowered at once; a command above the lower limits is refused |
| Joint sensors are reporting, no joint is running away or far from its target, and no touch sensor is pressed too hard | the robot stops |
| The clock never goes backwards | power goes at once |

- **Whole or not at all.** One command covers every joint of the lease. Half an order could drive two
  fingers into each other.
- **Refused, never quietly changed.** A refusal gives its reason and does not renew the lease, so a
  controller that sends only bad commands stops the robot.
- **A lease can lower limits, never raise them.** A hand that holds a knife is lent its joints with
  lower speed and torque. No operation raises the robot's own limits.
- **Loads need brakes.** A lease that carries a load or a tool is refused on a joint without a brake
  that closes when power goes.
- **Stopping.** Any program may be given the right to stop the robot, and nothing can refuse it. Joints
  halt for a fixed time, then lose power. Every lease ends. Only a person's reset starts it again.
- **Lowering a robot that balances.** Without power it would fall. So during its controlled stop, and
  only then, one stop controller in the safety domain may take over every joint and lower it, within
  the limits for a person being near. If it goes quiet, or a sensor reports trouble, the joints halt.
  Power goes when the stop time ends, at most ten seconds after the stop began, whatever it is doing.
  A stop controller that was held up for some milliseconds has to take the joints over again and go on
  (`kernel/robot/lowering.cap`). The first one did not: on a MacBook, where the virtual machine loses time now
  and then, the arm twice hung above its rest until power went. The stop time needs room for such delays, and
  nothing yet checks that a robot's has it.

**Separate rights.** Commanding, sensing, stopping, resetting and lowering are separate endpoints of the
gate, and it grants leases itself. The reset belongs only to a control a person touches. The network domain holds none
of them except, where wanted, stop. The Unitree attack in §3 would then reach a domain with no
capability to any motor.

**What the gate cannot do.** It limits how a robot moves, not whether a movement is wise. A slow,
gentle, permitted movement can still knock over a kettle. It also depends on its sensors: it can tell
that the people sensor is silent, not that it is wrong.

## 6. No insecure configuration

David, 25 December 2026:

> There's no way Schooner should be able to get into an insecure configuration. And we can work out
> proofs for that.

> And ASLR and DEP cannot be turned off.

This applies to every edition. `kernel/helm/plan.cap` is the only way from a description of a system to
a running one, and it works in four steps.

1. **There are no words for an insecure choice.** A plan names an edition, its programs by role, which
   service each one talks to, and how much time and memory each gets. It has no field for rights, DEP, ASLR or a
   safety rule, so none can be weakened or turned off. The only yes-or-no answer in it says whether the
   robot balances.
2. **Who may reach what is part of the system, not of the plan.** `may_use` lists, for every service, the
   roles that may use it. A plan that links the network, an AI agent or the planner to the motors is
   refused with a reason. So is one that leaves out the motion gate, the joint sensors, the reset or
   the stop control, or whose programs could miss a deadline.
3. **The result is checked, not only the request.** Before anything runs, `starts_safely` reads the
   kernel's own records and takes nothing on trust from the steps before it. It refuses to start if any
   program holds more than its role allows, if anything else holds a capability table, or if a robot's
   safety parts are not there and connected.
4. **Nothing can grow afterwards.** No program receives the right to pass a capability on, memory to
   make objects from, or a capability to any table. The thread that set the system up withdraws
   itself. From then on authority can only shrink.

### 6.1 What must be proved

PC-1 to PC-6 are proved in Capstan's own proof checker, of the kernel, the start, the motion gate and the
memory maps as their source writes them. For PC-6 that means DEP; that places are random is tested (§6.1).

| ID | Statement |
|---|---|
| PC-1 | If a plan starts, then in every state the kernel can reach from there, each program's working capabilities are within its role. |
| PC-2 | So in every such state only the motion gate can send to the motor driver, only the reset control can reach the gate's reset, and only the motor driver holds the motors' registers. |
| PC-3 | Every plan is either refused or satisfies PC-1. There is no third outcome, and a refusal leaves nothing running. |
| PC-4 | While the gate is off, no joint is powered. While it is stopping, a joint halts or is lowered within the near-person limits, for at most the stop time, which is at most ten seconds. |
| PC-5 | Whatever a program does, every page it can write is not executable, and this holds from its first instruction to its last. |
| PC-6 | No operation of the kernel turns off DEP or ASLR, for itself or for a program. |

**What is proved** (`lib/hol/authority.cap`). A state says who holds which right to which object. Five
rights are *powers*: to pass capabilities on, to make objects, to take their memory back, to fill a
capability table, and to configure a thread. If the role table gives nobody a power, and every program starts within its role,
then every program stays within its role after any number of steps, whatever the programs do. If the
table lets only the motion gate send to the motors, then no other program ever can. The theorems hold for any
programs, objects and rights, use no axioms beyond the proof checker's three, and are checked again by
a second, independent checker.

**What connects the proof to the code** (`lib/hol/authority_kernel.cap`). A step in the first proof may
do anything at all once somebody holds a power. While nobody does, a program gains only copies of what
it already held. That every operation of `kernel/helm/objects.cap` is such a step is now proved too:

- `tools/hol_kernel_ops.py` reads the source of every operation and writes what it does to the kernel's
  record of authority as terms (`lib/hol/kernel_ops.cap`), so no operation is copied by hand. A test
  fails if the source and the terms differ, and a new operation is included without being asked for.
- For each operation, whatever its arguments and whichever thread asks, the new state gives nobody more
  than copies of what they held, with the same badge or in place of the empty one.
- A capability that does not work never works again, unless its slot is emptied and filled anew.
- So PC-1 and PC-2 hold after any number of operations. An independent checker re-derives this as well.

**Every plan** (`lib/hol/plan_start.cap`). `plan_start` answers in one of two ways: a reason, which carries
no system, or a running system. The second happens in one place, straight after `starts_safely` has
passed that system. `tools/hol_plan_check.py` reads `starts_safely`, and all it calls, from the source as
terms (`lib/hol/plan_check.cap`), and refuses a source in which a system could start in any other way. It
is proved of any system that passes, whatever its plan and however it was set up:

- It is in a state the proofs above are about, and what each program holds is within its role.
- So after any number of kernel operations, what each program holds is still within its own role.
- Only the motion gate can ever send to the motor driver, only the reset control can reach the gate's
  reset, only the controller can command a movement, only the stop controller can lower, and only the
  motor driver holds the motors' registers.
- Whoever can send on the door that windows come by is an app, and the badge on what it sends is its own. Only the
  screen program can receive there.
- If it is a robot, then as it starts its motion gate reaches its motor driver, its joint sensors, reset
  and stop reach the gate, a robot that balances has its stop controller connected, and it has no apps.

The setting-up code is not trusted in any of this. A fault in it can stop a good plan from starting. It
cannot start a bad system.

**The motion gate** (`lib/hol/motion_gate.cap`). `tools/hol_gate_ops.py` reads every operation of
`kernel/robot/motion_gate.cap` into terms (`lib/hol/gate_ops.cap`), and refuses a source in which a motor
could be told anything by another function, or a gate made or changed in another way. It is proved of
every gate, whatever its limits, and of any requests in any order, hostile ones included:

- Take any state that the gate can reach in which it is not running. Until a reset, whatever it tells any
  motor is one of three things: no power; or, while it is stopping, to halt or to follow the lowering.
- Halting and lowering use no more torque than is allowed near a person, and lowering no more speed. They
  end with the robot's stop time, counted from when the stop began, and that is never more than ten
  seconds. A second stop does not start the count again.
- After an emergency stop the gate is not running.
- Only a reset sets a stopped gate running, and only once its stop time has passed.

Two limits. The gate decides when it is asked, by the clock it is given, so the ten seconds hold if the
motor driver keeps asking and lets go when nobody answers. And the proof says how fast and how hard a
joint may move while it is lowered, not where it goes: the range of positions is tested only.

**Memory maps** (`lib/hol/space.cap`, PC-5). The kernel hands out maps in one place, straight after its
function `spaces_safe` has read them back and passed them. `tools/hol_space_check.py` reads that function
from the source, for x86-64 and 64-bit ARM alike, and these are proved of every map that passes:

- What a program reaches is a page of its own, with the entry that the page's one use calls for.
- If two programs reach the same page, they are the same program, or the page is a window: one of them has it as its
  window and the other in a part for looking at windows.
- Only one program in the system has such parts: the desktop. So two programs with windows share nothing.
- Two programs that can write the same page are the same program. So the desktop cannot write a window.
- If any program can write a page, no program can run it.
- No program reaches a table that the processor reads for any map, or the kernel's memory.

The last is why this holds from a program's first instruction to its last: what could change it is out of
every program's reach. The tool also refuses a source that writes the tables a second time, gives a program
another map, or takes a map's places from anything but the processor's random numbers. So a program has no
way to turn DEP off, and the kernel has no operation that does. That is PC-6 for the programs. That the places are
random is a matter of that reading, not a theorem.

A fault planted in the check showed that the theorem was first too weak. It took for granted that the
processor follows every entry above the last table, but some entries stand for a large page instead. The
theorem now covers those, and the fault makes the proof fail.

**The kernel's own map** (`lib/hol/home.cap`, PC-6). This map is made by machine code that the compiler
writes, which no proof here reads. So the kernel does not trust it. Before it starts a program it reads back
all 22 tables, entry by entry, and starts nothing unless each entry is one that `home_safe`
(`kernel/helm/home.cap`) allows. `tools/hol_home_check.py` reads that function for both processors, and
refuses a source in which a program could start without it. These are proved of every map that passes, by
following every walk the processor could take through it:

- If the kernel can write a page, through any address, it cannot run that page through any address.
- No program can read, write or run anything through it.
- None of its own tables is in any page that it gives. So the kernel has no address for them, and nothing it
  does later can change them.

So DEP holds for the kernel too whenever a program has started, however the map was made. A kernel that starts no
program does not make the check; there the map is tested only.

**What this still rests on.**

| Relied on | How it is checked |
|---|---|
| The five tools read the source rightly. They cover a small part of the language and refuse the rest. | Tested: 6,000 random requests to the running kernel are held against the terms (`tests/helm/kernel_ops.py`), and so are the answers of `starts_safely` for about 600 systems, most of them spoiled on purpose (`tests/helm/plan_check.py`), and about 32,000 random requests to 530 gates (`tests/helm/gate_check.py`), and the answers of `spaces_safe` for about 1,000 sets of maps, most of them spoiled (`tests/helm/space_check.py`), and the answers of `home_safe` for about 1,050 maps of the kernel's own, of which 48 have a hole made on purpose, such as code that can also be written (`tests/helm/home_check.py`). |
| What the kernel reads back is what the processor uses. The kernel has no address for its tables, so it checks a copy that its first code leaves in pages kept from programs. | Tested at six starts on each emulated processor: the copy is the same, bit for bit, as the tables in use, but for the marks a PC's processor makes in them (`tests/helm/kernel_places.py`). |
| The settings that say what an entry means, such as the one that turns no-execute on. | Read from the emulated processors at each of those starts. No proof covers them. |
| What each bit of a memory map's entry means to the processor, and that the kernel's other writes miss the tables. | The tool has the bits from the manuals. Programs try every page on emulated processors (`tests/helm/space.py`, `tests/helm/isolation.py`). |
| The role table says the right thing: who may use which service is a decision. | Read it: it is short. A test repeats it independently, and the theorems above say what it means for the motors, the reset and the registers. |
| That a system can keep its deadlines is decided by the schedule's own admission test, not by this proof. | Tested (`kernel/helm/sched_tests.cap`). |
| The compiler, and the processor. | Not covered. Isolation (gate H1) is what makes a program use the kernel's operations at all. |

The proof covers who holds a right. That using a right requires holding it is tested
(`kernel/helm/objects_tests.cap`), and so is that revoking takes effect.

Doing the proof found two things in the code. The thread that sets a system up stopped itself but kept
its table, with every power in it, so the proof did not apply to a started system. A stopped thread now
lets go of its table. And the right to send capabilities was checked when a thread began to wait, not
where the capabilities move. It is now checked there. Neither was a way in that we know of: the stopped
thread cannot run, and a waiting thread's rights cannot change.

PC-3 has one limit: a runtime check that fails while a system is being set up stops the kernel, and then
nothing runs.

### 6.2 Each program's own memory

`kernel/helm/space.cap` builds the page tables that keep programs apart on an x86-64 or a 64-bit ARM
processor, and `kernel/helm/system_space.cap` builds them for a system that a plan started.
`kernel/helm/start.cap` puts them in memory and runs every program in its own. An insecure map is kept from
being built:

- **DEP.** A page has one of six uses: code, constants, data, a device's registers, a window, or a view of another
  program's window. The use fixes what
  may be done with the page, and no use allows both writing and running. There is no other way to ask for
  rights, so there is nothing to turn DEP off with.
- **ASLR.** Every part of every program gets its own place, drawn from random numbers. A caller cannot name
  a place, and without a random number for every part nothing is built. A place has at least 33 bits that
  cannot be guessed, and empty pages on both sides.
- **No shared memory but windows.** A page belongs to one program or none. A set of programs in which a page appears
  twice, or belongs to the kernel or to a table, is refused. The one exception is the picture that an app shows: the app
  writes it and the desktop reads it ([windows RFC](RFC-schooner-windows.md)). `kernel/helm/windows.cap` holds the windows
  against the plan.
- **Devices.** A program's image cannot ask for a device. The motors' registers go into the map of the
  program that holds their capability in the kernel's records, which §6.1 proves is only ever the motor
  driver.
- **The result is checked.** `spaces_safe` reads back every entry of every table and accounts for every bit
  of it before the maps may be used.

**The kernel's own place.** The kernel is linked like a program, for no fixed place. The first code that runs
draws random places for its code, its data, its stack, its heap, the programs' memory and the processor's
gates, changes every address in the image to match, and goes on in a map that has these six and nothing else:
not the place it was loaded at, and not its own page tables. The closure RFC (C-INFO) does not ask for this,
because it does not count the kernel's place as a secret; RB-D6 does. There is no option for it, and a
processor without random numbers is refused. The kernel checks the map before it starts a program, and what
follows is proved (§6.1). `tests/helm/kernel_places.py` starts the kernel six times and
reads the places from the emulated processor.

**How a program is built and entered.** `capstanc native --program` compiles a program on its own, for no
fixed place: it is linked twice, for two different places, and the two results may differ only where the
image says that an address stands. The result is Capstan source, which the kernel's build includes. The
kernel reads that image as untrusted data, puts it in pages of its own at the drawn places, and enters it in
user mode. A program leaves that mode only by a request, a fault or the timer, through one short piece of
code (`compiler/native_schooner.cap`).

- **Random numbers** come from the processor's own generator. Without one the kernel does not start.
- **Starting.** The kernel refuses a processor without any of the features this rests on (no-execute, and
  what stops the kernel from running or reading a program's pages by accident: SMEP and SMAP).
- **What else is closed to a program** (on x86-64; §9.1 has ARM)**:** the clock's fast counter, the floating point unit, debug registers,
  ports, and the processor's older ways into the kernel. A program gets a fault for each.
- **Leaks between programs (Meltdown and its relatives).** A program's map shows only the kernel's code, the
  processor's tables and the page its own registers are kept in. The kernel's data is absent, not merely
  closed. On each switch the kernel also clears what the processor has learned about branches. A processor that
  cannot do that is refused (AC-D4), except QEMU's own emulated one, which predicts nothing and gives its name.
- **Time.** A program is told when the present round of the schedule began, not the time now. That is the same
  whatever the kernel or another program does meanwhile, so it times neither. A robot's gate therefore sees time in steps of
  one round, 1 or 2 ms, and what it counts from one moment to another can be out by that much.

`tests/helm/isolation.py` runs 56 programs written in machine code that a Capstan program cannot contain.
They are told where the kernel is, which no program can find out by itself, so that they hit something.
Each tries one thing it may not do: to reach the kernel or another program, to run its own data, to change
its map, to stop interrupts, to run for ever, or to pass the kernel false requests. All are stopped or
refused, and an honest program beside each one finishes its work. Another 58 do the same on ARM.

What the maps allow is proved (§6.1). That the processor and the kernel's machine code keep to them is
tested, not proved. `tests/helm/space.py` loads the tables into QEMU's x86-64 and ARM processors
and lets each of four programs, in user mode, try to read, write and run every page of every program, the
empty pages around them, the kernel's memory and the tables. On ARM it also lets the kernel try to run the
program's pages, which it may never do.

**On ARM** the tables have the same shape, and three things differ:

- A program may run any page that does not forbid it, even one it may not read. So the kernel's memory is
  closed twice, against reading and against running. The test leaves each out in turn and sees the hole.
- Every page of a program forbids the kernel to run it.
- Settings outside the tables decide what the tables mean, so the kernel must set them before it uses a
  map and never change them: memory kind 0 is a device's and kind 1 ordinary memory (`MAIR_EL1`); what an
  upper table forbids stays forbidden below it (`TCR_EL1.HPD0` is 0); no second set of tables
  (`TCR_EL1.EPD1` is 1).

### 6.3 Where a vulnerability can still be expressed

The aim is that none can. These are the places where that is not yet true.

| Gap | Closed by |
|---|---|
| The kernel trusts whoever gives it random numbers: the processor's own instruction, or on an ARM processor without one the firmware (ARM's standard call, DEN0098), which in a virtual machine is the program that makes the machine. A failure it reports stops the start, but bad numbers that look good cannot be noticed. | mixing in a second source |
| Many ARM processors in today's robots have no random number instruction, among them the Cortex-A76 and A78 families. Schooner starts on them only if the firmware answers the standard call for random numbers, and stops if an answer is an error, zero, or the same twice (`tests/helm/chance_arm.py`). Firmware without that call is refused, so nothing is open, but it does not run there either. | a port to each board (RB-7) |
| On ARM, what one program taught the branch predictor is kept from another by the processor's own promise (CSV2), which an emulated processor cannot show to be kept, and no test here has tried on a real one. A processor that does not promise it is refused. Nor can it show that the kernel throws away what the processor remembers of the maps: the emulated one forgets them by itself, and the test does not notice when that instruction is left out. | a real processor (RB-7) |
| Which memory page is a device's comes from the description of the board. A wrong one could give the motor driver a page of some other device. | a board description checked and signed with the image |
| The kernel's code is in every program's map, closed to it. A processor with the Meltdown fault could leak it, and exact timing could give away where it is (a program is told the time only in steps of a round of the schedule, but one that counts between steps, or two together, can make a rough clock). Neither gives a program anything it may use, only the kernel's place. | a map for coming and going that has only a few instructions of the kernel; timing needs a real processor |
| The kernel's parts have 25 to 27 bits of chance in their places, fewer than a program's 33. A wrong guess from inside the kernel stops the machine, so nobody guesses twice. | nothing planned |
| QEMU loads the kernel at a fixed place in memory. After the first moments nothing maps that place, but a device that moves memory by itself would find the kernel there. | IOMMU (driver model RFC) |
| Clearing what the processor has learned about branches is never exercised: the emulated processor does not offer it, and is let through by its name. Whatever runs the kernel could give that name falsely, but it could read everything anyway. The kernel asks the processor to empty its buffers without checking that it does. Other shared parts, such as caches, are not cleared, and no record of tested processors exists yet, as AC-D4 wants. | a real processor (RB-7) |
| The driver model RFC makes exact time a capability. There is none, so no program can have it, even one that has a good reason. | a capability for it, if a driver needs one |
| The code that enters and leaves programs is hand-written machine code that only its author has read. The boot and supply RFC (BS-D4) wants two parties to review all trusted code, and none of it has had that. | a second reviewer |
| A device that moves memory by itself does not go through a program's map. | IOMMU (driver model RFC) |
| A plan knows one device, the motors' registers. In the robot image even these are simulated: the driver moves the arm by a kernel request that needs its capability, and no real device's page has been mapped. The sensors look at that arm by a request that goes by the program's role, not by a capability that it holds; a real sensor would be a device page with a capability. The screen and the network have none yet, and an image that asks for one is refused. | driver model RFC; RB-7 |
| Neither the kernel nor a program can use Seachest, the cryptographic library, yet. The compiler refuses one that does, so nothing weaker takes its place unnoticed. | Seachest in an image that is moved |
| A plan is not yet signed, and is compiled in. The role a program's code really deserves is taken on trust. | signed images (kernel core and update RFCs) |
| `may_use` could itself be written wrongly. It is short, a test repeats it independently, and the theorems of §6.1 say what it means for the motors, the reset and the registers. For the other services nothing but reading it does. | reading it; a theorem for each service that matters |
| The gate's joint limits come from the robot's maker. Impossible ones are refused, but merely dangerous ones are not. | a signed robot description, checked against the robot library |
| Whether a robot balances is stated, not discovered. If that is stated wrongly, the robot falls when it stops. | the same description |
| A program's request that takes the kernel longer than the 10 microseconds set aside at each change of program can make the next program that much late. The longest seen in the robot images is 20, on an emulated processor. | copying messages faster, and a bound that is checked for each request |
| Sensors can be wrong. The gate notices silence and impossible readings, not a plausible lie. | independent sensors |
| A program that stops closes the doors it served, and whoever waits for it learns that it has gone. One that goes on running but never answers holds each caller up for as long as `door_patience` says (§9.6), up to a minute and a half. | an answer that a service promises within a time |
| A started system cannot start a program with a device or a window again (§9.3), so a storage or a screen that fails is gone until the machine restarts. | setting the device back to a known state first |
| While a visitor's new map is made and looked at (§9.4), every other program on that core stands still: 11 ms on an emulated processor with five programs, and somewhat more for a larger one. | looking at the maps in steps, which needs a proof that they do not change in between |
| Which screen is on the display (§9.5) is the board's to carry out. No board does it yet: the test plays that part. | the Mac's board; a display driver |
| Programs that may talk can still be fooled by what they are told, for example an AI agent given a hostile instruction. It can then do only what its role allows. | labels on data (classification RFC) |

## 7. The robot library

The robot library ([Keel](../KEEL.md)) owns movements, planning, balance, a robot's shape and the
values of its limits. The operating system owns the gate, timing and stop. The two agreed on 25
December that the library will run this same gate in its simulation, so a movement refused by a real
robot is refused in rehearsal too.

[Mine Clearance](RFC-mine-clearance.md) is the first module built on that split: rules of its own around the gate, for a
simulated robot that finds things in the ground and leaves them to people.

## 8. Evidence

| Claim | Evidence | Not shown |
|---|---|---|
| Admitted threads meet their bound | 300 random systems: every job within the bound it was admitted with (`kernel/helm/sched_tests.cap`) | a proof; the cost of a context switch inside a domain |
| A domain's timing does not depend on another | the same trace with a quiet and a greedy neighbour | caches, buses and other hardware sharing |
| The gate's rules hold | a case that breaks each rule, and 60 random runs of 1,500 requests, some hostile, half of them with a stop controller (`kernel/robot/motion_gate_tests.cap`) | a proof of the rules for a robot that is running |
| A robot that would fall reaches its rest before power goes | the stop controller against the real gate, held up for 1 to 20 ms at 37 moments of a lowering, and 500 lowerings in which each program loses one round in 200 (`kernel/robot/lowering_tests.cap`) | a real robot; longer delays |
| A stopped robot has no power, or is halted or lowered gently for at most ten seconds | proved for every gate and any requests, read from its source (`lib/hol/motion_gate.cap`, §6.1) | the reading of the source, which is tested; how often the gate is asked; the compiled code |
| Authority only moves as the kernel's rules say | long random runs compared with an independent model after every request (`kernel/helm/objects_tests.cap`) | a proof; address spaces, mappings and faults |
| An insecure plan does not start | all 77 forbidden pairs of role and service refused, each missing safety part refused, and 40 runs in which every program sends random requests and none reaches beyond its role (`kernel/helm/plan_tests.cap`) | that each program is what its role says |
| Authority never grows | proved for every kernel operation, read from its source (`lib/hol/authority.cap`, `lib/hol/authority_kernel.cap`, §6.1) | the reading of the source and the starting state, which are tested; the compiled code |
| Page tables keep programs apart, with DEP and ASLR | 4,644 attempts on QEMU's x86-64 processor and 5,328 on its ARM processors, in 3 random layouts each, all ending as worked out from the list of parts alone (`tests/helm/space.py`); a change to any one bit of a table is noticed (`kernel/helm/space_tests.cap`). Proved of every map that passes the kernel's check (`lib/hol/space.cap`, §6.1), and of the kernel's own (`lib/hol/home.cap`) | a real processor and its leaks |
| A hostile program is kept in | 56 programs in machine code on an emulated x86-64 processor and 58 on a 64-bit ARM one, each trying one thing it may not do, beside an honest one that always finishes (`tests/helm/isolation.py`) | a proof; attacks not thought of; a real processor and its leaks |
| Programs mean the same on ARM | 217 of the compiler's test programs, among them one for each check made while running, say the same and end the same as on x86-64 (`tests/helm/arm.py`); an assembler agrees with every instruction that is written in the compiler as a number (`tests/helm/arm_words.py`) | a proof; programs that use files or the network, which a kernel cannot run |
| The kernel is somewhere else at each start | six starts read from the emulated processor: every part moves by itself, nothing else is mapped, no page is both written and run (`tests/helm/kernel_places.py`); ten faults planted in the code that moves it were all noticed. The same six starts on ARM, where the processor's settings are read as well, after firmware that left them all wrong. Of 19 faults planted in the ARM parts, the tests notice 18 (the other is in section 6.3). That nothing it can write can be run is proved (§6.1) | a proof that the places are random; a real processor |
| They work together | on x86-64 and on 64-bit ARM, `kernel/robot_image.cap` boots in QEMU from a checked plan, after refusing one that links the network to the motors. Its eight programs run in memory of their own at random places, and talk only by kernel messages. The controller keeps its 1 ms cycle while a planner is cut off 1,000 times and a network program tries every capability it has and is refused 2,000 times. When the controller crashes, the arm begins to stop about 8 ms later, is lowered to rest and loses power (`tests/helm/robot.py`) | a real processor, a real motor |

## 9. Finishing the microkernel, and what follows

In order:

| ID | Work | Needs |
|---|---|---|
| RB-1 | Kernel objects as tested Capstan code: capability tables, typed memory, messages and replies, revocation (KC-1). **Written and tested.** Address spaces, mappings and faults are the kernel's alone (§6.2), not objects that a program can hold | nothing |
| RB-2 | Gate H1: a timer interrupt and a separate address space for each program. **Done in QEMU**, on x86-64 (§6.2) and 64-bit ARM (§9.1) | |
| RB-3 | The schedule driven by the real timer, with measured switch costs and worst delays. **The timer drives it**, and the costs are measured on an emulated processor only (§4) | a real processor |
| RB-4 | Bounded or no garbage collection in threads with deadlines. **The kernel takes no memory while programs run**, which both robot images check. A program collects after every 8 KiB that it takes, and its budget must have room for that; nothing yet refuses a plan whose budget has not | a measured bound for each program |
| RB-5 | The programs of the robot image isolated, with the gate reached only by message. **Done in QEMU**, on both processors (§8) | |
| RB-6 | Helm on 64-bit ARM (RB-D7). **Done on QEMU's emulated board** (§9.1) | a real board |
| RB-7 | A motor bus driver (CAN first, then EtherCAT) and a real joint on a bench | RB-5, RB-6 |
| RB-8 | Proofs: admitted threads meet deadlines; the gate's rules beyond PC-4, such as each lease's limits while the robot runs. **PC-1 to PC-6 are done for the source** (§6.1) | the HOL model of KC-2 for messages |
| RB-9 | Load the kernel at a random address, with no way to turn that off. **Done in QEMU**, on both processors (§6.2) | |

**Two choices in RB-1 differ from the [kernel core RFC](RFC-schooner-kernel-core.md) as it was first approved.** David
decided on 27 December 2026 to keep them (RB-D8). KC-D3 had a resumable walk that withdraws a capability's descendants. Here a
capability works only while all its ancestors do (at most 16), so withdrawing them needs no walk, and
deleting a capability also withdraws what was derived from it. And there is no separate reply object:
the thread that takes a call owes one answer, and cannot take another call until it has given it.

A third difference is that memory maps belong to the kernel alone (§6.2), where that RFC has them as objects that a
program can hold. David decided on the same day to keep that too (RB-D9). So memory that programs share, when there is
any, has to be written in the plan, and is checked before anything runs.

Robots rely on a large body of existing Linux software, mostly around ROS 2. How much of it to
support, and whether to run it in a sandbox (SF1), is left open.

### 9.1 64-bit ARM

Most robots have an ARM processor, so this is the one that matters most here (RB-D7). It is developed on
QEMU's `virt` board, which costs nothing. A real board comes later.

`capstanc native --kernel --arm64` and `--program --arm64` build for it. The kernel objects, the schedule,
the start plan, the motion gate and the robot's programs are the same Capstan code on both processors. These parts differ:

| Part | On ARM |
|---|---|
| Memory maps | the same shape, other bits (`kernel/helm/space.cap`, §6.2) |
| Code generation | `compiler/native.cap` writes every program with a small set of operations, and `compiler/native_arm.cap` writes each of those in ARM instructions. So every check of the language is made by the same code of the compiler. A condition that the last comparison does not answer on ARM is an error when a program is built, not a wrong jump |
| Addresses | none is in the code. Data is reached from a register, and code from where it is, so nothing ever writes in code, not even while the kernel moves |
| Starting | the kernel starts at a kernel's level (EL1), reads how much memory there is from the board's description, and refuses a processor without random numbers, PAN (which keeps the kernel off programs' pages), CSV2 and CSV3 (which promise that one map's branches and closed memory do not leak into another's work). It refuses to start above EL1 |
| DEP | besides the page tables, the processor refuses to run any page that can be written (`SCTLR_EL1.WXN`) |
| ASLR | as on x86-64, for the same parts, and for the board's devices too. Where the kernel's data is, is kept in a register that no program can read, so it is not in the code that every map shows |
| Entering and leaving programs | one table of entry points; the kernel's map is number 0 and a program's is one of 1 to 32, so numbers of 8 bits are enough (an Apple M2 gives a virtual machine no more), and two programs can share one. That is safe because what the processor remembers of the maps is thrown away before every run of a program, which costs time |
| Timer and interrupts | the processor's own timer and the interrupt controller (GIC version 2), with only the timer let through |
| Switching off | the firmware's standard call (PSCI). There is no way to hand a number to whoever started the board, so the kernel prints it |

The same kernel also starts on a real processor, in a virtual machine on an Apple M2: `tools/schooner_mac` makes the
machine and `tests/helm/mac.py` checks what ran there. It is not in the test suite, since it needs a Mac. On 27 December
2026 the 218 language programs gave the right results and the 58 hostile programs were kept in. The robot's image kept
every safety rule but was 8 to 56 microseconds late, against a limit of 10, so it fails its own test there. macOS takes the
processor away from the machine for 10 microseconds or more about 20 to 30 times a second, which is probably why. Only a
real board can show the timing.

Not done: a real board. Each needs its serial port, its interrupt controller (many have GIC version 3), its random
number generator, often a start at EL2, and care for caches that the emulated processor does not have. The
backend for ARM serves Schooner alone: there are no ARM programs for Linux. Programs with actors will be refused
when the work on concurrency is joined with this, until ARM's memory order is settled.

Memory order is the main thing that ARM makes harder: it lets one core see another's writes in a
different order. Helm starts on one core, and code for more waits for the language's rules on concurrency.

### 9.2 A screen

The desktop (`kernel/helm/desktop.cap`, from the Harbour at dusk design) is a program like any other
(`kernel/desktop_program.cap`). The kernel image that starts it (`kernel/desktop_image.cap`) draws nothing. It gives
the program two things that others do not have (`Room` in `kernel/helm/program.cap`): a larger heap, and a part
of memory that the board shows. The program writes there with `schooner_show(word, pixels)`, which stops the program
at a word beyond its screen, and the screen is an ordinary part of its map, so the theorems of §6.1 about memory cover it
as they cover the rest. What was pressed comes to it as numbers that are Tainted until they are checked.

The kernel and the board speak through two pages that are given to no program: where the screen is, and what was
pressed. The kernel passes an event on without looking at more than its number.

A part of a program can have up to 131,072 pages (512 MiB), where 256 was the most. A large one takes several tables one after another,
and still has 255 places or more to start at within them. All programs together share the memory from 512 MiB to its end,
of which the kernel uses 8 GiB at most (on a PC only what lies below its first hole, 3 GiB or so). In a kernel that runs programs the kernel's own heap has
the 192 MiB from 64 MiB on instead; until 27 December it was the other way round. The board decides how much there is, and
the kernel asks (`machine_frames`). `tools/hol_home_check.py` refuses a layout in which any two of these areas overlap.

**Every program's memory is stated.** A plan says for each program how many pages it gets beside its code and its stack
(`memory` and `screen` of `PlanProgram`). There is no default and no word for "as much as it needs": a plan that leaves it
out is refused, and so is one that gives a screen to any role but the screen's. `start_planned` (`kernel/helm/live.cap`)
starts the programs of a plan with that much and no other, and looks again at what each one got. If they do not all fit
in the machine, none starts. A program that needs more than it has is stopped, and nobody else notices. This carries out
§4.1a of RFC-schooner-resources.md for a fixed set of programs. It is tested, not proved.

`tests/helm/screen.py` starts two programs, one with a screen and one without, on both processors. They also
try the two instructions below with numbers that go beyond an end.

**A press is answered at once, however slow the machine.** The aims, agreed for the design: something shows within 50 ms of every
press; a window that was drawn before is whole within 100 ms, and anything else within 250. The desktop first works out where
everything is, which draws nothing, and then does one small piece of work at a time, what the screen shows before what lies in
a window, and shadows last. Between any two pieces it takes what was pressed. It keeps the pixels of closed windows, and while
nothing happens it draws the windows that nobody has opened yet, the letters of the menu, and how each title bar and each
place on the shelf will look when another window is in front. Then it collects its garbage, and leaves room for what a press
needs, so that a press seldom waits for that (`schooner_tidy` and `schooner_room`). A heap that is full is still collected.

Two instructions beside `schooner_show` do the copying: `schooner_show_run` shows many pixels of a list with one colour laid on them,
and `schooner_lay_run` lays pixels of one list on those of another. Each compares all its numbers with the ends of the lists
and of the screen before it writes anything, and stops the program otherwise. In a program the collector's pauses follow
how much there is in small blocks, not in large ones such as pictures.

`tests/helm/desktop_quick.py` holds the desktop to the limits on an emulated processor that does one instruction in each
nanosecond, without a graphics chip, and compares what it shows after each of 32 rounds of presses with the same screen drawn slowly, dot
by dot. It needs the files of the design, which are in another pull request, so `boot.sh` runs it only where they are. On that
processor on 28 December 2026 the first change showed after 1 to 21 ms, a window was whole within 100 ms, a letter typed in the menu
within 125, and the menu itself within 250. One gap: while the menu, or a window that nobody has opened, is being drawn for the
first time, a single piece can take up to 155 ms there, and a press made in it waits that long. The test holds that to 160 ms.
With two pixels to a point there is four times as much to draw, and the times are not held to anything.

**The picture behind everything moves, and gives way.** `kernel/helm/moving.cap` draws the design's moving harbours a few rows at a
time, each piece in about 12 ms or less, and only when there is nothing else to draw; after anything else was drawn it waits a
quarter of a second. It draws at most twelve moments a second and takes at most half of the processor's time. A machine that needs
more than 600 ms for each of five moments shows the picture still, and tries again a minute later; the slow processor above is one.
"Keep it still" in the menu stops it. The pictures it is made of are packed by `tools/schooner_mac/pictures.py`, much as JPEG does,
and unpacked by `kernel/helm/plate.cap`. The lighthouse keeper is not among them, nor a picture of the person's own.

The windows on it (My things, Aldis, Letters, Drafting, Photographs and Anchor) are all drawn by that one program from sample
data. They are kept from the rest of the machine, not from each other: each becomes a program of its own when programs can
own windows ([how](RFC-schooner-windows.md)). Anchor's assistants give sample answers, and nothing is sent anywhere.

On a 64-bit ARM board a program's variables are kept in registers where they can be, and the bodies of small functions stand in place of
their calls, as in programs for a Mac (`keep_variables` in `compiler/native_arm.cap`). Every check stays. The kernel is built
without that, since it uses some of those registers itself. `tests/helm/quick_code.py` runs made-up programs, aimed at that part of the
compiler, on Schooner and as ordinary executables for x86-64, and both must say the same.

What it does not do yet: the image has one program and no start plan, so the screen is not yet a capability that a plan
gives. With two pixels to a point the desktop needs a heap of 512 MiB, so a machine with 2 GiB: every window keeps its own
pixels, and the runtime keeps about 44% of a program's heap for its collector.

### 9.3 When a program stops

A program stops when it ends, or is stopped when it does what it may not. Either way the doors that it served close, and
whoever waits for its answer, on any core, is told that none will come (`k_close` and `k_end` in `kernel/helm/objects.cap`,
`tests/helm/gone.py`). Whether it did what it was asked last is not known, and a caller must reckon with both.

**Spares.** A plan can give a program spares, up to seven. A spare is the same program once more, set up before the clock starts: with its own
memory, at random places of its own, and looked at by the same checks as every other program. If the program is stopped for doing
what it may not, the next spare goes on in its place, in the program's own time. Nothing is made while the system runs, so:

- **No new power.** The spare has the thread and the permissions that the plan gave the program. `k_anew` grants and withdraws nothing; as
  `tools/hol_kernel_ops.py` reads it, it leaves the kernel's record of authority as it is, and the proof of §6.1 covers it. The root thread stays gone.
- **Nothing left over.** The spare's memory was never the last one's, so nothing that an attacker wrote is there. The theorem that programs
  share no memory covers spares as it covers programs, for they are the same to it.
- **No endless guessing.** Each start is at other places, and there are only as many as the plan says. Whoever attacks a program by guessing its places
  gets one guess for each. After the last the program has gone for good.
- **No delay.** Changing over takes no more than a few numbers.
- **What one start was granted is not the next one's.** Beside the badge, each message says how often the program it came from had been started again when it
  sent it (`MESSAGE_START`). An answer says the same of the service, so a caller notices that its session there has gone.

Nothing that moves a robot has a spare, so RB-D3 stands: only a person starts a stopped robot again. A program with a device or a window has none
either, because the device stays as the last one left it, and the storage's key is wiped once it has been handed over. A program that ends by itself is not started again.

The price is memory: a program with two spares takes three times its share. `tests/helm/again.py` runs a service and an asking
program through three starts each, on both boards and across two cores. That the plan refuses the wrong spares is tested, not proved.

### 9.4 Starting one program afresh

One program can be started again while the system runs, as often as the person asks: the window for a site that is on no list
(role `Visitor`, [network plan](RFC-schooner-network-plan.md) §2.2). It runs whatever strangers send it, and what one site leaves there must not meet the next.
`start_over` in `kernel/helm/start.cap` does it, and nothing else does:

1. The kernel makes the program a new map at new random places, for the same pages. Every other program's map stays as it is.
2. `spaces_safe` looks at all the maps together again, the same check as before the first start. Maps leave
   `kernel/helm/space.cap` in one place only, straight after it, and `tools/hol_space_check.py` refuses a source in which that is not so. So the theorem that programs share no memory
   (§6.1, `lib/hol/space.cap`) holds of the new maps as it did of the first.
3. The program's memory is wiped and filled from its image, in steps of some microseconds and in the program's own time (`fill_step` in `kernel/helm/program.cap`).
   It runs only when all of that is done: `run` has no other way in. The processor forgets the old map, as it does whenever a program is entered.
4. `k_anew` counts the start, and forgets what the program waited for and whom it owed an answer. It grants nothing.

Only the approver (§9.5) can ask for it (`ASK_AFRESH`), once for each press of the person's, and it is told the count, which stands beside
the badge on everything the new start says (`MESSAGE_START`). A visitor that was stopped for doing what it may not is ready to be started again.

Making and looking at the maps takes the kernel time in which nobody else runs: about 11 ms with five programs, counting one nanosecond for each instruction.
The rest, 50 ms for a program with 1 MiB, is the visitor's own time. The robot edition has no such program, so nothing that moves can be held up. `tests/helm/visit.py` starts one five times on
each board, half of the times after it was stopped for writing outside its memory.

### 9.5 Asking the person

Some things only the person may allow, such as a site that is on no list. If the desktop asked them, somebody who had taken the desktop over could show one site
and approve another, or press the button by themselves. So the question comes from a small program of its own, the approver (role `Approver`),
on a screen of its own, and the kernel sees to it that nothing comes between it and the person (`kernel/helm/attention.cap`):

1. The desktop can only ask for something to be approved (door `Consent`). It can approve nothing (door `Approve`), nor start a visitor.
2. The kernel tells the board whose screen to show: the approver's, or the desktop's. No program can. Both are memory of their own program
   alone, and a plan is refused unless they are of one size.
3. Everything that is pressed goes to the program whose screen is shown, and to no other. The approver can therefore not be pressed for by
   the desktop, which does not learn what is pressed either.
4. The approver comes up once at most for each press that the desktop was given, so it cannot be made to come up again and again by itself.
5. A press counts for the approver only when the board has said that its picture is on the display, a second has passed since, and every key
   and button has been up. So somebody typing fast does not approve what they have not seen. One press allows one thing.
6. After a minute the desktop is back, whatever the approver does. If the approver is stopped, the desktop is back at once.

`kernel/helm/attention_tests.cap` tests each rule by itself and in 200 random runs against a second account of what happened. In `tests/helm/visit.py`
the desktop behaves as if somebody had taken it over, on both boards. No theorem covers these rules yet; that only an approver can
tell the network program of an approval is proved for the plan's source (`approve` in `lib/hol/plan_start.cap`).

What this does not do: the approver is still told by the desktop what to ask about, so it must show the site itself and never the desktop's words for it. A desktop that
somebody has taken over can draw a false approver, but what is pressed there approves nothing. The approver has the fine clock, as storage and the network program do, because
Seachest draws chance from it for what it says to the person's phone; so a fault in it could time other programs. And the board has to show the screen that the kernel names,
and to tell the truth about when it does.

### 9.6 When no answer comes

A service can go on running and never answer, because of a fault or because somebody has taken it over. Until 28 December 2026 whoever had asked it
waited for ever. Now the kernel ends every such wait.

- **Every call has a limit, and there is no way to ask for none.** The limits stand in one table, by door (`door_patience` in `kernel/helm/plan.cap`): a second for
  everything that moves a robot, five or ten for a window or a sound, a minute for storage and an AI's answer, a minute and a half for the
  person. A plan cannot change them, and a program neither gives one nor can forget to. They are far longer than a service that works
  takes, so reaching one means that the service is broken, not busy.
- **It covers both waits:** until the question is taken, and until it is answered. A program on another core is told in the same way: its question waits on the service's
  core, whose kernel counts. The longest that anyone waits is the limit and a few rounds of the schedule.
- **The caller learns what it learns from a service that has stopped** (`SAID_CANCELLED`): no answer comes, and whether the service did what it was asked is not
  known. It goes on, and may ask again.
- **A late answer reaches nobody,** not even the same program when it waits for the answer to another question by then.
- **It gives nobody a new power.** `k_late` in `kernel/helm/objects.cap` changes no permission, which is proved with every other kernel operation
  (`lib/hol/authority_kernel.cap`), and only the kernel's own clock leads to it. A program that waits to be *asked* may wait for ever.

`tests/helm/late.py` boots it on both boards, on one core and on two. That each wait ends is tested, not proved. If the whole kernel of another core stops, whoever waits
for a service there still waits (cores RFC §4.1).

## 10. Decisions (David, 25 to 27 December 2026)

| ID | Decision |
|---|---|
| RB-D1 | One Helm kernel with three editions (devices, television, robot), each a signed configuration and none a fork. **David confirmed one microkernel for televisions, robots and other devices on 25 December 2026.** |
| RB-D2 | Only the motion gate can reach a motor. Planning, AI and network programs never can. **Approved by David on 25 December 2026.** |
| RB-D3 | Any program may be given the right to stop the robot; only a person may start it again. **The restart rule was approved by David on 25 December 2026**, as the rule to start with. |
| RB-D4 | A robot that must balance may hold or lower itself with a small stop controller inside the safety domain before power goes, for at most ten seconds. Without one, such a robot falls when it stops, so a plan for a robot that balances is refused without it. **Approved by David on 25 December 2026, with ten seconds as the limit.** |
| RB-D5 | No version of Schooner can be put into an insecure configuration, and proofs of that are to be worked out (§6). **Stated by David on 25 December 2026.** |
| RB-D6 | ASLR and DEP cannot be turned off. **Stated by David on 25 December 2026.** |
| RB-D7 | Robots come first on ARM, because most robots have it. **Stated by David on 26 December 2026.** That this means 64-bit ARM, tested on an emulated board until there is money for real ones, is our reading of it. |
| RB-D8 | Withdrawing or deleting a permission at once stops everything passed on from it, and a service must answer one call before it takes the next. **David chose to keep both, as built, on 27 December 2026.** They take the place of KC-D3's walk and of the separate reply object. |
| RB-D9 | Only the kernel arranges memory. No program can hold a permission to change a memory map, its own or another's. **David chose this on 27 December 2026.** It takes the place of the AddressSpace and PageTable objects of the kernel core RFC. |

[menlo]: https://developer.arm.com/community/arm-community-blogs/b/internet-of-things-blog/posts/rethinking-humanoid-control-how-menlo-research-built-asimov-s-real-time-motion-stack-on-arm
[redhat]: https://www.redhat.com/en/blog/research-lab-factory-floor-why-humanoid-robots-need-enterprise-grade-foundation
[unipwn]: https://spectrum.ieee.org/unitree-robot-exploit
[cve]: https://nvd.nist.gov/vuln/detail/CVE-2025-35027
[gap]: https://arxiv.org/pdf/2608.02809
[pilz]: https://www.pilz.com/en-PL/support/law-standards-norms/manufacturer-machine-operators/machinery-regulation
[ansi]: https://blog.ansi.org/ansi/iso-10218-1-2025-robots-and-robotic-devices-safety/
[iso]: https://www.iso.org/standard/91469.html
