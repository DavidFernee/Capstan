# Schooner for the home

**Status:** a design, its rules as a library (`lib/home/house.cap`) and a mock-up of its screens
(`examples/shroud/schooner/home`), 27 December 2026. Schooner has no network, sign-in, device drivers or
model yet, so none of this runs a real house. David asked for "Schooner for home as well, for a home
operating system", with fridge monitoring and food orders, and agreed that a person approves each food order
before money is spent. Everything else here is a proposal.

It rests on [the agents RFC](RFC-schooner-agents.md) (AG-D1 to AG-D7), where the AI is called Mate, and
on the phone sign-in design for claiming devices.

## What each may do

| | The AI, by itself | The AI prepares, a person approves | A person only |
|---|---|---|---|
| Lights, blinds | Change them; at night, sleeping rooms only down | A daily routine | |
| Heating | 16 to 22 °C, in a room whose sensor is believed | | Below or above that |
| Doors | Say whether they are shut and locked | A routine that locks them | Unlock |
| Cameras | Turn one off | | Turn one on, or watch |
| Oven | Say that it is on | | Turn it off from a screen, or on at the oven |
| Food | Keep the basket | Place an order | |
| People | | | End someone's access, read the record |

Locking a door, and turning a light, a camera or the oven off, takes no finger: anyone in the house can do
it, as with a switch on the wall. By hand, heating goes from 10 to 26 °C.

## How the rules are held

- **An end for each.** The AI, a hand on a screen, a device, a shop and Schooner itself each hold a value of a
  type of its own. `MateEnd` has no function that unlocks, spends, watches or approves, so a program that
  tries doesn't compile. `tests/home/refused_*.cap` keep it so.
- **A yes is for one thing.** Schooner draws the question and gives it a number. Any change to an order, such as a
  price, changes the number, and a finger given for the old one does nothing. A finger works once.
- **Two steps.** Touching Yes does nothing until a finger is on the gold button, and a finger does nothing until Yes
  has been touched.
- **A routine is a list of fixed steps,** approved whole. Lights, blinds, heating and locking are the only steps
  there are. It runs without the AI.
- **What strangers write is `Tainted`.** The mock-up's function for asking Mate takes ordinary text, so handing it a
  note or a web page is a compile error (CWE-20). This doesn't stop a model from being misled by text it
  reads. It means that a misled model still has only a `MateEnd`.
- **A device speaks for itself.** Nonsense readings are dropped, and after 30 minutes without a sensible one the
  heating holds and the AI may not change it.
- **Fire unlocks nothing.** Smoke turns on every light and stops the heating. The doors must open by hand from inside,
  with no power, so a false alarm can't open the house. Smoke alarms stay ordinary certified ones that sound by themselves.
- **Every adult who lives there can read the same record,** including who watched a camera. An owner can't remove another
  owner from a screen.

## Food

Food past a use-by date is never suggested; a best-before date is about quality only. Food Standards Australia New
Zealand says cold food is kept at 5 °C or below, and thrown away after four hours or more above it
([2-hour/4-hour rule](https://www.foodstandards.gov.au/sites/default/files/2023-10/2hour4hour_Final.pdf)). The rules
count those minutes and then suggest nothing from the fridge until someone has been through it. This is simpler than the
standard, and is not advice on food safety.

## Not done

- Nothing is proved. The rules are tested, and the mock-up is pressed at random; that shows no fault was found.
- The ends are kept apart by the compiler, inside one program. In Schooner each would be a program of its own, and the
  kernel's isolation would have to hold too.
- Adding people, guests and devices; removing an owner by a reset at the hub; key fobs; more than one house screen at once.
- What is left in the fridge, from a camera or by habit. No shop has agreed to take orders.
- Whether a lock or camera that uses Matter should ever be allowed.
