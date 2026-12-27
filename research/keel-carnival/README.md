# Keel carnival: a Luna Park to ride

A page to play: the Scenic Railway (ride it, or be the brakeman), a Ferris wheel, flying chairs, a swinging ship, gallopers, dodgems, a ghost train, and a park to walk about in and eat
fairy floss. By day, dusk or night. It is not made or approved by Luna Park Melbourne, and the people in it are invented.

| Where | What |
|---|---|
| `lib/coaster` | The railway's train on the line that `keel-twin/lib/buildings/scenic` draws: gravity, rolling and air, a cable up the first hill, and a brakeman with the only brake |
| `lib/rides`, `lib/dodgems` | Wheel, chairs, ship and gallopers from their own mechanics; bumper cars that keep their momentum |
| `lib/fairground`, `lib/gallopers`, `lib/stalls` | What all of it looks like, as triangles |
| `people/fairgoers.txt` | Who is at the fair: 44 invented people from fifteen parts of the world, six of them at work in uniform, each a number, a man or a woman, and where their family is from. That list is all this folder says about their looks: `keel-people` makes them from Keel's shared bodies, faces, hair and clothes |
| `people/fairgoer_ways` | Every way they hold themselves here, each taken through `keel-athletes/lib/limits` first, so that nobody does what a body can't. `keel-eating` says how each of them eats floss, `keel-athletes` how each walks |
| `people/pack_fair.py` | Puts them in the page's files |
| `web/town.js` | St Kilda's streets, flats, houses, gardens and beach round the park, and the city behind |
| `web/ghost.js` | The ghost train, inside and out |
| `people/pack_floss.py` | `keel-eating`'s fairy floss for the page, with its threads combed the way they run |
| `web/park.js` | Where things stand; the crowd, which walks round everything and everybody; the queue; who rides and who eats |
| `web/draw.js`, `web/shaders.js` | Pictures: WebGL 2, with `keel-live`'s sky and finish; every lamp of the park summed into one grid of light |
| `web/sound.js` | Sound worked out as it happens: wheels on rails, riders' shouts, an organ playing a waltz of our own. No recordings |

```sh
make native
sh research/keel-carnival/check.sh                              # the rides' rules, and the page if it has been made
sh research/keel-people/make.sh TREE BUILT                      # TREE is a checkout of the shared people (claude/project-thread-e10wh9, 69b0809d0 or newer), with keel-eating (#1400) in it
sh research/keel-carnival/people/fairgoers.sh TREE BUILT FOLDER # the people: some hours on four cores for all of them, up to 6 GB each
sh research/keel-carnival/web/bake.sh FOLDER FLOSS              # shapes, people and floss for the page 
python3 research/keel-carnival/web/ground.py SURFACES           # the ground's pictures (SOURCES.md)
sh research/keel-carnival/web/build.sh                          # rules to WebAssembly; the page is then build/page
```

The people are never copied here. When the shared bodies, faces, hair, clothes or eating change, run those three again with an empty FOLDER: nothing here has to be edited.

## Checked

`programs/checks.cap`: the line is as long and high as published, the train tops the published speed without going faster than a fall allows, runs home and stops at the mark with the
brakeman, runs through without him, and does not get over the next hill if braked too hard; chairs fly out as wide as their maker says; the wheel's height and speed; a gondola's swing; the ship's weight at the bottom;
momentum kept in a knock. `web/check.mjs`: half a minute of the crowd with nobody in anybody or anything, floss getting smaller as it is eaten, and a seat found on every ride.

## Not known, not done

- Not found anywhere, so supposed and marked in the code: the railway's drops, friction and air drag; what a dodgem weighs and does; the gallopers' size and speed; how loud anything is.
- Riders do not lean or brace by physics: they are held in ways of sitting. Clothes follow the body but don't swing.
- People walk round things but not to a ride's gate: the riders stay aboard.
- Skin has the colour that Keel's people give it, times 1.35: our guess at the light that comes off the paving and through the skin, which the page does not work out.
- Nobody has judged the sound by ear, and the page has not been timed on a phone.
