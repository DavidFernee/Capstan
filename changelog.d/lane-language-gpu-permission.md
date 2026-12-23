- **A program can draw with the graphics card, and has no way to write a malformed command.**
  `host_gpu()` (in `main` or a test; CWE-250) opens the session's graphics service on Linux, and
  `lib/gpu/gpu.cap` draws through it. That library is the only text that may send the service raw
  commands (`PRIV_GPU`, pinned by SHA-256 like the network library; CWE-749 elsewhere). Programs
  hold its opaque `Gpu`, `GpuMesh`, `GpuPicture`, `GpuDepth`, `GpuTarget` and `GpuProgram`, and
  write shaders as steps on a `Shade` (`lib/gpu/shader.cap`), never as text. So a forged or freed
  handle, a triangle past the end of its mesh, a buffer or picture read before it is filled,
  shader text from outside and a shader that loops for ever cannot be written. Other mistakes stop
  the `Gpu` before anything is sent, the card's memory is limited from the start, and what comes
  back is `Tainted`. `tests/gpu/service.py` checks every message against a scripted service, on
  both back ends, and the picture against a real renderer where one is installed.
