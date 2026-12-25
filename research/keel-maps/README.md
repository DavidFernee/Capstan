# Road to Beersheba

![Beersheba from the crest, over the real ground](images/crest.jpg)
![Going in on foot](images/on-foot.jpg)
![The evening of 31 October 1917](images/evening.jpg)
![Good Friday 1915](images/cairo.jpg)
![The remount depot](images/depot.jpg)

**Status:** research prototype, stacked on `lane/keel/saddle`. Playable.

Two games on one page. **Ride with the Light Horse** is one trooper's war in the first person, action by action as it happened; Beersheba and the remount depot at Moascar can be played, the rest is listed as still to be built. **Take command** is Allenby's map, July to November 1917, where the war can go another way, and where the player may ride in one mounted attack a turn himself.

| File | What it holds |
| --- | --- |
| `game.cap` | The rules, the enemy and the state: whole numbers in lists that never grow. The same seed and orders give the same war |
| `game_view.cap` | The live board and every word the player reads |
| `game_checks.cap` | 1,200 wars played by four kinds of commander, with the state checked after every turn |
| `trooper.cap` | The first-person rules: the horse's paces and breath, the charge, the trenches, the depot and everything said there. Fifty steps a second, whole numbers, lists that never grow |
| `condition.cap` | How the horse is and how his rider is: water, feed, rest and spirits, what wears them down, what puts them back, and what they do to his pace and nerve. Kept apart so that better rules can replace it |
| `herd.cap` | What horses do left to themselves: graze, drink, dung, see off flies, look round at whoever comes, take fright and droop, and the same for the player's own |
| `dial.cap` | The dial at the top left, drawn with Shroud: a marching compass with the horse's gauges down the left of its rim and his rider's down the right. Its bearings are true for the charge at Beersheba and supposed elsewhere |
| `actions.cap` | The Light Horse's actions in order, from the War Memorial's list |
| `trooper_checks.cap` | About a thousand charges by four kinds of trooper, and a walk round the depot |
| `field/` | Programs that bake the real Keel horses, saddles, uniforms, depot and town into light models |
| `forces.cap`, `stages.cap`, `ground.cap` | Units, positions and places from the histories |
| `chart.cap`, `campaign.cap`, `page.cap` | The staff maps and the page |
| `relics.cap`, `capitals.cap`, `menu.cap` | The menu picture and its lettering |
| `web/` | What a browser needs that is not Capstan: a runtime stand-in and bridge (C) and page scripts (JavaScript) with the shaders and sound. No rule of the game is there |

