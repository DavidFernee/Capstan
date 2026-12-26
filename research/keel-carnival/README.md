# Keel carnival: a Luna Park to ride

A page to play: the Scenic Railway (ride it, or be the brakeman), a Ferris wheel, flying chairs, a swinging ship, gallopers, dodgems, a ghost train, and a park to walk about in and eat
fairy floss. By day, dusk or night. It is not made or approved by Luna Park Melbourne, and the people in it are invented.

| Where | What |
|---|---|
| `lib/coaster` | The railway's train on the line that `keel-twin/lib/buildings/scenic` draws: gravity, rolling and air, a cable up the first hill, and a brakeman with the only brake |
| `lib/rides`, `lib/dodgems` | Wheel, chairs, ship and gallopers from their own mechanics; bumper cars that keep their momentum |
| `lib/fairground`, `lib/gallopers`, `lib/stalls`, `lib/town` | What all of it looks like, as triangles |
| `people/visitors` | Eight invented people from Keel's shared libraries and the ways they hold themselves; `floss_down` asks `keel-eating` how each of them eats floss, and `keel-athletes` how each of them walks. Face, skin, hair and eyes are chosen together, by `person_for`; `pack.py` makes the page's files, with a small picture of each face |
| `web/park.js` | Where things stand; the crowd, which walks round everything and everybody; the queue; who rides and who eats |
| `web/draw.js`, `web/shaders.js` | Pictures: WebGL 2, with `keel-live`'s sky and finish; every lamp of the park summed into one grid of light |
| `web/sound.js` | Sound worked out as it happens: wheels on rails, riders' shouts, an organ playing a waltz of our own. No recordings |

```sh
make native
sh research/keel-carnival/check.sh                              # the rides' rules, and the page if it has been made
sh research/keel-carnival/people/visitors.sh TREE FOLDER        # the people; TREE is a checkout with research/keel-eating (#1400), and the newest people (#1367) and their walk (#1380) merged into it
sh research/keel-carnival/web/bake.sh FOLDER                    # shapes and people for the page
python3 research/keel-carnival/web/ground.py SURFACES           # the ground's pictures (SOURCES.md)
sh research/keel-carnival/web/build.sh                          # rules to WebAssembly; the page is then build/page
```

The people are never copied here. When the shared bodies, hands or eating change, run `visitors.sh` and `bake.sh` again.

## Checked

`programs/checks.cap`: the line is as long and high as published, the train tops the published speed without going faster than a fall allows, runs home and stops at the mark with the
brakeman, runs through without him, and does not get over the next hill if braked too hard; chairs fly out as wide as their maker says; the wheel's height and speed; a gondola's swing; the ship's weight at the bottom;
momentum kept in a knock. `web/check.mjs`: half a minute of the crowd with nobody in anybody or anything, floss getting smaller as it is eaten, and a seat found on every ride.

## Not known, not done

- Not found anywhere, so supposed and marked in the code: the railway's drops, friction and air drag; what a dodgem weighs and does; the gallopers' size and speed; how loud anything is.
- Riders do not lean or brace by physics: they are held in ways of sitting. Clothes do not move. Hair is one shape.
- People walk round things but not to a ride's gate: the riders stay aboard.
- Skin has the colour that Keel's people give it, times 1.35: our guess at the light that comes off the paving and through the skin, which the page does not work out.
- Nobody has judged the sound by ear, and the page has not been timed on a phone.
