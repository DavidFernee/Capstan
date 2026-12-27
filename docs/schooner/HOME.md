# Schooner for the home

**Status:** a design, its rules as a library (`lib/home/house.cap`) and a mock-up of its screens
(`examples/shroud/schooner/home`), 27 December 2026. The rules also run inside Schooner, on emulated x86-64 and 64-bit
ARM processors, with a simulated house. Schooner has no network, sign-in, device drivers or model yet, so none of
this runs a real house. David asked for "Schooner for home as well, for a home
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
| People | | | Let a guest in (an owner), end someone's access, read the record |
| Devices | | | Let one in, or stop believing one |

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
- **A guest gets one door, until one day,** at most 31 days off. Anyone may write a guest down. Only an owner's finger lets
  them in, and access ends by itself.
- **A device is nothing until a person lets it in.** A new one waits on the devices' page, and nobody is notified, so a
  stranger's device can't pester the house. The question shows the six digits that should be on the device or its box. After that
  it is believed about that one thing for ever, and a second device can't speak for the same thing.
- **A device speaks for itself.** Nonsense readings are dropped, and after 30 minutes without a sensible one the
  heating holds and the AI may not change it.
- **Fire unlocks nothing.** Smoke turns on every light and stops the heating. The doors must open by hand from inside,
  with no power, so a false alarm can't open the house. Smoke alarms stay ordinary certified ones that sound by themselves.
- **Every adult who lives there can read the same record,** including who watched a camera. An owner can't remove another
  owner from a screen.

## As programs in Schooner

`kernel/helm/plan.cap` has a fourth edition, `Home`. A home's plan names a program for the rules, one for the screen, one for
the fingerprint reader, one for the AI, one for the network, and one for each device. Each end above is a door of the
rules' program, and only one role may use each door:

| Door | Who may use it | What it can carry |
|---|---|---|
| `HouseHand` | the screen | what a hand could do, questions, and Yes to the question that was on the screen |
| `HouseTouch` | the fingerprint reader | whose finger it read |
| `HouseReport` | each device | what it is, and what it measures |
| `HouseAsk` | the AI | what `MateEnd` can do |
| `HousePrice` | the network program | a price |

A plan that joins any other pair is refused, and so is one without the rules, the screen or the reader, or one that gives anything
in the house the internet for itself. The kernel tells the rules which program sent a message, so a device can't say that it is
another. `lib/home/hub.cap` turns each message into a call on one end.

`tests/helm/house.py` runs twelve such programs, each in memory of its own, for a simulated evening. People let seven devices in,
unlock a door, buy the shopping, and let in a guest who opens the back door. Meanwhile the AI has been talked round, the network
program and a camera have been taken over, and a lamp's program crashes. They try all 64 places where a program can hold a
capability. The two locks open once each, after the right finger. The order goes through only once the price is what it was when the
person said yes.

`lib/hol/plan_start.cap` proves, of the kernel's source and for every plan that starts, that only the reader can ever send
on the reader's door, only the screen on the hand's, and only the network program on the price's. It says nothing of the compiled
code, or of the rules in `lib/home`, which are tested and not proved. The robot RFC, section 6, says what these proofs rest on.

## Food

Food past a use-by date is never suggested; a best-before date is about quality only. Food Standards Australia New
Zealand says cold food is kept at 5 °C or below, and thrown away after four hours or more above it
([2-hour/4-hour rule](https://www.foodstandards.gov.au/sites/default/files/2023-10/2hour4hour_Final.pdf)). The rules
count those minutes and then suggest nothing from the fridge until someone has been through it. This is simpler than the
standard, and is not advice on food safety.

## Not done

- The rules are not proved. They are tested, and the mock-up is pressed at random; that shows no fault was found.
- In the simulated house the kernel stands in for the locks, the lamps, the touch screen and the reader, and lets each program at
  its own. A real driver would hold a capability for its own registers instead. The screen's program there draws nothing.
- A screen program that was taken over could show one question and send Yes to another. The person's finger would still be
  needed, but it could be misled. Schooner has to draw the questions itself, which this doesn't do yet.
- How a guest's finger is enrolled; adding someone who lives there; removing an owner by a reset at the hub; key fobs; more than one
  house screen at once. A device's six digits are compared by eye, and nothing yet ties them to a key that the device holds.
- The house in Schooner forgets everything when it restarts. Schooner now has a storage program (`Door.Store`), but the plan
  doesn't let the house's rules use it yet.
- What is left in the fridge, from a camera or by habit. No shop has agreed to take orders.
- Whether a lock or camera that uses Matter should ever be allowed.
