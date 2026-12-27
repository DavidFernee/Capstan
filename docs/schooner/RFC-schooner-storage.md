# RFC: Schooner's first storage

**Status: draft, 27 December 2026.** Storage works on both of QEMU's boards: a program saves, the power is cut at any moment,
and after a restart it finds its last finished save (`tests/helm/storage.py`). That no two areas ever meet, and that a power cut
never spoils a save, is proved (ST-1, ST-2 and ST-4, §6). No image but the test's uses it, because no board yet has a place to keep the key
(§5). It is the first step towards the
[files RFC](RFC-schooner-files.md), whose decisions FS-D1 to FS-D4 David approved on 7 December 2026.
Nothing here changes those. Choices made here are ours, and §9 lists them.

David, 27 December 2026, of Capstan AI, Anchor and the AI game maker: "That's all got to work on
Schooner." And of the virtual machine that trains Capstan AI: "launch the VM on startup to train it." A
program that trains for days has to find its work again after a restart. Today nothing that a program for
Schooner does survives one.

## 1. What a program gets

A program may have **one area**, of a size that the plan states. In it lies one saved thing: the last save
that was finished. A program can read it, or replace it whole. That is all.

- **There is no way to name anything else.** No request takes a file name, a path, an area's number or a
  place on the device. The storage service knows whose request it is from the badge that the kernel
  delivers, and a program cannot choose its badge.
- **A save is finished or it did not happen.** If power goes at any moment, the program finds either its
  last finished save or the one before. It never finds a mixture.
- **Nobody else reads it.** What is stored is encrypted, always. There is no setting for that, and until it
  works no image has storage (§5).

Files, directories, labels and the file picker come afterwards, on top of this, as the files RFC has them.

## 2. Who does what

| Part | Does | Cannot |
|---|---|---|
| The plan | says which programs save, and how many blocks each may use | leave a size out, or say "unlimited" |
| The kernel | gives the device's registers to the storage service alone, and each saving program a capability to the service with its own badge | none of this is new: PC-1 and PC-5 prove it for the motors' registers and doors |
| The storage service (`Role.Storage`) | turns a badge and a block number into a place on the device | reach any other device, the network or a motor |
| A saving program | asks | reach the device |

The service is one program: it drives the device and keeps the areas apart. So its few lines that turn a
badge into a place are trusted, as the motion gate's are, and are proved in the same way (§6). To put the driver in a
program of its own would not take that trust away, because whoever holds the registers can write anywhere on the device.

`may_use` allows the storage door to the planner, agents and the screen. The robot's safety programs
never have it, so that none of them can ever wait for a device.

A plan is refused if two areas have the same owner, if an owner is not a program of the plan, if a size
is less than one block, or if the areas do not fit the device. The service reads the sizes from the kernel, which has them from the
plan that passed.

## 3. Requests

A block is 512 bytes, which fits in one message with room for its number.

| Request | Answer |
|---|---|
| `look` | the size of the area, and the length and number of the last finished save |
| `read n` | block `n` of the last finished save |
| `begin` | a new save is started. The last finished one stays as it was |
| `write n` | block `n` of the new save, which must be the next in order |
| `finish` | the new save becomes the last finished one, once the device has it all |

Anything else, or out of order, or past the end, is refused with a reason and changes nothing. A program that
stops part way loses only its unfinished save.

## 4. On the device

```
head | roots of area 0 (two) | area 0, half A | area 0, half B | roots of area 1 ...
```

- **Two halves.** A new save goes to the half that the last finished one does not use. So an area of `n`
  blocks takes a little over twice that.
- **Two roots.** A root says which half, how many blocks and which number this save has. `finish` first
  makes sure that every block is on the device, and then writes the older root. The higher number that checks out is the one that
  counts. A root cut off half way does not check out, so the other one counts.
- **The first word of a root is written last.** Flash turns ones into zeros, so a first word that was cut off has a one
  too many and is not taken for a root. A check word over the rest guards against damage.
- **The head** lists who owns which area, and is kept twice, in the same way. An owner that a new plan leaves out keeps its area; nobody else
  is given it. A new owner gets space that no one had, or that a person has cleared. If the plan and the
  head disagree on a size, that area is not opened. So a changed plan cannot hand one program another's data.
