# RFC: Mine Clearance, a Module for Schooner for Robots

**Status:** draft. Written and tested in simulation only, on emulated x86-64 and 64-bit ARM processors. It has
never run on a robot, and it makes no real ground safe.
**Date:** 2026-12-27
**Builds on:** [Schooner for Robots](RFC-schooner-robot.md) (the motion gate, §5; no insecure configuration, §6)

Schooner is the experimental Capstan operating system whose design goal is to prove, via HOL, that it can never
enter an insecure configuration. Schooner for Robots is its edition for robots. What is proved so far, and what is
not, is in that document's §6; what it means for this module is in §4 here.

## 1. What it is

David asked on 27 December 2026:

> Let's develop a module for Robot Schooner, called Mine Clearance.

A robot searches ground, digs towards what it finds from the side, touches it gently, marks it, backs away, and
calls people. The robot library ([Keel](../KEEL.md)) has the programs that search, plan and dig. This module is
what stands between such programs and the motors, and holds them to rules that they cannot change.

**What it leaves out, on purpose.** The things in its ground are plain blocks. Nothing here says how a mine or a
fuze works, and nothing could be asked to open, move or disarm one. Every find is treated as live, and is left to
accredited people. No military source was used.

| The robot library owns | This module owns |
|---|---|
| searching, digging, planning, how the ground behaves | the rules of §2, and their numbers |
| sorting finds by outer shape, into invented kinds | keeping the record, and who may close it |
| working below the limits: it stops at 2 N by itself | the limit: 3.5 N |
| | timing, stopping, and who may start the robot |

## 2. The rules

Each is a constant or a line of `kernel/robot/mine_clearance.cap`. There is no setting, so there is nothing to set
wrongly: `clearance_new` takes one number, which program may ask for movement.

1. **Touch.** The robot stops when the blade presses with more than 3.5 N, or when the force sensor or the
   joints have been silent for 25 ms. A firm touch (2 N) in the ground is a find, whatever the controller says. A
   firm touch above the ground stops the robot, because it may be somebody.
2. **The ground round a find is closed.** After a touch the blade may only draw back the way it came: level for
   30 mm, then up. It may not turn so that it leans over the find. From then on nothing goes lower than 50 mm above
   the ground, there or anywhere. Once the robot has been 500 mm away, no part of it may come nearer again.
   Stopping and starting the robot changes none of this.
3. **Every find is kept.** The list only grows, and holds 64. When the controller hands a find over, the robot
   stops. It starts again only when a person has read the record and has said that the find is dealt with, and that
   can be said only while the motors have no power.
4. **Only a person starts it,** and it does not move while anybody is near. Silence from the sensor that watches
   for people counts as somebody.
5. **The tool goes slowly near the ground:** 150 mm/s, and 40 mm/s down. No deeper than 165 mm. Only the blade goes
   into the ground, and the base stands still while it is there.

AI and network programs never reach the motors, as in every plan for a robot: the start plan gives them no door to
the gate, and one that does is refused.

**Where the tool is, the module works out itself,** from what the joints report and what they are told
(`kernel/robot/clearing_arm.cap`). The controller's own account of where the blade is appears nowhere in the rules.

The controller can say one thing about the ground: that something lies there which it could not touch
(`clearance_mark`). That can only close ground, never open any.

## 3. How it fits together

```
 controller ──ask──▶ ┌──────────────────────────────┐
 sensors ───report─▶ │ mine_clearance.cap: the rules │ ──▶ motor driver ──▶ motors
 a person ──start,   │   └ motion_gate.cap: limits,  │
   read, close ────▶ │      leases, stopping         │
                     └──────────────────────────────┘
 planner, network: no way in
```

The motion gate is held inside the module, which is an opaque type: the only way to it is through the module's
functions. Which program may use which door is decided by the start plan, not by the module. The panel that a
person stands at has the reset control's role, so what a person may say, no program can say.

## 4. What is shown, and what is not

