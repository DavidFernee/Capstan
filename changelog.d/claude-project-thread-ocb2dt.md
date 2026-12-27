- Helm: the processor schedule as tested Capstan code (`kernel/helm/sched.cap`, KC-D4): a fixed frame of
  domain slots, budgets inside each domain, and admission only of threads certain to meet their deadlines.
- Helm: kernel objects, capabilities, messages and revocation as tested Capstan code
  (`kernel/helm/objects.cap`, KC-1), without address spaces, mappings or faults.
- Schooner: a system starts only from a checked plan (`kernel/helm/plan.cap`). A plan has no field that
  weakens security, and one that gives a program more than its role allows is refused.
- Schooner for robots: a design draft (`docs/schooner/RFC-schooner-robot.md`), the motion gate that
  guards the motors and lowers a balancing robot when it stops (`kernel/robot/motion_gate.cap`), and an
  image that runs it all in QEMU with a simulated arm.
- Schooner: programs run in user mode, each in memory of its own at random addresses, for its own time,
  and are stopped by a timer (tested on emulated processors). `capstanc native --program` builds
  one. `tests/helm/isolation.py` runs 56 hostile programs against it, and 58 on 64-bit ARM.
- Schooner on 64-bit ARM: `capstanc native --kernel --arm64` and `--program --arm64` build the kernel and its programs
  for QEMU's `virt` board, with every check, random place and wall that x86-64 has. The robot image runs there too.
- HOL: `lib/hol/authority.cap` and `lib/hol/authority_kernel.cap` prove that a Schooner system started
  within its programs' roles stays within them, so only the motion gate can ever reach the motors. The
  proof is about the kernel's operations as `tools/hol_kernel_ops.py` reads them from
  `kernel/helm/objects.cap`; tests check that reading against the running kernel.
- Schooner: before a system runs, `starts_safely` checks what came up against the kernel's own records.
  `lib/hol/plan_start.cap` proves, for every plan, that it is either refused or starts within its roles
  and stays there, and that a robot starts with its safety parts connected.
- Helm: page tables that give each program its own memory (`kernel/helm/space.cap`,
  `kernel/helm/system_space.cap`), with DEP and ASLR that nothing can turn off, and the motors' registers
  only for the program that holds them. They are written for x86-64 and 64-bit ARM and tested on QEMU's
  processors of both kinds, and Schooner uses them on both.
- HOL: `lib/hol/motion_gate.cap` proves that a stopped robot has no power, or is halted or lowered within
  the limits for a person near for at most ten seconds, and that only a reset starts it again. The proof is
  about the motion gate as `tools/hol_gate_ops.py` reads it from its source; a test checks that reading
  against running gates.
- Helm: the kernel puts each part of itself at a random address at every start, and refuses a processor
  that has no random numbers. Its map then holds nothing but those parts, so a stack that overflows, or an
  address that is wrong, meets unmapped memory. A kernel that uses Seachest is refused for now.
- HOL: `lib/hol/space.cap` proves that memory maps which pass the kernel's check keep programs apart: no
  shared page, nothing that can be written can be run, and no table in reach. The proof is about the check as
  `tools/hol_space_check.py` reads it from its source; a test holds that reading against real maps.
- HOL: `lib/hol/home.cap` proves the same of the kernel's own memory map: nothing that the kernel can write can be
  run, no program can use its memory, and its tables are out of its own reach. The kernel now reads that map back
  before it starts a program (`kernel/helm/home.cap`) and starts none if an entry is wrong.
- Schooner for Robots: Mine Clearance, a module for a simulated robot that finds things in the ground, touches them
  with no more than 3.5 N, backs away and leaves them to people (`kernel/robot/mine_clearance.cap`,
  `docs/schooner/RFC-mine-clearance.md`). Its rules have no settings. Simulation only.
- HOL: `lib/hol/mine_clearance.cap` proves that Mine Clearance keeps the ground round a find closed: once the robot has
  backed away, it accepts no order that would bring it back until a person says that the find is dealt with. The proof
  is about the module as `tools/hol_clearance_ops.py` reads it from its source; a test checks that reading.
- Schooner refuses an x86-64 processor that cannot clear its branch predictor between programs, and tells programs the
  time only in steps of one round of the schedule, so that they cannot time the kernel or each other.
- Schooner kernel core RFC, amended by David's decision: withdrawing or deleting a capability at once stops everything
  derived from it, and a service answers one call before it takes the next.
- Schooner: the kernel takes no memory of its own while programs run, so it never stops to tidy it. It used to stop for
  28 ms after some seconds. A program for Schooner now tidies its memory often and briefly.
- Schooner for robots: a stop controller that was held up for a few milliseconds now goes on lowering the robot. Before, the
  arm could hang above its rest until its power went (`kernel/robot/lowering.cap`).
- Schooner: a design draft for the first storage (`docs/schooner/RFC-schooner-storage.md`): one encrypted area for a
  program that saves, which survives a restart and a power cut.
- Schooner: storage areas for one saved thing for each program, on a simulated flash chip (`kernel/storage/areas.cap`). A save
  survives a power cut at any step, or did not happen.
- HOL: `lib/hol/storage.cap` proves that no two areas of Schooner's storage ever meet, whatever a program asks for. The proof is
  about where `tools/hol_storage_check.py` reads from the source that an area lies.
- Schooner: a program can use Seachest. Its test of the program that it is in now works wherever the kernel puts that; a changed
  program still stops. The kernel cannot use Seachest.