**Baking** needs the other lanes checked out, because each part lives in its own: `lane/keel/saddle` (`bake_horses.cap`), `lane/keel/cloth` (`bake_men.cap`, with `men.py`, which adds a way to read that library's triangles), `lane/keel/remount-depot` (`bake_camp.cap`), `lane/keel/buildings` (`bake_town.cap`, `bake_school.cap`), `lane/keel/furniture` (`bake_wells.cap`, `bake_cairo.cap`) and `lane/keel/arms` (`bake_arms.cap`). Compile each with its lane's sources and `bake.cap`, then run `field/packs.sh`. The sounds are `research/beersheba-sound`'s (#1247): `field/bake_sound.cap` lays them end to end, needs that library's `rush` and `wind` exported, and ffmpeg makes the MP3. Four lines, the trooper's, the sergeant's and the Major's two, are recordings that David made for the game; `field/voice.sh` adds them, and they are not in the repository. After new horses are baked, `field/seats.py` fits the riders to them. `web/field.js` sets the sounds off by what happens in the ride. The baked files are not in the repository.

`build.sh` draws the maps and the page, `build-game.sh` makes the browser game (it needs `pip install ziglang`), `build-menu.sh` renders the menu picture. All write to `build/campaign`.

**Capstan-only policy:** `web/` is an exception of the kind `research/keel-k7` proposes, for the same reason: Capstan has no WebAssembly target. The stand-in runtime is not Capstan's and carries none of its assurance. Approval: not given.

**Found on the way:** the HTML checker cannot follow `<select>`, so the page script makes that one control.

Positions are reconstructed from published histories. Strengths in the game are rough steps. No badge, insignia or existing artwork is copied. Map lettering is DejaVu Serif, cut down to Latin (`fonts/`, with its licence).

**Good Friday, 1915.** `wazza.cap` is a street in Cairo on 2 April 1915, played on foot with nothing to press: people speak as he comes up to them, and stopping beside a thing is how he does it. Its head says what is from the record and what is made up. `floor_at` tells which of several floors is underfoot, so the three flights of stairs are climbed. `field/bake_cairo.cap` builds the street, the stairs and the room, with the furniture of `research/keel-furniture` (#1248); `field/bake_piano.cap` makes the hymn, the fall, the fire and the crowd. `wazza_checks.cap` follows the corporal up and down again. The fall is worked out by Keel's physics: `field/bake_fall.cap` takes the piano, its 206 pieces and the strength of its 343 joints from `lib/wreck.cap` of `research/keel-furniture` (#1248), lets it go from this window, and writes down where each piece is fifty times a second. The strengths and the way it leaves the sill are supposed, and nothing was compared with a real fall.

**Romani, 3 to 5 August 1916.** `romani.cap` plays the battle in the first person with the 1st Light Horse Brigade: the posts by Mount Meredith at night, the rush, back by halves to the led horses, Wellington Ridge at first light, and the bayonet advance at daybreak on the 5th. Nothing is pressed: he fires when he kneels still and looks at a man. Its head gives the sources and says what is supposed, which includes the shape of the sand, the distances, which are shortened, and every word spoken. The moon had set hours before the attack, by calculation, though some accounts have it later. `romani_checks.cap` plays it five ways.

**Magdhaba, 23 December 1916.** `magdhaba.cap` plays the day with the reserve, the 1st Light Horse Brigade: the night march, ten minutes of it on foot, the halt at first light, the gallop into the dry river, the rifle pits along its banks, the redoubt, and the ride home on a third night without sleep, when what stands beside the road is gone as soon as it is looked at. Its head gives the sources and says what is supposed: the shape of the river and the works, every distance, and every word. `field/bake_plane.cap` makes the B.E.2c that brings the airmen's report. `magdhaba_checks.cap` plays it five ways.

**Rafa, 9 January 1917.** `rafa.cap` plays the day with the 1st Light Horse Brigade: up the old road by a full moon, the first grass (a horse stopped on it eats), the pillars on the frontier at sunrise, the slope by rushes, a run back for ammunition, the order to break off and the New Zealanders who never had it, and a wounded man led in after dark. Its head gives the sources and says what is supposed: the ground, every distance, a wagon for this brigade, how the order came, and every word. `field/bake_rafa.cap` makes the grass, the pillars and a sand-cart, and brings the heliograph, and the depot's second forge and saddle, from `research/keel-furniture` (#1248). `rafa_checks.cap` plays it five ways.

**Gaza, the first time, 26 March 1917.** `gaza.cap` plays the day with the 2nd Light Horse Brigade: round behind the town by compass in the fog, down to the sea, in through prickly pear that has to be cut, a captured gun aimed by looking through its barrel, a street, the infantry of the 53rd (Welsh) Division, and the order to come away. Its head gives the sources and says what is supposed: the ground, the hedges and the street, every distance, every word, and that anybody but a New Zealander looked through that barrel. `field/bake_gaza.cap` makes the prickly pear, an olive and the hole in the wall. `gaza_checks.cap` plays it five ways, one of them walking at the hedges.

**Gaza, the second time, 19 April 1917, and the summer.** `second_gaza.cap` follows the 9th Light Horse Regiment's war diary: forward through the barley at four in the morning, a redoubt under fire, white flags at nine, back at noon, the counterattack at half past four, withdrawn after dark. Whoever keeps still in the barley is hidden. Then the summer: sand brushed off a church floor at Shellal, the horses in the sea at Marakeb, and Beersheba seen through a pair of glasses. Its head gives the sources and says what is supposed: the ground, every distance, every word, and that one trooper was at all of it. `field/bake_summer.cap` makes the barley, a Mark I tank to its published size, and the floor, which is made up in the manner of the Shellal Mosaic and is not a copy of it. `second_gaza_checks.cap` plays it five ways.

**Jerusalem, November and December 1917.** `jerusalem.cap` follows the 10th Light Horse Regiment by the 3rd Light Horse Brigade's own account: a horse led over the hills to the broken bridge at Bittir, who stops at every ledge until somebody stands by him; 8 December in the rain, in the gap between two divisions; the ride in on the 9th; and the guard at the Jaffa Gate on the 11th. Its head gives the sources and says what is supposed: the ground, the plan of the gate, the fight at the wall, the crowd and every word. General Allenby is not drawn as a likeness, and nothing is put in his mouth. `field/bake_jerusalem.cap` makes the walls, the gate with its clock tower, the citadel, terraces and the bridge. `jerusalem_checks.cap` plays it five ways.

**Jericho, 20 and 21 February 1918.** `jericho.cap` goes with the 1st Light Horse Brigade down the Wadi Kumran in single file by the moon, to the Dead Sea at first light, and up the valley into an empty town. On the track the way to do it is to press nothing: the horse finds his own feet, and will not be turned over the edge. Its head gives the sources and says what is supposed: the ground, every distance, where the spring is put, and every word. `field/bake_jericho.cap` makes the rocks, palms, saltbush, mud houses, the spring and the hares. `jericho_checks.cap` rides it five ways.

**Voices.** A caption is spoken if there is a recording with its number in `voices.mp3`. `field/voices.py` cuts one from an actor's recording, mends what the microphone clipped, and levels it by how it is meant to be said. Neither the recordings nor the file is in the repository, and the page does without.

**Horse and rider.** Each has numbers from 0 to 1000 that carry over from one ride to the next and are kept with the war. A dry or tired horse is slower, longer getting his breath, and likelier to shy or refuse; an uneasy rider makes him worse. Nothing is pressed: he drinks and eats where he is stopped, he turns towards water by himself if he is dry and let alone, and a halted rider drinks from his bottle. The horse's water, heat, sweat, weariness and fear are the rules of `research/keel-twin/lib/animal/life.cap` (#1300), copied without the parts that draw him, and run second for second; that file says what is published and what is supposed. The night march, the midday water and feed and the load are from the Australian War Memorial. The rider's rates are supposed. `condition_checks.cap` tests that care and neglect both tell.

**What the horses do.** The poses are `research/keel-twin/lib/animal/life.cap`'s (#1300), baked by `field/bake_herd.cap` from that branch with `research/keel-tack` (#1233) laid over it. The two do not yet build together: both have a private `eased_`, and the scratch copy they were baked in renames the saddle's. Between poses `web/field.js` bends the neck, swings the tail and darkens the coat with sweat, by numbers `herd.cap` sends. How often they swish, stamp and throw their heads is held to the counts #1300 cites. How long each stays at one thing is supposed.

**The evening of 31 October 1917.** `evening.cap` follows the charge: he rides in by moonlight, waters his horse, follows an ambulance sergeant's lamp to the dormitories of the boarding school, and sleeps by his horse. The school is `research/keel-twin/history/beersheba.cap`'s, inside and out (`field/bake_school.cap`), with its own furniture left out and `research/keel-furniture`'s put in (`field/bake_wells.cap`). `school_plan.cap` is baked from the same walls, so what can be seen is what stops him. `evening_checks.cap` makes the visit four ways.

**The governor's house.** After the ward a man of his own section shows him through it: he waits at each corner, turns and beckons. The house is `research/keel-twin`'s with its furniture left out and `research/keel-furniture`'s suites (#1248) put in, room by room, by `field/bake_wells.cap`. `field/house_plan.py` marks walls and furniture on one plan, so both stop him. How it was furnished, and that anybody went through it that night, are supposed.

**Weapons.** `research/keel-arms` (#1268) made small by `field/bake_arms.cap`: Lee-Enfield, 1907 bayonet and Mauser in the men's hands, a Maxim on each flank of the first trench, Krupp field guns before the town, 13-pounders and limbers behind the start. How many stood where is supposed. Our battery fires over the riders' heads until they are 900 m from the first trench, its barrels running back as #1268's drill has them; their field guns flash when a shell is on its way. Our fire is there to be seen and heard and changes nothing. Flash, thin haze and dust, since cordite is nearly smokeless. Men going in on foot carry the rifle with the bayonet fixed. Each gun has a crew in the cloth lane's own dress for them, who put their hands up once the line breaks; ours wear British infantry drill, since that lane has no horse artillery. The lip of the trench is `keel-arms`' sewn sandbags. `research/keel-1917` (#1276) is not used: this game decides hits by its own odds, set against the record. Nor is its charge board (#1282): it costs several times what the charge did, as its own notes say.

**The ground at Beersheba is real.** `beersheba_ground.cap` is baked by `field/bake_ground.cap` from NASA's SRTM tile N31E034 (public domain; heights every 30 m, February 2000): 24 km each way coarsely, 3 by 11 km finely. `gzip -dc N31E034.hgt.gz | bake_ground > beersheba_ground.cap`. How well it fits:

| | Recorded | Here |
|---|---|---|
| Point 1280, a mile south of where the 4th and 12th formed up (12th Regiment's report) | 1,280 ft | 1,292 ft, the hill at 31.210 N, 34.883 E: **our identification** |
| Point 1180, whose machine guns fired on the left, 3 miles south of Tel es Saba | 1,180 ft | 1,196 ft, 3.8 miles from it: **our identification** |
| The town first seen from the top of a ridge | yes | hidden at 8.2 km, in view from the crest at 7.8 km |
| The sun at half past four | late, before dusk | 3 degrees up, 250 degrees: ahead of the riders and a little left |

Still wrong or supposed: buildings of the modern city are filtered out, not surveyed out; the wadi's steep banks are too narrow for the radar and are missing; a mile from the mosque to the trenches rests on one published distance; small unevenness is made up. Between the crest and the last mile the picture goes dark and about 4 km are passed over. The evening, the depot and Cairo are still flat, and so are attacks in the war game anywhere but Beersheba, on ground that is not claimed.

**Nothing to press.** Paterson's depot works as Cairo does: people speak when he comes up, and stopping does the thing.
