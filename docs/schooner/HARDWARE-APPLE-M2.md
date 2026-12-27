# Schooner directly on an Apple M2 MacBook Pro: what it takes

**Status:** a study, 27 December 2026. Nothing here has been tried, and nothing on a Mac has been changed for it. Starting Schooner
on the hardware, or changing the Mac's disk, startup or security settings, is David's decision each time.
**The Mac:** a 13-inch MacBook Pro with an M2 and 24 GB (`Mac14,7`). The 14 and 16-inch models have other chips and screens.
**Today:** Schooner runs in a virtual machine on the M2 ([robot RFC](RFC-schooner-robot.md) §9.1, `tools/schooner_mac`).

## 1. Is it allowed, and is it safe for macOS?

Apple's design permits it. The security policy belongs to each installed system, not to the Mac, so one system can be set to
"Permissive Security", which starts a kernel that Apple has not signed, while macOS beside it stays at "Full Security"
([Apple](https://support.apple.com/guide/security/sec7d92dc49f), [Asahi Linux](https://asahilinux.org/docs/platform/security/)). A person
has to set it at the Mac, by holding the power button as it starts and giving an administrator's password. No program can do it.

What would change on the Mac, all of it outside macOS's own part of the disk:

- macOS's part is made smaller, and a small second system of about 2.5 GB is added whose only work is to start ours. Asahi's
  layout has about 0.5 GB beside it, and then whatever Schooner's storage needs
  ([layout](https://asahilinux.org/docs/platform/open-os-interop/)).
- That second system is set to Permissive Security.

The risks: a mistake while the disk is divided can lose what is on it, so a full backup comes first. A Mac that no longer starts
can be brought back from another computer over a cable. And a fault in our kernel could write to macOS's part of the disk once we
have a disk driver, so the driver must refuse every block outside Schooner's part.

## 2. What the hardware has that the virtual machine does not

Nobody but Apple has the documents. What is known comes from the Asahi Linux project, which found it out by experiment. Its
code is the reference, and we may read it and must respect its licences (Linux is GPL; the starter m1n1 is
[MIT with parts under others](https://github.com/AsahiLinux/m1n1)).

| Part | On the M2 | What Schooner has now | Work |
|---|---|---|---|
| Start | Apple's iBoot starts our first program. m1n1 can do that part, and passes on a kernel in Linux's format | starts as QEMU and our machine start it | small with m1n1; its C and Rust then join what has to be trusted |
| Processor level | the kernel is entered at EL2, and [the M1 cannot leave the variant of it called VHE](https://lists.infradead.org/pipermail/linux-arm-kernel/2021-March/648756.html); we expect the same of the M2 | refuses to start above EL1 | small, but the start is part of what the proofs assume |
| Random numbers | the security chip gives them, and iBoot passes on a seed; [m1n1 hands on either](https://github.com/AsahiLinux/m1n1/blob/main/src/kboot.c) | an instruction that the M2 lacks, or a firmware call that is not there | small: a third source, with the same checks |
| Interrupts | Apple's own controller (AIC 2), with the timers on a separate line (FIQ) | GIC version 2 | medium |
| Text for finding faults | a serial line over the USB-C socket, which needs a second computer or a special cable | a serial port | small, but the second computer is needed |
| Devices reaching memory | each device sits behind a DART, which decides what memory it can reach, in [pages of 16 KiB](https://lwn.net/Articles/861126/) | no device reaches memory | medium, and it comes before any device: a device without limits could write over the kernel |
| Screen | iBoot leaves the screen on, as plain memory, which is enough to draw on. Brightness, a second screen and smooth changes need Apple's display processor | the same shape: `schooner_show` | small for the first picture, large for the rest |
| Keyboard and trackpad | behind a processor of their own with its own firmware, on the M2 laptops | events from our machine | large |
| Disk | Apple's own form of NVMe, with a processor of its own | the storage of [the storage RFC](RFC-schooner-storage.md) | large |
| Power, battery, sleep | the SMC and other processors | none | medium. Without it the Mac runs warm and its battery empties faster |
| USB, Wi-Fi, sound, graphics | each has a driver of its own, and most need Apple's or Broadcom's firmware | none | very large, graphics most of all |

Asahi's [list for the M2](https://asahilinux.org/docs/platform/feature-support/m2/) shows how much this is: after more than four years,
the main screen, keyboard, trackpad, speakers and graphics are still in Asahi's own Linux and not in the standard one.

## 3. What it does to our guarantees

- **Better:** no macOS underneath. The processor is not taken away, so timing can be held and measured on this chip.
- **Worse:** Permissive Security means that Apple's chain no longer vouches for our kernel. Whoever holds the Mac and an administrator's
  password can put another kernel there. Our own signature check has to take over from there
  ([boot and supply RFC](RFC-schooner-boot-supply.md)).
- **Unchanged:** a dozen Apple processors with closed firmware run beside ours. The DARTs keep them out of our memory. We cannot check what they do.

## 4. Order, if David wants it

| Step | What | Changes on the Mac |
|---|---|---|
| HW-0 | EL2 start, a third source of random numbers, and drivers for AIC 2 and the DART, tested without hardware as far as an emulator can | none |
| HW-1 | A kernel sent over a USB cable from a second computer, which starts, writes to the screen and the serial line, and passes the hostile programs. It is not written to the disk | the second system, Permissive |
| HW-2 | The desktop on the built-in screen, with keyboard and trackpad | none more |
| HW-3 | Storage in Schooner's own part of the disk | that part |
| HW-4 | Battery, sleep, USB, network, sound | none more |

**Proposed:** not yet. The virtual machine gives a desktop, storage, several programs and more cores with no risk to the Mac, and
all of that work is needed on the hardware as well. HW-0 can be done at any time. HW-1 is worth asking for once Schooner has storage
and more cores, and it would be best on a Mac that holds nothing precious.

## 5. Not known yet

- Whether the M2 has everything that the kernel asks of a processor when it starts (PAN, CSV2, CSV3) outside a virtual machine.
- How large this is in practice. Asahi's years are the only measure, and it does far more than we need.
