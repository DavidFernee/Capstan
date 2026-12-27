# Keel hair

**Status: an exceptionally early draft.** Stacked on #1225 (cloth), which is stacked on #1219. Not a supported contract, not for a train, and expected to change
throughout. Nobody who cuts, dresses or studies hair has looked at it.

Hair for Keel's people, a hair at a time: how it is cut and dressed, how each kind of it hangs, and what weather does to it. All Capstan: no C host, shader,
graphics card, picture or model from outside.

![Long and straight; short with a full beard; an afro and a boxed beard; tied back](images/portrait.jpg)

*By `studio` lamps: `programs/portrait.cap`.*

![Eight types of hair in four kinds of weather](images/weather-1.jpg)

*The same cut, 38 to 44 cm long pulled straight, on the eight types of hair from straight (left) to tightest coils (right). Rows: a room; 40 minutes at 33 degrees and 92 percent
humidity; 40 minutes of downpour; a gale. Nobody set how short each looks: a coil is that much shorter than its hair.*

![Four more](images/weather-2.jpg)

*Very dry air; snow; hard frost; spray at sea.*

## The heads

They are #1289's sculpture, not a new face: `face/` is a copy of its files as they stood at `21655098`, credited, with 20 names changed that the game's files have too. It is a copy because #1289 is built on the medical library, which is not built into the game. `lib/sculpt` puts one on each of #1219's people: as old, as dark, and man or woman as they are, and the rest from their own number. Or make your own: `skull_with(o,sculpt_of(o.wearer_(),p,anybody(4711),feeling))`.

- **The neck** is set out as the neck session's is (#1331, #1341): a leaning column, and round it sternomastoid, splenius, trapezius, scalenes, straps and windpipe, from bone to bone. It is a still neck: none of #1341's movement is here.
- **The skin** seen is traced on the sculpture itself, not on a mesh. Light is spread under it, red the furthest; shadows are soft, and come from the head's own shape and from the hair.
- **The eyes** look at whoever is looking.
- Nobody pictured is real. As in #1289, nobody can be made under eighteen, and nothing here can tell where a real person is from.

## How it falls

- **Hairs gather twice:** into wisps, and wisps into locks a finger wide. A lock stands a little out from its neighbours, sways as one, and in loose hair its wisps wave
  together, so waves run across a head instead of breaking up into frizz.
- **An afro is a ball,** shorter towards the hairline, whatever head it grows on.
- **Fringes know their side.** Curtains part round the eyes; a swept fringe goes over to one side.
- **Combed short hair lies to the head,** and curls hang where they used to stand out in wings.
- **Hairlines are soft:** thinner and shorter hairs at the edge, and with tied styles a few loose ones (`STRAY_HAIR`), at most 4 in 100 and within 20 mm of the head.

## Ties

![Ponytails, pigtails, plaits and a crown plait](images/ties.jpg)

Tied hair keeps to the side it came from, draws in over its last few centimetres, turns, and goes through a band that bites into it. Below, a tail springs open in locks with loose ends, by the ponytail equation; a plait is held at both ends. A tie at the height of an ear goes behind it, and hair that grows before the ear is tucked over it. A bun sits on the head by a narrow neck: hair lies close all the way to it and goes in underneath.

Until now the weave of every plait and twist in the library was drawn sixteen times too long, so that plaits looked like straps. That was a mistake in units, and is mended.

## What was here before

| Where | How hair is drawn | What it lacks |
|---|---|---|
| #1219 `people/hair` | Ribbons, a lock each, painted by a shader; nine styles; three kinds of beard and four moustaches | One lock is one flat ribbon, so it looks cut from paper close to. Wind is a wobble in the shader. Water does nothing |
| #1225 `keel-cloth` | The same ribbons, with gaps painted between strands | The same. Its weather reaches the clothes and not the hair |
| #1223, #1243 `keel-medical` | True single hairs, traced by light | Cropped hair, brows and lashes only; a hair is a plain glossy bar; nothing moves |
| #1230 `keel-twin` | Manes and tails of guide hairs that settle over the horse, thousands grown between | Each moment is found afresh, with no motion carried on; weight and wind are set by hand |

Nothing in those is changed. This library draws the hair in place of #1219's when it is asked to; the guide-hair idea is the one #1230 uses.

## On other heads

![Twelve people of keel-athletes, each in the hair that the library picked for them](images/shared-heads.jpg)

*`onto/heads.cap`, by the light tracer of `research/keel-athletes`: twelve people from their numbers alone, aged 20 to 65. Nobody chose their styles.*

