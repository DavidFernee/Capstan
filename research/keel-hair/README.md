# Keel hair

**Status: an exceptionally early draft.** Stacked on #1225 (cloth), which is stacked on #1219. Not a supported contract, not for a train, and expected to change
throughout. Nobody who cuts, dresses or studies hair has looked at it.

Hair for Keel's people, a hair at a time: how it is cut and dressed, how each kind of it hangs, and what weather does to it. All Capstan: no C host, shader,
graphics card, picture or model from outside.

![Straight, loosely curled, tightly coiled and tied back](images/portrait.jpg)

*By `studio` lamps: `programs/portrait.cap`.*

![Eight types of hair in four kinds of weather](images/weather-1.jpg)

*The same cut, 38 to 44 cm long pulled straight, on the eight types of hair from straight (left) to tightest coils (right). Rows: a room; 40 minutes at 33 degrees and 92 percent
humidity; 40 minutes of downpour; a gale. Nobody set how short each looks: a coil is that much shorter than its hair.*

![Four more](images/weather-2.jpg)

*Very dry air; snow; hard frost; spray at sea.*

## What was here before

| Where | How hair is drawn | What it lacks |
|---|---|---|
| #1219 `people/hair` | Ribbons, a lock each, painted by a shader; nine styles; three kinds of beard and four moustaches | One lock is one flat ribbon, so it looks cut from paper close to. Wind is a wobble in the shader. Water does nothing |
| #1225 `keel-cloth` | The same ribbons, with gaps painted between strands | The same. Its weather reaches the clothes and not the hair |
| #1223, #1243 `keel-medical` | True single hairs, traced by light | Cropped hair, brows and lashes only; a hair is a plain glossy bar; nothing moves |
| #1230 `keel-twin` | Manes and tails of guide hairs that settle over the horse, thousands grown between | Each moment is found afresh, with no motion carried on; weight and wind are set by hand |

Nothing in those is changed. This library draws the hair in place of #1219's when it is asked to; the guide-hair idea is the one #1230 uses.

## Use it

```
Person p=person_from(23);p.hair.beard=0;Outfit o=dress(p);o.stand(rest_joints());
Head_ h=dry_hair(hair_type(5).coloured_as(dye(7)));                    // ringlets, auburn
Hairdo d=do_hair(skull_for(o),find_style("Long layers"),h,18);
h.live(downpour(),3600);d.weathered_so();d.live(downpour(),100);       // an hour of rain, then a second of it blowing
png_write(here,"hello_hair.png",portrait_of(d,downpour(),head_view(d,330,440,400,500)));
```

| To choose | Write |
|---|---|
| A style | `find_style("Box braids")`; `style_number(4211)`, one of 12,461; or your own: `cut("Mine",LOOSE,120,300,320,300,260).parted(-30).fringed(CURTAIN)` |
| Hair | `hair_type(1)` to `hair_type(8)`; then `.coarse()` `.fine_()` `.thickly(130)` `.coloured_as(dye(7))` `.grey(40)` `.worn(600)` |
| Weather | Keel cloth's: `fine` `breeze` `gale` `downpour` `hard_frost`. Here: `snowfall` `sea_spray` `sticky_heat` `dry_heat` `sea_fog` `drizzle` |
| Light | `portrait_of` uses the weather's own sun and sky; `portrait_in(d,w,f,studio(330))` lights a portrait with soft lamps |
| Time | `h.live(w,seconds)` for what weather does to the hair; `d.live(w,hundredths)` for how it moves; `d.moved(ax,ay,az,spin)` for a head that jerks or turns |

## The styles

![Some of the named styles](images/styles-2.jpg)
![Braids, twists, locs, rows, knots and afros](images/styles-3.jpg)
![Shaped curls, and styles of their time](images/styles-4.jpg)

**187 named styles** in nine families, and **12,461** when each is worn in every parting, fringe, length and finish that makes sense for it. So the thousands are
variations on 187 cuts, not thousands of separate designs. Any of them can go on any of the eight types of hair, in any colour, which is not counted.
`programs/list_styles.cap` prints them.

The names are in common use. The cuts are ours, from general knowledge of what each name means; none is taken from a picture, a book or a person.

## How it works

| File | What it has |
|---|---|
| `lib/fibre` | One hair: its thickness, weight, stiffness, curl and colour, and how water changes them |
| `lib/curl` | How far a curl opens under a pull: the helix that costs least energy |
| `lib/weathered` | Water in the hair and on it, ice, rime, snow, salt, sunshine; how long a set lasts |
| `lib/rod` | A lock as an elastic rod that keeps its length, solved for all its joints at once |
| `lib/scalp` | Where hair grows, and the head, neck, shoulders and clothes that it lies on |
| `lib/tail` | How a ponytail spreads: the equation of Goldstein, Warren and Ball |
| `lib/style`, `lib/catalogue` | What a style is; all of them |
| `lib/groom` | Makes a style on a head, moves it, and grows the single hairs |
| `lib/fibre_light` | Light on one hair: glancing off, going through, and coming back coloured |
| `lib/draw` | The picture |

A few hundred locks are worked out as rods. Between them grow the hairs: about 20,000 to 35,000 are drawn at 400 dots across, each standing for a few, so that they hide what 100,000 would.

