# Keel cloth

**Status:** research prototype, stacked on #1219. Not a supported contract.

Clothes that hang, swing, blow, soak, cling and freeze because of what they are made of. All of it is Capstan: the cloth, the weather, the photograph reader and the renderer. It uses #1219's people and meshes, and Shroud's pixels and PNG writer, and changes neither. There is no C host, shader, graphics card or other language. `check.sh` only starts the compiler and the programs.

![Four outfits in four kinds of weather](images/four.jpg)

*Nobody here is posed by hand. Left to right: tartan flannel in sun; oilskin in a squall; a wool cape in a gale; and a skirt whose cloth came from a photograph of brick paving. The tartan is invented, and so is everybody in it.*

## Use it

```
Outfit o=dress(person_from(2));              // somebody, in the layer that is under everything
o.wear(trousers(denim()));                   // inside first
o.wear(coat(oilskin()));
walk_for(o,gale().raining(20),200);          // two seconds of walking in it
photo_of(o,gale(),here,"picture.png");
```

That is `programs/hello_cloth.cap`, nearly whole. For finer control, `o.stand(joints)`, `o.live(weather,joints)` for each hundredth of a second, and `o.soak(weather,seconds)` for time in the rain with nobody moving.

| To choose | Write |
|---|---|
| A garment | `skirt` `shirt` `jumper` `trousers` `coat` `cape` `scarf` `sundress`, each given a fabric; `longer(g,120)`, `fuller(g,150)` |
| A summer dress | `dress_for_summer(person)` instead of `dress`, then `sundress(f)` with `halter`, `one_shouldered`, `with_slit` or `tiered(g,3)`; `longer(g,60)` is above the knee, `longer(g,140)` to the ankle |
| A fabric | `cotton_poplin` `linen` `jersey` `denim` `wool_coating` `wool_serge` `tartan_wool` `silk_satin` `oilskin` `velvet` `knitted_wool` `viscose` `canvas_duck`; then `.dyed(0x23304A)`, `.weighing(210)`, `.checked(stripes)`, `.spotted(0x23365E,26)` |
| Weather | `fine` `breeze` `gale` `downpour` `hard_frost`; then `.windy(cm_s,towards)` `.gusting` `.raining(mm_h)` `.at_sea(spray)` `.degrees` `.humid` `.sunny` |

### A cloth from a photograph

```
match(made_from(AS_COAT,here,"tweed.jpg",120)){          // the picture spans 120 mm of cloth
    case Made(g){o.wear(g);}
    case NotMade(why){println(why);}
}
```

`in_photo(coat(canvas_duck()),here,"tweed.jpg",120)` does the same over a fabric you name. PNG and ordinary JPEG are read, in Capstan. The light is evened out, the pattern's repeat is found, the edges are joined, and relief is read from shading. Photograph the cloth flat, square on and in even shade.

What it does **not** do: find a garment, an object or a person in a picture. A photograph cannot say how heavy or stiff a cloth is, so that still comes from the fabric.

![Four summer dresses](images/summer.jpg)

*Square neck, halter with a slit, one shoulder, and three tiers. General styles, not anybody's designs.*

## Finery

![Eight evening dresses on dress forms](images/evening.jpg)

*Gilded velvet, velvet scrolls on satin, butterflies in satin, peacock embroidery; cloth of gold, spangles, shot taffeta, watered silk. The dresses are a plain general cut; the period cuts are under Great gowns, below.*

```
o.wear(longer(sundress(peacock_embroidery()),140));
Fabric f=spangled(silk_satin().dyed(0x101820),6,0xE8D9A8,700);     // 6 mm spangles over seven tenths of any cloth
Fabric g=figured(silk_satin(),velvet(),SCROLLS,230);               // one cloth woven into another, in a pattern
photo_of(o,gallery(),here,"picture.png");                          // a photographer's lamps instead of a sky
```

`lib/finery.cap` has twelve stuffs, and what they are made with goes on any fabric: `of_metal`, `shot_with`, `watered`, `figured`, `fading`, `spangled`, `beaded`, `jewelled`, `sewn_with`, `with_vines` and, over those, `swagged`. Metal shows its surroundings in its own colour; pile stands above its ground and shades it; a shot cloth changes colour as it turns; a net is open and what is behind it is seen through it.

![Eight of them close to](images/finery.jpg)

**What prompted them.** Celebrated pieces of about 1898 to 1925. `lib/finery.cap` says beside each what it was, who made it, where, when and the source. Every pattern is drawn here by rule and none is copied from a picture. No house's name or mark is on anything, and none has approved this. A piece is used only if it was shown or published before 1931 and its known designer died before 1955, which is a careful reading of the rules of the United States, Australia and the European Union, not legal advice. Left out for that reason: the Delphos gown (Henriette Negrin, its credited designer, died in 1965).

**Limits.** Weight and stiffness of these stuffs are usual or estimated, not measured, and how they shine was set by eye. The light, and the green and apricot silks of the 1887 gown, have been set beside a museum's photograph of the real dress; the rest have not. Embroidery and beads are shaded, not solid, so they do not stand out at the edge of a fold. Cut stones do not bend light through themselves. Patterns run straight on over a seam. `programs/finery.cap` and `programs/gowns.cap` draw the pictures; `programs/finery_checks.cap` has five checks. The sheets above come from one run of each program for every stuff.

## Great gowns

![Eight gowns of 1887 to 1924 on a stand](images/great-gowns.jpg)

*After Charles Frederick Worth 1887, Jean-Philippe Worth 1898, the House of Worth 1898 to 1900, the peacock dress of 1903, Poiret 1912, Callot Soeurs about 1914, Gallenga about 1920 and Lanvin 1924.*