- **What the device says is not trusted.** The head and the roots are read as data from outside: every number
  is checked before it is used, and a head that does not check out opens no area. It is not taken for a new device. A person has to
  say that a device may be cleared. The same goes for a new device that loses its power twice while it is first set up;
  nothing can have been saved on it by then.

Erasing is slow and works on whole sectors of flash, so each root and each half begins at a sector of its own.

## 5. Encryption

FS-D3 requires it, so an image that has storage without it is not built, not even as a trial.

- **Each save has a new key of its own**, drawn by Seachest for it alone. Its blocks are sealed with AES-256-GCM.
  Each seal also covers whose save it is, which save, and which block. So a block that was moved from another place, another save or
  another program does not open.
- **The root carries that key, sealed** with the machine's key. That seal covers the owner, the save's number and how many blocks it
  has, so a save cannot be made shorter either.
- **Replacing a save destroys its key**, so what is left on the device cannot be read.
- **Where the first key comes from.** The files RFC wants it from the device's own hardware, after a
  measured boot and sign-in. No emulated board has that. On the MacBook, macOS can keep it and hand it to the virtual
  machine when it starts. The tests use a key that is written in the test and is refused elsewhere.
  Without a key there is no storage, and a plan that asks for it does not start.

**Seachest in a program that is moved.** Seachest tests the program that it is in against a digest from when that was
built, and Schooner moves every program to a random place. So the digest is over the program as it was before: at each
place that holds an address, the test takes off again what the kernel added. The list of those places lies at the end of
the program's data, and the digest covers it too. `tests/helm/seachest.py` starts the same program at two places on both
processors, and nine copies with one word changed, which all stop. The kernel itself still cannot use Seachest, and has no need to.

**Where the random numbers come from.** Seachest takes them from how long its own work takes, and only mixes in what the
processor's generator gives. It refuses to start without a fine clock and 64 MiB of memory. A program for Schooner has no fine
clock, so that programs cannot time each other. So the storage service gets one, by its role, and no other program does. The
other way was a second source for Seachest, the processor's generator alone. That would have been less to trust in the
kernel, and more to trust in the maker of the processor.

## 6. What must be proved

In Capstan's own proof checker, from the service's source as a tool reads it, like PC-1 to PC-6:

| ID | Statement |
|---|---|
| ST-1 | Whatever is asked, every place on the device that the service reads or writes for a program is in that program's own area. |
| ST-2 | No place is in two areas, for every plan that starts. |
| ST-3 | Only the storage service holds the device's registers, and only a program that the plan names can reach the service. This follows from PC-1 once `Role.Storage` is in the role table. |
| ST-4 | Stop the writing after any number of steps, with the last one done in part. After a restart, `read` gives the last finished save or the one that was being finished, whole. |
| ST-5 | A program never reads a block that it did not write itself in the save that it is reading. |

**ST-1 and ST-2 are proved** (`lib/hol/storage.cap`), for any number of areas of any sizes and any offsets, and
hold for erasing too. `tools/hol_storage_check.py` reads from `kernel/storage/areas.cap` where an area lies. It refuses a source in which the chip
is reached for an area in any other way, an area is changed after it was made, or a request could use another area than
that of the program that asks. 39 faults planted in the source were all refused. Doing this found one weakness: the store kept
the chip's shape in a record that its caller could still change. It now keeps a copy.

**ST-4 is proved** (`lib/hol/power_cut.cap`): after any number of steps, each done or cut off, some save that was asked
for is there whole, never an older one than the last finished, and it is the one that is read after a restart. The same
tool refuses a source that writes a save in another order. The proof rests on three things about the chip: a power cut
changes only the word or the sector that was being changed; what the chip says is there to stay is; and a sector
whose erasing was cut off does not by chance begin with the mark. It needs nothing of the check word. Planning it
found a weak spot that the tests had not: a mark that had been cut off was cleared before its sector was erased, and clearing it in part
could have made it whole for a moment. Such a mark is now left alone. ST-3 and ST-5 are not proved. ST-5 is about places and order,
not about the cipher. That nothing is stored unsealed is a matter of the tool's reading: the source has one place that
writes blocks.