- HOL: `lib/hol/power_cut.cap` proves that a power cut never spoils a save in Schooner's storage, whatever step it comes at.
- Schooner: storage that survives a restart. A plan says which programs may save, and how much; only the storage program has the flash
  chip (`kernel/storage_program.cap`, `kernel/storage_flash.cap`), and nothing is kept unsealed. Tested on both of QEMU's boards with the
  power cut in the middle of saves (`tests/helm/storage.py`).
- Schooner: the rules for windows that several programs show on one desktop. A plan says how large each app's window is; the app
  writes it, the desktop reads it, nobody runs it, and two apps share nothing. `lib/hol/space.cap` and `lib/hol/plan_start.cap` prove
  this of the source. No image shows such a window yet.
- Schooner: the app whose window is in front can have more time (`front_time` in a plan). Only the desktop chooses which app that is,
  and only once for each press by the person. Tested on both of QEMU's boards (`tests/helm/front.py`).
- HOL: `lib/hol/front_time.cap` proves that every program keeps its own time, whoever is in front. The proof is about the
  scheduler's source, which `tools/hol_sched_check.py` compares with the text that it is about.
- Schooner: more than one processor core, with a whole kernel on each (`docs/schooner/RFC-schooner-cores.md`). Two cores work at the same
  time on QEMU's ARM board, each with its own kernel, memory and programs (`tests/helm/cores.py`). A plan names the core of
  each program, and one can ask a service on another core (`kernel/helm/boxes.cap`, `tests/helm/across.py`). A robot's moving programs share
  their core with nothing else. Kernels that start different plans start nothing.
- `capstanc native --kernel --arm64 --core=K/N/GIB` makes the kernel for one core of several; `scripts/join-cores.py` joins them into one file.
- HOL: `lib/hol/home.cap` proves that every page in a kernel's own map is a device's, lies in its core's part of memory, or is one of
  the boxes in which a core tells the others something, and that each of those has one core that writes it.
- Schooner: a plan names each site that a program may reach, by its whole name, and one program alone has the network card
  (`docs/schooner/RFC-schooner-network-plan.md`). Real frames go out and come back on QEMU's ARM board (`tests/helm/network.py`), with a card that
  cannot reach memory by itself; every other device on the bus is off. There are no network protocols yet.
- Schooner: when a program stops, the doors that it served close, and every program that waits for it, on any core, is told. Before, they
  waited for ever (`tests/helm/gone.py`).
- Schooner: a plan can give a program spares, set up and checked before the clock starts. When the program is stopped for doing what it may
  not, the next one goes on in its place, with fresh memory at new places and no other rights. Nothing that moves a robot has any (`tests/helm/again.py`).
- Schooner: a plan with sites also says where the machine is on its network: its address, its router's card and the directory that is asked
  for names. Only the network program is told, and nothing on the network changes it.
- Schooner: roles for a browser's two windows (`docs/schooner/RFC-schooner-network-plan.md` §2.2). `Browser` reaches the plan's list, whose entries
  may cover the names below them. `Visitor` reaches one site, which the person approves, and is started afresh for each: wiped memory, new places, the
  same check of every map as at the start (`tests/helm/visit.py`). That only the approver can approve is proved for the plan's source. No browser runs in them yet.
- HOL: `lib/hol/across.cap` proves that a question between Schooner's processor cores reaches its service once and whole, and so does its answer (CR-3). Writing
  it found that with three or more cores a core that was not asked could read a question while the next one was being written; that is mended.
- Schooner: a plan may name all of `gov` or `int` for the browser, whose registries hand out names to their own kind only. A program that starts afresh is wiped
  and filled in its own time, so the others stand still for 11 ms and not 61.
- Schooner: what only the person may allow is asked by a program of its own, the approver, on a screen of its own (`docs/schooner/RFC-schooner-robot.md` §9.5).
  The kernel decides whose screen shows and who is told what is pressed, so a desktop that somebody has taken over can approve nothing. A press counts
  only once the approver's picture has been seen for a second. No board shows the second screen yet.
- Schooner: sound (`docs/schooner/RFC-schooner-sound.md`). Programs that a plan links to `Play` give sound to one program, which mixes it. The chip is told
  once, before any program starts, which pages to play, and nothing in the running system can reach it. On QEMU's ARM board every moment comes out as it was
  given (`tests/helm/sound.py`). Nothing records.
- HOL: `lib/hol/plan_start.cap` proves that only Schooner's network program can ask the network card's program, which itself can only
  answer. The proof is about the plan's source.
- Schooner: a window has its pages. An app draws in them, the desktop reads them with one instruction, and the processor stops everyone else
  (`docs/schooner/RFC-schooner-windows.md` §6, `tests/helm/windows.py`).
- Schooner: an app with a window may run on another processor core than the desktop, so that the desktop can have a core of its own
  (`docs/schooner/RFC-schooner-windows.md` §5.1, `tests/helm/windows_cores.py`). Works on QEMU's ARM board.
- HOL: `lib/hol/cores.cap` proves that the programs of two of Schooner's processor cores share no memory but a window, or a device that both plans
  name, and that the one that looks at a window from another core can neither write nor run it.
- Schooner: every call to a service has a time limit, which no plan and no program can change or leave out. Whoever waits longer is told that no answer
  comes, on any core, and a late answer reaches nobody (`docs/schooner/RFC-schooner-robot.md` §9.6, `tests/helm/late.py`).
- `tests/helm/kernel_ops.py` also covers closing a door, ending a program and starting one afresh: its random requests had never made those.
- `capstanc native` refuses actors with `--program` and `--arm64`, as it already did with `--kernel`.
