# Shroud on Linux: the first Wayland embedder

**Status:** first implementation slice of S1 (stage H2–H5 and P3 of the
[host-I/O contract](proposals/CAPABILITY-IO-HOST-API-V0.1.md) and the
[Linux/Wayland prerequisites](proposals/SHROUD-LINUX-WAYLAND-PREREQUISITES.md)).
A Shroud program opens a real window in a Wayland compositor, shows its frames
and receives pointer input. Linux is **not** yet a supported Shroud platform in
the sense of [SHROUD-PRODUCTION-READINESS.md](SHROUD-PRODUCTION-READINESS.md) §4:
there is no keyboard, text input, clipboard, accessibility bridge or fractional
scaling yet.

Try it inside any Wayland session (GNOME, KDE Plasma, Sway, Weston):

```sh
make
build/capstanc build -o window.c lib/shroud/*.cap examples/shroud/window.cap
cc -O2 -Iruntime window.c -o window && ./window
```

## 1. What is where

| Layer | Where | Language |
|---|---|---|
| Example application (model, view, update, event loop) | `examples/shroud/window.cap` | Capstan |
| Wayland client: message encoding, registry and binding, xdg-shell configure handshake, `wl_shm` buffers, pointer input, activation, resize, close, whole-number scales | `lib/shroud/wayland_client.cap` | Capstan |
| Wire framing and bounded argument decoding (existing) | `lib/shroud/wayland_wire.cap` | Capstan |
| Stable error codes | `lib/shroud/host_errors.cap` | Capstan |
| Host-I/O builtins, C backend: kernel entry and result marshalling only | `runtime/capstan_rt.h`, section "Host I/O for platform embedders" | C (trusted base, below) |
| Host-I/O builtins, native backend: the same decisions | `lib/native/rt.cap`, section "host I/O for platform embedders" | Capstan, over one-call intrinsics emitted by `compiler/native.cap` |
| Type checking of handles and issuers | `compiler/checker.cap` (`TY_HOST`) | Capstan |

No Wayland message is built or parsed in C. The runtime knows nothing about
Wayland: it moves bytes, one descriptor and pixels.

## 2. The language surface

Four opaque handle types, `DisplayConnection`, `ShmAuthority`, `SharedMemory`
and `MonotonicClock`, and ten builtins, specified in
[SPEC.md](SPEC.md) ("Built-in functions", area `builtins.host`). The rules that
matter for security:

- **Authority is issued, not fetched.** `host_display()`, `host_shm()` and
  `host_clock()` may be called only in `main` or a test (compile-time error
  CWE-250 elsewhere). Library code, Shroud included, receives handles as
  arguments and cannot choose a socket, read the environment or allocate shared
  memory beyond the budget it was handed.
- **Handles are opaque.** No `==`, printing, interpolation, conversion to
  `int` or construction; there is no descriptor number to leak or forge. A
  closed handle stays closed, so descriptor-number reuse cannot redirect it.
- **Shared memory is budgeted and sealed.** `ShmAuthority` carries a live-byte
  ceiling; each `SharedMemory` is an anonymous memfd of exactly the requested
  size, sealed against growing and shrinking; `host_close` releases its
  reservation exactly once.
- **Sends are all-or-poison.** `display_send` sends every byte, attaching the
  descriptor to the first `sendmsg` that makes progress, or poisons the
  connection. Partial bytes and committed descriptors are therefore never
  resent (contract §6.2).
- **Inbound descriptors are refused unless announced.** A descriptor from the
  compositor is closed and the connection poisoned (`protocol_violation`),
  unless the program announced exactly one with `display_expect_fd` (for
  `wl_keyboard.keymap`). That one is held by the runtime, never visible, and
  `display_read_fd` copies at most a constant bound of its bytes (regular files
  only, so it never blocks) and closes it exactly once.
- **Time is trusted host time.** Events are stamped with `clock_now_ms` of the
  issued `MonotonicClock`; compositor timestamps are ignored, as
  [SHROUD-HOST.md](SHROUD-HOST.md) §4 requires for the activation guard.

### Differences from the v0.1 contract (interim)

The contract assumes `Result<T, E>` and affine types, which the language does
not have yet. Until it does:

