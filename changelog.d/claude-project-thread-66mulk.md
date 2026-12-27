- Programs for Macs with Apple's own processors, without Apple's developer tools: `capstanc native --macos` writes the
  executable and its signature itself, on Linux or on a Mac (`docs/NATIVE-MACOS.md`). Windows, shared memory and
  networking are refused for now. Tested on an Apple M2 and, automatically, in
  a stand-in for macOS on an emulated processor.
- `bin/capstan-launch.zsh` starts a Capstan program as `bin/capstan-launch` does, on a Mac that has no Python.
- `make mac-pack` packs Capstan for a Mac without developer tools, with a script that installs it into `~/.capstan`;
  `capstan run`, `build`, `test`, `check`, `fmt` and `lsp` work there without Python or a C compiler.
- Programs for a Mac run faster: the variables a function uses most are kept in registers, small functions are put in place
  of their calls, and arithmetic with known numbers leaves out what those numbers rule out. No check is lost.
