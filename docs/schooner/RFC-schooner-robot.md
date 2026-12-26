# RFC: Schooner for Robots, and Schooner's Editions

**Status:** draft; David settled the decisions in §10 on 25 and 26 December 2026. The processor schedule (§4),
the motion gate (§5), the checked plan a system starts from (§6) and the kernel's objects and messages
(§9, RB-1) are written and tested. In QEMU, on an emulated x86-64 processor, each of the robot's eight
programs runs in memory of its own and for its own time, and moves a simulated arm (§8).
Three things are proved of the source: authority never grows, no insecure plan starts, and a stopped
robot has no power or is lowered gently (§6.1 says what that rests on). Nothing else is proved, and
nothing has run on a real processor, on ARM or on a robot.
**Date:** 2026-12-25
**Programme:** Schooner / Helm
**Builds on:** [kernel core](RFC-schooner-kernel-core.md) (domains, scheduling contexts, badges),
[processes](RFC-schooner-processes.md) (supervision, admission control),
[driver model](RFC-schooner-driver-model.md), [networking](RFC-schooner-networking.md)

## 1. Summary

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

**Memory.** A thread with a deadline must not wait for Capstan's garbage collector. The kernel creates no
objects while it runs programs, so it has no collection to wait for. Each program has a heap of its own,
and what it collects costs only its own budget. The motion gate still creates objects for its answers, so
its budget has to have room for a collection, and nothing bounds that yet (§9, RB-4).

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
   service each one talks to, and how much time each gets. It has no field for rights, DEP, ASLR or a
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

PC-1 to PC-4 are proved in Capstan's own proof checker, of the kernel, the start and the motion gate as
their source writes them. PC-5 and PC-6 are not yet proved.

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
- If it is a robot, then as it starts its motion gate reaches its motor driver, its joint sensors, reset
  and stop reach the gate, and a robot that balances has its stop controller connected.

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

**What this still rests on.**

| Relied on | How it is checked |
|---|---|
| The three tools read the source rightly. They cover a small part of the language and refuse the rest. | Tested: 6,000 random requests to the running kernel are held against the terms (`tests/helm/kernel_ops.py`), and so are the answers of `starts_safely` for about 600 systems, most of them spoiled on purpose (`tests/helm/plan_check.py`), and about 32,000 random requests to 530 gates (`tests/helm/gate_check.py`). |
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
nothing runs. PC-5 and PC-6 are not proved. What they are about now exists, and the next section says how
it is tested.

### 6.2 Each program's own memory

`kernel/helm/space.cap` builds the page tables that keep programs apart on an x86-64 or a 64-bit ARM
processor, and `kernel/helm/system_space.cap` builds them for a system that a plan started. On x86-64
`kernel/helm/start.cap` puts them in memory and runs every program in its own. An insecure map is kept from
being built:

- **DEP.** A page has one of four uses: code, constants, data or a device's registers. The use fixes what
  may be done with the page, and no use allows both writing and running. There is no other way to ask for
  rights, so there is nothing to turn DEP off with.
- **ASLR.** Every part of every program gets its own place, drawn from random numbers. A caller cannot name
  a place, and without a random number for every part nothing is built. A place has at least 33 bits that
  cannot be guessed, and empty pages on both sides.
- **No shared memory.** A page belongs to one program or none. A set of programs in which a page appears
  twice, or belongs to the kernel or to a table, is refused.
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
processor without random numbers is refused. `tests/helm/kernel_places.py` starts the kernel six times and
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
- **What else is closed to a program:** the clock's fast counter, the floating point unit, debug registers,
  ports, and the processor's older ways into the kernel. A program gets a fault for each.
- **Leaks between programs (Meltdown and its relatives).** A program's map shows only the kernel's code, the
  processor's tables and the page its own registers are kept in. The kernel's data is absent, not merely
  closed. On each switch the kernel also clears what the processor has learned about branches, if the
  processor offers that.

`tests/helm/isolation.py` runs 56 programs written in machine code that a Capstan program cannot contain.
They are told where the kernel is, which no program can find out by itself, so that they hit something.
Each tries one thing it may not do: to reach the kernel or another program, to run its own data, to change
its map, to stop interrupts, to run for ever, or to pass the kernel false requests. All are stopped or
refused, and an honest program beside each one finishes its work.