| Contract | Interim |
|---|---|
| `Outcome<T, HostError>` | negative `int` codes from `host_errors.cap`, or `T?` plus `display_status()` |
| `PendingSend` continuation | all-or-poison send with a bounded timeout |
| absolute `Deadline` argument | relative timeout (0..60,000 ms) converted once to an absolute monotonic deadline |
| `ReceivedHandle` | inbound descriptors rejected |
| `DisplayEndpoint` capability | the issuer resolves `$WAYLAND_DISPLAY` / `$XDG_RUNTIME_DIR` in `main` only |
| affine ownership | handles are ordinary references; `host_close` is idempotent and invalidating |
| handle released on drop | not yet: an unclosed handle keeps its descriptor until exit |

## 3. Trusted base added by this change

These C functions in `runtime/capstan_rt.h` are trusted for exact kernel entry
and marshalling (contract §10). Each is under 70 lines and does no protocol
parsing.

| Function | System calls |
|---|---|
| `cap_host_display` | `socket`, `connect`, `fcntl` |
| `cap_display_send` | `sendmsg` (`SCM_RIGHTS`, `MSG_NOSIGNAL`), `poll`, `clock_gettime` |
| `cap_display_receive` | `recvmsg` (`MSG_CMSG_CLOEXEC`), `poll`, `close` of any received descriptor not announced |
| `cap_display_expect_fd` | none |
| `cap_display_read_fd` | `fstat`, `pread`, `close` |
| `cap_shm_create` | `memfd_create`, `ftruncate`, `fcntl(F_ADD_SEALS)` |
| `cap_shm_write_pixels` | `pwrite` |
| `cap_host_clock`, `cap_clock_now_ms` | `clock_gettime(CLOCK_MONOTONIC)` |
| `cap_host_close` | `close` |

The native (C-free) backend implements the same builtins in Capstan
(`lib/native/rt.cap`) over eleven intrinsics in `compiler/native.cap`, each one
system call (`socket`, `connect`, `fcntl`, `sendmsg`, `recvmsg`, `poll`,
`clock_gettime`, `memfd_create`, `ftruncate`, `pwrite64`) or one copy (packing
pixels into little-endian words). Those routines are its trusted base for host
I/O; everything around them (deadlines, retries, error mapping, parsing of
received control messages and closing of unexpected descriptors) is checked
Capstan. A native Shroud window needs no C compiler, C runtime or C library:
the executable is static and makes its own system calls (Linux x86-64).

## 4. Tests

`tests/shroud/wayland_host.py` (run by `tests/run.sh`, and again under
ASan+UBSan) builds the example and drives it against a scripted compositor over
a real Unix socket, with real `SCM_RIGHTS` transfer and real memfd memory:

- the first frame arrives in `wl_shm` memory at 640×480 with the theme's
  background pixel; pointer enter, motion and a left click on the accent button
  produce exactly one click; deactivation is delivered as focus loss; a
  configure with a new size produces a frame of that size; close ends cleanly;
- an unexpected descriptor, a malformed frame, `wl_display.error`, a global
  whose interface name is not valid UTF-8, and the compositor hanging up all
  make the program fail closed with the right reason;
- `tests/shroud/host_io.cap`: shared-memory budgets, bounds, double close,
  release-once and the clock.
- every scenario, and `host_io.cap`, also run from the native backend; with
  `tests/run.sh --full`, the native click scenario is repeated collecting at
  every allocation with freed blocks quarantined (`CAPSTAN_GC_STRESS=1
  CAPSTAN_GC_VERIFY=1`; about four minutes).

If Weston is installed, the same test also opens the window in a headless
Weston and takes a real screenshot. CI does not install Weston yet, so there
the scripted compositor is the gate. Compile-time rules are covered by
`tests/reject/host_issuer_outside_main.cap` and `tests/diagnostics/host_handle_*.cap`.

A program that calls `wayland_follow_scale(w)` before `wayland_open` gets a frame with as many pixels as the screen has,
2 to 4 for each point, where the compositor offers `wl_compositor` 6 and says so (`preferred_buffer_scale`). `w.width` and
`w.height` are then pixels, `w.scale` is what `new_ui` and `Ui.resize` take, and pointer events are in pixels too. The
shared memory that `host_shm` allows must be enough for frames of that size. Without the call nothing changes.

## 5. Next

In order: inbound descriptors as `ReceivedHandle` and the keyboard (keymap
parsing in Capstan, committed text as `Tainted`); `text-input-v3`;
`fractional-scale-v1` and `wp_viewporter`; damage tracking and frame callbacks;
`xdg-decoration` or client-side decorations; the AT-SPI accessibility bridge;
Weston in CI.
