- The rules of a house that Schooner runs, as a library (`lib/home`): what the AI, a hand on a screen, a
  device, a shop and a person's finger may each do to lights, heating, doors, cameras, routines and food
  orders. The AI has no way to unlock a door, spend money or approve anything, and a routine has no step
  that unlocks. No device, network or model is connected to it yet.
- A working mock-up of the house's screens for a wall and a phone (`examples/shroud/schooner/home`), driven
  by those rules. The AI's understanding is a stand-in that matches words from a short list.
- Guests and devices are let into a house by a finger: a guest for one door until one day, a device as one thing that it says
  it is. Until then nothing it says is used.
- A home edition of Schooner's start plan (`kernel/helm/plan.cap`): the rules, the screen, the fingerprint reader, the AI, the
  network and each device are programs of their own, each with one door to the rules. `tests/helm/house.py` runs such a house
  on emulated x86-64 and ARM processors with three of its programs taken over and one that crashes. The house is simulated.
