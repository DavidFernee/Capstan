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
| `lib/rules` | What the game then says: unhurt, shaken, out of action, horse down |

## What it does not do

David allowed the flight of 1917 bullets and shells for this game on 24 December 2026. These stay out, whatever the source:

- any sum that finds how to aim, and any sight or range table;
- what a shot does to a body, a horse or a thing: no wounds, depth, energy on arrival or blood;
- fuzes, bursts, blast and fragments;
- weapons now in service.

**The odds in `lib/rules` are made up for play.** They come from no record and say nothing about real bullets.

## Checked

`research/keel-1917/check.sh`, after `make native`: a few seconds.

| Check | Got | Known |
|---|---|---|
| no drag, 100 m/s at 45 degrees | 1,019.716 m | v^2/g |
| one Cd at every speed, distance in a second | 584.178 m | 584.180 m, ln(1 + k v t)/k |
| aside in a wind of 4 m/s | 0.859264 m | 0.859267 m, Didion's rule |
| 240 steps a second against 3,840 | 754.88 m | 754.20 m |
| hands set to wander 3 thousandths | 2.997 | 3 |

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
- No battle yet: no riders, no lines, no orders.
