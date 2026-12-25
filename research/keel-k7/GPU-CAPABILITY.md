# A graphics permission for Capstan: proposal, v0.1

**Status:** proposed, for David's decision. Nothing in the compiler or the runtimes has been changed.
**Prototype:** `lib/gpu/`, `lib/materials/paint.cap` and `capstan/gpu_ship.cap` draw *Enterprize* at sea through a graphics driver, with no C or shader source of ours.

## The question

A Capstan program can touch only what its runtime hands it. Nothing hands it the graphics card, so K7 draws through a C host. This proposes the smallest thing the runtime could hand over that lets everything above it be Capstan.

## What the prototype shows

| Layer | Written in |
|---|---|
| Models, camera, light, order of drawing | Capstan |
| Messages to the driver, handles, memory budget (`lib/gpu/device.cap`) | Capstan |
| Shaders (`lib/gpu/shade.cap` builds them; `paint.cap` and `air_and_sea.cap` use it) | Capstan |
| Turning messages into driver calls | `virglrenderer`, an existing open-source service, not ours |
| Driver and card | The maker's |

It opens the service's socket with `host_display()`, by naming that socket in `WAYLAND_DISPLAY`. That borrows a permission meant for the screen. It serves for a trial and should not ship.

It has been run only on Mesa's software driver, on Linux. No card has been tried.

## Proposed permission

`host_gpu(ceiling)` gives `GpuAuthority?`. It follows `host_shm`:

- **Issued, not fetched.** Callable only in `main` or a test (CWE-250). Libraries receive the handle as an argument.
- **Budgeted.** `ceiling` is the most graphics memory that may be live at once, in bytes. The runtime charges each buffer and picture before making it (CWE-770).
- **Opaque.** The handle cannot be compared, printed or made from a number. `host_close` revokes it and everything made with it.
- **Refused in a set-ID process**, as `host_env` is.

Four operations, so that no graphics API is spelled out in the language:

| Operation | Meaning |
|---|---|
| `gpu_send(g, words, first, count)` → `int` | Sends a run of whole messages in one fixed format. All of it, or the connection is poisoned. |
| `gpu_upload(g, handle, offset, words, first, count)` → `int` | Fills a buffer or picture. |
| `gpu_receive(g, handle, max)` → `Tainted?` | Reads a picture back. What a driver returns is untrusted. |
| `gpu_status(g)` → `int` | The last error. |

## Who turns messages into driver calls

| Route | For | Against |
|---|---|---|
| **A. Existing service over a socket** (`virglrenderer`) | Nothing new to trust in our runtime; works today; the driver runs in another process | Linux only; must be installed; its reader has had security faults of its own |
| **B. A small adapter in the runtime** | Works wherever we write one, including Metal on a Mac | New trusted code for each system, in the language's own runtime; the driver runs inside the program |
| **C. Our own service process** | The driver is kept out of the program; one design for Linux and macOS | We write and maintain it, and it cannot be Capstan until Capstan can call a system library |
| **D. Drive the card directly** | No driver to trust | A driver for each card, which is years of work; impossible on a Mac |

**Recommended:** A on Linux now, C for macOS next, behind the same four operations, so that a program does not know which it has.

Route C needs an exception to the Capstan-only rule for that one process. It would be far smaller than today's C host, because it would hold no scene, camera, light or shader.

## What this does not claim

- The driver, its shader compiler and the card stay trusted. Checking messages in Capstan does not make them safe.
- A hung card can still stall the program. A time limit on waiting ends the wait, not the work.
- Nothing here is proved in HOL.

## Decisions for David

1. Is a graphics permission wanted in the language at all?
2. If so, are the four operations above the right size?
3. Is route A acceptable on Linux, given that it relies on an outside service?
4. May route C be written in another language, for macOS, as a named exception?
