# Keel sport

**Status:** research prototype for Keel, stacked on #1240 (buildings) and #1225 (cloth). Not a supported contract. All Capstan.

Grounds, grandstands, balls and players for field sports, beginning with Australian football.

![Grass at an ankle, standing, and from the stand](images/grass.png)

![An invented ground, from the reverse camera and from the air](images/stadium.png)

![Thirteen Australian grounds from the air, and two from the main camera](images/venues.png)

![Two seconds after a goal, from the post: its supporters are up](images/goal.jpg)

![Dusk and night under floodlights](images/night.png)

![Eighteen of the audience, close to](images/audience.jpg)

| Library | What it does |
|---|---|
| `lib/oval` | A ground's lines and posts from the Laws of Australian Football 2026, Law 3; where sixteen a side stand at a centre ball-up, and whether that is lawful |
| `lib/stadium` | **A whole ground from a short description**: tiers, roofs, rooms, screens, lights, a grassed bank. It draws it, counts its seats, says how many are under cover, places its cameras, and reports what is wrong with the design |
| `lib/bowl` | The rows themselves, round an oval or a rectangle with round corners. The height of each is worked out from whether people can see over the row in front. Stairs, ways in, seats, spectators, fence, light towers |
| `lib/stand` | Roofs hung by cables from masts, carried on trusses, in one shell, in a ring (plain, waved, with a rim, or round a square opening), or slung from an arch; an old members' pavilion; glass-fronted rooms; lit ribbons; big screens that show a picture; the outside; benches; a park |
| `lib/marks` | Capstan's and Keel's marks, as shapes, for the boards and the big screens |
| `lib/cameras` | Where the cameras stand at a big match, 28 of them, worked out for any ground from Free TV Australia's OP-33; the decks, crane, rail and cables that hold them |
| `lib/pitch` | A rectangular pitch and its goals, from Law 1 of the IFAB's Laws of the Game |
| `lib/showground` | An invented ground, to show how one is described |
| `venues/australia` | **Thirteen Australian grounds**, each described from published figures |
| `lib/audience` | **The people in the seats**: who comes, how they sit, where they look, and how much of them to draw |
| `lib/shoot` | A ground made ready once, then as many pictures of it as are wanted, from any camera at any moment |
| `lib/frame` | A picture, or one strip of it, so that several programs can share the work |
| `lib/cricket` | **The same oval in summer**: posts out; square, pitch, creases, circle, rope and sight screens in; and football back again |
| `lib/figure` | **Players from Keel's athletes**, read from the files that library writes, and moved apart until nobody is inside anybody else |
| `lib/ball` | A football from its two circumferences, and its flight with drag |
| `lib/bodies` | Somebody from Keel's athletes who can move: a shape at rest, and where each of 66 bones carries it |
| `lib/moving` | A kick from one footballer to another: she runs in and kicks, the ball flies, the other runs, leaps and marks it; and several players at once, with a ball that goes from one to another |
| `lib/filming` | What the programs that draw a film share |
| `lib/scenes` | A film of a still place with many things moving in it: only what moves is traced again. The idea is #1249's |

## Describing a ground

```
Stadium a=stadium("The Show Ground",g,laid_out(g),bowl(170000,143000));      the field, then the fence round it
a.tier_up(0,360,2600,1150,28,820,75,12);                                      a tier over half the way round: how far back, how high, rows, tread, C-value, entry row
a.roof(HUNG,0,360,20000,54000,40000,35000,18000);  a.lights(90,4,62000,48000);
List<string> wrong=a.faults();   a.count();   a.covered();   a.cameras();   a.raise();
```

`faults()` finds heads through a roof, a tier with no room to stand beneath it, rows that cannot see over the row in front, a back row that looks into the tier above, and a tower of ramps that an arch or a stand runs into. An empty list does not mean that a building would stand up: nothing here is structural engineering.

## Australian grounds

`venues/australia` describes the Melbourne Cricket Ground, Perth Stadium, Docklands, Adelaide Oval, Lang Park, the Sydney Cricket Ground, the Gabba, Stadium Australia, Kardinia Park, Carrara, Melbourne Rectangular Stadium, Sydney Football Stadium and Western Sydney Stadium. `programs/survey` prints how each compares with what is published: seats are all within 25 in a thousand, and the share under cover, where a figure was found, within 50. `programs/venue_photo` takes a picture of any of them from any of its cameras.