A drawn ribbon stands for several hairs, so a white one is not all white, and a braid or loc has one tone all through. That needs a camera that mixes grey into a hair's colour by its share. `hair_look` in their `lib/paints.cap` does so from after `05c7d479`; before that it picked white or not afresh along each hair, and braids sparkled.

The hair does not need #1219's people. `onto/any_head` takes any head and body as triangles, with the heights of its chin, mouth, nose and crown, and where its hairline runs. `onto/athlete` does that for the people of `research/keel-athletes`, whose head is Keel's shared one (`research/keel-visage`, #1367):

```
Haircut c=find_style("Short, brushed up in front");Brows b=full_brows();                // or natural_brows()
roots_painted(head,sculptor,c,b,520);                                                   // after their paint_head: the skin under hair, brows and stubble. 520 with stubble, 200 for a shaven man, 0 for a woman
Skull k=skull_for_cut(clay,sculptor,worn,c);                                            // worn: their clothes, for long hair to lie on
camera.stand(hair_on(k,sculptor,c,dry_hair(hair_type(2)),0x4A3629,seed,p3(0,0,0)));
camera.stand(face_hair_on(head,sculptor,clay,b,8,0x4A3629,0,seed));                     // brows, and stubble 0.8 mm long
```

**Hair grows out of the skin (`onto/face.cap`).** One line, `grows_in`, says where hair begins. The colour of the skin, the hairs and how they thin, shorten and grow finer over the last 13 mm (6 on a buzz cut) all go by it. A cut can set it back over the temples (`set_back`) and say how low it comes before the ears (`burned`). Brows are single hairs in short pieces, up at the inner end and over at the outer. Stubble is some 8,000 hairs, placed by the area of skin, as thick as a beard's. `skull_on` is still there for a cut that leaves the line alone.

A portrait must be focused on the eyes. Focused on the middle of the head, at a wide stop, the face is smeared by millimetres and none of this can be seen.

Or let the library choose. Say first where somebody's people come from, by the 15 places of `research/keel-visage` (`lib/folk`), and let face, skin and hair all follow from that:

```
Hair_of h=hair_from(EAST_ASIA,EAST_ASIA,woman,age,melanin,seed);                        // two different places for mixed parents; the same person has the same hair every time
if(plays){h=tied_for_sport(h,woman,seed);}                                              // long loose hair tied back, and no fringe in the eyes
roots_painted(head,sculptor,h.cut_,h.brows,520);                                        // h.brows: brows and beard to match
camera.stand(face_hair_on(head,sculptor,clay,h.brows,8,h.rgb,0,seed));
camera.stand(hair_on(k,sculptor,h.cut_,h.is_,h.rgb,seed,p3(0,0,0)));
```

A place moves the odds and settles nothing, and people from every place differ among themselves. It sets how likely each of the eight types of hair is, how thick and how many the hairs are, their colour, how thickly the beard grows and where, and how full the brows are; brows and stubble curl as the hair does. Styles are ones that such hair is worn in, and small braids, twists, locs and cornrows go only to people whose own they are. It cannot tell where a real person is from, and must not be used to try. `hair_of(woman,age,melanin,seed)` is for whoever knows only how dark the skin is: it picks a place where that is usual, and then its hair. Before, it chose curl from skin alone, and gave many faces hair from another part of the world.

**What stands behind the numbers.** `onto/origins.cap` makes 2,000 people for each place:

