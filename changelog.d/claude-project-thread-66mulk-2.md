- Native programs for a Mac make TCP and UDP connections, with the same rules and errors as on Linux (`tests/mac/net.py`,
  in a stand-in for macOS so far).
- Native programs for a Mac make shared memory (`host_shm`), which has no name and keeps its size.
- Programs with actors run natively on a Mac, on as many threads as it has processors (macOS 14.4 or later). The order of
  memory accesses they rely on is written down for ARM (`docs/NATIVE-BACKEND.md`), with a test for it (`tests/mac/litmus.py`).
- Native programs for a Mac open a window (`host_display`), with the same code as on Linux. A second process of the same
  program shows it, so Apple's AppKit is never loaded into the program itself (`docs/NATIVE-MACOS.md`, "Windows"; in a
  stand-in for macOS so far). A native program for a Mac now refuses nothing that one for Linux has.
- Shroud windows are sharp on dense screens, on a Mac and on Linux, in programs that call `wayland_follow_scale` and draw at
  `w.scale`. Without that call nothing changes.
