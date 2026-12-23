# Keel K7: persistent graphics host, native mesh compiler and the Windward game

**Status:** experimental prototype. It is not part of Keel, not a supported contract and not an approved GPU backend.
**Built and tested on:** `66ea208b1842d34ada984b721cdc37adf54892f7`.

Capstan code generates two ships, Hobsons Bay and Melbourne as indexed meshes, and holds the rules of a small sailing game. A C renderer draws them on Linux and, compiled to WebAssembly, in a browser.

This is a demonstration of Capstan only. It is not affiliated with *Enterprize*, *Alma Doepel* or the organisations that run them. It is not for navigation.

## Conflict with the Capstan-only policy

`docs/keel/FROM-SCRATCH-AND-CAPSTAN-ONLY.md` allows no C, JavaScript or other non-Capstan code in a shipped Keel subsystem. This prototype has all of these, so it needs the maintainer's decision under section 9 of that policy. The proposed exception:

| Section 9 asks for | Proposal |
|---|---|
| Functionality and boundary | Drawing only, in this folder: `host/` (C), `shaders/` (GLSL), `web/` (HTML, JavaScript and C). Geometry, scene content and game rules stay in Capstan. |
| Why not Capstan now | Capstan has no OpenGL or WebGL interface and no WebAssembly target. |
| Security and supply chain | The C code, graphics driver and shaders are trusted. EGL and OpenGL ES come from the system; Emscripten builds the browser version. No engine or library source is copied in. |
| Licence | The shoreline comes from GSHHG, which is LGPL data (Wessel and Smith). This needs a licence decision before merging. |
| Minimum authority | A client holds one socket with fixed rights and a byte budget. The Linux host runs under a system-call allow list. |
| Removal | Move pack validation and handle bookkeeping to Capstan first, then command construction once Capstan has a platform graphics interface. No date is set. |
| Approval | Not given. |

By size, about half of the source is Capstan (109 KB). The rest is C (56 KB), shaders (31 KB) and web pages (32 KB).

## The voyage: Yanonung Quay to Gem Pier

`web/gempier.html` shows *Enterprize* springing off the quay in Docklands, going down the Yarra under engine and sail, and berthing at Williamstown under engine with her sails stowed. `capstan/voyage.cap` holds the seamanship and works out every crew joint; `capstan/stage.cap` composes each frame, cameras included.

- **Lines, sail and fenders:** headline, forward spring, aft spring and stern line, topsail first out and last in, boards outside the fenders. These follow David's description.
- **Engine additions:** figures with 18 joints, lines that stretch and sag between ship and shore, objects fixed to the ship, a second and wider shadow map, sheltered-water waves, and new façade, timber, concrete, steel, cloth, skin and plumage shading.
- **Depths:** declared depths from Ports Victoria Notice to Mariners 329(T) of 2026. No figure is shown where the notice gives none.
- **Beacons:** those flagged 1 in `capstan/channel.cap` stand at published positions. The rest have published numbers but are spaced by eye along the channel, and are drawn hollow on the chart.
- **Shoreline:** corrected from Victorian locality boundaries (Geoscape Australia, CC BY 4.0, simplified copy). River banks and Victoria Harbour are drawn by hand to agree with published positions. Gem Pier, HMAS Castlemaine, Docklands Stadium and Bolte Bridge use published main dimensions; the other buildings are generic.
- **Not included:** the *Cow Up a Tree* sculpture, because it is an artist's work. An invented sculpture stands on the esplanade.
- **Crew:** invented figures. No real person is depicted.

## Libraries

`lib/` holds what can be used again; `capstan/` holds the ships, places and scenes made with it. `sources.py` lists the files of each program.

| Library | What it has |
|---|---|
| `core` | Meshes, repeatable noise, carved letters (`Sign`) |
| `people` | `figure`: modelled heads, hair, hands and folded cloth. `motion`: `Actor` and `Posture`, with a planted walk and tasks that blend |
| `ships` | `hull` (the form), `planking`, `rigging`, `fittings` |
| `sails` | Gaff, square and head sails, stowed canvas, reef points, a reefed foot |
| `buildings`, `plants`, `wildlife` | Towers, sheds, wharves and piers; gums and Norfolk pines; dolphins and an albatross |
| `physics` | `Rope`, `Hawser`, `Raft`, `Fender`, `Warp`, buoyancy from the hull form, and `Berthing` |

Water has no library yet: it is still in the shaders and the C host.

- **Berthing:** from the moment the forward spring is fast at Gem Pier, *Enterprize* is moved by engine, line, fender and water forces, not by a path. The engine order is timed; the hands on the lines follow a simple rule.
- **Hair:** each lock bends in the apparent wind by its length and stiffness. This is a quasi-static formula in the vertex shader, not a strand simulation.
- **Reefing:** the crew tie in one reef and shake it out again on the way down. The wind does not freshen to call for it; it is there to show the work.

## Compared with Last Light