```
Outfit o=on_a_gown_stand();dress_in(o,DAMASK_1887);o.stand(rest_joints());
Garment g=evening_gown(a_gown().trained(700).belled(800).necked(13050,13550,13300).scooped(700),moire_silk());
```

`lib/gown.cap` cuts a gown: a boned bodice with its neckline and point, a skirt over petticoats with its bell or dome, bustle, folds and train, a frill, and sleeves. `lib/great_gowns.cap` holds the eight, each with what it is, who made it, where, when, its background and the source written above it. They are studies and not copies. `house WHICH VIEW TALL` draws one.

![The 1887 gown beside the real one](images/gown-beside-photograph.jpg)

*Right: the Metropolitan Museum of Art's own photograph of [155770](https://www.metmuseum.org/art/collection/search/155770), public domain. Left and middle: ours, on somebody laced to the real one's waist. Not yet photorealistic: the real silk has finer creases, richer weaving and far more handwork. The leaves and cords stand up to a millimetre and a half off the cloth on the newer people, and lie flat in this folder's own renderer.*

## Uniforms

```
Outfit o=in_uniform(person_from(12),uniform("Navy","S1"));
Outfit p=in_uniform(person_from(9),with_skirt(uniform("Army","1A")));
Outfit q=in_uniform(person_from(30),uniform("1914-18","ALH"));
```

`uniforms()` lists 126 orders of dress of the Navy, Army and Air Force; `campaign_1917()` lists 33 of the Middle East in the war of 1914 to 1918, on both sides. `programs/uniforms.cap` prints the list or draws a sheet of any of them.

![Some orders of dress in use](images/uniforms.jpg)

![The Middle East, 1914 to 1918](images/campaign.jpg)

![Six of them walking into a gale](images/march.jpg)

*On the march in a gale (`programs/march.cap`): the same clothes, moved by walking and wind.*

The garrison of Beersheba is among them: Ottoman infantry in cotton and in serge, Arab infantry in headcloths, officers, a sergeant, a lancer, machine gunners, gunners, engineers, transport and a medical orderly, whose armband is left blank because the red crescent is protected.

**This is an unofficial study of how clothes are cut and hang.** It is not made or approved by the Department of Defence. Badges, rank, medals, name tapes, cap tallies, swords and unit colours are left out, the tartan is invented, and the camouflage is our own pattern in the general colours, not the issued one.

**How each is known is recorded with it**, and a star on a sheet marks the second kind:

- `READ`: its table was read in the manual, or, for 1914 to 1918, a museum's or society's description of a real one was. `lib/uniform.cap` and `lib/uniform_1917.cap` name the sources.
- `BY_NAME`: 29 Army orders (Scottish, mounted, band, ADFA, military police, emergency response, clinical, catering, physical training), two Air Force ones and 24 of the 33 of 1914 to 1918. The Army and Air Force manuals list theirs, but the tables were past the end of the text that could be read, so what is drawn is a reading of the name. The others are general knowledge. **Have somebody who knows check these.**

Not covered: Navy S/W9, S/W16 and S/W18, whose tables were not found; an Army Dress Manual issue said to take effect on 30 June 2026, and any Air Force one after November 2024, which were not read. Army SO4 is left out because it has not been worn since 2022. One set of colours is used for all ranks, and lapels, ties and cuffs are the same for everybody.

### What it is made with

| To make | Write |
|---|---|
| A tailored coat | `tunic(f,860,2)`: its hem at 860 mm, open at the neck; 1 for a standing collar. `opened_on(g,rgb)` shows a shirt collar |
| Its fit | `tucked`, `cinched`, `sleeveless`, `breeched`, `pressed`, `sleeved_to`, `down_to`, `striped` |
| What is sewn on | `marked(g,patch_mark(...))`, `slash_mark`, `wedge_mark`, `stud_mark`, `shoulder_strap`, `lapel_mark`, `pouches`. In millimetres on the body. With `standing(m,n)` it is a raised piece that rides on the cloth |
| Hat, shoes, socks | A `Look`: 22 kinds of headgear, from a peaked cap to a slouch hat, turban and wound cap; `dressed(person,look)` |

## Buttons

![A tunic done up, with two buttons undone, and with five](images/undone.jpg)

A coat, tunic or shirt that buttons is open cloth: two edges that overlap, held together only at its buttons. `o.unbutton(which,n)` undoes so many from the top, whether they are standing or walking, and 0 does them up again; `which` counts from the first garment put on, and 0 is the outermost that buttons. `unbuttoned(g,n)` makes it so from the start. The layer under everything stays on. `programs/undone.cap` draws it.

## Headcloths

A headcloth is a square of real cloth, folded, laid on that person's own head and held by its cord, and it hangs and blows like any other. `headcloth(f)` and `veil(f)`.

## Sweat, dust and days

![Clean, after hard work in damp heat, after a week in the desert, and washed](images/days.jpg)

```
sweat_for(o,weather,1000,2400);              // a litre an hour, for forty minutes
wear_for_days(o,desert(),7,750,1500);        // a week: work, dust, and drying at night
launder(o);
```

Sweat comes out where people sweat most, soaks through, and dries by the weather. Its salt stays behind, moves with the wet and shows white at the edge of where it dried. Dust settles, grease from the skin builds at collar and cuffs, and dried salt and dirt stiffen the cloth. Washing takes most of it out. `programs/worn.cap ORDER DAYS WASHED` draws it. How much sweat, where, and how salty are from the papers under Sources; how dust and grease build up, and all their colours, are by eye.

## Under women's clothes

![Bras on dress forms, before and behind](images/bras.jpg)

**Every garment hangs over a bra.** A woman has one on from the start, and every garment is measured, hung and moved over it, so cloth goes straight across from the fullest part of one side to the other and falls from there. It is never drawn in round each breast, dry or soaked. This is in the measurements themselves (`over_a_bra` in `lib/wearer`), so somebody cutting a new garment need not think of it. The layer under everything goes straight across too.

