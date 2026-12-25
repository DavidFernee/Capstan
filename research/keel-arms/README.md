# Keel arms

**Status:** research prototype, stacked on #1230. Not a supported contract.

The rifles, bayonets, revolver, machine guns and field guns of both sides at Beersheba on 31 October 1917, for the recreation of the Light Horse charge. They load, fire, recoil and smoke. All Capstan; new files only, and nothing in `research/keel-twin/` is changed. **Outward shape only:** [SCOPE.md](SCOPE.md) says what is left out.

![Loading, firing, smoke and bursts](images/moments.jpg)

![Light horsemen at a Vickers, and the garrison's Maxim and Krupp](images/crews.jpg)

Films: [a gun and its crew](films/crew.mp4), [light horsemen at a Vickers](films/vickers-crew.mp4), [the garrison's Maxim](films/maxim-crew.mp4), [the garrison's Krupp](films/krupp-crew.mp4), [13-pounder](films/13-pounder.mp4), [18-pounder](films/18-pounder.mp4), [Krupp](films/krupp.mp4), [shells bursting](films/bursts.mp4), [Lee-Enfield](films/lee-enfield.mp4), [Mauser](films/mauser.mp4), [Webley](films/webley.mp4), [Hotchkiss](films/hotchkiss.mp4), [Vickers](films/vickers.mp4), [Maxim](films/maxim.mp4).

![The crew of a 13-pounder, loading and firing](images/crew.jpg)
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
| The British infantry divisions' artillery | 18-pounder |
| Ottoman garrison | Mauser 1903 and its bayonet, Maxim MG 08 on its sledge, Krupp 77 mm |

## Use it

```
Weapon p=bayonet_1907();                                    // p.s is a core/mesh Soup; p.hold, p.fore, p.rest: hands, shoulder or ground
Soup s=in_millimetres(p,p3(x,y,z),yaw,pitch,roll);          // for the scenes of #1230, #1233 and #1240
DrillMoment m=gun_drill_at(THIRTEEN,ms);                    // the gun at that moment: m.s, m.shots, m.kick, m.back
Smoke k=smoke(wind);  k.from_field_gun(muzzle,way,ms-m.shots[0],seed);  k.shrapnel(at,way,since,seed);  k.high_explosive(at,since,seed);
```

- **Meshes are in tenths of a millimetre**; `in_millimetres` gives whole ones. Muzzle at -x, up +y, right hand side -z.
- Every moment is worked out from the time alone, so any frame can be drawn without the ones before.
- `programs/firing.cap WHAT MS SAMPLES WIDE` draws a moment, `firing length` prints each drill's length and shots, and `programs/plate.cap VIEW SAMPLES WIDE` draws a still.

## The crew

`lib/crew.cap` says where each man is at any moment of a gun's drill: four at the 13-pounder, 18-pounder and Krupp, two at the Vickers and the Maxim. They are dressed and bent to it by `dressed/muster.cap`, built with #1225's clothes, and come back as files that `programs/firing.cap` draws beside the gun. `dressed/crew.sh` does it all.

Nobody is in the way of a barrel as it runs back: the checks hold every hand and chest clear of it, and every drawn point of the men in the films of the 13-pounder and the Krupp was measured against it. The Krupp's breech slides out to the right, into where a man on that seat would be, so its breech number kneels behind it.

## How the smoke works

Smoke is a cloud of puffs with noise in them, and light is followed through it, so it is shaded, casts shadows and is lit by the flash. A puff keeps its smoke, thinning as it widens. Thrown, its distance goes as the fourth root of time; warm, its height goes as the square root. The checks hold it to all three. Its billows are three sizes of noise belonging to the whole cloud, which the wind carries and which turn over as it climbs.

## How a picture is made

`lib/bench.cap` follows light from the eye. The lens has a width, so what is nearer or farther than the piece is out of focus, and the shutter stays open for five milliseconds while what moves slides across it, so that it smears. A wavelet filter then takes the grain out, stopping at edges of shape, facing and brightness, with smoke treated separately. At six looks to a point it comes 44% nearer to a long exposure than the bare film, and keeps the light within 0.7%.

## For other sessions

- **Sound (#1247):** `firing length` prints when each shot is, in ms. The burst scene's shells are at 0.4, 1.5, 2.3 and 3.4 s.
- **Cloth (#1225):** thank you; the crew are yours, unchanged.
- **Cloth and tack (#1233):** `p.hold` and `p.fore` are for hands. The rifle hangs across the back in `programs/together.cap`.
- **Buildings (#1240):** only this library's own renderer draws the smoke. `Smoke.l` is a plain list of puffs that another could read.

## Checked

`research/keel-arms/check.sh`: 130 checks, and one that it builds and lies right with #1230's horses. Overall lengths against published ones, recoil and rates of fire against published ones, breeches shut while a barrel moves, every part back where it began, the smoke's laws, the crew's reach, speed and distance from the gun, and the filter against a long exposure.

## Known limits

- **No armourer, gunner or historian has looked at it**, and nothing was compared with photographs of a particular piece. Most shapes are by eye: [SOURCES.md](SOURCES.md).
- The rifles, the Webley and the Hotchkiss still load themselves, and the men who bring up shell are not drawn. Hands close but do not wrap round what they hold, and a shell can cut into a sleeve.
- Smoke billows but is not a simulation of moving air. There is no blast wave, crater or heat shimmer.
- That the garrison's machine guns were MG 08s is supposed. A photograph of Ottoman gunners in New Zealand's archives is captioned MG 09, the pattern made for export.
- The 18-pounder is the 13-pounder with a longer, thicker barrel and springs. Its carriage differed in ways not drawn.
- Older Ottoman rifles, British howitzers, grenades and aircraft are not here.
- **Pictures** are drawn and cleaned by Capstan. ffmpeg joined the films and steadied what flicker was left between frames, and the picture sheets were put together outside Capstan. The filter can blur fine wear.
- Not live: half a minute to over a minute for a small film frame. Not in CI, nothing proved in HOL, and the full suite and the C back end were not run.
