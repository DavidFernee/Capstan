- Native programs for a Mac make TCP and UDP connections, with the same rules and errors as on Linux (`tests/mac/net.py`,
  in a stand-in for macOS so far).
- Native programs for a Mac make shared memory (`host_shm`), which has no name and keeps its size. Only windows are refused now.
- Programs with actors run natively on a Mac, on as many threads as it has processors (macOS 14.4 or later). The order of
  memory accesses they rely on is written down for ARM (`docs/NATIVE-BACKEND.md`), with a test for it (`tests/mac/litmus.py`).
