# The Big Wet

An action game in the Australian outback, for one or two players. **Mission one, the escape, can be played from the locked door to the Defence Force.**
An invented group, the Holy Brotherhood, holds an invented base, Camp Freedom, in a cyclone. You are a prisoner; Sergeant Zahra Idris unlocks the door.
Neither of you is armed. Take a weapon from a patrol, reach the armoury, send a warning from the tower, fight out through the east gate and drive a
Bushmaster to the link-up. With one player the game plays Zahra; with two, the second does. "Just drive" is the first step, a drive to an airstrip.

```
make native                          # once: the Capstan compiler
pip install ziglang                  # once: C to WebAssembly
sh research/keel-outback/build.sh    # build/outback.html, one file; open it. build/outback is the same for a server
sh research/keel-outback/check.sh    # play it with no page, then again in WebAssembly, and compare
```

The game opens on the wall of a cell and pauses on a wet map: both are `examples/shroud/menus`. The menu lists the keys; M turns the sound off. A gamepad or a touch screen will do. Two can play on one screen.

| File | What it is |
|---|---|
| `valley.cap` | The land: heights, the track, the creek, colours |
| `land.py`, `country.cap`, `land-near.jpg`, `land-far.jpg` | A real piece of the Kimberley: its heights and its colours from above, and what made them |
| `truck.cap` | The Bushmaster as a vehicle on `research/keel-physics` |
| `shapes.cap` | Boabs, gums, spinifex, rocks, termite mounds, a shed |
| `camp.cap` | Camp Freedom: walls, floors, doors, what stops a shot, and the way round it all |
| `men.cap` | Everybody on foot: walking, seeing, hearing, shooting |
| `mission.cap` | The seven steps of mission one, what is said, and starting again |
| `cast.cap`, `figures.cap` | How everybody is built, and how they stand and hold things |
| `gaits.cap`, `ways.cap` | How each of the nine stands and walks, by the rules everybody in Keel stands and walks by (`research/keel-athletes/lib/afoot.cap` at the commit in `people-from`), and how the game plays it. Running is the game's own until those rules cover it |
| `strides.sh`, `strides.py`, `programs/strides.cap` | Make `ways.cap` again; run it when `people-from` or the list of people changes |
| `people.cap`, `kit.cap` | Everybody made once from Keel's athletes (`research/keel-athletes`): body, face, hair, hands and cloth, laid out for a game, and what they wear over it |
| `people-from`, `people.sh` | The commit whose shared people (`research/keel-athletes`, `research/keel-hands`) everybody is made from, laid out in `build/shared-people` and not copied here. For newer people, write the newer commit there and build |
| `props.cap` | Outside shapes of three weapons and two doors |
| `game.cap` | The game, as `research/keel-live` asks for it |
| `heard.cap`, `noise.js` | What makes a noise, when and where; and how loud, from which side and how late it arrives |
| `sounds.cap` | Every sound, worked out once from what makes it: raindrops by size, plates, bubbles, broken air, a crooked lightning channel; boots, thunder and a room's echo come from `research/keel-physics` |
| `page.html` | The words round the picture, and which key does what |
| `programs/` | The checks, and the programs that draw the Bushmaster and the people once |

![The control tower at Camp Freedom, in the rain](images/tower.jpg)

![Behind the Bushmaster on the track, grass either side and sandstone ahead](images/first-drive.jpg)

## What is real and what is not

- **The land is a real piece of the Kimberley**, turned, and smoothed where the base and the track lie. The base, the track, the creek, every tree and the
  sandstone beside the track are invented, and no site or art of Aboriginal people is shown or named. Heights are made with Copernicus DEM, © DLR e.V.
  2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. Colours contain
  modified Copernicus Sentinel data 2026. The page gives the same credits.
- **The Bushmaster's outside** is `research/keel-twin/army/vehicles.cap`, from published pictures and sizes.
- **How she drives is invented to make a game**: weight, springs, engine, brakes, steering and grip. It says nothing about the real vehicle, and nothing
  here may be read as a test of it (`research/keel-twin/SCOPE.md`). No armour, weapon, sensor or damage is described.
- **Camp Freedom's layout is invented.** It is not taken from any base, and nothing in it is a real security arrangement.
- **The Holy Brotherhood is invented**, with no real group, leader, flag or scripture behind it. Its Arabic name does not appear in the game.
- **The weapons are props.** Each is an outline made by eye from openly published pictures: nothing inside, no maker's marks, no real sizes. Damage, recoil
  and spread are made-up numbers. Taking a man down is an animation, not instruction.
- Not connected with, or approved by, the Australian Defence Force.

## Nothing goes through anything

The Bushmaster, the trees and the ground are bodies of `research/keel-physics`, which keeps this rule for them. People are moved by the game, so
`clear_` in `mission.cap` keeps it for them: at the end of every tick whoever stands in a wall, the truck or somebody else is moved clear before anything is
drawn, and the check measures it at every tick of the whole mission. Whoever falls
turns as he goes to where he can lie clear of walls, the truck and the others on the ground (`falls_`), and the check looks at each of them once he is down. Not
covered yet: walking or driving over somebody who has fallen, the hands in the takedown, and what is held in the hands.

## Sound

Nothing is recorded. `sounds.cap` says which published formula each sound follows and which numbers are guesses. The door and the roof are flat plates that
stand in for real ones, the engine is a six-cylinder diesel in general, and the shots are plain pressure pulses with invented lengths that say nothing about
a real weapon. They have been checked by their pitches and loudness, and not yet by many ears. The player is `examples/shroud/menus/web/sound.js`.

## Opening on a phone

On a simulated 10 Mbit/s connection the menu is up in about 3 seconds from `build/outback`, against about 32 from the one file. The game itself and its small shapes come next, while
the menu is being read; then sound, the land's colours, and people and the truck close up, each put in as it arrives. Not yet timed on a real phone.

## Playing together

Everything is whole numbers and the game advances in equal steps, so the same presses make the same game anywhere. `check.sh` drives the whole track
natively and again in WebAssembly and compares every number shown, once a second of play. The whole mission is played the same way, by one simple hand and
by two. Two players far apart would need to send each other only what
they press. That connection is not built.

## What is not done

Everybody's words are on the screen only. The simple hand that plays the mission for the check says it can be finished, not whether
it is a good fight; people have to say that. Trees do not yet stand where the real ones do.