| Claim | Evidence |
|---|---|
| A stopped robot has no power, or is held gently for under ten seconds, until a person starts it | proved of the motion gate's source (PC-4). It carries over, because every order to the motors comes from that gate |
| No plan gives AI or network programs a way to the motors or to the person's panel, and memory keeps programs apart | proved of the kernel's source (PC-1 to PC-3, PC-5, PC-6) |
| The ground round a find stays closed until a person says that the find is dealt with | proved of the module's source (`lib/hol/mine_clearance.cap`, MC-1, below), for every find and any requests. That the reading of the source is right is tested: 9,022 random cases of what a request does to a find (`tests/helm/clearance_check.py`) |
| The other rules hold | **tested, not proved**: twelve tests (`kernel/robot/mine_clearance_tests.cap`), one of them a controller that asks 120,000 times for movements that would break them, judged from the joints alone |
| The tests would notice a broken rule | 42 faults planted in the module, 39 noticed. The other three each remove a check that a second one repeats |
| It works as separate programs under the kernel | `tests/helm/mine.py`, on emulated x86-64 and 64-bit ARM: seven programs take a simulated robot through one find. It meets a block with 2.2 N, is refused when it tries to dig on and when it tries to come back, hands the find over, and may return only after a person has said so. The kernel judges this from the simulated joints. With the 500 mm rule taken out, the test fails |

**What MC-1 says.** Take any find, at any time while it is not dealt with. Whatever is asked of the module after
that, in any order and as often as anybody likes, but that a person says the find is dealt with:

- once the blade has left the ground, no order is accepted that takes any part of the arm lower than 50 mm;
- once the robot has been 500 mm away, no order is accepted that puts any part of it nearer than that;
- once the find has been handed over, the robot does not start again.

It also says that no request moves a find or takes back what is noted of it, that the robot counts as away only
after an order that took it there, and that a find is dealt with only when a person says so, after reading its
record and while the motors have no power. `tools/hol_clearance_ops.py` reads every operation from the source, and
refuses a source in which an order could reach the gate without being judged.

Three limits. "Where an order puts the robot" is what the module works out from the joints; that it works this out
rightly is tested, not proved. An order is not a movement: a person can push the arm, and a real arm
follows a little late. And the proof is about the source, not the compiled code.

**Where a mistake can still do harm.** The aim is that none can.

| Gap | Closed by |
|---|---|
| The touch-force ceiling, the way out from under a find, and the slow and shallow digging are tested, not proved. | a proof like MC-1 over their arithmetic |
| Where the module thinks the arm is, is tested and not proved. | a proof of the arm's geometry, with its rounding |
| Where the base stands is simply given. A real robot has to find that out, and a robot that is wrong about it closes the wrong ground. | a positioning sensor of its own, and a rule for when it is unsure |
| The module knows of a find only what touches the blade, or what the controller marks. A search that misses something, or a controller that does not say what it heard, is not noticed. | the detector reporting to the module directly |
| A controller that never hands a find over: the robot can then be stopped and started again without anybody having read the find's record. The ground round the find stays closed all the same, since only a person can say that it is dealt with. | the module asking for the handover itself once the robot is away |
| A force sensor that is stuck at a low number looks like soft ground. | a second sensor, and a check of both before each dig |
| The joints follow their orders a little late, so the blade goes on for a moment after a touch: 0.1 mm in the simulation. A real arm has its own figure, and the thing it touches its own stiffness. | measurement on a bench |
| The arm's shape is fixed in the source, and invented. Another arm needs its own. | a signed robot description |
| "Somebody" at the panel is whoever stands there. | identity (its own RFC) |
| The gate program's image is taken on trust, as in every image today. | signed images |

## 5. What running it found

The first runs of the find lasted 20 seconds, where the robot image had always run for one. They showed that the
kernel stopped for 28 ms once, about five seconds after the start, and that orders to the motors then came 46 ms
apart. The kernel had been using up a little memory with each message, and was tidying it. Nothing could have
stopped a robot in that time.

- The kernel no longer takes any memory while programs run. Both robot images now fail if it takes a single byte.
- A program for Schooner now tidies its memory after every 8 KiB that it takes, so each time is short, and the gate's
  budget has room for it. Before, that could take the gate more than twenty cycles.
- The longest time between two orders to the motors is now 2.3 ms, in a cycle of 2 ms.

These figures count instructions on an emulated processor, not time on a real one.

**The robot library's searches, replayed.** On 28 December 2026 the robot library's thread put every order of ten whole simulated searches, 2,577,077 of them with five
finds handed over, to this module after the fact. All were accepted, after two mends on the library's side. So the rules leave room for a real search. It was a replay: the
module did not stand between that program and its motors, so what the program would do when an order is refused has not been seen.

## 6. Next

1. Run the robot library's own programs, and its simulated ground, live through this module in place of the stand-in
   controller (§5: a replay has been done).
2. Prove the rest of the rules: the way that the blade draws back from a find, and the touch-force ceiling.
3. A sensor for where the base stands.
