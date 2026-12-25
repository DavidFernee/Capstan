# RFC: Schooner for Robots, and Schooner's Editions

**Status:** draft for David's review; of the decisions in §9, he has approved the restart rule in RB-D3. The processor schedule (§4) and the motion gate (§5) are written
and tested, and run in kernel mode in QEMU on a simulated clock and arm (§7). Nothing here is proved,
isolated by hardware or run on a robot.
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
holds, and otherwise stops the robot.

## 2. One kernel, three editions

An edition is a signed configuration: which services are present, the domain schedule, and the budgets.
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

`kernel/helm/sched.cap` implements KC-D4 as decisions, without the hardware that will act on them.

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

**Memory.** A thread with a deadline must not wait for Capstan's garbage collector. `sched_pick` and
`sched_charge` create no objects. The motion gate still does, for its answers, so it is not yet fit for
a hard deadline. That needs either answers without objects or a bound on collection (§8, RB-4).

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

**Separate rights.** Commanding, granting, sensing, stopping and resetting are separate rights on the
gate's endpoint. The reset belongs only to a control a person touches. The network domain holds none
of them except, where wanted, stop. The Unitree attack in §3 would then reach a domain with no
capability to any motor.

**What the gate cannot do.** It limits how a robot moves, not whether a movement is wise. A slow,
gentle, permitted movement can still knock over a kettle. It also depends on its sensors: it can tell
that the people sensor is silent, not that it is wrong.

## 6. The robot library

The robot library ([Keel](../KEEL.md)) owns movements, planning, balance, a robot's shape and the
values of its limits. The operating system owns the gate, timing and stop. The two agreed on 25
December that the library will run this same gate in its simulation, so a movement refused by a real
robot is refused in rehearsal too.

## 7. Evidence

| Claim | Evidence | Not shown |
|---|---|---|
| Admitted threads meet their bound | 300 random systems: every job within the bound it was admitted with (`kernel/helm/sched_tests.cap`) | a proof; the cost of a context switch inside a domain |
| A domain's timing does not depend on another | the same trace with a quiet and a greedy neighbour | caches, buses and other hardware sharing |
| The gate's rules hold | a case that breaks each rule, and 60 random runs of 1,500 requests, some hostile (`kernel/robot/motion_gate_tests.cap`) | a proof; unforgeable badges, which need the kernel |
| They work together in kernel mode | `kernel/robot_image.cap` boots in QEMU: the controller keeps its timing while a planner overruns and an intruder sends commands; when the controller crashes, the arm halts about 5 ms later and loses power 200 ms after that (`tests/helm/boot.sh`) | a real clock, a real motor, isolation between the four programs |

## 8. Finishing the microkernel, and what follows

The kernel boots (gate H0-C) but has no user mode, interrupts or timer. In order:

| ID | Work | Needs |
|---|---|---|
| RB-1 | Kernel objects as tested Capstan code: capability tables, typed memory, messages and replies, revocation (KC-1) | nothing |
| RB-2 | Gate H1: a timer interrupt and a separate address space for each program | changes to `compiler/native.cap`, so after merge trains 4 and 5 |
| RB-3 | The schedule driven by the real timer, with measured switch costs and worst delays | RB-2 |
| RB-4 | Bounded or no garbage collection in threads with deadlines | RB-2 |
| RB-5 | The four programs of the robot image isolated, with the gate reached only by message | RB-1, RB-2 |
| RB-6 | Helm on ARM64. Menlo's robot in §3 has an ARM processor | RB-2; ARM64 in the native backend |
| RB-7 | A motor bus driver (CAN first, then EtherCAT) and a real joint on a bench | RB-5, RB-6 |
| RB-8 | Proofs: admitted threads meet deadlines; no output breaks the gate's rules | the HOL model of KC-2 |

Robots rely on a large body of existing Linux software, mostly around ROS 2. How much of it to
support, and whether to run it in a sandbox (SF1), is left open.

## 9. Decisions for David

| ID | Proposal |
|---|---|
| RB-D1 | One Helm kernel with three editions (devices, television, robot), each a signed configuration and none a fork. |
| RB-D2 | Only the motion gate can reach a motor. Planning, AI and network programs never can. |
| RB-D3 | Any program may be given the right to stop the robot; only a person may start it again. **The restart rule was approved by David on 25 December 2026**, as the rule to start with. |
| RB-D4 | A robot that must balance may hold or lower itself with a small stop controller inside the safety domain before power goes, for at most a fixed time (10 s in the code). Without one, such a robot falls when it stops. The gate can only halt joints today. |

[menlo]: https://developer.arm.com/community/arm-community-blogs/b/internet-of-things-blog/posts/rethinking-humanoid-control-how-menlo-research-built-asimov-s-real-time-motion-stack-on-arm
[redhat]: https://www.redhat.com/en/blog/research-lab-factory-floor-why-humanoid-robots-need-enterprise-grade-foundation
[unipwn]: https://spectrum.ieee.org/unitree-robot-exploit
[cve]: https://nvd.nist.gov/vuln/detail/CVE-2025-35027
[gap]: https://arxiv.org/pdf/2608.02809
[pilz]: https://www.pilz.com/en-PL/support/law-standards-norms/manufacturer-machine-operators/machinery-regulation
[ansi]: https://blog.ansi.org/ansi/iso-10218-1-2025-robots-and-robotic-devices-safety/
[iso]: https://www.iso.org/standard/91469.html
