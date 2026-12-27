- Programs for Macs with Apple's own processors, without Apple's developer tools: `capstanc native --macos` writes the
  executable and its signature itself, on Linux or on a Mac (`docs/NATIVE-MACOS.md`). Windows, shared memory and
  networking are refused for now. Tested on an Apple M2 and, automatically, in
  a stand-in for macOS on an emulated processor.
- `bin/capstan-launch.zsh` starts a Capstan program as `bin/capstan-launch` does, on a Mac that has no Python.
