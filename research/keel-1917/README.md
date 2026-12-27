# Keel 1917: where a shot goes

**Status:** experimental prototype for a game and a film about the Light Horse at Beersheba, 31 October 1917. Not a supported contract, and not for any use with a real weapon.

![Four flights](images/paths.png)

A library apart from the physics engine, all Capstan, in whole numbers: the same seed gives the same battle. How the weapons look, load and smoke is the arms session's work (`research/keel-arms`, #1268); this is only the flight.

```
Missile m=missile();  Chance c=chance(1917);
fired(m,rifle_303(),x,y,z,along,up,across,wander,c);          // hands that wander so many thousandths of a radian
while(m.flying){  m.on(240,wind_x,0,wind_z);  match(falls(usual(),met(m,figures),figures,c)){ ... }  }
```

| File | What it has |
|---|---|
| `lib/flight` | Four rounds of 1917; gravity, drag and wind; seeded chance and unsteady hands |
| `lib/outline` | Whether a shot met a man or a horse. Never where |
| `lib/battle` | The charge itself, by rules: 798 riders, three lines, a trench, and orders for both sides |
| `lib/rules` | What the game then says: unhurt, shaken, out of action, horse down |

## The charge

![The first line at the trench](images/charge.jpg)

The last two and a half kilometres, seen from above. The orders are the player's:

```
build/charge SEED GALLOP_AT APART OPENS RAISED LOWERED RIFLES GUNS WANDER
build/charge 1917 2000 365 1600 10 0 400 4 6
```

When to gallop, how far apart the lines ride, when the trench opens fire, how high its rifles are held, whether it brings them down as the horses close, how many rifles and machine guns, and how unsteady the hands. `programs/charge_film.cap` draws it; `programs/odds.cap` fights it many times.

| Mean of four battles | Riders out | Horses down |
|---|---|---|
| 400 rifles, sights left up | 364 | 135 |
| 400 rifles, sights brought down | 355 | 302 |
| 100 rifles, sights left up | 115 | 39 |
| 100 rifles, sights brought down | 89 | 80 |
| 400 rifles, sights left up, hands twice as unsteady | 166 | 103 |
| the same, four times | 73 | 61 |
| the same, eight times | 33 | 36 |

