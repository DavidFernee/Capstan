# The Big Wet

An action game in the Australian outback, for one or two players. This is its first step: **drive a Bushmaster across a flooded valley to an airstrip.**
There is nobody to fight and no weapon in it.

```
make native                          # once: the Capstan compiler
pip install ziglang                  # once: C to WebAssembly
sh research/keel-outback/build.sh    # build/outback.html, one file; open it
sh research/keel-outback/check.sh    # drive it with no page, then again in WebAssembly, and compare
```

W A S D or the arrows drive, space brakes, V changes the view, R puts her back on the track. A gamepad or a touch screen will do. Two can drive on one
screen.

| File | What it is |
|---|---|
| `valley.cap` | The land: heights, the track, the creek, colours |
| `truck.cap` | The Bushmaster as a vehicle on `research/keel-physics` |
| `shapes.cap` | Boabs, gums, spinifex, rocks, termite mounds, a shed |
| `game.cap` | The game, as `research/keel-live` asks for it |
| `page.html` | The words round the picture, and which key does what |
| `programs/` | The checks, and the program that draws the Bushmaster once |

![Behind the Bushmaster on the track, grass either side and sandstone ahead](images/first-drive.jpg)

## What is real and what is not

- **The valley is invented**, in the manner of the Kimberley in the wet. It stands for no place, and no site or art of Aboriginal people is in it.
- **The Bushmaster's outside** is `research/keel-twin/army/vehicles.cap`, from published pictures and sizes.
- **How she drives is invented to make a game**: weight, springs, engine, brakes, steering and grip. It says nothing about the real vehicle, and nothing
  here may be read as a test of it (`research/keel-twin/SCOPE.md`). No armour, weapon, sensor or damage is described.
- Not connected with, or approved by, the Australian Defence Force.

## Playing together

Everything is whole numbers and the game advances in equal steps, so the same presses make the same game anywhere. `check.sh` drives the whole track
natively and again in WebAssembly and compares every number shown, once a second of play. Two players far apart would need to send each other only what
they press. That connection is not built.

## What is not done

There is no sound. Keel's sounds are to be worked out from physics, with no recordings, and an engine has not been done yet. The land does not yet follow
real satellite and height data.