[Last Light](https://github.com/DavidFernee/Capstan/pull/1180) is the original interactive sailing game (`demos/last-light`, in pull request #1180, not yet merged).

![Last Light on the left, Windward on Keel K7 on the right](images/last-light-and-windward.jpg)

| | Last Light | Windward on K7 |
|---|---|---|
| Course | Five lanes, 16 gates in sequence | Free steering on Hobsons Bay, round four marks and home to Williamstown |
| Wind | Set by gate: beam, broad or close reach | Shifts and gusts; you tack and gybe |
| Sail trim | Six sails trimmed separately, six settings each | One sheet setting for all sails, or the crew trims |
| Ship | Sprites drawn from a 3D model at start-up | Full 3D mesh of *Enterprize* every frame, from four views |
| Setting | Painted dusk and lighthouse | Shoreline, city, bridge and beacons built as geometry |
| Sea and light | Animated 2D image | 3D waves, reflections, shadows, haze and light through the sails |
| Same rules in the browser | No, the browser version has its own JavaScript simulation | Yes, the same Capstan source, with identical traces |
| Drawing code | Capstan | C and GPU shaders |

Last Light is ahead on two points: its native version draws everything in Capstan, and it lets you trim each sail.

## Build and check

From the repository root, after `make native`:

```sh
python3 research/keel-k7/build_packs.py       # both compiler back ends; packs must be byte-identical
research/keel-k7/build_host.sh                # needs libegl-dev and libgles-dev
python3 research/keel-k7/tests/test_k7.py     # boundary, lifetime and rendering tests on the real host process
research/keel-k7/build_web.sh                 # Emscripten; tested with 3.1.6
research/keel-k7/build_game.sh                # game traces, then the browser game
python3 research/keel-k7/tests/test_physics.py # the physics library against theory
python3 research/keel-k7/tests/web_smoke.py   # needs Playwright and Chromium
```

To play, run `cd research/keel-k7/build/web && python3 -m http.server`, then open `/windward.html`. `/index.html` is the scene viewer and GPU benchmark. None of this is connected to CI yet.

## What was checked

| Check | Result on this source |
|---|---|
| Scene packs from the native and C compiler back ends | 46 of 46 byte-identical |
| Game and voyage traces in the native, C and WebAssembly builds | 635 checkpoints identical |
| Physics against closed-form answers (`tests/test_physics.py`) | Rope sag within 4%, line sag within 1%, drift within 5%, turning within 10%; native and C builds identical |
| Host tests: rights, budgets, handles, sandbox, injected device loss, repeatable pixels | All pass |
| Pack validator fuzzing with address and undefined-behaviour sanitizers | 3,001,148 inputs, no failure |
| Browser: ten views, benchmark, real context loss and restore | Pass, on a software renderer |

## Speed

Measured at 1200 × 800 with Mesa's software renderer on two CPU cores. No physical GPU has been measured yet.

| | K6 | K7 |
|---|---|---|
| Sent per frame | 356,160 bytes | 636 bytes |
| Shader compilation per frame | 37.9 ms | none after start-up |
| Vertex processing and upload per frame | 65.0 ms | none after start-up |
| Triangles in the ship's pack | 7,056 | 71,924 |
| Whole frame, with readback | 353.9 ms | 855.9 ms |

K7 takes longer per frame here because it does much more shading. The saving is in work that no longer repeats.

## Design

- **`capstan/`** builds every mesh and camera with checked integers and writes one little-endian pack format, `K7PK` version 1. `windward.cap` holds the game: wind, sail trim, steering, tacking, leeway, the course and the wildlife.
- **`host/k7_admit.c`** checks the whole pack before any graphics call: exact offsets, recomputed bounds, every index, a closed list of materials and zero padding.
- **`host/k7_core.c`** is the renderer, shared by Linux and the browser. Handles are never reused. Budgets are charged before anything is created. Two frames can be in flight; a third gets `BUSY`.
- **`host/k7_service.c`** is the Linux host process. Uploads must be sealed memory files, so the bytes checked are the bytes uploaded.
- **`web/`** has the viewer, the game page and a small shim that stands in for the Capstan runtime. The shim has no garbage collector and covers only what the game needs.

## Limits

1. Nothing here is proved in HOL. The C code, shaders, driver and kernel are outside Capstan's guarantees.
2. The Linux sandbox is x86-64 only. A hardware driver needs `ioctl`, which `require-gpu` mode allows, and that exposes the driver.
3. In the browser, WebAssembly and the browser's own sandbox replace the socket boundary.
4. Budgets count logical bytes, not driver memory. There is no GPU time limit, so a hung driver blocks the host.
5. Device loss was tested by injection on Linux and by real context loss in WebGL.
6. Sails move by formula, not cloth simulation. Waves do not respond to the hull beyond a drawn wake.
7. The physics uses assumed values where none are known, among them the height of the ships' centres of gravity. It is for the demonstration, not for stability or mooring calculations.
8. The people are convincing at deck distance, not close to. River banks, plazas and suburbs are still sparse.
9. In the game only *Enterprize* can be sailed. The handling is plausible, not measured from the ship.

## Where the scenes come from

- **Ships:** published length, beam and mast height, shaped by eye from David's photographs. *Enterprize*'s stern, colours and companionway also follow one of his photographs and a public video he pointed to; nothing from the video is included. "Melbourne" on her lower name board is read from a blurred photograph. *Enterprize* has a tiller. Her companionway and hatches, and *Alma Doepel*'s helm and deck layout, still need checking by someone who knows the ships.
- **Shoreline:** GSHHG full resolution, except 31 points placed by hand from Williamstown to Port Melbourne. `tools/make_coast.py` regenerates it. Rock and sand along the edge are generated.
- **Beacons:** the 11 positions published in the K5 work. The Williamstown Channel is not included.
- **City:** 24 named towers with published heights, placed to about a city block. Other buildings, houses and trees are generated.

## Next

1. Run the browser benchmark on named GPUs.
2. Replace the generated shoreline and towers with open survey data.
3. Make *Alma Doepel* sailable.
4. Move pack validation from C to Capstan.