```
Outfit o=dress(person_from(12));              // she has a plain one on already
o.wear(bra(HIGH_IMPACT,power_knit()));        // or choose: this takes its place
o.wear(shirt(jersey()));
BraSize s=bra_size(o.wearer_());              // s.label() is "12C"
Outfit f=on_a_form(person_from(12));          // a dress form with her measurements
```

`lib/bra.cap` cuts nineteen, to whoever is to wear them: moulded, full cup, balconette, wire-free, longline, strapless, front-closing, soft and square-necked for every day; studio, compression, high impact, zip-front, high-neck, panelled, longline and cross-strap for sport; a nursing one, and one pocketed to hold a form after a mastectomy. `programs/bras.cap` draws them on dress forms and on four athletes. They are general shapes that many makers use, copied from no maker, with no name or mark. They go on over the layer that is under everything, which stays where it is.

![Each of the twelve on six sizes](images/bra-sizes.jpg)

*Each kind on six sizes, smallest at the left; every other one is turned to the side (`programs/sizes.cap`).*

**Any woman.** `programs/sizes.cap` puts every kind on bands 8 to 42 and cups AA to past K, heights from 1.40 to 1.95 m, ages from eighteen to ninety, every pairing of wide or close, high or low, round or long, uneven sides, after a mastectomy on one side or both, and with child: 1,932 in all. `shaped()`, `uneven_bust()` and `expecting()` in `people/build` say which. Before this a stout woman's bust was set inside her ribs, and the skin was measured no further than 36 cm from the spine.

**Straps are in tension.** Each finds its way over the shoulder as a string would, lying on what stands out and going straight across hollows. Everyday ones have a slider and a ring; those for sport are padded and bound. The sports ones have mesh at the throat, under the cups and between the shoulder blades; a full cup, a balconette, a longline and a strapless one are seamed or boned where such things are.

**How each one holds.** Each side is a weight on springs and dampers, moved by the chest in all three directions, for only about half of the movement is up and down. A body holds it less firmly along one slanting line than across it, and more firmly the larger it is. What a bra adds is worked out from its cloth, the width and stretch of its straps, the depth of its band and its cut, and it only holds up; nothing is taken to push sideways. `goes_in(a_side(grams,holds),RUNNING)` measures it, and `programs/support.cap` prints it for every bra and swimsuit, in three sizes, walking and running. The bra, what is under it and what is over it go together; `programs/film.cap` has three women at an easy run on the spot, moved by the same sums.

From end to end, ahead by outwards by up, in millimetres:

| Women, running | Measured | Here |
|---|---|---|
| D cup, nothing (9 km/h, ten women) | 41 by 50 by 60 | 41 by 51 by 62 |
| D cup, everyday bra | 34 by 36 by 34 | 34 by 40 by 33 |
| D cup, sports bra | 24 by 26 by 18 | 23 by 26 by 18 |
| A to C cups, nothing (10 km/h, fifteen women) | 32 by 45 by 58 | 35 by 43 by 55 |
| 32F to 36E, nothing (10 km/h, twenty-four women) | 60 by 77 by 85 | 55 by 68 by 90 |
| D cup, nothing, walking: all three together | 42, give or take 10 | 34 |

**The first five rows were fitted to and are no test of it; only the last was not.** The spring that the fit gave for a body alone is 268 N/m, where Cai and others measured 245. The weights of the three groups (250, 450 and 850 g a side) and the way the chest moves are ours, for the studies give bra sizes only. No garment here has been worn or measured. It is a figure for clothes and sport, not a medical one.

**The bodies under all this were put right as well,** in `lib/people/anatomy` of #1219: the upper back was a ledge five centimetres deep and is now an even slope from the nape over the shoulder blades, the chest slopes down from the collarbone, and the hip runs into the thigh. `tests/test_anatomy.py` still passes on three hundred bodies.

## To go with a bra

`lib/lower.cap` has seven kinds of brief, from low on the hip to one over a bump and a soft high one for after a birth or an operation. `o.wear(to_match(NURSING,jersey()))` picks the kind that goes with a bra; `briefs(HIGH_BRIEF,f)` chooses one. They are cut like the lower half of the swimwear, and are shown on shop forms. On people they go over the layer that is under everything, which stays.

![Bras with the briefs that go with them](images/bra-sets.jpg)

## For swimming

![Swimsuits](images/swimwear.jpg)

`lib/swim.cap` has sixteen, from a triangle tied at the hips to a racing suit and a zipped one for surfing, with one pocketed for a form and one to go over a bump: `o.wear(swimsuit(ONE_PIECE,ribbed_swim()))`. The front runs down and right under in one piece, lined and flat, 67 mm wide or more between the legs. The leg is one curve from the hip, down the fold of the groin and up over the seat. The only seam across is underneath, towards the back. They are shown on shop forms (`on_a_long_form`). On people they go on over the layer that is under everything, which stays: that is Keel's rule, not a style.

**The cloths** (`lib/fabric`): swim knit, ribbed, crinkle, honeycomb, marl and fluted, and five prints drawn here (`printed(f,OF_LEAVES,...)`). Close to, plain knits show their columns of loops and swim knit its finer warp knitting; edges are turned over elastic and sewn with two rows of stitches, side panels are seamed, and zips have teeth. Elastane cloth has a soft shine that runs across the stitches, pales a little where it is stretched, and shows long shallow lines the way it is pulled.

![New, wet, drying and worn out](images/swim-conditions.jpg)

*New; fresh from the sea; eight minutes later; after 300 hours in a pool and 40 in the sea. Below, the same close to.*

