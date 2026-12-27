# RFC: the network in the start plan

**Status:** 27 December 2026. Built for QEMU's ARM board: the plan's rules, the card's program and the way to it. The rules in §3
marked "proved" are proved for the source. The network program itself, with its protocols, comes next (§6).
**Builds on:** the [networking RFC](RFC-schooner-networking.md) (NW-D1 port 443 only, NW-D2 IPv6 only, §7 egress), the
[driver model RFC](RFC-schooner-driver-model.md) and the [robot RFC](RFC-schooner-robot.md) (the start plan; network programs never reach the motors).

## 1. Who does what

| Program | Role | It has | It can never |
|---|---|---|---|
| The card's program | `NetworkCard`, one of them | the card's registers | call any other program, or reach a program's memory |
| The network program | `Network`, one of them | the list of sites; the right to ask the card's program | touch the card |
| Any other | | the right to ask the network program, if the plan says so | see a frame, or reach a site that its plan does not name |

A fault in the card's program can lose, change or invent frames, as anyone on the wire can. So nothing is trusted because
it came from the card: the network program authenticates and encrypts everything (networking RFC §3 and §5).

## 2. A site is written in the plan

`Plan.sites` holds pairs of a program and a name, such as `weather.example`. A name is a whole one, in lower case, as it goes on
the wire. There is no word for "any site", for an address or for a port. An entry can cover the names below it as well, so that `gov.au` stands for
every name that ends in `.gov.au` (`below`): for the browser's role only, by David's decision of 28 December. A plan is refused if

- a program is linked to the network and has no site, or has a site and is not linked to it;
- a site is given twice, or its name is not a name, or `below` is said for any program but a `Browser`;
- there is a card and no network program that is linked to it.

The kernel tells the list to the network program alone, one site at a time (`ASK_SITE`), each with the badge that the kernel itself
puts on that program's requests. A program cannot choose its badge, so it cannot ask in another's name.

### 2.1 Where the machine is

`Plan.network` says where the machine is on its network (`PlanNetwork` in `kernel/helm/plan.cap`): its own IPv6 address, the router's card, and
the name and the address of the directory that is asked where a site is. The network program alone can ask the kernel for it
(`place_of_plan` in `kernel/helm/wire.cap`), and nothing that comes over the wire changes it.

A plan with sites and no such place is refused, and so is one with a place and no sites. The machine's address must be that of a single
machine, on the internet (`2000::/3`) or on a network of one's own (`fd00::/8`). The directory's must be another one on the internet, because the
network program reaches nothing else; the router's card that of one card; and the
directory's name a whole name, as a site's. The date is not here: the last section says why it is still open.

### 2.2 The browser's two windows

People open sites that nobody listed. David decided on 28 December 2026: **one site per approval**. So there are two programs:

| Role | Its sites | It keeps |
|---|---|---|
| `Browser` | the plan's list, whose entries may cover the names below them; 256 entries at most in a plan | what an app keeps |
| `Visitor`, one of them | none in the plan. The person approves one site, for one start of the program | nothing: it is started afresh for each approval, with wiped memory at new places ([robot RFC](RFC-schooner-robot.md) §9.4) |

The approval goes to the network program by a door of its own, `Approve`, which only the approver can use: a small program that asks the person on a
screen of its own ([robot RFC](RFC-schooner-robot.md) §9.5). The desktop can only ask it to (door `Consent`). An approval names the site and the start that it is for.
The network program knows the visitor's badge from the kernel (`place_of_plan`), and the start from what the kernel puts beside
the badge, so a grant for one start is worth nothing to another. Holding to that is the network program's duty, as holding to the list is.

A plan is refused if it has two visitors, or a visitor with a site, a spare, or no link to the network; if a visitor is there and no approver is
linked to `Approve`, or the other way round; if the desktop cannot ask the approver; and if the visitor and the network program are on different cores.

## 3. The rules, and how far each is shown