**They are likenesses, not surveys.** The field, the number of seats and the kind of roof come from published figures; how the tiers divide, their depths and heights, and all the detail of the outside are supposed, and chosen so that the seats come out right. The Melbourne Cricket Ground's outside follows what is written of it: three glazed entries on the north, held by nets of steel rod, and ramps inside the southern stand, drawn behind open floors. Perth Stadium has its folded bronze over an earthy cast base, Adelaide Oval its brick arches, bronze blades, fig trees on the mound and scoreboard of 1911, Sydney Football Stadium its bronze fins over a base the colour of sandstone, Melbourne Rectangular Stadium its twenty shells of steel tube and triangles, Stadium Australia its four towers of ramps and the blocks its arches push against, Western Sydney Stadium its roof of cloth hung under the steel, its open frame and its western stand in wood, Lang Park its four clear-span trusses, and Kardinia Park a northern front of folded metal (`lib/fronts`, `lib/landmarks`, `lib/shells`), from written descriptions and pictures looked at; the other grounds' outsides are plain. They are known by their places and not by a sponsor's name, and the only words on their screens and ribbons are KEEL and CAPSTAN. Nothing here should be used for an evacuation, a seating plan or a structure.

Each ground knows its latitude and longitude and which way it faces, so the sun and the shadows of its stands and trusses are where they would be on the day (`a.sun(2026,10,24,870)`). Which way it faces is to the nearest quarter of the compass, going by what its ends are called; that the main cameras are on the west side is supposed.

## A match

![A contested mark, held](images/contested-mark.jpg)

![The same kick, punched away](images/spoil.jpg)

![A ruck contest in the centre](images/centre-ball-up.jpg)

![A tackle on the wing](images/tackle.jpg)

`programs/match.sh LIST OUT.ppm W H SAMPLES` takes a picture of a moment. A list names a camera and, for each player, who she is, which of the football moves she is making, how far through it she is, and where she stands. `plays/` has a contested mark held, one punched away (`spoil.txt`), a ball-up in the centre and a tackle on the wing. Two in a tackle, a ruck contest or a contested mark come from one piece of work in keel-physics (`football/takes`): give both the same place and turn, as moves 200 and 300 upwards, and they are kept as they were worked out. Keel's athletes dress and pose each player in a program of their own (`research/keel-athletes/football/match`) and write her to a file; this library stands her on the grass. The two cannot be one program: they share names, and together they pass the compiler's limit.

`programs/film.sh OUT.mp4 W H SAMPLES PLATE` films one kick and one mark. Each player is made once and carried from picture to picture by her bones, at the speed her own training allows; the ball flies by `lib/ball`'s rule, and she who marks it starts her run so that her hands are where it comes. What does not move is traced once.

`programs/play.sh ruck OUT.mp4 W H SAMPLES PLATE` and `play.sh tackle ...` film several players at once, from `plays/moving/`. The contests are the ones worked out in Keel's physics (`keel-athletes/football/takes`): two bodies meet by their weight, speed and strength. Before the recording begins the players run in as they were running when it was made, or walk up from where they waited; the umpire throws the ball up and goes backwards out of it, and a rover runs onto the tap. A foot that is down stays where it was put (`keel-athletes/football/match/footing`). Two in contact are written knowing of each other, so that neither goes into the other (`match/apart`); their rows must have the same coarseness and times. `EVERY=20` films at half speed.

A play may be several shots, cut one to the next: `play.sh passage ...` is a centre ball-up, the tap, the rover who takes it, runs two strides and kicks, and one of her side who runs in and marks it 34 m away. One player goes from one move into another in a single file (`keel-athletes/football/match/moments`, `a_chain_`): both moves are written to join at the same foot of a run. The ball flies by the same rule as the single kick, and she who marks it is timed by it.

**Nobody goes through anybody.** Each file says what room its player takes up, as eighteen pills. Before a picture is drawn every pair is compared and moved over the ground until they only touch. Whole players move; limbs do not give way. That is for players who are bodies in `keel-physics`, whose step has the same rule.

`programs/moments.cap` films people who are already posed: each is a row of files, one for every picture, and the ground and its crowd are built only once. If the crowd keeps still it is also traced only once, as `film_photo` does. Keel cricket's clean bowled is filmed with it.