This is tested, not proved. `tests/helm/space.py` loads the tables into QEMU's x86-64 and ARM processors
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
| ASLR and isolation are used on x86-64 only. Schooner does not run on ARM yet, so nothing is open there, but nothing is shown either. | RB-6 |
| The kernel trusts the processor's generator to be good. A failure it reports stops the start, but bad numbers that look good cannot be noticed. | mixing in a second source |
| Many ARM processors have no random number instruction. The kernel must then ask the board's own generator or its firmware, and refuse to start if neither answers. A board without any cannot run Schooner. | RB-6 |
| Which memory page is a device's comes from the description of the board. A wrong one could give the motor driver a page of some other device. | a board description checked and signed with the image |
| The kernel's code is in every program's map, closed to it. A processor with the Meltdown fault could leak it, and exact timing could give away where it is (programs have no clock for that, but two programs together might make one). Neither gives a program anything it may use, only the kernel's place. | a map for coming and going that has only a few instructions of the kernel; timing needs a real processor |
| The kernel's parts have 25 to 27 bits of chance in their places, fewer than a program's 33. A wrong guess from inside the kernel stops the machine, so nobody guesses twice. | nothing planned |
| QEMU loads the kernel at a fixed place in memory. After the first moments nothing maps that place, but a device that moves memory by itself would find the kernel there. | IOMMU (driver model RFC) |
| Clearing what the processor has learned about branches is never exercised: the emulated processor does not offer it. Other shared parts, such as caches, are not cleared. | a real processor (RB-7) |
| The code that enters and leaves programs is hand-written machine code that only its author has read. | an independent review |
| A device that moves memory by itself does not go through a program's map. | IOMMU (driver model RFC) |
| A plan knows one device, the motors' registers. In the robot image even these are simulated: the driver moves the arm by a kernel request that needs its capability, and no real device's page has been mapped. The screen and the network have none yet, and an image that asks for one is refused. | driver model RFC; RB-7 |
| Neither the kernel nor a program can use Seachest, the cryptographic library, yet. The compiler refuses one that does, so nothing weaker takes its place unnoticed. | Seachest in an image that is moved |
| A plan is not yet signed, and is compiled in. The role a program's code really deserves is taken on trust. | signed images (kernel core and update RFCs) |
| `may_use` could itself be written wrongly. It is short, a test repeats it independently, and the theorems of §6.1 say what it means for the motors, the reset and the registers. For the other services nothing but reading it does. | reading it; a theorem for each service that matters |
| The gate's joint limits come from the robot's maker. Impossible ones are refused, but merely dangerous ones are not. | a signed robot description, checked against the robot library |
| Whether a robot balances is stated, not discovered. If that is stated wrongly, the robot falls when it stops. | the same description |
| Sensors can be wrong. The gate notices silence and impossible readings, not a plausible lie. | independent sensors |
| A started system cannot restart a failed program. Allowing that must not reopen step 4. | a supervisor with fixed powers |
| Programs that may talk can still be fooled by what they are told, for example an AI agent given a hostile instruction. It can then do only what its role allows. | labels on data (classification RFC) |

## 7. The robot library

The robot library ([Keel](../KEEL.md)) owns movements, planning, balance, a robot's shape and the
values of its limits. The operating system owns the gate, timing and stop. The two agreed on 25
December that the library will run this same gate in its simulation, so a movement refused by a real
robot is refused in rehearsal too.

## 8. Evidence