| | Rule | Shown by |
|---|---|---|
| NP-1 | Only the network program can send to the card's program. | proved (`wire` in `lib/hol/plan_start.cap`) |
| NP-2 | The card's program holds nothing but the receiving end of its door. | proved (`card`, the same file) |
| NP-3 | A plan's sites and links agree, as in §2. | tests of the plan, and the theory's plan check against the source |
| NP-4 | Only the card's program can touch the card. | tested; the same page tables as in the proof of `lib/hol/space.cap`, but the card's page is not in that proof |
| NP-5 | Only IPv6 frames pass, both ways, and out only under the card's own address. | tested. The card's program enforces it |
| NP-6 | Nothing on the bus but the card is on, and the card cannot reach memory by itself. | tested; see §4 |
| NP-7 | Only the approver can approve a site. | proved (`approve`, the same file) |
| NP-8 | A visitor has no site in the plan, and starts afresh in wiped memory at new places. | tested (`kernel/helm/plan_tests.cap`, `tests/helm/visit.py`); that its new map shares no memory is proved (`lib/hol/space.cap`) |

`tests/helm/network.py` is the other end of the wire. It exchanges 72 real frames of 60 to 1,514 bytes with the board and sends others
that may not pass; it reads the bus's settings while the board runs, after it turned another device on before the kernel started; and it
runs a program without a network, which reaches nothing and is stopped when it reads the card.

## 4. Why this card

Most network cards, QEMU's virtual one included, read and write the computer's memory by themselves. Whoever steers such a card can have
it write anywhere, page tables or not, unless the board has a unit that limits it (an IOMMU), which Schooner does not work yet.
Schooner's proofs that programs share no memory would then say nothing.

So this first card is of the NE2000 kind (`ne2k_pci`). It has 48 KiB of its own, and every byte goes through one register. It is slow, and
that is its only fault here. Before any program starts, the kernel turns off every device on the bus and then lets this one answer on its
ports, and nothing more: the bit that would let it reach memory stays off. A faster card needs the IOMMU first. The plan has no way
to ask for a card without one.

## 5. Where a vulnerability can still be expressed

- The kernel's code that sets up the bus, and the instructions that reach the card's registers, are written by hand in
  `compiler/native_schooner_arm.cap` and `compiler/native_schooner.cap`. They are tested, not proved. They look at the first of the
  board's buses only, and not behind bridges: QEMU's board has none.
- NP-5 is a rule of the card's program, not of the kernel. If that program were taken over, frames of other kinds could pass.
- That the network program keeps each program to its sites will be that program's own duty. The kernel only makes sure that it knows whose request it has.
- The two programs share the clock and the processor. The network program gets the fine clock, which Seachest needs to draw chance
  from; so it could measure others through what they share in the processor. It runs in a slot of its own.
- Frames that come are fetched when the network program asks. If it does not ask, the card's memory fills up and frames are lost.

- **Whoever takes the approver over could approve a site that nobody approved.** The kernel knows that the person saw its screen and pressed something, not what for.
  It is small and hears from the desktop alone. The message on `Approve` leaves room for a signed statement from what the person signs in with (#1448, §9a),
  which the network program can then check for itself.
- An entry with `below` trusts whoever hands out the names below it. One such as `com.au` would let in anybody who buys a name there, and the plan does not
  know which names are sold like that. A name of one part, such as `com`, is refused, but for `gov` and `int`:
  their registries give names only to governments of the United States and to bodies that treaties have founded. That is why only the browser can have such an entry.

## 6. What is not there yet

- **The network program.** Its protocols are pull request #1465. The one in `kernel/network_test_stack.cap` only tests the way to the card.
- **The date.** Certificates need it, and Schooner has none. A date taken from the network without proof would let old certificates pass.
- **A PC.** The card's ports are reached by special instructions there. A plan with a card is refused on a PC.
- **The browser itself.** Its two roles are there (§2.2), and no browser runs in them yet. Neither has a window until windows get their pages (WN, W-2).