A picture first finds which piece of which hair is nearest at each small dot, and lights only those. While hair is dressed it is kept off the face, each lock to its own side of the parting; in the wind it is not.

## What is measured, and what is judged

**Read in a published source, and used as given**

- Water taken up at 12 to 85 percent humidity: *J. Soc. Cosmet. Chem.* 33 (1982), Table IV.
- Stiffness in twisting at five humidities: *J. Soc. Cosmet. Chem.* 18 (1967), Table I. Stretching stiffness dry over wet, 2.7: *ibid.* 38 (1987). About 4 GPa in a room; weight of about 65 µg/cm; the ponytail equation and its constants: Goldstein, Warren and Ball, *Phys. Rev. Lett.* 108, 078101 (2012).
- That there are eight types of curl: Loussouarn and others (2007). That types VII and VIII curl within 0.98 cm and V and VI do not: *PLoS ONE* 12(6) e0172834 (2017).
- Hair density and cross-section by population (161 to 226 to the square centimetre): the review at PMC7187942. They guided the figures for each type, which are not a table from any paper.
- How light scatters: Marschner and others (2003). Pigment: d'Eon and others (2011), by way of pbrt.

These were read as abstracts, single pages or extracts, not whole papers.

**Judged here, with no source for the number**

- Where each type's curl lies within its range; how many times shorter it is than its hair.
- How long a set lasts at each humidity. That it goes faster in damp is published; the times are not.
- How much film hair holds, how fast it freezes and thaws, how salt stiffens it, below what humidity it charges.
- How much of the wind reaches a hair inside a lock. It is worked out from the weight and size of a head of hair, not measured.
- How much hairs in a curl hold one another's curl: a lock is taken to open as though each hair were twice (loose curls) to five times (coils) as stiff.
- How far tight coils hold one another up; how much air hair keeps between hairs; how hairs gather in wisps.
- Swelling by a seventh when wet, and White's law for the drag of a cylinder, are general knowledge and were not looked up.
- All the colours' pigment.

## Checked

`programs/checks.cap`, 69 checks:

| What | Result |
|---|---|
| A hair held level, 20 to 30 mm, in 20 to 36 pieces: sag of its tip | Within 8% of beam theory. In 9 pieces, 22% too much |
| Swing of a limp hanging hair | Within 5% of theory |
| Lean in a steady wind, three speeds | Within 3% |
| Length over which a hair bends under its own weight | Within 12 mm of the published 50 |
| A curl under a small pull | As a coil spring |
| Light coming back from a hair, ten colours | Never more than fell on it (to 1%); all of it, if there is no pigment |
| Water, through seven weathers and then drying and freezing | Every milligram accounted for |
| Curls put in with heat, after two hours | 99% left at 30% humidity, 69% at 72%, 6% at 86%, none at 100%. This follows from our own times above; it is not evidence for them |
| The catalogue | No two styles alike, no two described alike |
| Eight types in eleven weathers | No lock stretched by more than 4%; no joint more than 3 mm inside the head |
| The same hair in the same wind | The same to the last place |

`programs/sweep.cap` made **all 12,461 styles** on one head, the types of hair taken in turn: **none at fault**. In the first draft 114 were, waist- and hip-length hair pressed into the head; the limits are the same. It
looks for locks past their own length, more than one joint in 200 over 3 mm inside the head, and styles with almost no hair. It does not look at whether a style looks like its name. `check.sh` makes one in a hundred of them; `check.sh all`, every one.

`hello_hair`, one 400 by 500 picture after an hour of rain, takes 10 seconds with the native compiler's code (20 to 21 in this library's first draft, on the same machine) and 4 with the C back end's. The two back ends' pictures of it are the same to the last byte.

None of this says that the pictures look like real hair. That has only been judged by eye, by the session that wrote it.

## What is wrong with it

- **No comparison with photographs or film of real hair**, in any weather.
- **Hair does not feel hair.** Locks are kept apart by adding up the room hair takes, not by touching. They can pass through one another, and hair does not tangle, knot or mat.
- **Loose curls are held up by a judged figure**, not by hairs that touch.
- **Nobody tucks hair behind an ear.** With some fringes, a thin veil of long hair still hangs across the face.
- **Long coils** (types VII and VIII) stand out in odd clumps where a parting pushes them aside.
- **Brows do not take the hair's colour.** They are painted on the skin in #1219's.
- **Weather changes the hair, then it is settled anew.** Drying, curling up and frizzing are not yet seen happening. Water does not run down hair, and rain does not know what is sheltered.
- **Braids, buns and knots are one rope each.** They do not come loose, and weather hardly changes their look. They do not touch one another or the shoulders well.
- **Beards are not done.** They are left to #1219, and `p.hair.beard=0` must be set, because this library removes #1219's hair and beard together.
- **No hats, helmets, scarves or hands.** The head and body do not move, though the hair can be told that they did.
- **Wind can lay thin strands across the brow**, most visibly in tight coils (type VII in sea spray, above).
- **Black hair loses its strands** in dull light, and reads as a flat shape.
- **Coarse near the root.** A lock of 9 joints sags a fifth too much.
- **Far from live speed.** See the times under Checked.
- The head, eyes and brows are #1219's and #1225's; the jagged edge under the jaw is theirs too.
- `lib/draw` is the fourth renderer in Keel. There should be one.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. Everybody drawn is one of #1219's grown, clothed, invented people.
