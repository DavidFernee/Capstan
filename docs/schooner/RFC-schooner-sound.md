# RFC: sound in Schooner

**Status:** 28 December 2026. Works on QEMU's ARM board, where every moment that two programs play at once comes out as it was given
(`tests/helm/sound.py`). Playing only: nothing records.
**Builds on:** the [driver model RFC](RFC-schooner-driver-model.md), the [robot RFC](RFC-schooner-robot.md) (the start plan; maps) and the
[network plan](RFC-schooner-network-plan.md), whose §4 says why a device that reaches memory by itself is a danger.

## 1. The danger

A sound chip fetches its sound from memory by itself. Whoever can steer it can have it read any memory, page tables or not, and most can also be told to write.
Schooner has no support yet for a unit that limits a device (an IOMMU). So the proofs that programs share no memory would mean nothing if a
program, or a fault in a driver, could tell the chip where to go.

## 2. The answer: nobody steers it

The kernel's start code tells the chip once what to do, before the kernel's own maps are on. From then on the chip reads four fixed pages over and
over, 85 milliseconds of sound, and writes into a fifth how far it has come. Then its registers are gone: they are in no program's map, and not in
the kernel's either, which the kernel checks when it starts (`lib/hol/home.cap`). Nothing in a running system can tell it to go elsewhere, to
write elsewhere, or to turn on a microphone.

| Who | Has | Can never |
|---|---|---|
| The chip | the five pages it was told of | be told of others |
| The sound program (role `Sound`, one of them) | the four pages with sound, and it is told how far the chip was when this round of the schedule began (`ASK_PLAYED`) | reach the chip's registers, or call any other program |
| Apps, the browser's windows, the desktop, planners and AI agents | the right to give it sound, if the plan links them to `Play` | hear what others play, or learn whether anybody does |
| What moves a robot, the network programs, the storage | | play |

The four pages are part of one program's map like its other memory, so the theorem that programs share no memory (`lib/hol/space.cap`) covers them.
When the sound program stops for any reason, the kernel clears them, and the chip reads silence.

## 3. How a program plays

`play` in `kernel/helm/play.cap`: 48,000 moments a second, 16 bits each for the left and the right, which is also how Halyard gives a film's sound. A program
gives up to 448 numbers in one message, ahead of time. The sound program keeps up to 100 milliseconds for each, adds
everybody's together, and stays 43 milliseconds ahead of the chip. If a sum is too loud for 16 bits, it is as loud as can be. An answer says only how much
of this program's own sound was taken.

A program is served once in each of its periods, and so is whoever it asks. So both need a period of 4.6 milliseconds or less in the plan to keep
up with a second of sound in a second. Nothing yet refuses a plan where they have longer ones: there the sound has gaps.

The clock is told as coarsely as to any program: once in a round. A finer one would help a program to time the others.

## 4. Which chip

Intel's High Definition Audio, the kind that most PCs have, because it plays 48,000 moments a second and can go round and round without being told again.
The kernel knows one (`8086:2668`, on the first bus) and how QEMU's codec is wired: its second part makes the sound, and its third is the speakers.
Real codecs are wired in many ways, so a real PC or laptop needs a table for each. A plan with a sound program on a board without this chip is refused.

## 5. Where a vulnerability can still be expressed

- **The start code is trusted.** Some 120 lines in `compiler/native_schooner_arm.cap` (`arm_sound_on`) write the five addresses. If one were wrong, the chip would
  read or write there. They are tested, not proved.
- **The chip is trusted** to go only where it was told. Its firmware, if it has any, is beyond what Schooner can check.
- The chip starts whether or not the plan has a sound program. Without one it reads silence, and no program has the pages.
- A program that plays can be heard, and what it plays can carry data to whoever listens in the room. `Play` in the plan is the permission for that.
- If the sound program is late by more than 43 milliseconds, the last 85 are heard again.

## 6. What is not there yet

- **The Mac.** Its virtual sound device is another kind, and belongs to the work on the MacBook (#1450).
- **A PC.** The chip is found through the ARM board's description of its bus.
- **Sound without messages.** An app's sound could lie in pages that it writes and the sound program reads, as is planned for windows. That
  would do away with the limit on periods (§3), and needs the rule for windows' pages to grow by a second reader.
- **How loud.** One setting for each app and one for all, which the desktop would change. **Recording**, which needs a decision by David first: who may listen, and how a person sees it.

## 7. Decisions

| | | |
|---|---|---|
| SO-1 | No program and no running kernel code can reach the sound chip's registers. | ours; it follows from SE-D3 and "vulnerabilities should be inexpressible" |
| SO-2 | Nobody can record until David decides how. | ours, for now |
| SO-3 | A robot's planner and AI may play sound; what moves it may not. | ours; can change |