| Claim | Evidence | Not shown |
|---|---|---|
| Admitted threads meet their bound | 300 random systems: every job within the bound it was admitted with (`kernel/helm/sched_tests.cap`) | a proof; the cost of a context switch inside a domain |
| A domain's timing does not depend on another | the same trace with a quiet and a greedy neighbour | caches, buses and other hardware sharing |
| The gate's rules hold | a case that breaks each rule, and 60 random runs of 1,500 requests, some hostile, half of them with a stop controller (`kernel/robot/motion_gate_tests.cap`) | a proof of the rules for a robot that is running |
| A stopped robot has no power, or is halted or lowered gently for at most ten seconds | proved for every gate and any requests, read from its source (`lib/hol/motion_gate.cap`, §6.1) | the reading of the source, which is tested; how often the gate is asked; the compiled code |
| Authority only moves as the kernel's rules say | long random runs compared with an independent model after every request (`kernel/helm/objects_tests.cap`) | a proof; address spaces, mappings and faults |
| An insecure plan does not start | all 77 forbidden pairs of role and service refused, each missing safety part refused, and 40 runs in which every program sends random requests and none reaches beyond its role (`kernel/helm/plan_tests.cap`) | PC-5 and PC-6 |
| Authority never grows | proved for every kernel operation, read from its source (`lib/hol/authority.cap`, `lib/hol/authority_kernel.cap`, §6.1) | the reading of the source and the starting state, which are tested; the compiled code |
| Page tables keep programs apart, with DEP and ASLR | 4,644 attempts on QEMU's x86-64 processor and 5,328 on its ARM processors, in 3 random layouts each, all ending as worked out from the list of parts alone (`tests/helm/space.py`); a change to any one bit of a table is noticed (`kernel/helm/space_tests.cap`) | a proof; a real processor and its leaks |
| A hostile program is kept in | 56 programs in machine code, each trying one thing it may not do, beside an honest one that always finishes (`tests/helm/isolation.py`) | a proof; attacks not thought of; a real processor and its leaks; ARM |
| The kernel is somewhere else at each start | six starts read from the emulated processor: every part moves by itself, nothing else is mapped, no page is both written and run (`tests/helm/kernel_places.py`); ten faults planted in the code that moves it were all noticed | a proof; a real processor |
| They work together | `kernel/robot_image.cap` boots in QEMU from a checked plan, after refusing one that links the network to the motors. Its eight programs run in memory of their own at random places, and talk only by kernel messages. The controller keeps its 1 ms cycle while a planner is cut off 1,000 times and a network program tries every capability it has and is refused 2,000 times. When the controller crashes, the arm begins to stop about 8 ms later, is lowered to rest and loses power (`tests/helm/robot.py`) | a real processor, a real motor |

## 9. Finishing the microkernel, and what follows

In order:

| ID | Work | Needs |
|---|---|---|
| RB-1 | Kernel objects as tested Capstan code: capability tables, typed memory, messages and replies, revocation (KC-1). **Written and tested.** Address spaces, mappings and faults are the kernel's alone (§6.2), not objects that a program can hold | nothing |
| RB-2 | Gate H1: a timer interrupt and a separate address space for each program. **Done on x86-64, in QEMU** (§6.2) | |
| RB-3 | The schedule driven by the real timer, with measured switch costs and worst delays. **The timer drives it**, and the costs are measured on an emulated processor only (§4) | a real processor |
| RB-4 | Bounded or no garbage collection in threads with deadlines | RB-2 |
| RB-5 | The programs of the robot image isolated, with the gate reached only by message. **Done on x86-64, in QEMU** (§8) | |
| RB-6 | Helm on 64-bit ARM (RB-D7). **The memory maps are written and tested** (§6.2); the rest is planned in §9.1 | RB-2; ARM64 in the native backend |
| RB-7 | A motor bus driver (CAN first, then EtherCAT) and a real joint on a bench | RB-5, RB-6 |
| RB-8 | Proofs: admitted threads meet deadlines; PC-5 and PC-6; the gate's rules beyond PC-4, such as each lease's limits while the robot runs. **PC-1 to PC-4 are done for the source** (§6.1) | the HOL model of KC-2 for messages and memory; RB-2 for PC-5 and PC-6 |
| RB-9 | Load the kernel at a random address, with no way to turn that off. **Done on x86-64, in QEMU** (§6.2) | |

**Two choices in RB-1 differ from the [kernel core RFC](RFC-schooner-kernel-core.md)** and need its
owner's agreement. KC-D3 has a resumable walk that withdraws a capability's descendants. Here a
capability works only while all its ancestors do (at most 16), so withdrawing them needs no walk, and
deleting a capability also withdraws what was derived from it. And there is no separate reply object:
the thread that takes a call owes one answer, and cannot take another call until it has given it.