**What becomes of it.** `o.swims(35)` puts it in the sea (0 for a pool): it darkens, shines, and water stands on it in beads. It stays opaque, being lined. It dries by the weather, and the salt stays. `after_use(f,pool,sea,sunned)` gives it hours of use: how much pull it has left follows two published studies; how far it fades is by eye, because neither measured colour.

## On other people

`onto/` puts these garments on the people of `research/keel-athletes` (#1367), with the hands of `research/keel-hands` and the hair of `research/keel-hair` (#1378): newer faces, bodies and skin than #1219's. The two libraries of people cannot be in one program, because some of their names are the same and together they pass the compiler's limit on size. So a garment travels as whole numbers.

```
build/pattern_book 0 18 250 > top0.csv     # a bra as it is cut: kind, style, bust in tenths of a millimetre
build/pattern_book 3 18 250 > run0.csv     # a stride in it: joints, and how far each breast has moved
onto/build.sh && build/runners 6 48 1280 3 # reads those files for each of three women, and writes runners.png
build/running_film 0 24 540 0 17           # a stride of one of them in 18 pictures, frame00.png on
build/shown 0 48 640 2060152 3104058       # garments on one of them, standing, and the colour of each: reads top00.csv on, writes shown00.png on
```

`onto/athlete.cap` finds each stitch's place on the new body at rest, moves it with the bones and the breast under it, then sets it down at its own thickness off whatever skin is there; straps are pulled straight over the shoulder, cloth goes straight across the hollow beneath an arm, from the armpit down it is fitted to the trunk without its arms, and arms are opened as far as it takes to keep hands off hips of another width. `onto/drawn.cap` draws the person: close shorts unless a garment covers the hips, and a close top unless one covers the chest, both looked for from the body itself. There is no setting that leaves either out. Skin well inside the edges of a garment is not drawn, so none can poke through it.

`onto/swinging.cap` makes the ponytails swing. The tail is keel-hair's own elastic rod, pulled by her weight less how her head speeds up, stride after stride until one is like the next; then the hair is grown again for each picture. Nothing tells it to go from side to side: that comes of the head going up and down, twice for each time the tail goes over and back. Left out are the turning of her head and a raised arm reaching the tail.

Uniforms go the other way about, because loose cloth has to hang: the person is measured, and the clothes are cut to that measure and hung over here.

```
build/sized_up 0                           # writes body.csv: the measure of one of the eight people in onto/people.cap, and how they stand
build/dressmaker 46 0 27                   # reads it, hangs an order of `uniforms()` on it, and writes worn.csv
build/uniformed 0 24 540 0                 # draws them in it: uniformed.png
build/handed_over 0 3600 0                 # or writes them down whole, for a program too full to have them in it: dressed.csv
```

A `poses.csv` beside them, in the form that `research/keel-twin/programs/boarding_poses.cap` writes, says how they sit, climb or reach; the last number of each command says which of its moments. Wrists and ankles go to within a few millimetres of where it has them. The eight are the sizes of the ships' crew of #1219, who make those movements.

`programs/dressmaker.cap` lists the orders when given none. A hat is made to the head's own size; the feet of boots are the athletes' own shoes, in the colour ordered, with this library's shaft above. For `handed_over`, give the dressmaker 70 in place of 27, or the file is several times the size.

Gowns go the same way. An ORDER of 1000 or more is one of the eight in `lib/great_gowns.cap`, and the people from 8 on are three women for them:

```
build/sized_up 8 && build/dressmaker 1006 0 40   # the gilded velvet of about 1920
build/gowned 8 24 560 -30                        # in a photographer's room, seen from 30 degrees round: gowned.png
```

![The eight gowns on newer people](images/gowns-worn.jpg)

Team clothes are cut and hung on the new people themselves, and swing: `onto/teamwear.cap`. It starts from a cut by that library's own tailor, or one of its own without sleeves, makes the net twice as fine, and steps the cloth 1,200 times a second. Gravity, the threads next to it, the air, and the skin it rubs on are all that move it, so a hem lags behind a hip that turns. `onto/teams.cap` has five kits, for teams that do not exist, with no maker's or sponsor's mark. Everybody has close shorts under theirs.

```
build/kitted 3 1 1290 0 35 24 560          # the third invented person, in the shirt with sleeves, 1.29 s into a run at 5 m/s, all of them, from 35 degrees round
build/kit_checks 3 1                       # a quarter of a second of that run: is anything in the body, stretched, slack or climbing?
```

![Team clothes](images/team-kit.jpg)

The kit of women's football (kit 4) is cut in `onto/guernsey.cap`, which needs only that library's tailor: a sleeveless guernsey cast from the body and drawn in to it, over a sports bra, and short, close shorts, whose legs reach a few fingers below where the thighs part. It is a stretch jersey, so `kit_checks` lets it grow further than loose cloth (90 thousandths on the average, not 60). `kit_checks WHO KIT DOING` does something else in place of a quarter of a second's run: 1 both arms overhead, 2 a kick, 3 sitting down, 4 a run of five sixths of a second. `kitted` draws the first three.

![A close guernsey: standing, both arms overhead, and running](images/womens-guernsey.jpg)

- Between two parts of the body with less than about 14 mm between them, such as the thighs as they pass, there is no room for cloth, and it goes into one or the other. The check counts those times and leaves them out.
- Arms are held a little further out than `lib/gait.cap` has them (`clear_of_cloth`), or a wrist would pin the shirt to the hip.
- A real sleeve slides down the arm as it goes up, so the shirt's sleeves are no longer carried by the arms, and there is room let in up and down each side under the arm (`roomed_`), as a gusset gives it. How much is by eye.
- Known faults, on people of a67108751. Both arms overhead in half a second: the shirt with sleeves rides up 12 cm where 7 is allowed, and its threads are drawn out a little too far (64 thousandths, 60 allowed). The jumper (fourth person) and the netball dress (first) have 84 and 53 threads in ten thousand drawn half as long again, where 50 is allowed; those two were last tried on people of ecaad3cd1. Running: so have the second person's netball dress (54 to 63) and, over a whole stride, the third's basketball vest and shorts (66). The second person's close shorts pull too far when running: 95 threads in ten thousand in a quarter of a second and 160 in a whole stride, where 90 is allowed. Every other check tried passes. Kicking and sitting down have been tried on four kits, on one person each.
- Mended, and what to look for if it comes back: a dress in tennis showed a centimetre of its shorts' colour on the front as the player bent, and a shirt a yellow fleck of the stripe beneath. Shorts are now left out wherever the dress or shirt over them lies within 8 mm (`less_about`); tennis drew its serve, run and backhand again without the fleck. The front of a thigh showed through loose shorts near the hem on a runner: their legs are drawn at least 5 mm off (`LEG_OFF`), though they hang as before.
- Still to mend, on the third person's basketball kit 1.29 s into a run, from behind: a faint grey blotch on the back of the white vest, and shorts that crumple into torn-looking scraps where a hand presses on them.
- The top edge of the sports bra under a singlet runs out to a point on a full upper arm. It is cut in `lib/person.cap` of the people's own library.
- Cloth loses 13 thousandths of its speed, against the wearer's, in each of the twenty parts of a sixtieth of a second. That is by eye: with less, a loose hem bounced 12 cm at every step.
- The air is given a fifth of its push, and folds their stiffness, by eye. Nothing here has been measured against a filmed runner.
- With three programs at once on four cores, somebody took one and a half to two minutes to dress for a standing picture, and about 3 seconds more for each sixtieth of a second they then moved. It is for pictures and films, not for a game as it is played.

A net is not a cloth with a thin look: `onto/netted.cap` lays every thread of its six-sided holes, 2.5 mm from one hole to the next, over the triangles it is handed, so that an arm shows through a net sleeve and the sleeve closes up where it is seen along its edge. Skin under a net is kept, and a net is not counted as covering anybody. Rumpled cloth has fine creases (`crease_at` in `lib/finery.cap`): long soft lines a little off the thread, others across them, and short sharp ones here and there. How high they stand was judged by eye.

Each corner then also says whether it is velvet, satin or metal thread, and `onto/knit.cap` has a look for each, judged by eye. The second of the three holds her hands before her waist, for skirts so wide that an arm at her side would go through them: 1000, 1004 and 1007. In the pairs drawn, no hand or forearm comes nearer to a skirt than 29 mm. `sized_up WHO LACED` and `gowned`'s last number lace the wearer in at the waist, as a corset does; without it, waists are the women's own and not those of 1887. Net is drawn as if it were close cloth. The slippers are the athletes' lightest boot, cut down.

- `onto/build.sh` needs a tree that has all four folders. This branch has one, so `check.sh` does not build it.
- keel-hair has to be at fcb63ed7 or later, for `ribbons_of`, and keel-athletes at 05c7d479 or later; before 40214719c its camera whitens rough cloth in a low sun.
- The movement is worked out on one of #1219's women with about the same bust, not on the woman drawn.
- `onto/knit.cap` is the look of stretch knit there: columns of stitches, sewn edges, zip teeth. That library's `lib/paints.cap` calls it for cloths numbered 5 and up since 1af4743b6; before that the cloth is drawn as its smooth jersey.
- All 16 swimsuits and 19 bras have been fitted to three women, standing: of those 105 fittings none has a stitch drawn out longer than 18 mm. Each has been drawn on one of them. Each of the eight gowns has been put on one of three women, and of the uniforms only three have been put on anybody: the Army's field and general duty camouflage and a flying dress, on a man standing, sitting and climbing. The others are untried there. Each pose is hung afresh, so its corners are not those of the pose before. The lower half of a suit is cut afresh on the new body, from the pattern's own height at the leg and waist.

## Mounting a horse

`lib/astride.cap` has a trooper mount, sit at attention and dismount by the drill of the Light Horse. Where the seat, irons and arches are comes from `programs/perch.cap` of `research/keel-tack` (#1233), and `programs/mounts.cap` writes the dressed rider, moment by moment, for that library to draw on its horse. The horse, its saddle and all that is strapped to it are solid to his legs (`lib/solid`): thigh, shin and boot are pushed out of it at every moment, and `programs/mounts.cap` stops rather than write a pose in which one is left inside. `research/keel-tack` then holds the legs against its own horse, separately, before it draws anything. The wind on his clothes goes with him in the file, and blows the mane, the tail, the grass and the dust too. The two are separate programs because #1219 and #1230 use some of the same names.

## Faces

![Six invented people, close to](images/faces.jpg)

`programs/portrait.cap WHO ORDER` draws a face from close to. #1219 lays each head out in named parts and leaves the painting to its shader; `lib/complexion.cap` does that painting in Capstan: iris, white and pupil, lids, lips, teeth, brows, the lines that years leave, roots under the hair, and hair with gaps between its strands.

**Skin takes its colour from melanin and blood**, by the published figures that #1223's medical library gathered. They are used here from the same sources, and none of that library's files are used, because its rules keep it apart from the game. Given only how dark a skin is, they come within about a tenth of the red that #1219 lists, and within a fifth of the blue, for its five lightest skins, and further out for darker ones; a correction does the rest. Light spreads under the skin before it comes out, red furthest. Where the blood lies thickest is judged by eye. Not medical.

## Nothing comes through what is worn over it

1. **Moving:** every free point of cloth is put outside the body a thousand times a second. On the trunk each garment lies on the one beneath it, and sleeves and trouser legs already on make a limb stouter for the next.
2. **Round a limb:** a sleeve lies on its own arm and nothing else, does not roll when the wrist does, and no point of a sleeve or trouser leg may cross the middle of the limb. Before that, a sharply bent elbow or knee could pull cloth right through itself.
3. **Fitting:** the layer under the clothes lies 7 mm inside the surface that clothes rest on, so cloth stretched between two points clears it.
4. **Drawing:** the picture is built from the skin outward, a garment at a time in the order they were put on. Where something is in front of a garment that goes over it, by no more than its own thickness, it has come through, and the garment is drawn. A coat below its buttons and a scarf are allowed only 40 mm, because a leg may step out of one and a hand may pass in front of the other.

Hands are the exception: a hand can truly be outside a skirt, so each is drawn wholly in or wholly out.

The under layer is opaque and has no way to be taken off. It goes from neck to wrists and ankles; for summer, from the top of the chest to the middle of the thigh, as #1219's `bare_of` does. Wet cloth gets darker and never clearer. [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies here.

## How it works

| File | What it has |
|---|---|
| `lib/fabric` | Weight, bending length, stretch, openness, water held and shed, friction on and inside, weave and shine of each cloth |
| `lib/finery` | Cloth of gold, figured, gilded, shot and watered silks, net, spangles, beads, stones and embroidery |
| `lib/weather` | Wind with gusts that travel, rain, spray, sun, drying (Penman 1948) and frost |
| `lib/cloth` | A sheet of cloth: extended position-based dynamics in steps of a millisecond, in whole numbers |
| `lib/shape`, `lib/wearer` | What cloth lies on: the skin of #1219's people, carried by their joints |
| `lib/bra` | Bras, their sizes, how firmly they hold, and dress forms |
| `lib/outfit` | Cutting and wearing garments. Cloth spans hollows: a front goes straight across the bust and falls from its fullest part |
| `lib/uniform`, `lib/uniform_1917` | The orders of dress, and what is known of each |
| `lib/laboratory` | A fabric from a mill's Kawabata sheet; Cusick's drape test, a crease test and a shear test |
| `lib/photo` | PNG and JPEG readers; a seamless tile from a picture |
| `lib/complexion` | Skin, eyes, lips, teeth and hair at each place on a face |
| `lib/worn` | Sweat, dust, days of wear and washing |
| `lib/solid` | A horse and its saddle as something a leg cannot enter |
| `lib/astride` | Mounting and dismounting; handing a dressed figure to another program |
| `lib/draw`, `lib/easy` | Pictures: threads, nap, satin, wet, raindrops, sun, sky and shadow |

## Cloth that behaves like cloth

Threads rub on one another. A cloth does not begin to bend or to go out of square until it is pushed hard enough for them to slip, and it keeps some of every bend. `lib/cloth` has this as a second spring beside the elastic one, that slips at the friction of the fabric. It is why cotton creases and wool does not, and it is half of how a cloth drapes.

```
Fabric f=from_kawabata("shirting",118,76,62,1939,1977);   // weight; then B, 2HB, G and 2HG in thousandths of their usual units
println($"{drape_of(f)}");                                // Cusick's drape coefficient, thousandths
```

Gider measured weight, bending, shear and drape of 185 commercial fabrics. Every third one in the thesis's order, 59 with whole records, was put through this solver from its figures alone, with nothing fitted:

| | Correlation with the laboratory | Mean miss, points of 100 |
|---|---|---|
| Before | 0.71 | 24 |
| Now | 0.87 | 10 |

(Run by hand with the C back end; `programs/checks.cap` repeats ten of them.) What was wrong before: solved once a millisecond, a light cloth could be no stiffer out of square than about 16 N/m, whatever its figures said, where real cloth is 13 to 400. Now each cloth takes two or three steps to the millisecond, and the part that is left is known and taken off beforehand.

Clothes are smoothed down as they are put on, so nothing sticks until they are straight; tunics, coats and bodices are pressed to the shape they were cut in, and hems are stiffened.

![Fourteen cloths in one colour](images/cloths.jpg)

`programs/swatches.cap` shows every cloth in one colour over one stand, so that only the cloth tells one from another. An edge has the cloth's real thickness, twice over at a hem, and stitches sink deeper into thicker cloth. Close to, every woven cloth is drawn thread by thread: over and under as its weave has it, plain, twill or satin, each thread wandering a little, twisted, thick and thin, with loose fibres standing off it (`programs/fabric_near.cap` and `programs/cloth_near.cap`). Linen, duck and denim have thick and thin places along their threads, felted wool is cloudy, velvet is dark looked straight into and bright along its sides, and light comes through thin cloth.

Sources:

- A. Gider, *An Online Fabric Database to Link Fabric Drape and End-Use Properties*, thesis, Louisiana State University, 2004, https://repository.lsu.edu/gradschool_theses/3902
- T. W. Shyr, P. N. Wang and K. B. Cheng, on the drape of natural-fibre woven fabrics, *Fibres & Textiles in Eastern Europe* 15 (2007), no. 3, from p. 81: mean bending, shear and hysteresis of cotton, linen, silk and wool
- P. Ukeya and P. V. Kadole, "Drape behaviour and shear properties of fabrics", *Indian Journal of Fibre & Textile Research* 48 (2023), 99-102: shear of heavier twills and linens

## Checked

After `make native`: `research/keel-cloth/check.sh`.

| What | Result |
|---|---|
| Droop of a strip at twice its bending length (Peirce's test), three cloths, three spacings | 38.7 to 41.4 degrees; theory 41.5. Without friction inside, which the theory leaves out |
| Stretch of a hanging strip under its own weight, jersey and knitted wool | Within 7% of theory |
| Fall through air in a quarter of a second | 255 mm; theory 264 |
| Lean in a steady stream, denim and duck, 3 to 4.5 m/s | Within 1.3 degrees of theory |
| Panels held by both sides, sagging only by going out of square, three cloths | Within an eighth of theory. It had been up to nineteen times too much |
| Drape of ten commercial fabrics on Cusick's drapemeter, from their measured weight, bending and shear alone | 6 points of 100 from the laboratory in the mean, 20 at most |
| Bent double and let hang | Cotton poplin keeps a crease of 6.6 mm, wool serge 0.5 mm |
| Water: caught against held, dripped and dried | Equal to the microgram |
| Eleven garments, walking in a gale and then drenched, seen from eight sides | No covered part of the body shows, in 497,212 places |
| Four outfits of two and three garments, walking in a gale | Nothing shows in front of a garment worn over it, in 556,860 places. The drawing had to correct about 1% of them |
| Twenty-four people in the under layer alone, winter and summer | No skin where there should be none |
| Twelve uniforms, seen from four sides | Nothing beneath a garment is seen in front of it, in 327,168 places. A separate sweep of all 159 found none in 4.4 million |
| Four uniforms walking in a gale | Nothing shows through, and every sleeve is still on its arm |
| Eight skins against the colours #1219 lists; more melanin or blood gives back less light; an eye has a pupil and a white | Within the limits set |
| 753 damaged picture files | Each read or refused; the program never stops |
| Programs the compiler must refuse (`refused/`) | 3 of 3 |
| Native and C compiler back ends | The same result for every check, and two film frames the same to the byte |

| Buttons: a jacket on a walker, done up, three undone, done up again | Edges 4 mm apart; 89 at the throat; 4 |
| Headcloth on four heads | Held about 6 mm off the scalp |
| Two robes in a gale: threads passing through another fold | 1,115; 6,182 when folds may pass. It was 645 before cloth had its real stiffness out of square |
| Sweat: taken up against held, dried and dripped | Equal within a thousandth |
| A week unwashed; then washed | More dust and grease, at collar most; salt falls to a fiftieth |
| Twelve riders mounting | The ball of each foot within 12 mm of its iron; their legs go round the horse, at most 1 mm further in than flesh gives (22 mm at the thigh, 10 at the shin, 6 at the boot) at any of 32,664 moments; no joint moves more than 66 mm in a hundredth of a second |
| 1,493 legs thrown at a horse and saddle | 1,492 pushed out, 1 reported as stuck; none left inside unreported |
| Shirts, jumpers, tunics, tees and dresses on eight women, dry, and soaked in a gale | The front never goes in between the breasts: it stands out by 3 mm or more on the average. A loose coat has folds of up to 6 mm |
| Nineteen bras on nineteen women | None of 107,455 places inside whoever wears it; straps and a size on each |
| Sixteen swimsuits and seven briefs on twenty-three women, slight to very full | None of 384,011 places inside anybody by more than about a millimetre; front meets back in one seam underneath, without a break; at least 66 mm wide between the legs; the layer beneath is whole |
| A suit out of the sea | Holds 99 ml; 22 after eight minutes of sun and breeze, 1 after half an hour more |
| The movement of five measured groups of women at a run, fitted; and walking, not fitted | Within 12 parts in a hundred of each published figure; 34 mm against 42, give or take 10 |
| Running, D cup: how much less moves up and down than with nothing | Everyday 35 to 49 percent (measured, one bra: 43); for the studio 48; for sport 55 to 62 (measured: 56 in one study, 70 in another). Stretchier or narrower straps, softer cloth and a shallower band each hold less |
| 2,622 women and bras: every size in the grid, heights, ages, shapes, uneven, after surgery, with child | Bands 8 to 42 and cups AA to M; none out of order. 20 wrong, where a few places come inside or a row of cloth is pulled apart: all on the largest bust (cup M), eighteen of them on the slightest body |

81 checks in all. Tolerances were chosen here, not taken from a standard.

## Known limits

- **Only some of the fabric figures are measured.** Shear and inner friction of the cotton, linen, silk and wool cloths follow the published means below. Jersey, viscose, velvet, knitted wool, oilskin and wool coating, and every figure for stretch, wind, water and thickness, are still typical values from general knowledge.
- **The drape figures were read through a tool that summarises a page,** not copied from the thesis by hand. Check a number against the thesis before relying on it.
- **A trouser leg can shake itself to pieces when a thigh is raised against the belly.** Of 27 moments of people climbing into machines, two stopped the dressmaker, both within 16 hundredths of a second of a pilot's thigh passing 20 degrees above level. The cause is not mended: take a moment just before or after.
- **Stiff fabrics come out a little too stiff:** of 59 fabrics fourteen miss by 15 to 38 points, every one of them too stiff.
- **Creases do not fall out with time, damp or ironing.** Published work says they do, sooner in wool and silk than in cotton.
- **Plain light cloths are alike from a distance:** poplin, viscose and serge in one colour differ in how they fall and shine, and little else, until their threads can be seen. How uneven six of them look was set against scans of real cloth; how cloudy or shiny was set by eye. Denim has no fuzz yet and looks too regular.
- **A headcloth worn over a thick cloak** bunches at the sides of the head; the fronts of one or two tunics still swing open below the belt; and a small dark speck shows at the knee of some breeches.
- **A loose jumper tucked into a skirt makes the skirt stand out at the waist.**
- **Slow.** On one processor core, through the C back end, a uniform is cut, hung and drawn in 3 to 5 seconds; it was about 14 before the wearer was measured once instead of at every stitch. The native compiler's code takes about twice as long. This is not for live display.
- **The show-through check looks for an inner garment in front of an outer one.** It cannot see a gap where the outer garment is missing altogether; the sheets were looked over by eye for those.
- **Folds feel one another only in part.** Robes, skirts, coats, scarves and headcloths do; tunics, trousers and capes do not. Between garments the drawing puts right what the movement misses, so an outer garment may look flatter there than it should. Arms pass through skirts and coats rather than pushing them.
- **Stiff cloth is a little too stretchy**: the solver looks at each thread once a millisecond. Denim stretches about four times what it should, which is still under a thousandth.
- **Steady wind is right, flutter is not checked.** In these tests denim starts to flutter somewhere between 4 and 6 m/s, and hangs lower then than the steady formula says.
- **Water runs down rows, not true downhill**, does not pass from one garment to another, and rain does not know what is sheltered by an arm or a hood.
- **Freezing stiffens a cloth but does not keep its shape.**
- **Lapelled coats** open only below the lapels, and the shirt front they show is painted on.
- **Only cloth gets dirty.** Faces, hands, hats, boots and leggings stay clean.
- **Briefs and the lower half of swimwear:** on some women a faint line shows across the front at hip level, and the short has small puckers at the leg. They are cut standing: how they ride up in a stride is not worked out.
- **Swimwear:** water, stretch, thickness and weight of the swim cloths are usual ones, not measured; fading is judged by eye; crinkle does not flatten when wet; a print breaks at the join down the back of an upper part.
- **Bras:** how much a cloth shares in holding is one number set by hand, so that the kinds fall in the range that published measurements give; nobody has worn these. Three directions of movement are worked out, but each side is one weight that keeps its shape, and a bra is taken only to hold up. A sports bra does not press the figure flatter, as a real one does. The cup on the label is worked out from what the bust itself adds, because #1219's ribs widen more towards the shoulders than a size chart expects.
- **Mounting:** hands close on what they hold by the clock, not by touch, and the horse does not feel the weight. The drill has the right hand on the rear arch before he springs; here it gets there on the way up, because with the iron so high his arm is not long enough.
- **Not photorealistic.** Hands are stiff, hair looks cut in locks from close to, and seams, darts and zips are drawn on, not sewn.
- Everybody walks in place. Everybody looks straight ahead, and faces do not yet show feeling.
- Relief from a photograph is a guess that darker is deeper: right for threads, wrong for print.
- Progressive JPEG and HEIC are refused, with a reason. A photograph's stored rotation is ignored.
- **The photograph readers decode untrusted bytes with `Tainted.at()`**, as `lib/shroud/ttf.cap` does. When the implicit-flow work (#1109 to #1128) lands they will need auditing as decoders like that one.
- `lib/draw` repeats the visibility and sky-light methods of #1222's renderer. They should become one library when both have landed.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

## Sources

- S. Haake and J. Scurr, *A dynamic model of the breast during exercise* (Sports Engineering, 2010), and Y. Cai and others, *A piecewise mass-spring-damper model of the human breast* (J. Biomechanics, 2018): the spring and damper. Abstracts only.
- A. Milligan, C. Mills and J. Scurr (ISBS): ten women of a D cup, running 5 km with nothing, an everyday bra and a sports bra, https://ojs.ub.uni-konstanz.de/cpa/article/view/5917/5400. A. Milligan and J. Scurr (ISBS, 2015): twenty-four women of 32F to 36E, https://ojs.ub.uni-konstanz.de/cpa/article/view/6486/5853. X. Chen and others, *Fibres & Textiles in Eastern Europe* 29 (2021), no. 2, https://doi.org/10.5604/01.3001.0014.6088: fifteen of A to C cups. J. Scurr, J. White and W. Hedger, *J. Sports Sciences* (2011), https://doi.org/10.1080/02640414.2010.521944: walking to running, D cup. The movement that the springs are fitted to and compared with.
- M. Norris and others (2020), accepted manuscript at the University of Portsmouth: how much 98 sports bras take off, and what in their making does it. J. Zhou and others, *Identifying effective design features of commercial sports bras* (2013): neckline, strap width and side depth. An excerpt and an abstract.
- *The Impact of Chlorinated Water and Sun Exposure on the Durability and Performance of Swimwear Materials* (PMC11548456, 2024) and *Seawater and Sunlight as Critical Ageing Factors Affecting the Mechanical Performance of Knitted Swimwear Fabrics* (PMC12692783, 2025): strength and thickness of nine swim fabrics after 200 and 300 hours. Read through a tool that summarises a page.
- Triumph's and Bonds's Australian size charts: bands and cups.
- M. Macklin, M. Müller and N. Chentanez, *XPBD* (2016); M. Macklin and others, *Small Steps in Physics Simulation* (2019).
- M. Bergou and others, *A Quadratic Bending Model for Inextensible Surfaces* (2006).
- F. T. Peirce, *The "handle" of cloth as a measurable quantity* (1930): the strip test, and the 41.5 degree rule.
- H. L. Penman, *Natural evaporation from open water, bare soil and grass* (1948).
- Skin: S. L. Jacques, *Phys. Med. Biol.* 58 (2013) R37; S. Prahl, omlc.org (haemoglobin); *J. Biomed. Opt.* 25 (2020) 085003 (melanin); H. W. Jensen and others, *A Practical Model for Subsurface Light Transport* (2001).
- Sweat: L. B. Baker, *Physiol. Rep.* 8 (2020) e14524; C. J. Smith and G. Havenith, *Eur. J. Appl. Physiol.* 111 (2011) 1391. Soiling of collars: S. Rajaganesh and others (2013), after M. J. Schick (1977).
- Mounting drill: Australian Light Horse Association, sections 75 to 77 (lighthorse.org.au). Smooth paths through set places: F. N. Fritsch and R. E. Carlson (1980).
- PNG: RFC 2083; DEFLATE: RFC 1951; JPEG: ITU-T T.81.
- How uneven a cloth looks from close to (swim knit, jersey, satin, poplin, linen, denim) is set against scans of real cloth from Poly Haven (polyhaven.com), all CC0. None is in this repository, and none is drawn from: only the spread of light and dark was compared.
- The brick photograph is scikit-image's `brick` sample, which that project lists as CC0. It is not in this repository.
