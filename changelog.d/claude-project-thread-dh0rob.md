- Schooner on 64-bit ARM: a processor without a random number instruction can take its random numbers from the firmware
  (ARM's DEN0098 call), and a bad answer stops the start. Maps need numbers of 8 bits only.
- Schooner starts in a virtual machine on an Apple Silicon Mac (`tools/schooner_mac`), for development and tests.
- Schooner: a first desktop on 64-bit ARM (`kernel/helm/desktop.cap`), drawn with Shroud from the Harbour at dusk design, with
  pointer and keyboard, in a window on a Mac. The kernel still draws it itself, which is not the design's final shape.