**ST-3** follows from what is proved already. Only a program that the plan links to the storage can send to it (PC-1 to PC-3, whose
proof was run again with the new role), and no two programs share a page (PC-5), the chip's included. That the program with the chip is
the storage program is the function `chip_for` of `kernel/helm/live.cap`: three lines, tested and not proved.

Tests, besides: power cut after every single write of a save, with the last write torn at each word; a hostile
program that sends every request with extreme numbers; a head and roots spoiled at every word; two
programs that try to find each other's data; and a restart of the whole machine in QEMU between a save and
a read, on both processors.

## 7. The device

The driver model RFC allows no device to move memory by itself without an IOMMU, and there is none yet. Most
storage works that way, virtio disks and NVMe included. So the first device is one that does not:

- **In QEMU, on both processors: a flash chip** in the processor's address space (CFI, `-drive if=pflash`). It
  is read as memory and written through its own registers, and QEMU keeps it in a file. It is small: 64 MiB a bank on the ARM board, less on the PC.
  The driver (`kernel/storage_flash.cap`) finds out which of the two it has. On a PC the chip lies right below the
  start-up code, on the ARM board in the second bank.
- **On the MacBook: a flash chip of the same kind, or larger, in the virtual machine's own board**, so that the same
  driver serves both. That part belongs to the thread that keeps the board.

This is slow. With one message for each block and one block for each round of the schedule, a program saves about half a
megabyte a second. That will do for settings, notes and small models. A large model needs shared windows (kernel core RFC, KC-D2),
so that a block does not travel in messages, and later an IOMMU and a real disk.

## 8. Order of work

1. **ST-A** Seachest in a program that is moved: its self-test over the program as it was before. **Written and tested** on both processors.
2. **ST-B** Areas, halves and roots as tested Capstan code on a simulated device that can lose power at any write (§4). **Written and
   tested**, with a power cut at each of the 876 steps of a run of four saves, four times each. ST-1, ST-2 and ST-4 are proved; ST-5 is not.
3. **ST-C** `Role.Storage`, its door and the areas in the plan, with ST-3. **Done.** A plan that gives storage wrongly is refused, and one with storage
   does not start without a key.
4. **ST-D** The flash driver, and an image that saves, restarts and reads in QEMU. **Done** on both processors, with the power cut in the middle of
   saves, another key, a changed bit and blocks that changed places.
5. **ST-E** The same on the MacBook.
6. Then the files RFC: labels first (FS-2), since every object needs them.

ST-B comes before any device, because the rule of this project is that nothing is relied on before its proof.

## 9. Choices made here

| Choice | Instead of | Why |
|---|---|---|
| One saved thing for each program, replaced whole | blocks that can be changed one by one | far less to prove, and it is what a program that saves its work needs |
| Twice the space | copying only what changed | the same |
| A key for each save | one key and a counter | a counter that is lost with the power would use a nonce twice |
| A fine clock for the storage service | the processor's generator as Seachest's only source | two sources that have nothing to do with each other |
| No storage at all until it is encrypted | plain storage for trials | FS-D3, and a trial setting is a setting that can be left on |
| An area whose owner left the plan is kept | using its space again | a mistake in a plan should not destroy data, or show it to someone else |

## 10. Where a vulnerability could still be expressed

| Gap | Closed by |
|---|---|
| Someone who has the device can put back an older copy of all of it, and Schooner cannot tell | a counter in hardware that only goes up |
| An owner is known by the name that the plan gives it, not by its code. A plan that gives an old name to another program gives it the data | signed images, with the signer as the owner |
| The storage service has a fine clock, so a fault in it could time other programs | it runs only this one source; the clock could be given only until it is ready |
| The sizes of saves, and when they were made, can be seen on the device | nothing planned |
| If the storage program stops, whoever waits for it is told so, but not whether the last thing it was asked was saved, and nothing can be saved until the machine starts again | a safe restart of one program |
| What lies in a program's message buffer from before is not wiped by the kernel. A service that answers with too many words would tell one program what another one said | the storage program wipes it itself, and a hostile program looks for it in the test; a limit in the kernel would be better |
| A program reads the words of a message as plain numbers, though another program wrote them | their type should say that they are input |
| A program can wear out a flash chip by saving without end | a budget for writing, with the memory budgets |
| Whoever runs a virtual machine can read its memory, and with it the keys | nothing: that computer is trusted |