**It does not agree with history, and was not made to.** The Australian War Memorial counts [67 men killed and wounded](https://www.awm.gov.au/encyclopedia/beersheba), and about [70 horses died](https://www.anzacmemorial.nsw.gov.au/gaza-and-beersheba). With the orders it starts with, the game costs several times that. The table shows why no number here should be believed: the result hangs on how many rifles there were and how steadily they were held, and both are guesses. That one row comes near the real figures proves nothing. What holds in every pair is that leaving the sights up saves horses.

| Published | From |
|---|---|
| About 800 men, two regiments of three lines, 300 to 500 yards apart, 5 yards between men; bayonets in their hands; no wire; four machine guns taken | [Wikipedia](https://en.wikipedia.org/wiki/Battle_of_Beersheba_(1917)), after Gullett and others |
| The Turks "mostly fired high", and their sights "were never lowered below 800 metres" | Brigadier Grant, quoted by [HistoryNet](https://www.historynet.com/the-light-horse-takes-beersheba.htm) |

Assumed: the number of rifles, how often they fired, every pace, level bare ground, and when men in a trench give up. Left out: artillery, the guns and machine guns that helped the charge, dusk and dust, the reserve regiment, and the fighting in the trenches, where the Shrine of Remembrance says [most of the losses fell](https://www.shrine.org.au/light-horse-middle-east).

## The charge from the ground

![Part of the front line at the gallop](images/ground.jpg)

![One of them, close to](images/trooper.jpg)

The same battle, seen by somebody keeping pace with the line. Each rider is where `lib/battle` has him, on one of the twelve Walers of #1230, with the saddle and kit of #1233, the clothes of `keel-wardrobe` (`lib/light_horse`) and the bayonet and rifle of #1268, and is one of Keel's shared people from head to foot. The light is #1230's, for half past four on 31 October 1917. The films show the line 870 to 856 m from the trench. Nobody in this stretch is hit then.

| Program | What it does |
|---|---|
| `muster` | Writes down who was where, thirty times a second, and where bullets struck the earth |
| `backs` | Follows a horse's saddle and irons through one stride, at 24 moments, and the horse as a solid thing |
| `onto/measured` | Takes a trooper's measure from the shared person he is (`keel-athletes`, #1367; `lib/troop.cap` says which), so that he is seated as long in the leg and back as he is |
| `blade` | Hands over the bayonet and the rifle |
| `gallopers` | Seats a man over that back for three strides, and keeps the third |
| `onto/riders` | Puts that person in that seat (`lib/seated.cap`), the near hand shut on the reins and the off hand on the bayonet, and dresses him there with one call, `as_light_horseman`. Whatever is mended in Keel's people, clothes, hats or hair comes to him too |
| `arming` | Gives him the bayonet and slings the rifle |
| `fitting` | Brings out whatever is inside the horse, and keeps him at three levels of detail |
| `ground` | Draws. `ground.sh` runs all of these |

**How he sits** is worked out, not posed (`lib/seat.cap`). He is three weights on springs, driven by the horse's back a thousand times a second: hips on a seat that can push and not pull, a trunk that leans forward and is held by his back, and a hand on the end of an arm. His irons carry a quarter of him. At this gallop:

- his hips go up and down by about 120 mm with the horse (70 mm before the horse's gallop was set beside published measurements, and rose and fell further). They press 17 to 28 mm into the seat, and for 35 to 51 in a hundred of the stride are clear of it, by 5 to 20 mm. That he leaves it so often is worked out from the horse; no measurement of a rider sitting to a gallop was found to set it beside;
- he bends forward by 5 to 19 degrees, some men more than others, and rocks some 4 degrees either way at every stride;
- no two men sit alike: lean, seat, back and arm differ by lot.

Published: a seated body answers most to shaking near 5 times a second ([Toward and Griffin 2011](https://ui.adsabs.harvard.edu/abs/2011JSV...330..827T/abstract)). **Supposed:** how stiff a back and an arm are held, how far he means to lean, and what the irons bear. Nobody who rides has looked at it.

**Set beside photographs** on 26 December. All are in the Australian War Memorial, out of copyright, and none is kept here: [A03313](https://www.awm.gov.au/collection/C629), a light horseman in full kit; [P00153.025](https://www.awm.gov.au/collection/C228231), a signaller of the 1st Regiment in 1917; [P03723.001](https://www.awm.gov.au/collection/C986543), a line at the gallop, said to be the charge and probably taken again for a film early in 1918. The first two were measured from the side, by eye on the picture, to a few degrees:

| | A03313 | P00153.025 | Ours before | Ours now |
|---|---|---|---|---|
| Thigh below level | 61° | 38° | 55° to 62° | 57° to 63° |
| Lower leg back from upright | 4° forward | 12° | 18° to 21° | 9° to 14° |
| Toe above a level foot | 34° | 0° | about 10° | about 17° |
| Ankle behind the iron | 75 mm | 85 mm | 122 mm | 78 mm |
| Rein hand over the seat | 280 mm | 240 mm | 23 mm | 140 mm |
| Rifle, against the line of his back | muzzle 18° further back, butt hidden by his hip | none | in line with it, across his back | muzzle 22° further back, butt beside his hip |
| Rifle behind his shoulder | about 50 mm | none | against it | about 50 mm |

Both men stand still. A horse at the gallop stretches its neck, and a hand goes with it, so his is set between the old place and theirs; that is supposed. The line at the gallop is too far off to measure, but its men sit nearer upright than ours did, and their rifles stand up steeply behind their shoulders: so he now means to lean 11 degrees and not 19. `gallopers` says how each man comes out; `ground 2 2 1 1280 1 26 3` draws the first one square on, as somebody was photographed.

**His legs are solid,** and so is the horse: they are kept off it by #1225's rule, and a man with a leg more than 6 mm inside is not drawn.

**His neck** bends as #1331's athletes' do: the bend is shared among six joints, the head stands forward and tips back 59 degrees at most. So he can lean forward and still look ahead. His collar is let out to fit it, and his jacket raised over the slope from neck to shoulder, both by eye.

**Their rifles are slung.** "Their rifles were slung over their backs": the [Anzac Portal](https://anzacportal.dva.gov.au/wars-and-missions/ww1/military-organisation/australian-imperial-force/australian-light-horse). Each is laid on the back it is on, as a stiff thing on a round one, and its sling is drawn tight round him under the off arm. How it hangs is from the photographs above. **Supposed:** that its bolt is outwards. It does not slap his back as it would.

**The men are nobody.** Twelve were made up by lot, all grown. One is Aboriginal by choice: Aboriginal men served in the Light Horse, though the rules of the day were against it. Some look set, some afraid, some are shouting; what they feel is supposed. Six have moustaches.

A picture is refused if a rider is missing, if any part of a man near by is inside his horse, or if a hoof is more than 25 mm in the ground. Up to 15 mm of a hoof's toe dips as it rolls over; that is laid flat on the surface.

**Crude:**

- **Falls are not drawn.** A horse that goes down is left out, and one that loses its rider runs on alone. So only stretches where neither happens near by are fit to be filmed.
- **Every stride is the same.** A man's face, hands and blade do not change from one to the next.
- **Changing pace is wrong.** From trot to gallop the feet jump to new places, and a hoof slid 691 mm. At a steady gallop it is 4 mm.
- **Faces are a surface with colours on it.** Light does not go into the skin as it does in `keel-athletes`' own pictures, and brows, moustache and hair are shades on it, not hairs.
- **Close to, cloth has ragged edges,** where only what could be seen from one side was handed over.
- **Missing:** the lines behind, the trench and the town. The same twelve men and horses come round again.

## What it does not do

David allowed the flight of 1917 bullets and shells for this game on 24 December 2026. These stay out, whatever the source:

- any sum that finds how to aim, and any sight or range table;
- what a shot does to a body, a horse or a thing: no wounds, depth, energy on arrival or blood;
- fuzes, bursts, blast and fragments;
- weapons now in service.

**The odds in `lib/rules` are made up for play.** They come from no record and say nothing about real bullets.

## Checked

`research/keel-1917/check.sh`, after `make native`: about fifteen minutes, most of it two riders: 48 checks.

| Check | Got | Known |
|---|---|---|
| no drag, 100 m/s at 45 degrees | 1,019.716 m | v^2/g |
| one Cd at every speed, distance in a second | 584.178 m | 584.180 m, ln(1 + k v t)/k |
| aside in a wind of 4 m/s | 0.859264 m | 0.859267 m, Didion's rule |
| 240 steps a second against 3,840 | 754.88 m | 754.20 m |
| hands set to wander 3 thousandths | 2.997 | 3 |
| a man on a horse that stands sinks into the seat | 8.172 mm | 8.172 mm, his weight over the spring |
| shaken 15 mm, 1.9 times a second, he goes | 1.164 times as far | 1.164, one weight on one spring |
| pushed to and fro at the hips, his trunk rocks | 8,288 millionths of a radian | 8,269, a sprung stick on its end |
| a hoof on the ground, 34 horses at the gallop | slides 4 mm at most | 0; #1230 allows 25 thousandths of the horse's height |

A head has no hole in it but where the neck ends under the collar, and is 154 mm across.

It also checks that a bullet at 744 m/s steps over nobody, that the nearer of two is met, that the rules keep their odds, and that flying allocates nothing. **These show that the sums are right. The flights have not been compared with any real firing.**

## Where the numbers come from

| | Weight | Speed | From |
|---|---|---|---|
| .303 Mark VII | 11.3 g | 744 m/s | [Harrington Museum](https://harringtonmuseum.org.uk/?p=333), 174 grains and 2,440 ft/s |
| 7.65 mm, rifle of 1903 | 13.65 g | 650 m/s | Wikipedia: [the cartridge](https://en.wikipedia.org/wiki/7.65%C3%9753mm_Mauser), [the rifle](https://en.wikipedia.org/wiki/Mauser_Model_1903). A lighter, faster bullet came later; which was at Beersheba is not known here |
| 18-pounder | 8.4 kg | 492 m/s | [Wikipedia](https://en.wikipedia.org/wiki/QF_18-pounder_gun) |
| 77 mm | 6.85 kg | 465 m/s | [Albert County Museum](https://www.albertcountymuseum.com/ww1-77-cmfk96-na-1); [Ordnance Society](https://ordnancesociety.org.uk/wp-content/uploads/2016/11/wwi-ottoman-empire-artillery.pdf) |

Read in search extracts, not page by page. **Assumed:** how drag changes with speed (one rough curve for bullets, one for shells), the bullets' width, the sizes of men and horses, and every rule of the game.

## Still crude

- Level earth only: no trenches, banks or cover.
- Spin, thinner air higher up and tumbling are left out.
- The 13-pounder is missing: no figures for it were looked up.
- Machine guns are a rifle's round fired often; the game must do the firing.
- The battle is a board seen from above. The orders are given once, before it starts; you cannot change them as it runs, and there is no window to play it in yet. The town, weapons and sound of the other sessions are not joined to it.
- Riders know only their line and the fallen in front of them. They never turn back, bunch or lose heart.
