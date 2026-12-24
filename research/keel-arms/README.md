# Keel arms

**Status:** research prototype, stacked on #1230. Not a supported contract.

The rifles, bayonets, revolver, machine guns and field guns of both sides at Beersheba on 31 October 1917, for the recreation of the Light Horse charge. They load, fire, recoil and smoke. All Capstan; new files only, and nothing in `research/keel-twin/` is changed. **Outward shape only:** [SCOPE.md](SCOPE.md) says what is left out.

![Loading, firing, smoke and bursts](images/moments.jpg)

Films: [13-pounder](films/13-pounder.mp4), [shells bursting](films/bursts.mp4), [Lee-Enfield](films/lee-enfield.mp4), [Webley](films/webley.mp4), [Vickers](films/vickers.mp4).

![A light horseman's arms](images/light-horse.jpg)
![The Ottoman infantryman's](images/ottoman.jpg)
![The Webley](images/webley.jpg)
![Machine guns](images/machine-guns.jpg)
![Field guns](images/field-guns.jpg)
![Hooked up, at half past four](images/hooked-up.jpg)

## What there is

| | |
|---|---|
| Light Horse and horse artillery | Lee-Enfield Mark III*, 1907 bayonet (in the hand, fixed, and its scabbard), Webley Mark VI, Hotchkiss Mark I, Vickers on its tripod, 13-pounder, its limber, and the two hooked up |
| Ottoman garrison | Mauser 1903 and its bayonet, Maxim MG 08 on its sledge, Krupp 77 mm |

## Use it

```
Weapon p=bayonet_1907();                                    // p.s is a core/mesh Soup; p.hold, p.fore, p.rest: hands, shoulder or ground
Soup s=in_millimetres(p,p3(x,y,z),yaw,pitch,roll);          // for the scenes of #1230, #1233 and #1240
Moment m=gun_drill_at(THIRTEEN,ms);                         // the gun at that moment: m.s, m.shots, m.kick, m.back
Smoke k=smoke(wind);  k.from_field_gun(muzzle,way,ms-m.shots[0],seed);  k.shrapnel(at,way,since,seed);  k.high_explosive(at,since,seed);
```

- **Meshes are in tenths of a millimetre**; `in_millimetres` gives whole ones. Muzzle at -x, up +y, right hand side -z.
- Every moment is worked out from the time alone, so any frame can be drawn without the ones before.
- `programs/firing.cap WHAT MS SAMPLES WIDE` draws a moment, `firing length` prints each drill's length and shots, and `programs/plate.cap VIEW SAMPLES WIDE` draws a still.

## How the smoke works

Smoke is a cloud of puffs with noise in them, and light is followed through it, so it is shaded, casts shadows and is lit by the flash. A puff keeps its smoke, thinning as it widens. Thrown, its distance goes as the fourth root of time; warm, its height goes as the square root. The checks hold it to all three.

## For other sessions

- **Sound (#1247):** `firing length` prints when each shot is, in ms. The burst scene's shells are at 0.4, 1.5, 2.3 and 3.4 s.
- **Cloth (#1225) and tack (#1233):** `p.hold` and `p.fore` are for hands. The rifle hangs across the back in `programs/together.cap`.
- **Buildings (#1240):** only this library's own renderer draws the smoke. `Smoke.l` is a plain list of puffs that another could read.

## Checked

`research/keel-arms/check.sh`: 103 checks, and one that it builds and lies right with #1230's horses. Overall lengths against published ones, recoil and rates of fire against published ones, breeches shut while a barrel moves, every part back where it began, and the smoke's laws.

## Known limits

- **No armourer, gunner or historian has looked at it**, and nothing was compared with photographs of a particular piece. Most shapes are by eye: [SOURCES.md](SOURCES.md).
- No hands or crew. Guns load themselves.
- Smoke does not swirl: its shape is noise that grows with it. There is no blast wave, crater or heat shimmer.
- Whether the Australian Mounted Division's batteries had 13-pounders by then is supposed, and so is the MG 08 as the garrison's gun.
- Older Ottoman rifles, British howitzers, grenades and aircraft are not here.
- **Pictures** have grain, most of all in the films. Every frame is drawn by Capstan; ffmpeg joined the films and smoothed their grain, and the picture sheets were put together outside Capstan.
- Not live: ten seconds to a minute for a small film frame. Not in CI, nothing proved in HOL, and the full suite and the C back end were not run.