| | Published | Ours |
|---|---|---|
| Europeans: straight, wavy, curly, in 100 ([Medland and others 2009](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2775823/)) | 45, 40, 15 | 46, 39, 14 (northern) |
| Africans: curly or tighter, in 100, of only 39 people ([cited here](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6894537/)) | 95 | 99 west, 91 east, 98 southern |
| Solomon Islanders with fair hair, in 100 ([Kenny and others 2012](https://doi.org/10.1126/science.1217849), worked out from how common the gene is) | about 7 | 7 |

Hairs to the square centimetre are from [Birnbaum and others 2017](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6219221/) and [this review](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7035527/). Thickness lies between two surveys that disagree (Lasisi and others 2016, and [this one](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7187942/)). That Chinese men's beards are thinner and lie mostly round the mouth is from [Wu and others 2012](https://doi.org/10.1111/j.1365-2133.2011.10785.x). **The rest is judged by us:** how the eight types are shared out within those figures, most colours, most beards, all brows, and which styles come up. No survey was found for First Nations Australia, Polynesia or the First Nations of the Americas, and those rows most need somebody who knows.

`onto/picks.cap`, over 4,000 people of every skin: 78 cuts, 1,885 different heads of hair, the commonest cut on 155 people, nobody grey before 27.

**Ten styles are held back.** All 100 that the picker could give, counting those for women and for men apart, were drawn on keel-athletes' heads and sorted by eye, and about 40 were not good enough. Most were mended. A shared person is never given these until they are: French plait, Bantu knots, starter locs, undercut, curtains, two-block, mop top, large afro, big curls and rounded curls. They can still be asked for by name.

For somebody far from the camera, `hair_far` draws one hair for every `few`, and wider, so that the skin stays covered; `ribbons_every` does so for hairs already grown.

For a film, keep one `Hairdo`, step it with `moved` and `live`, and stand `ribbons_of(d.grown(130,seed),sculptor,rgb,seed)` for each picture, with the same seed. The fashion library (#1361) swings its runners' ponytails so.

**Somebody who moves (`onto/swings.cap`).** A person of keel-athletes who is made once and carried from pose to pose had their hair carried whole with the head, so a plait stayed stiff and stood out sideways when they went down. Now:

```
Swinger w=swinging(hairdo,sculptor,rig,rgb,seed);     // once, in the pose they were made in
w.on_ground(0);w.beside(other_rig);                   // where the ground is, and anybody close
Carved c=w.at_rig(rig,40);                            // for each picture, in order: 40 ms after the last
```

The hair is left where it is in the world while the head moves under it, so its lag and swing are worked out and not put in by hand. It lies on the head and trunk as they were made, on arms, neck and shoulders as rounded rods, and on the ground. How soon a swing dies away, and how thick those rods are, is judged by us and not measured. Hairs are fewer and drawn in longer pieces than for a still, which takes about a second a picture; `w.finer()` draws as many as a still and takes about ten times as long.

`onto/swing_checks.cap` runs one woman at 3 m/s, stops her dead, and throws her on her side, 6.4 s in all:

| | Single plait | Ponytail | Long layers |
|---|---|---|---|
| Hairs through the body, in 20 poses | 0 of 175,800 | 30 of 173,160 | 316 of 170,520 |
| The worst pose, in 1,000 hairs | 0 | 1 | 15 |
| Its end hangs below where it is held | 447 mm | 322 mm | 485 mm |
| Left behind on setting off | 405 mm | 272 mm | 435 mm |
| Runs on after the stop | 258 mm | 288 mm | 165 mm |

She sets off and stops all at once, which nobody can, so real swings are smaller. The body is felt in its shape when made: clothes that shift, a leg, or whoever is `beside` are only met as rods or not at all. These are on #1367's people at `f77b9715`. On those at `10a47061` loose long hair did better, 181 hairs through and 5 in 1,000 at worst; why was not looked into.

Tried only with those three styles, and not beside a second person.

![An afro, a ponytail and box braids under a cap, a beanie and a sun hat, and with no hat](images/under-hats.jpg)

*The hats are the hats thread's (#1424), and the people those of that branch, from before the newest faces.*

**Under a hat (`onto/under_hat.cap`).** Hair is pressed into the room there is inside a cap, a beanie or a brimmed hat, and comes out below the edge as it would:

```
HatPress t=hat_press(a.clay,frame,out,tall,gap,gap_tall,strap);     // the hat's frame, and a table of the room in it as `hat_room` of research/keel-wardrobe gives
int up=t.rides(hair,own.is_);                                 // how much higher the hat sits for all that hair, 1/32 mm. Move the frame up by it and make the HatPress again
c.stand(t.pressed(hair,goes_out_behind(own.cut_)));           // tails and plaits go out by the opening in the back of a cap; loose hair only swells there
```

Every place of a hair keeps its direction from a point inside the head and is brought nearer to the skin, so hairs keep their order and none comes through the cloth. Below the edge hair leaves the band lying flat and opens out from there, late for straight hair and soon for coils (`hat_press_for` takes the curl); a tail goes out by the opening only on its way down from its tie, and hangs from there. The hats thread wrote these two. `onto/hat_checks.cap` counts them, in a plain hat with 7 mm to spare, with and without an opening:

| | Places of its hairs over the edge | Through the hat | If it were not pressed | The hat rides up |
|---|---|---|---|---|
| Textured crop | 592,700 | 0 | 179,735 | 0 mm |
| Long layers | 832,678 | 0 | 476,209 | 0 mm |
| Afro | 3,862,557 | 0 | 3,410,217 | 10 mm |
| Ponytail | 2,251,255 | 0; 4 beside the opening | 1,090,142 | not checked |

Looked at in the hats thread's own cap, beanie and sun hat (#1424) on an afro, long layers, a crop, a ponytail and box braids. How far a hat rides up is worked out from how much hair there is, but how closely each type packs, and that a hat finds 2 mm of room for every 3 it goes up, are judged. It is a shape and not a force: hair does not keep the hat's mark when it comes off, and a high bun or a very large style is flattened where a real one would not fit. `strap` is how high the strap across the foot of a cap's opening is: a tail goes out over it, and hair swells only above it. The hats library (#1435) calls this.

Otherwise it keeps the hairline that their own face has. It hangs as it should from a head that is turned, bowed or leaned. All 188 named styles can be asked for; lashes and long beards are still theirs. `sources.sh` lists the files as `ONTO`, to go after their `PHOTO`; `MORE` has what only `fits` and the catalogue's numbers need.

**Since `onto/face.cap`,** built against #1367 at `dfd350c9`, `fits` has been run on 28 people, a few of them again after a mend to the stubble. No hair of the head went through anybody, and brows and stubble start at the skin on all of them. **One is at fault:** on number 7, who bows and leans their head, 18 of 201 long locks of "Long hippie hair, 1960s" do not hang. The code before gives the same. Run again against `1af4743b`, whose thread moved the outer end of the brow and keeps hair off the back of the ear: none of 254,593 hairs went through, and the same person is at fault, with 16 of 202. `fits` and `heads` need that commit or later now, for its `Mane` has one field more.

**Arms held up.** An arm beside the head was taken for part of the head, so long hair was laid along it and went up with it. Now it is only something to go round. With both arms overhead and long layers, 1 of 3,808 hairs goes through; with them down, none of 3,817. `fits` was run again after this and the changes to curls: none of 254,593 hairs through anybody on the same 28 people, and number 7 still at fault, with 182 of 202 long locks hanging. 

That was still not enough with the arms straight up against the ears: what of an arm was near enough to the head was still felt as scalp, and hair caught under it was laid over it, so braids stood like horns (found by the yoga thread). An arm is now told by what lies under each corner of the skin and not by how far off it is. Hair is done with the arms down; then an arm that goes up puts what is in its way behind it, and what it presses to the head stays under it. The scalp's darkening no longer runs on to the arm. `onto/arm_checks.cap` checks both, with cornrows, box braids and long layers. It is not checked for hands behind the head. Hair may be hidden in an arm that is pressed to it.

An arm held out under a bowed head, as in a kick at football, made one lock stand straight out like a wire (found by the Keel libraries thread). The arm was level with the lower part of the head and was in the table of its shape, so ends of hair were laid out along it. A lifted arm is now solid and no part of that table, and no hair is moved by the table from more than 20 mm inside it. The check has that pose too: 189 pieces of hair jumped before, by up to 186 mm, and none now.

**Short hair in the air, and short hair that looked like a bald front** (found by the human rendering thread on the newest people). The grid that hair is kept out of the head by ended 130 mm over the middle of the head, so the crown of a tall head came out through its top, and hair there was thrown up to 19 mm into the air. It ends at 162 mm now. A short hair caught behind an ear was drawn out by up to 46 mm, and because it was then measured as it had become, it no longer counted as short and was not left out; hair is now judged by its own length. `onto/arm_checks` has three tall heads in a taper: 4 hairs stood over the crown and 7 were drawn out before, and none now.

Short hair is thin over its first 13 mm, so a buzz cut was seen to begin about 90 mm over the eyes and looked like a man going bald. The thin edge is now 6 mm on a buzz cut (judged), the line is 5 mm lower and up to 6 mm further forward over the temples, and more hairs are drawn of a tight curl cut close. Foreheads were 61.4 mm high, give or take 9.7, in young Turkish men ([Sirinturk and others 2017](https://doi.org/10.1007/s00276-016-1771-1)) and 66.5 mm in Japanese men ([Kashiyama and others 2021](https://doi.org/10.1097/GOX.0000000000003751)), who mostly had an M-shaped or a straight line. We found no such measurements of men of African descent.

After both: 106 of 106 checks pass, `sweep 7 100` has no style at fault, in `through 3 12` none of 516,554 hairs went through and 480 were cut short, and none of 258,601 went through anybody on the 28 people, with number 7 at fault as before. Still wrong: a side ponytail in the tightest curl has pieces of hair that jump by 16 mm and more where it is moved off the body.

**A man bun that looked like a lump** (found by the eating thread, on the back of a man's head). Hair was led straight to the outside of the bun, so from the nape and sides it stood off the head like a tent and hid that there was a bun. It now follows the head and goes in at the bun's foot, in every style with a coiled bun. A new check in `programs/checks.cap` measures hair within 25 mm of four kinds of bun: 38,733 of 141,528 places were more than 10 mm off the head before, and 14 of 123,390 are now. The 10 mm is judged: hair drawn back by hand is given about 7 mm of body. After this: none of 254,391 hairs through anybody on the 28 people, 1,452 cut short, and number 7 at fault as before.

**Loose curls, twists and fringes.** After the changes to these, against #1367 at `ecaad3cd`: none of 254,634 hairs through anybody on the same 28 people, and number 7 still at fault, with 181 of 204 long locks hanging. `checks` and `checks_light` pass 105 of 105 with the native compiler; `sweep 7 100` has no style at fault, and in `through 3 12` none of 515,285 hairs went through, both with the C back end.

**Since the styles were sorted,** against #1367 at `10a47061`: none of 254,705 hairs through anybody on the same 28 people, and number 7 still at fault, with 181 of 204 long locks hanging. `checks` and `checks_light` pass 105 of 105, `sweep 7 100` has no style at fault, and in `through 3 12` none of 515,285 hairs went through and 457 were cut short. More are cut short than before (293), because of the next rule.

**With a hat's pressing added,** against #1367 at `f77b9715`: none of 254,391 hairs through anybody on the same 28 people, 1,453 cut short, and number 7 still at fault, with 182 of 206 long locks hanging.

**A hair does not crawl over a body.** One that comes out inside a shoulder or a shirt is moved out by the shortest way. For a few hairs of a ponytail that way led round the neck, and they lay over the chest in curls. A long hair now ends where it would have to be moved more than 70 mm, or 30 mm and more round a corner that it did not have. Both figures are judged.

**Joined to the people.** #1367's branch is merged into this one, at `f77b9715` now, so both are in one place: whoever builds with `research/keel-athletes/sources.sh` here has this hair, and `MovingPerson.lively` swings it when it is long. Where nobody moves (`without "... borne"`), `sources.sh` puts `lib/unmoving` and `onto/still` in the place of `lib/moving` and `onto/swings`, because the compiler takes a program of a certain size and no more. All 49 programs of keel-athletes' `check.sh` build so; of its checks, 13 have been run on this code. 12 pass: size and weight, necks, bodies, veins, wrists, shapes, carrying, shorts, fat, swelling, breathing and joint limits. `build_checks` has one fault in 24, a thigh 1 mm thicker at the knee than just above it, and has it on #1367 alone too. Making somebody with a ponytail and moving them six times takes about two minutes, nearly all of it the making.

**`check.sh` builds `onto/hat_checks` and `onto/swing_checks`, and not the rest of `onto/` yet.** It was first built and run against that branch at `05c7d479`, with one change to its camera (below). `onto/fits.cap` put 28 people in 28 styles, some with heads turned, bowed or leaned: **none of 256,023 hairs went through** head, body or shirt, 450 were ended or left out, and at least 98 roots in 100 were within a millimetre of the skin. A few roots, by the ears, are up to 7 mm off it. It also checks that hair is pulled down at 9.81 m/s²: an earlier version pulled sixteen times too hard on these heads, which flattened afros. Not yet tried: helmets, and any style but those drawn or run by `fits`. The colours of `natural` are matched by eye.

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
| A style | `find_style("Box braids")`; `style_number(4211)`, one of 12,464; or your own: `cut("Mine",WORN_LOOSE,120,300,320,300,260).parted(-30).fringed(CURTAIN)` |
| Hair | `hair_type(1)` to `hair_type(8)`; then `.coarse()` `.fine_()` `.thickly(130)` `.coloured_as(dye(7))` `.grey(40)` `.worn(600)` |
| A beard | `d.bearded(find_beard("Full beard"))`, or `beard_number(37)`, one of 230; or your own: `whiskers("Mine").lips(150,310,98,LIP_DOWN).chins(260,150)`. Brows fuller or thinner: `d.browed(130)` |
| Weather | Keel cloth's: `fine` `breeze` `gale` `downpour` `hard_frost`. Here: `snowfall` `sea_spray` `sticky_heat` `dry_heat` `sea_fog` `drizzle` |
| Light | `portrait_of` uses the weather's own sun and sky; `portrait_in(d,w,f,studio(330))` lights a portrait with soft lamps |
| Time | `h.live(w,seconds)` for what weather does to the hair; `d.live(w,hundredths)` for how it moves; `d.moved(ax,ay,az,spin)` for a head that jerks or turns |

## The styles

![Some of the named styles](images/styles-2.jpg)
![Braids, twists, locs, rows, knots and afros](images/styles-3.jpg)
![Shaped curls, and styles of their time](images/styles-4.jpg)

**188 named styles** in nine families, and **12,464** when each is worn in every parting, fringe, length and finish that makes sense for it. So the thousands are
variations on 187 cuts, not thousands of separate designs. Any of them can go on any of the eight types of hair, in any colour, which is not counted.
`programs/list_styles.cap` prints them.

The names are in common use. The cuts are ours, from general knowledge of what each name means; none is taken from a picture, a book or a person.

## Beards

![Thirty-two of the beards and moustaches](images/beards-1.jpg)
![Fourteen more, and some of them at other lengths](images/beards-2.jpg)

**46 by name**, from two-day stubble to a very long beard, moustaches and side whiskers, and **230** when each is also cut back or grown out. Any goes with any hairstyle and any of the eight types of hair. `programs/beards.cap` draws them. The names are in common use; the shapes are ours. A beard is hairs, each with its own curl, weight and lean in the wind; it is not yet moved as the hair is.

Brows and lashes grow where and how #1289 grows them, each drawn as the one thin hair it is, in the hair's colour.

## How it works

| File | What it has |
|---|---|
| `lib/fibre` | One hair: its thickness, weight, stiffness, curl and colour, and how water changes them |
| `lib/curl` | How far a curl opens under a pull: the helix that costs least energy |
| `lib/weathered` | Water in the hair and on it, ice, rime, snow, salt, sunshine; how long a set lasts |
| `lib/skies` | More weathers by name |
| `lib/rod` | A lock as an elastic rod that keeps its length, solved for all its joints at once |
| `face/`, `lib/sculpt` | #1289's sculpture, a copy; and how it is set on a body, with its neck |
| `lib/flesh_light` | Skin, eyes and mouth in the light that the hair lets through |
| `lib/skull` | The shape of a head, neck and shoulders, whoever's they are |
| `lib/scalp` | #1219's people as such a shape, and where their hair grows |
| `onto/` | The same for any other head, and for the people of `research/keel-athletes`; `onto/swings` when they move |
| `lib/solid`, `lib/proof` | The body and what is worn, as a solid thing that no hair goes through; and the check that none does |
| `lib/moving`, `lib/unmoving` | The same when somebody moves; and what takes its place where nobody does |
| `lib/tail` | How a ponytail spreads: the equation of Goldstein, Warren and Ball |
| `lib/style`, `lib/catalogue`, `lib/ways` | What a style is; the named ones; every way to wear each |
| `lib/beard`, `lib/beards` | How beards, moustaches, whiskers, brows and lashes grow; the named beards |
| `lib/groom` | Makes a style on a head, moves it, and grows the single hairs |
| `lib/fibre_light` | Light on one hair: glancing off, going through, and coming back coloured |
| `lib/draw` | The picture |

A few hundred locks are worked out as rods. Between them grow the hairs: about 20,000 to 35,000 are drawn at 400 dots across, each standing for a few, so that they hide what 100,000 would.

**No hair goes through the body.** `lib/solid` makes one solid of the very triangles that are drawn: head, ears, neck, trunk, arms and clothes. A place is free only if a small ball fits there without touching any (7 mm across at the head, 14 mm below it), so a hair cannot slip behind an ear or down a collar, nor in by the holes that #1219's meshes have. Locks lie on it. Then every hair drawn is felt along its length, eased over whatever it meets, and, in the last resort, ended there.

Light is followed through a grid of 2.5 mm cells; it was 5 mm, too coarse for the shadow between two locks.

A picture first finds which piece of which hair is nearest at each small dot, and lights only those. While hair is dressed it is kept off the face, each lock to its own side of the parting; in the wind it is not.

## What is measured, and what is judged

**Read in a published source, and used as given**

- Water taken up at 12 to 85 percent humidity: *J. Soc. Cosmet. Chem.* 33 (1982), Table IV.
- Stiffness in twisting at five humidities: *J. Soc. Cosmet. Chem.* 18 (1967), Table I. Stretching stiffness dry over wet, 2.7: *ibid.* 38 (1987). About 4 GPa in a room; weight of about 65 µg/cm; the ponytail equation and its constants: Goldstein, Warren and Ball, *Phys. Rev. Lett.* 108, 078101 (2012).
- Beard hair against hair of the head: 1.7, 1.9 and 2.1 times the cross-section, in three groups of men, and about twice as wide as thick: *J. Soc. Cosmet. Chem.* 34, 361 (1983), Table III. Two men and twelve cross-sections to each figure.
- That there are eight types of curl: Loussouarn and others (2007). That types VII and VIII curl within 0.98 cm and V and VI do not: *PLoS ONE* 12(6) e0172834 (2017).
- Hair density and cross-section by population (161 to 226 to the square centimetre): the review at PMC7187942. They guided the figures for each type, which are not a table from any paper.
- How light scatters: Marschner and others (2003). How much a deep mass of hairs sends back: van de Hulst's approximation (1980), from general knowledge. Pigment: d'Eon and others (2011), by way of pbrt.

These were read as abstracts, single pages or extracts, not whole papers.

**Set by measurement**

- How light hair is, and of what colour. `metered(d,false)` is a colour meter: it lights the hair evenly from all round and reads what comes back; `lab_of` gives it as L\*, a\* and b\*. Nine natural colours were set to lie among those of 107 heads measured in Edinburgh: Mengel-From and others, *BMC Genetics* 10:88 (2009), [doi:10.1186/1471-2156-10-88](https://doi.org/10.1186/1471-2156-10-88). Where each named colour lies in that range is judged.

**Judged here, with no source for the number**

- Where each type's curl lies within its range; how many times shorter it is than its hair. Types III to V were made a little curlier because loose curls looked nearly straight in short hair. The published limits between the types were looked for and not found in the open pages of those papers.
- How little hair left to fall, and thin twists and braids, push back against the way they hang: they are taken to have dried or hung so. Before, twists stood out from the head like a tent.
- How long a set lasts at each humidity. That it goes faster in damp is published; the times are not.
- How much film hair holds, how fast it freezes and thaws, how salt stiffens it, below what humidity it charges.
- How much of the wind reaches a hair inside a lock. It is worked out from the weight and size of a head of hair, not measured.
- How much hairs in a curl hold one another's curl: a lock is taken to open as though each hair were twice (loose curls) to five times (coils) as stiff.
- How far tight coils hold one another up; how much air hair keeps between hairs; how hairs gather in wisps.
- Swelling by a seventh when wet, and White's law for the drag of a cylinder, are general knowledge and were not looked up.
- How much light the scales scatter without colouring it, and how much more light comes straight off a hair than the shadow grid allows (`ROUGH_`, `GAIN_`): set so that the colour meter reads right, not measured singly.
- How far long, tight coils start out from the head.
- How wide locks and wisps are, how far a lock stands out and how much its tone differs from the next; how thin a hairline is; how many hairs escape a tie. All by eye.
- How thickly beards grow, 35 to 120 hairs to the square centimetre by place, and how curly and how stiff they are against the hair.

## Checked

`programs/checks.cap` (73) and `programs/checks_light.cap` (33), 106 checks, all passing on this code with the native compiler. They are two programs because together they are more than the native compiler takes in one (250,000 nodes):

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
| Eight types in eleven weathers | No lock stretched by more than 4%; fewer than one joint in 500 more than 3 mm inside the smoothed head of `lib/scalp`, which the solid then puts right |
| Nine natural colours, by the colour meter | Within 2 of the range measured on real heads: L\* 17 to 52 here, 16.4 to 53.2 there. White is not in that study |
| Ten colours lit by a sky, then by lamps | As light either way, to 4 of L\*. None sends back more light than it gets |
| Hair through the body, each piece of each hair against each triangle: eight styles, types and people, still and in a gale | None of 113,894. The first 1.5 mm is let off, where a hair leaves the skin |
| All 46 beards, on six people, in still air and in a wind | Each grows, no two alike, and no hair of them goes through the body |
| Necks of 16 people, by tape | Women's 326 mm round in the mean, men's 367; #1331 cites 323.5 and 396, for athletes |
| Hair on the new heads | None of 8,002 roots off the skin; nobody under eighteen; no two of 16 faces alike |
| Tied hair, four styles | None of 15,952 hairs passes outside its band; no tie on an ear; tails open by three tenths and more below it. Loose hairs are drawn outside the band on purpose, are not counted here, and have their own check |
| Loose hairs of tied styles | No more than 4 in 100, none further than 20 mm from the head |
| The same hair in the same wind | The same to the last place |

**Before these heads and ties**, `programs/sweep.cap` made **all 12,461 styles** on one head, the types of hair taken in turn: **none at fault**. It looks for a hair through the body, locks past their own length, more than one joint in 200 over 3 mm inside the head, and styles with almost no hair. It does not look at whether a style looks like its name.

Also before them, `programs/through.cap` put the 187 named styles on 94 people, each with a beard or moustache, still, then in weather, then after half an hour of it: **none of 6,085,548 hairs went through the body or what is worn**. 16,259, one in 375, were ended or left out to keep it so: nearly all of them clipped hairs that grow in the crease behind an ear.

**On these heads**, the same run: **none of 5,990,377 hairs went through**; 3,970, one in 1,500, were ended or left out. A first run had found seven, all of long beards, through the thin rim of the collar, which is now taken thicker. `sweep` has not been run on them in full.

**Since locks, soft hairlines and the finer light** (C back end), only samples have been run: `sweep 7 100` made 125 styles, none at fault; in `through 3 12`, 48 looks, none of 521,905 hairs went through, and 374, one in 1,400, were ended or left out. The full runs above are of the code before. `checks` passes with both back ends, 105 of 105.

**Since the softer edge, the strands of tied hair and the cut brushed up in front**, `checks` passes 105 of 105, `sweep 7 100` has no style at fault, and in `through 3 12` none of 515,285 hairs went through; those with the C back end. The native back end has since passed the 105 checks too; `sweep` and `through` have not been run with it again.

`check.sh` makes one style in a hundred; `check.sh all`, every one, and runs `through`.

`hello_hair`, one 400 by 500 picture after an hour of rain, took about 9 seconds with the C back end on a quiet machine, where the last version took 6; the native compiler's code took 31 on a busy one, and has not been timed on a quiet one. The two back ends' pictures of it were the same to the last byte. Those times and that comparison are from before the finer light, which makes a picture take about 40 percent longer (four at once: 13.5 seconds against 9.4).

None of this says that the pictures look like real hair. That has only been judged by eye, by the session that wrote it.

## What is wrong with it

- **No comparison with photographs or film of real hair**, in any weather. Only its colour, dry, has been set beside measurements.
- **Red hair is not red enough.** It reads a\* 8; the reddest heads measured reach 12.7. Red pigment as renderers have it, in three bands, goes no further.
- **Some long tops still stand a little over short sides**, though hair is now cut back over a comb where it passes shorter hair, 9 mm over it (judged). In shade, black hair looks too blue on keel-athletes' heads.
- **Hair does not feel hair.** Locks are kept apart by adding up the room hair takes, not by touching. They can pass through one another, and hair does not tangle, knot or mat.
- **Loose curls are held up by a judged figure**, not by hairs that touch. Hair left to fall is held up by less than it was, and lies less thickly over the upper sides of the head: curly bobs stood out there in a ledge.
- **Only tied hair is tucked behind an ear.**
- **Necks are cut to #1219's collars,** and squeezed low down to fit them. Men's are slimmer than the figures above.
- **Hair drawn back is too dark just before its band.**
- **Some shapes are still wrong.** A swept fringe flares at its side, a curly fringe reaches the eyes, an afro over a fade is still a little like a mushroom, curly bobs are a wide mass, a few hairs of layered cuts float loose at the ends, now and then a twist lies on the forehead, a crown plait's top is flat, and liberty spikes are sparse. Long straight hair has gained least from the locks.
- **Weather changes the hair, then it is settled anew.** Drying, curling up and frizzing are not yet seen happening. Water does not run down hair, and rain does not know what is sheltered.
- **Braids, buns and knots are one rope each.** They do not come loose, and weather hardly changes their look. They do not touch one another.
- **Beards do not move.** They lean in the wind and droop when wet, but are not worked out as rods, and do not touch the hair. `p.hair.beard=0` must be set, because this library removes #1219's hair and beard together.
- **No hats, helmets, scarves or hands.** 
- **Wind can still lay strands, now and then a whole lock, across the face.**
- **The body does not move.** It is made solid once, as it stands.
- **The solid is a little larger than the body:** hair lies about a millimetre off it, more at ears, neck and hands.
- **Coarse near the root.** A lock of 9 joints sags a fifth too much.
- **A plait takes a lot of memory:** about 6.5 GB while one head with a single plait is drawn, against 2.8 GB with long layers.
- **Far from live speed.** See the times under Checked.
- **Faces are not yet mistaken for photographs.** Resting faces look a little stern.
- `lib/draw` is the fourth renderer in Keel. There should be one.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. Everybody drawn is one of #1219's grown, clothed, invented people.