Robots rely on a large body of existing Linux software, mostly around ROS 2. How much of it to
support, and whether to run it in a sandbox (SF1), is left open.

### 9.1 64-bit ARM

Most robots have an ARM processor, so this is the one that matters most here (RB-D7). It is developed on
QEMU's `virt` board, which costs nothing. A real board comes later.

The kernel objects, the schedule, the start plan and the motion gate are ordinary Capstan code and do not
depend on the processor. These parts do:

| Part | On ARM | Waits for |
|---|---|---|
| Memory maps | **written and tested** (`kernel/helm/space.cap`) | |
| Code generation | 64-bit ARM instructions from `compiler/native.cap`, with the same checks as on x86-64: overflow, bounds and stack use | RB-2. Files are agreed with the work on concurrency: the backend refuses programs with actors until ARM's memory order is settled |
| Starting | firmware or QEMU enters the kernel with the tables off. It checks the processor, drops to the kernel's level (EL1) if it was entered above it, builds its own map with no page both writable and executable (`SCTLR_EL1.WXN` too), makes the settings of §6.2 and only then turns the tables on. A missing feature stops the start | code generation |
| Random numbers | the processor's instruction if it has one, otherwise the board's generator or its firmware. Without one it refuses to start | starting |
| Entering and leaving programs | one table of entry points for calls, faults and interrupts; a change of map is a change of `TTBR0_EL1`, with a number for each map so that old entries need not be thrown away | starting |
| Timer and interrupts | the processor's own timer and the interrupt controller (GIC), which drive the schedule of §4 | entering and leaving programs |
| Switching off | through the firmware's standard call (PSCI) | starting |

Memory order is the main thing that ARM makes harder: it lets one core see another's writes in a
different order. Helm starts on one core, and code for more waits for the language's rules on concurrency.

## 10. Decisions (David, 25 and 26 December 2026)

| ID | Decision |
|---|---|
| RB-D1 | One Helm kernel with three editions (devices, television, robot), each a signed configuration and none a fork. **David confirmed one microkernel for televisions, robots and other devices on 25 December 2026.** |
| RB-D2 | Only the motion gate can reach a motor. Planning, AI and network programs never can. **Approved by David on 25 December 2026.** |
| RB-D3 | Any program may be given the right to stop the robot; only a person may start it again. **The restart rule was approved by David on 25 December 2026**, as the rule to start with. |
| RB-D4 | A robot that must balance may hold or lower itself with a small stop controller inside the safety domain before power goes, for at most ten seconds. Without one, such a robot falls when it stops, so a plan for a robot that balances is refused without it. **Approved by David on 25 December 2026, with ten seconds as the limit.** |
| RB-D5 | No version of Schooner can be put into an insecure configuration, and proofs of that are to be worked out (§6). **Stated by David on 25 December 2026.** |
| RB-D6 | ASLR and DEP cannot be turned off. **Stated by David on 25 December 2026.** |
| RB-D7 | Robots come first on ARM, because most robots have it. **Stated by David on 26 December 2026.** That this means 64-bit ARM, tested on an emulated board until there is money for real ones, is our reading of it. |

[menlo]: https://developer.arm.com/community/arm-community-blogs/b/internet-of-things-blog/posts/rethinking-humanoid-control-how-menlo-research-built-asimov-s-real-time-motion-stack-on-arm
[redhat]: https://www.redhat.com/en/blog/research-lab-factory-floor-why-humanoid-robots-need-enterprise-grade-foundation
[unipwn]: https://spectrum.ieee.org/unitree-robot-exploit
[cve]: https://nvd.nist.gov/vuln/detail/CVE-2025-35027
[gap]: https://arxiv.org/pdf/2608.02809
[pilz]: https://www.pilz.com/en-PL/support/law-standards-norms/manufacturer-machine-operators/machinery-regulation
[ansi]: https://blog.ansi.org/ansi/iso-10218-1-2025-robots-and-robotic-devices-safety/
[iso]: https://www.iso.org/standard/91469.html