The clubs, colours and players are invented.

## Outside

![The Melbourne Cricket Ground from the south](images/outside.jpg)

`a.outer(...)` is glass between slabs, `a.decks(...)` open floors of concrete with ramps between them, and `a.gatehouse_(...)` a glass hall to come in by. The other grounds still have only the first.

## Cricket

![The Melbourne Cricket Ground laid out for women's cricket](images/cricket.jpg)

`a.for_cricket(women,white_ball)` turns any of the nine ovals over to cricket and `a.for_football()` turns it back; a rectangle refuses. Creases, circle and rope are where the Laws and the ICC's conditions put them: a rope is 60 to 70 yards from the middle for women and at most 90 for men, and 3 yards inside the fence. Stumps, bails and players are left to the game. The Laws and conditions used, and what is supposed, are at the head of `lib/cricket`.

- The square is painted and has no blades, since it is mown shorter than can be seen from the boundary.
- The pitch's hardness, grass and wear are supposed, not measured.
- No covers, no bowlers' run-ups worn into the outfield, and no drop-in tray's edge.

## Soccer

`venues/rectangles` adds five grounds to the four rectangles already in `venues/australia`: Hindmarsh in Adelaide, Perth Rectangular, Newcastle, Central Coast at Gosford and Campbelltown. `ground_set(n)` gives any ground by number, and 300 more than an oval's number gives that oval laid out for soccer (`a.for_soccer(long,wide)`): the Melbourne Cricket Ground, Docklands and Stadium Australia.

`lib/soccer` has the ball. Its drag falls away above a critical speed and its spin bends it; it bounces and rolls within what FIFA asks of a good natural pitch, comes off posts and bar, and is held by the net. Goals, corner flags and benches are there too. The players are in [keel-athletes/soccer](../keel-athletes/soccer/README.md); their `programs/figure` takes the place of football's in `programs/match.sh`.

- **Seats:** the four whose seats are published are within 25 in a thousand of it. Campbelltown's 17,500 counts people on grass banks, and no number of seats was found, so its 11,392 are not compared.
- **Not drawn:** Stadium Australia's lower seats, which move in for a rectangle; anybody on the grass banks; the water at Gosford.
- **Supposed:** the shapes and heights of the stands, as for the other grounds, and how much a spinning ball swerves, which was fitted to one paper. A ball without spin does not wander as a real one can.

## Night

Once the sun has set the floodlights are on (`keel-twin/lib/render/floods`): the towers, or a dozen rows of lamps under the roof's edge where a ground has no towers. `venue_photo ... MINUTES` sets the time.

- **How bright:** 1,400 lux on the field on average, with roofs and stands in the way; that is what Free TV Australia's OP-31 asks for at major grounds, though it asks for it towards the camera and here it is on the level. The darkest place on any field gets a little over half the average, the best grounds are even throughout.
- **How it is drawn:** each bank is a light with a size, asked for at every surface in proportion to what it gives there, so players and posts have several soft shadows. Distant grass is told by a table measured off real blades, for light from any side.
- **Dusk:** the sky's light follows the figures of the American Meteorological Society's glossary for sunset and the end of civil twilight. Its blueness is made up. So are the haloes round lamps, which are a tenth as strong as an eye would see.
- **Supposed:** which grounds light from the roof, the towers' places and most of their heights, how light spills past the field, and the lamps' colour. There are no house lights in the stands. Before sunset the lamps are off: sun and lamps together are not done.

## The audience

They are Keel's athletes (`research/keel-athletes/crowd`), the same people as the players: grown, dressed and invented, each with a build, a face, hair, skin and an age of their own. Twenty-four are made, fourteen men and ten women, twelve of them for the seats of those in hats, and each can wear an outfit of their own from the modern fashion library (`research/keel-modern`, whose `programs/packed` cuts it to their measure; `OUTFITS` names the folder for `programs/crowd.sh`). Each is written to a file once, at rest, at five degrees of detail and with seven faces, together with where every bone goes for each of sixteen ways of sitting and standing and five ways of looking. This library reads the files, bends whoever a picture needs, and the seat gives the clothes their colours. `programs/crowd.sh` makes the files the first time a picture is taken, in half an hour or so on four processors.

| | Counted or measured | Those who come |
|---|---|---|
| Men in a hundred | 59 (ABS, Australian Rules, 2009-10) | 58 |
| Under 55, in a hundred | about 80, equally from each ten years (the same) | 78 |
| Height, men and women | 1756 and 1618 mm (ABS, 2011-12) | 1753 and 1615 |
| Waist, men and women | 993 and 910 mm (ABS, 2022) | 1010 and 920 |

They lean forward, sit back, fold their arms, clap, hold a cup or a telephone, or now and then stand, and turn their heads to the ball as far as a neck will go. They come in parties of one to seven and leave their empty seats between one party and the next. More wear hats where the sun falls, which is worked out for each seat. `programs/row_photo` shows eighteen of them close to, at rest or at a goal. `keel-athletes/crowd/programs/checks` measures 2,400 people made by the same rule.

**They react.** `goal(whose, since)` says who scored and how many hundredths of a second ago. Each party has come to see one side win, or neither. Nobody moves until they have had time to notice; then those it pleases get up, cheer, punch the air or film it, the others put their hands to their heads and sink in their seats, some only clap, and all settle again within a minute. Their faces do as they do. A seat with nobody in it is tipped up. Somebody's place in all this is worked out from their seat and the time alone, so any moment can be drawn without the ones before it. They get up and sit down in six steps, and hands that clap and arms that pump go round in six; from one other posture to the next they still jump. Whoever is in a seat stays the same person.

**Supposed, not measured:** all of how they react and how soon; the shares of skin colour, of each way of sitting, of hats, of standing, and of parties of each size; the spread about each average; and how many are over 65. The counts were of people over 15, and Keel draws only adults, so nobody here is under 18, though children come to matches. Outfits are cut in two sets of twenty-four, for a cold day and a warm one; without one, somebody wears the athletes' own top, trousers and shoes. Close to, the edges of open jackets look ragged, and there can be a gap at the armpit under a raised arm.

Each is drawn with as much detail as can be seen: up to some 400,000 triangles beside the camera, about 1,300 across the ground. `programs/roll_photo` takes many of one ground and builds it once.

## Speed

`programs/frame.sh OUT.ppm VENUE CAMERA W H SAMPLES` makes a picture with every processor: each traces a strip of it.

One thread, C back end, 320 by 180, Stadium Australia, in millionths of a second for each sample. The machine is shared and its speed wanders by a third, so these are the least of two runs:

| Camera | Without beams, small boxes and remembered light | With them |
|---|---|---|
| Main | 10.2 | 5.6 |
| From the air | 5.0 | 4.3 |

- **Distant grass from a table.** A blade less than a pixel wide is not looked for: at the start real blades are traced from 25 heights and all round, and what they look like is used from then on. By itself this halved the time of the main camera, and it is in both columns.
- **Beams.** All of a pixel's rays start from the few branches of the search tree that its pixel can see, and all rays to the sun from those that shade their patch of the world. Half as many boxes are tried (297 to 148 a sample at the main camera) and the rays meet just what they met before, which is checked.
- **Smaller trees.** A box takes 32 bytes and not 64.
- **Bounced light remembered** (`Eye.recall`, off unless asked for). Where the sun is full on, one ray in four goes on to look for bounced light and carries the others' share; and what each patch 3 m across sends back is worked out once. For the same error against a picture of 768 samples it is between 1.2 and 2 times as fast.
- **`Eye.thrift`** leaves a pixel early once its light seems known. Measured the same way it gains little and makes the picture slightly dark, about 1 step in 256, so nothing here uses it unless told to.

**Added to the digital twins' libraries, for everybody:**

| | |
|---|---|
| `land/turf` | A mown field whose lines are rules and not pictures |
| `land/sward` | Grass that is really there: some 300 million blades on a full-sized ground, kept as seven pieces that thin out where they overlap, so that no seam shows. It has an `Estate` to itself, `Eye.sward` |
| `render/kit` | Colours by rule: kits with numbers, seats, crowds, blades, leather, and lit screens that show a picture |
| `render/estate` | Things turned by any angle, kept as fine as a sixteenth of a millimetre, and moved from frame to frame |
| `render/tree` | `refit`: something that moves or bends keeps its search tree; one thing to a leaf where each is costly to try |
| `render/path` | Light through a blade of grass from behind; distant grass from a table measured off the real blades; beams, and bounced light remembered (`recall`); lit things in the still scene as well as in what is stood in it; a lens with a width and a focus; level ground found by one division; a window of a picture |
| `science/roots` | Moved out of `render/light`, so that a program can have it without the quick renderer |

The struct `Fabric` in `buildings/fabric` is now `Facing`: Keel cloth has a `Fabric` too, and the two could not be in one program. The buildings' list of sources is now two, `TOWN` and `VICTORIA`, and only the first has the furniture: with the grass, both together are more than the compiler takes in one program (250,000 nodes).

## People, clubs and places

- **Everybody is invented and grown.** No real player's name, face or number is used, as [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) requires.
- **The only marks here are Capstan's and Keel's own,** drawn over from the pictures in `assets/branding`. No club's, league's or other maker's is here, nor any club's guernsey. Real clubs' names and colours go in `match/`, which git ignores. Using them in anything published or sold needs the leave of whoever owns them.

## Checked

`research/keel-sport/check.sh`: over 110 checks, all passing. `research/keel-twin/check.sh` also passes with the changes above. Among them: chalk where the Laws put it; unlawful starts refused; flight without air against the textbook answer; boot and hands at the ball when it is kicked and caught; every seat counted against the length of its row; rays on turned things against the same triangles written out; no fault in any of the first thirteen grounds, and their seats near what is published; and distant grass within 9 in a hundred of the brightness of the blades it stands for, from twelve directions (most are within 5); rays begun from a beam's branches against the same rays begun from the root; bounced light remembered against bounced light traced; the sun due north at noon at every ground; and the audience's sex, age, height and girth against what the ABS counted and measured, each in a seat, dressed, and looking at the ball; that nobody reacts to a goal before they could have seen it, that supporters get up and opponents do not, and that all settle; the two marks whole, on the right sides, and not mirrored on the screens; every ground's floodlights bright and even enough, and what reaches the field of one with its stands in the way; grass by lamplight near and far; dusk against what was measured; and nothing in the face of any of the 284 cameras; and named stands on the side of the compass they are on in the world.

Faults they found, now mended: lines faded twice too fast from far off, a marked ball hung in the air for most of a second, upper tiers whose people could not see over one another, grass twice as thick along every seam, a camera whose zoom missed by one part in twenty, a penalty spot with a hole in it, a bay of seats lost wherever two stands met, a camera behind a pane of glass and another inside a wall, a tower whose light half missed the field, and spectators who became somebody else when they stood up.

## Limits

- **Assumed, not sourced:** the ball's drag (0.42), mass and spin, the width of a line, eye height, and the movements that did not come from keel-physics, which were made by eye and not from motion capture.
- **Clothes are carried by the body and do not hang or flap.** When a spectator's arm goes up, skin shows through at the armpit close to.
- **Not live.** A frame takes seconds to minutes. Through the C back end it is about three times as fast as native code.
- Spectators are twenty-four bodies, and most postures change at a step: at a goal, look-alikes can be found.
- **Cameras:** OP-33 gives heights for the main deck, the reverse and those behind the goals. Where the others stand, and how wide every lens is, are supposed.
- **Stadiums:** the sun comes through a glass roof undimmed. A roof that opens is drawn open. Every ground has the same park round it.
- There is no match yet: `plays/` are moments, and the films are one kick and mark, one ruck contest, one tackle and one passage of play that joins a tap, a kick and a mark, each written beforehand: nobody decides anything. Those who wait or run past are not in the contest's physics; they are only kept clear of it. Two in a tackle lie still once the recording ends. The physics gives each body simple rounded limbs, thinner than the people drawn on them and without hands, so `keel-athletes/football/match/apart` moves arms, legs and trunks until the two drawn skins only touch. A little is left: in the films' own files, looked at every 80 ms by a program that is not part of this, the deepest any point goes in is about 2 cm where it was 4 to 5, and there is 96 hundredths less of it in the tackle and 99 in the ruck contest. It looks at one player against the other, the ball and the ground, not at a player's own limbs against each other. Of the fifteen contests written down, by `contact_checks`, 99 hundredths of it is gone; `tackle_behind` and `ruck_wrestle` still have a few moments where one is 4 to 5 cm in, and in `ruck_leap_second` and `tackle_spill` a hand or a foot changes its speed 20 to 30 mm more sharply in 40 ms than it did. The two films were made just before crossed and trapped limbs were mended for the others.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.
