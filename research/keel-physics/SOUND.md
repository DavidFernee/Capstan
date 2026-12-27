# The sound of struck things

`lib/struck.cap` works out the sound of a bar or plank from what it is made of, its size and what hit it. No recording is used. The stiffness, weight and damping come from the [materials library](../keel-materials/README.md).

1. **The blow.** A round-headed hammer presses in as [Hertz](https://en.wikipedia.org/wiki/Contact_mechanics) has it: newtons, sample by sample. A hard thing is hit for a shorter time, which wakes higher pitches.
2. **The pitches.** Eight of them, from Euler and Bernoulli's rule for a free bar.
3. **The ringing.** Each pitch is a weight on a spring, pushed by the blow and dying at the material's own rate.

`Ringing.sounds(push,rate,samples)` takes any force against time, so a hoof, a hull or a falling pan can be the blow.

## Against a real bar

A steel bar 1 m by 70 mm by 10 mm, hung on threads and struck ([measured, table 2](https://www.mdpi.com/2673-3161/1/2/10/html)). The aim, 5%, was set before the first run.

| Pitch | Measured, Hz | By its own stiffness and weight | By the library's mild steel |
|---|---|---|---|
| 1 | 50.83 | 51.98 (+2.3%) | 53.17 (+4.6%) |
| 2 | 140.40 | 143.27 (+2.0%) | 146.52 (+4.4%) |
| 3 | 274.74 | 280.92 (+2.2%) | 287.30 (+4.6%) |
| 4 | 456.94 | 464.37 (+1.6%) | 474.93 (+3.9%) |
| 5 | 678.90 | 693.69 (+2.2%) | 709.46 (+4.5%) |

The other checks are against formulas, not measurements: cycles counted in the sound, how fast it dies, and Hertz's greatest push and time. How loud each pitch is has not been compared with anything real.

Two checks failed on the first run. The hammer's push was 0.7% low because tiny steps were lost in rounding; it is now kept finer. The other was a wrong check: it expected oak to keep under a third of what steel keeps after 0.4 s, a guess. It keeps 31 thousandths to steel's 75. The check now is that oak's last pitch dies at the rate its damping gives.

## Damping

From [Principles of Vibration, table C.1](https://www.globalspec.com/reference/74164/203279/appendix-c-assorted-material-constants), read in a summary, not in the book. Its "damping factors" are taken to be shares of critical damping. All timbers share one range. Real things lose more where they are held, so a bar bolted down rings for less time than this.

## Not right yet

- Only free bars. No plates, shells, pots, hulls or curved shoes.
- What is struck does not move while it is struck, and nothing dents.
- How well a bar is heard is a simple rule for a thin bar in air, not worked out from the air itself. There is no room round it.
- Thick or short bars come out too high, since the rule takes them as thin.
- The crash model is too smooth to make its own noise: it has no folding or tearing.

# Trodden ground

`lib/trodden.cap` works out the thud of ground under a foot, hoof or pad from the push and what the ground is made of (`research/keel-materials/lib/ground.cap`).

```
Thud t=thud(loess_(),area);                    // the ground; the area, m2
List<int> s=t.sounds(push,rate,samples,away,along);  // newtons sample by sample; metres; along the ground Q_ONE, straight above 0. Pascals
```

The ground is a deep, even, springy block. How far it gives under a round foot is Lysmer and Richart's spring (1966). What is heard is all the ground that moves, not only the patch under the foot: Lamb's answer for a push on such ground (1904), taken at the slowness of sound in air. The method came from the work on horses' hooves in `keel-twin`, and is worked out again here. Until late on 25 December 2026 only the patch was counted, which made firm loess 11 times too quiet and gave the ground the wrong order of loudness.

It does not hold for ground whose waves are as quick as sound in air (343 m/s) or quicker, such as rock. There `known` is false and nothing is heard, rather than something wrong.

| 5,000 N coming and going in 12 ms on 100 cm2, heard along the ground at 1 m | Sinks | Loudest | Figures |
|---|---|---|---|
| Firm loess | 0.13 mm | 0.38 Pa | measured at Beersheba, over the top 12 m |
| Loess trodden to dust | 1.06 mm | 0.86 Pa | **supposed** |
| Dry sand | 0.40 mm | 0.40 Pa | **supposed** |
| Rolled gravel | 0.19 mm | 0.57 Pa | **supposed** |
| Stony ground | 0.08 mm | 0.26 Pa | **supposed** |

What matters most is how fast a shake goes through the ground, and it was found for firm loess only. The rest are round guesses and `supposed` says so in the code. Ten checks in `programs/trodden_checks.cap` compare the arithmetic with the formulas worked out apart from it. **No real footfall on soft ground has been compared.**

Only the thud is here: no crunch of stones, hiss of sand, clink of a shoe or echo (for stones and echoes see below). A foot that digs in loses energy that this does not count, so the loud soft grounds are probably too loud. What it does make is a hole that air must fill, and `hole_left` gives that sound: for a galloping hoof it is several times the thud.

# Forces at touches

`lib/felt.cap` reads the newtons at every touch of a body after a step, for fingertips, feet and wheels. Eight checks in `programs/felt_checks.cap`: weight at rest, a stack, a slope, sliding, and 72 tonnes, each within 5 parts in a million of what it must be. A bounce is not counted; the engine settles it by itself.

# Held against real recordings

From 25 December 2026 the sounds below were measured beside real ones: how much of each lies in every octave, how sharply it rises and falls, how peaky it is. The recordings are CC0 and CC BY clips of [ESC-50](https://github.com/karolpiczak/ESC-50), whose `LICENSE` names the maker of each. **They were only measured. None is in this repository and none is part of any sound.** What follows are dB below the whole, by octave. The method was run once, by hand, and is not part of the checks.

| Middle of the octave, Hz | 125 | 250 | 500 | 1,000 | 2,000 | 4,000 | 8,000 |
|---|---|---|---|---|---|---|---|
| Aircraft from the seat | -5 | -10 | -13 | -16 | -22 | -36 | -63 |
| A real propeller aircraft (3-193767) | -5 | -5 | -11 | -20 | -25 | -37 | -67 |
| Boots on concrete | -14 | -10 | -5 | -6 | -8 | -21 | -29 |
| Real steps in a factory hall (1-155858-D) | -19 | -12 | -7 | -4 | -5 | -16 | -19 |
| Boots on gravel | -14 | -11 | -5 | -7 | -8 | -12 | -16 |
| Real steps on gravel (4-117627) | -10 | -12 | -11 | -7 | -7 | -9 | -15 |
| Thunder, 1,300 m | -7 | -3 | -10 | -15 | -24 | -35 | -45 |
| Real thunder (1-24524-B) | -7 | -3 | -9 | -15 | -22 | -31 | -38 |

One real clip stands for each, and real ones differ among themselves by 5 to 10 dB, so this shows that ours are of the right kind and not that they are exact. Where each clip was recorded, and how far off, is not known.

# Propellers

`lib/propeller.cap`. Each blade pushes on the air and shoves it aside; both are added up by Ffowcs Williams and Hawkings's formula, near or far, standing or flying. `propeller_checks`:

- Far off and standing still it is Gutin's formula of 1936, worked out apart, to a thousandth.
- [NACA Technical Note 747](https://ntrs.nasa.gov/api/citations/19930081525/downloads/19930081525.pdf) (1940) listened to a real one: two blades 9.5 ft across, 1,700 turns a minute, 668 lb of pull. It heard 28.7 W in the first four beats, and its own sums for the push gave 12.3 and 11.3. Ours give 10.2 for the push and 18.4 with thickness, about 2 dB under what was heard. The width of its blades, 20 cm, is supposed.

From the seat most of the beat is not that sound at all but the blades' wakes slapping the canopy (`washes`), with the air rubbing along it (`rushing`), both dulled by the weight of the canopy (`behind_a_wall`). Supposed: that a canopy feels 3 parts in 10 of a wake, how much wakes sway, and how unevenly a blade pulls in front of a wing. Left out: the engine, its exhaust and gears, and the cabin's own echo. From outside a real aircraft therefore has more hiss and roar than ours.

# Footfalls on hard ground, and stones

`lib/footfall.cap`. A sole slaps the floor, and the stiffness and thickness of its rubber decide the pitch: 602 a second for the heel and 1,602 for the ball. Stones knock together for as long as Hertz says. The boot, how many stones move and how fast are supposed. Left out: leather, squeaks and the floor's own shaking. The very top is still 10 dB short on concrete.

# Rooms

`lib/room.cap` gives a plain room's answer to one clap, by mirrors. Its first echo comes when it must, and it dies away within 3 parts in 10 of Sabine's rule.

# Thunder

`lib/thunder.cap`. A channel crooked at every size, with branches and three to five strokes. How crooked it is and how strong each stroke is are drawn by lot. No hills or buildings send it back.

# Tyres and a stall, from the seat

`lib/wheels.cap`: a smooth runway's rumble through tyre, leg and hull; one tyre touching down, which slides for 55 thousandths of a second until it is spun up; and a stalled wing's torn air, which beats about 20 times a second. How long and how fast these go follows from the weight, the wheel and the speed. The hull's own pitches, the tyre and the rubber are supposed, and **none of the three has been compared with a real one**.

`programs/sounds_checks.cap` holds the last four against figures worked out by hand.

# A violin, a clarinet and the hall they play in

`lib/orchestra`. Nothing is recorded: the bow, the string, the breath and the reed are worked out as they go, 48,000 times a second or more, from what the hands do. `rows_sound` plays a file of a hand's movements; `check_orchestra.sh` holds what must always be so.

| Part | How | From |
|---|---|---|
| Bow on string (`strings.cap`) | Rosin that grips by bristles, softens as it warms and stiffens as it cools | van Walstijn and others, Acta Acustica 2026, measured on a cello |
| Violin's box | Five lowest swings of a real violin | Leung, McGill, 2015 |
| The box above 750 a second | Drawn by lot; how loud by pitch is **fitted to the tone of real violins**, not worked out from the wood; raised by about 9 dB near 2.3 kHz on 26 December 2026; on 27 December 2026 lowered near 4,200 a second and raised near 3,300, after which a tune from Keel's hands lies within 5 dB of the middle of the recordings of real solo violin in bach-violin-dataset, sixth by sixth of an octave from 1,000 to 8,000, one ear at a time | ours |
| Cello's box | Its six lowest swings where [Bynum and Rossing](https://www.ioa.org.uk/system/files/proceedings/eric_bynum_and_thomas_d._rossing_holographic_studies_of_cello_vibrations.pdf) saw a cello's by hologram: 102, 144, 170, 195, 219 and 277 a second. How loud each is, and those above, is **fitted to a real cello's tone** ([Philharmonia samples](https://github.com/skratchdot/philharmonia-samples)). A tall bridge that hands on less and less above 2,400 a second is ours, and so is that figure | as said |
| Viola's box | The violin's, made larger; its air sounds lower and louder, and above 5,000 a second it is quieter, both **fitted to a viola section's tone** (VSCO 2) | ours |
| Clarinet's bore and 24 holes (`reeds.cap`) | Air in slices, with loss at the walls and in the holes, and the air inside closed holes. The bell is the paper's model, a catenary that opens by e in 85 mm: the diameters its table gives near the bell leave the lowest note 60 cents flatter. The mouthpiece is cut shorter than theirs, for tune (`SHORT`). On 26 December 2026 it was tuned as a maker tunes: the bell pulled out 4.5 mm and five holes opened by 5 to 7% | a Buffet Crampon measured in [arXiv physics/0309051](https://arxiv.org/abs/physics/0309051), table 3 and section 3.5 |
| Clarinet's reed | A spring that beats on the mouthpiece. Firmer lips close it: 4 N shut it, and a note starts at about 4.8 kPa less 1.1 for each newton (tried before the reed was made a little softer on 27 December 2026), near the 4 falling to 2 kPa measured | [Li and others, UNSW](https://www.phys.unsw.edu.au/jw/reprints/PlayingParameters.pdf); its width and spring are ours |
| The player's lungs (`winded.cap`) | Every cubic millimetre through the reed leaves the lungs, and an empty player falls silent. Breath comes back only when the rows ask for a pause with loose lips | the lungs every Keel body has, `research/keel-athletes/lib/lungs.cap` |
| The hiss, and warmth of air | Set beside recordings, and a guess | ours |
| Hall (`hall.cap`) | The first echo of each wall by mirrors (Allen and Berkley, 1979), then sixteen delays that feed each other (Jot, 1991), each blurred twice on its way round so that no single echo is heard, as loud as Sabine's rule says | |

**The cello's low notes, and how loud each is.** On 27 December 2026 the cello's six lowest swings were set again, how loud, which way and how sharp, against eighteen notes of the same real cello from its open G to middle C. Before, two of them cancelled near its E at 165 a second, which on a real cello is almost all fundamental. The overtones below 330 a second now lie 3.4 dB from the real ones on average (5.9 before), and how loud each note is beside the others 2.5 (6.5 before). Its open strings now lose 6 to 8 dB in the 0.35 seconds after the bow has left, as the real ones do (5 to 10 in 0.3); they lost half that. Violin, viola and cello are as loud beside each other as players are at forte, 89, 87 and 90 dB of sound power ([ISO 23591, annex A, as given here](https://www.akutek.info/Papers/MS_solitary-practice-exposure.pdf)); before, the cello stood 11 dB too high.

**A string quartet.** `play.sh OUT.wav first=A.txt second=B.txt viola=C.txt cello=D.txt` plays each part on its own instrument and in its own seat, in a half circle before the listener. `cello2=E.txt` adds a quintet's second cello, a metre beyond the first.

**Cello and viola beside real ones.** Twelve notes over two octaves and a half or more, bowed firmly at a fifth of a metre a second or a little over, heard without a hall, and each overtone's share of the sound averaged in bands. The cello lies 1.9 dB from a real player's loud notes on average between 60 and 8,000 a second, 5.6 at the worst; before, its lowest band was 20 dB too weak. The viola lies 2.0 from a section's between 180 and 11,000, 6.2 at the worst; fifteen players together are not one, so that is a weaker test. Played softly both are further off, up to 10 dB in a band. Above 8,000 the cello has almost nothing. A light bow, or one too near the bridge, makes either speak the octave, as a violin does: at an eighth of the string from the bridge the cello wants 2.5 newtons at a fifth of a metre a second.

**Live.** `eases()` is a setting for games. As WebAssembly on a cloud machine, with the hall, the violin takes 31% of real time on one core and the clarinet 20%. `web/build.sh` builds it, `web/time.mjs` times it and `web/page.py` makes a page that plays both; in Chromium the page kept up with no gaps. No phone has been tried.

**How loud.** Played softly to loudly by Keel's hands, in the hall, with the listener 4.7 m away (1.3 m in `rows_sound` and on the page since 26 December 2026, where a microphone for a soloist stands; at 2.4 m the last note, still in the hall, blurred the pitch of the next for a tenth of a second), single notes of the violin run from 54 to 87 dB and of the clarinet from 49 to 84. Before the reed was turned to answer the lips as measured, the clarinet had only 80 to 91.

**In tune.** The violin's open strings come within 11 cents (hundredths of a semitone), and in a 36-second tune from Keel's hands no note is more than 23 out, the loudest and quickest most. The clarinet's six fingerings with the register key that the tune uses are within 5 cents, where they were 0 to 23 sharp before it was tuned; the same six without the key are 5 to 20 flat, and the open G 35. A real clarinet's twelfths are not true either. Real sustained notes (VSCO 2 CE, a yardstick only) begin within 5 cents of where they settle, half of the time, and within 11 nine times in ten, for the violin; 4 and 7 for the clarinet.

**The bow's hiss, and a finger that brushes.** Beside three recordings of a real violin (Bach10, for comparison only), what lies between the tones of a played tune was 9 to 15 dB too quiet above 2,500 a second: ours was too clean. Since 27 December 2026 the hair's grip flutters while it slides, and up to 9,000 a second the hiss is within 4 dB of the real player's, 5 above. How much is fitted, not worked out. A fingertip that only brushed the string, with under three tenths of a newton, used to shorten it at once and squeak; now the string keeps its length. So a flageolet, which is such a touch at the right place, cannot be played yet. Between notes ours is still rougher than the real player's, by about 12 dB below 1,000 a second in the worst tenth.

**How a note ends.** A stopped string loses its sound to the fingertip that holds it. Since 26 December 2026 that loss is **set from a real violin**: 25 plucked notes of VSCO 2 CE (the recordings are measured, never heard) whose swings, from 200 to 12,000 a second, die by a factor of e in 1/(13 + w/3,500) seconds, w in radians a second. Before, ours rang about ten times as long in its low tones, and a short stroke took 580 thousandths of a second to fall by 20 dB. In the hall it now takes about 280, where a real solo violin's short strokes, in their own room, take about 185. Open strings were already near the real ones.

**The keys.** No noise of keys, pads or springs is made here. Until 26 December 2026 holes opened and closed in jumps a thousandth of a second apart, and each slurred note began with a click of up to 30 dB over the hiss above 5,000 a second. Fingers now move smoothly between rows, and half of the note changes add nothing there. How loud a real clarinet's keys are at that distance was not found.

**The static.** On 27 December 2026 David heard static in the clarinet. It was clicks: 26.7 times a second in the clip, where three recorded players (Bach10, for comparison only) have 0.1 to 0.2. Three things jumped that should glide. The sway of the player moved each hole's sound by whole samples; now by parts of one. A hole that closed cut its flow off; now it chokes it, since the push behind it stays while the mass in the way grows, and a soft fingertip seals over some thousandths of a second (supposed). The tongue landed all at once; now over the last half of its way. The same rows now give none in the hall and 0.1 a second dry. `orchestra_checks` plays six seconds of all three and counts.

**The tongue.** It presses the reed all but shut and takes the ring out of it. Until 26 December 2026 it was far too weak: with the tongue on the reed for good, a held note fell by 10 to 110 dB a second or went on. Now it falls by 200, 215, 225 and 290 dB a second on the written C4, G4, B4 and G5. Players' notes fall by 340, 400, 380 (C5) and 520 ([Li and others](https://www.phys.unsw.edu.au/jw/reprints/LiArticulationEcology.pdf), table III), and a blowing machine's C4 by about 200 ([the same group](https://www.phys.unsw.edu.au/jw/reprints/LiArticulationRobot.pdf)). So ours still rings on too long against players, most of all on high notes, where the pipe itself loses too little.

**The reed's own breath.** Until 27 December 2026 the reed was only a valve. A real one also pushes air: as it closes it drives air into the pipe, and as it opens it draws some out. A player's reed gives about 7e-12 cubic metres a pascal ([Chen and others](https://www.phys.unsw.edu.au/jw/reprints/ChenetalJASA09.pdf)), which at 600 Hz is as much air as the breath that blows past it. Ours now sweeps 50 square millimetres (`SWEEP`), two thirds of that figure. It also lands softly: past six tenths of the way less of it is free to bend and the air caught under it must be squeezed out. How hard, from where, and its swing of 2,000 a second are ours, chosen against recordings. The walls take 1.4 times what they did, for the pipe rang 1.6 to 1.9 times too long against published widths; that has not been measured again since. Beside one player on every note, very soft to very loud ([Philharmonia samples](https://github.com/skratchdot/philharmonia-samples), for comparison only), the tones past the seventh of notes from D5 to A5 (as sounded) now fall away as the player's do when loud, where ours stayed level near 35 to 40 dB under the first. Blown hard, the octave above is 3 to 9 dB stronger than it was.

**Like a real clarinet (measured before the change above).** On the D of 587 Hz its first twelve tones are 3.5 dB from a real one's at middling loudness, on average; before the reed's opening was halved they were 7. One player, one note; the recording is only for comparison.

**Not right yet**

- **High notes that drop (27 December 2026).** Tongued, the clarinet's notes from the G of 784 up fell a twelfth or more unless lips and breath were just so, and the B flat of 932 never started. 25 pairs of lip and breath, tried on each of eight fingerings, set three figures afresh (the head of `reeds.cap` says which), and these notes now speak at a tenth over the breath a note needs, and G at three tenths, with up to 1.9 newtons of lip. Far more breath than that still drops them, and the top B flat is 16 cents sharp.
- Tuned by fingering, 29 of them: with the register key within 9 cents but for that B flat; without it 4 to 28 flat, most of them 10 to 20.
- The clarinet's open G, with every hole open, is 26 cents flat. Real players hold it nearer: [measured at the University of New South Wales](https://www.phys.unsw.edu.au/jw/reprints/PlayingParameters.pdf). Notes above the written B of its second register have not been tried.
- The clarinet's octave above is still weak on high notes: played loud, 5 to 16 dB under a real player's very loud E5, F sharp 5 and A5, though level on G5. And its soft notes are too bright: a real player's fourth tone and up fall 10 to 40 dB lower when very soft.
- After a rest a clarinet note takes about 0.1 seconds to reach half its loudness, and a low note some 20 dB weaker sounds before it for a few hundredths of a second.
- An open violin string rings long after the bow leaves it, about 8 seconds for the A to fall 60 dB. How heavy the box's swings are is ours, and that sets it. Beside a real violin's plucked open A and E (VSCO 2 CE), most of its tones die at about the same pace.
- The violin's wood below 750 a second loses twice as much here as the one it was measured on, which hung from a thread: a chin and a shoulder damp it. That holding does so is measured; twice is supposed.
- The double bass is the violin's box made larger, which is a guess, and nobody has compared it with a real one. The viola and the cello were too until 27 December 2026.
- The strings in this library before 26 December 2026 lacked a factor of pi in the string's shape under the bow, which made their tone wrong.
- The hall is a plain box. Balconies, seats and people are only in the times to fade that it is given.

# A piano

`lib/orchestra/piano.cap`, a grand and an upright; `piano_sound` plays a file of what the fingers and feet do, and `check_piano.sh` holds what must always be so. Nothing is recorded. It began as `wire.cap` in `research/keel-hands`, whose string and hammer figures it keeps.

| Part | How | From |
|---|---|---|
| Hammer | Felt, force = K x^p, thrown at five times the speed of the key's front (supposed), so a harder press is louder and brighter | Chaigne and Askenfelt's hammers for C2, C4 and C7, in [Bank and others 2003](https://home.mit.bme.hu/~bank/publist/jasp03.pdf) and [Euphonics 12.2](https://euphonics.org/11-2-hitting-strings-the-piano-and-its-relatives/) |
| Bass hammers, grand | From the E below middle C down, the felt is made harder step by step, five times at the lowest C, or the low notes are up to 25 dB too dull: **fitted to a real Steinway**, and more than the C2 figure above | ours |
| Felt, grand | 1.8 times as hard at a millimetre's squeeze, and the power p lower by 0.3, so that a light touch is not dull: **fitted to a real Steinway** | ours |
| Strings swinging sideways | Three tenths of the blow, in the grand growing to eight tenths two octaves above middle C, and the bridge does not give that way, so this part rings on when the rest has gone. The cause is known; how much is **set from how real notes fall** | the way of it: Weinreich, as below |
| Strings pulling lengthwise | A swinging string stretches, and the pull runs along it 16 times as fast as the note's own waves. The ratio, the third lost at each turn and the tenth that reaches the board are guesses. In the bass only, fading out by middle C: in the treble it made each loud blow click | ours |
| Strings | One, two or three to a note, each as all its swings up to 12,000 a second, stiff, and a little out of tune with each other | [Bensa and others 2003](https://core.ac.uk/download/28975049.pdf), table I. What a string loses without its board, and the lengths of the lowest, are ours |
| Bridge | The strings' only meeting place, so a note falls fast and then slowly, and an open string answers others | the way of it: Weinreich, "Coupled piano strings", 1977; how easily the bridge gives is set so that notes die as Bensa's did |
| Dampers | Felt an eighth of the way along, lifted by the key or the right pedal, lightly touching at half pedal; none on the top nineteen notes | how fast they stop a note is **set from real releases** |
| Left pedal, grand | Hammers shift across: past six tenths they miss one string of three; the felt they use is up to half as hard | half is ours |
| Left pedal, upright | Hammers start nearer, and arrive at up to 26% less speed | 26% is ours |
| Board, and the knock of the key | Some 400 swings in the grand and 150 in the upright, drawn by lot; how loud by pitch is **fitted to real pianos** | ours |

Held beside a Steinway B and a Knight upright (both [VCSL](https://github.com/sgossner/VCSL), CC0; a yardstick only). The grand, 18 keys from the lowest C but one to the highest but one, each ear by itself, as heard in our hall: on average every octave from 250 to 8,000 a second is within 1 dB of the Steinway's struck hard; struck softly or middling, within about 3. One key alone is typically 3 or 4 dB off, and 9 above 8,000. Five loud seconds of a tune, beside the same notes put together from the Steinway's: within 2 dB in every octave from 125 to 15,000 a second, and in the first hundredth of a second of each note within 3. Ten keys from the E flat above middle C up fall, on average, 4, 10, 21, 28 and 34 dB in 0.1, 0.3, 0.8, 1.7 and 2.3 seconds; the Steinway's fall 5, 12, 17, 26 and 30. The upright, seven notes: 3 dB or less. Our keys ran at 0.64 metres a second, and 0.25; how fast theirs went is not known. A key struck 4.6 times as fast is 14 or 15 dB louder.

**The click.** On 27 December 2026 David heard a click in the forte. The board had just been made louder above 4,000 a second, matched to the Steinway with our keys at 0.64 metres a second; at 0.9 the first hundredth of a second then stood up to 9 dB above the Steinway's loudest. The board is now matched by both, and `piano_checks` holds the first ten thousandths of the hardest blows. David still heard it, and two more causes were found. The board's quick swings died in a thousandth of a second, so a blow's highest part leapt out ahead of the note, 3 dB over what followed between 3,000 and 8,000 a second and up to 10; in the Steinway it builds with the note. They now lose 1.5 hundredths of their swing at every pitch, as the slow ones about do. And the dampers took their share in steps, four a thousandth, which buzzed as the pedal came up in loud passages: now at every sample. David heard it again after both. The measure was at fault: it had added the two ears together, and what is high reaches them out of step and cancels. Each ear by itself was 6 to 8 dB too bright between 2,000 and 4,000 a second, most of all as a note began. The board was matched again, ear by ear. That was not the click either. It was the strings nobody had struck. With the pedal down they ring in sympathy; as it came up they were no longer worked out at all once their dampers lay on them, so they stopped dead in mid-swing, and went on from there when it next went down. Each time the sound above 9,000 a second jumped by up to 44 dB for half a thousandth of a second, some twenty times in forty seconds. No measure that averages could see it, and one that looks only at blows does not look there. They now ring on under the felt until too faint to hear, and `piano_checks` plays a loud chord through a change of pedal: 18 dB of jump before, 2 now. A smaller jump went too: the knock of a key was cut short when another landed within four thousandths of a second of it.

**Not right yet.** Its neighbouring notes differ by 1.3 dB on average (3.0 at most, over 27 keys struck alike, heard without a hall) where the sampled Steinway keeps within about 1; before 27 December 2026 they differed by 2.4 and up to 5.2, and two F sharps were far too bright. What helped: a board whose pitches and weights are more even, neighbouring ones answering up and down by turns. The upright's low notes are thin. The upright's A at 110 a second is far too bright. The top strings answer less than they might. It is now fast enough for a live game on a good computer, but the hall comes 2.7 seconds late (below).

**How long it takes.** `play.sh OUT.wav FILE.txt ...` goes from what the hands did to a sound file, every player at once on a core of its own. On a cloud machine of four cores, 68 seconds of a clarinet and a piano, the slow movement of Mozart's concerto, take 35; alone and on one core, 40 seconds of a pedalled grand take 16, a clarinet 15 for 37, a violin about the same. On 26 December 2026 ten seconds of piano took 45, and ten of clarinet 18. Five things did it. The hall, and the piano's board, never change, so what they make of one clap tells what they make of everything (`lib/orchestra/echo.cap`): added up by pitch and not step by step, with less than 0 dB between the two ways, where 0 dB is the least an ear can hear. A struck string's high swings are let go once they are far too small to hear. And numbers that are written together lie together in memory. A string that only answers the others is followed in strides, eight samples at once below 500 a second, four below 2,000 and two below 4,000, with straight lines between: on the forty seconds that is within 0.5 dB in every octave from 125 to 8,000 a second. And a struck string's swings are let go at a level 100 dB or more under a loud chord, not 125. The violin's body is still worked out step by step, as its player turns. A live game cannot use echoes made this way: the sound comes 2.7 seconds late.

**As the hands play.** `rows_sound -` and `piano_sound -` take what is piped in, and give the same sound to the last bit as from a file. The first of it comes about a second and a half after they start and once 2.7 seconds of playing have come, because the hall is added up in blocks that long.

**In one room.** Two halls just alike, with the microphones in the same place in both, give the same when added up as two players in one. `h.sits_at_piano()` puts a piano in the middle of the stage and `h.stands_by_piano()` a player in the bend of its side; the microphones are two metres before the player. How loud each is beside the other is what their hands and lungs make it.

# An umpire's whistle

`lib/whistle.cap`. The breath makes a jet, the jet swings in and out of the chamber across a sharp edge, the air in the chamber answers, and a cork pea is flung round and gets in the way. The breath is the player's own, from the lungs every Keel body has. No recording is in the sound, and nobody sets the loudness or the trill. `whistle_sound` blows seven times, in the open or in a sports hall; `check_whistle.sh` holds what must always be so.

| Part | How | From |
|---|---|---|
| Jet and edge | A bend that grows on its way to the edge and arrives late | the flute model of [arXiv 1402.3143](https://arxiv.org/abs/1402.3143). That bends travel at 0.3 of the jet is the low end of what it gives; how much of the jet lags, and a loss in the window 0.3 of theirs are ours |
| Chamber, with a pea | A round box 19 mm across, slit 1.6 mm, edge 6.4 mm away | the police whistle described under [Physics of whistles](https://en.wikipedia.org/wiki/Physics_of_whistles); 16 mm wide is ours, and how much air moves in the window is **set by the pitch of a real one** |
| Chambers, without | Three pipes shut at one end, 6.82 mm across, 21.5, 21.75 and 23 mm long | [US patent 4,821,670](https://patents.google.com/patent/US4821670); slit and windows are ours, and the air that moves outside each, 10 mm of it, is **set by the pitch of a real one** |
| Pea | A cork ball of 10 mm that rubs, bounces, wanders from side to side, and is struck by the jet as it passes the window | sizes, rubbing, how hard and how unevenly it is struck, and how much it hinders the window are ours |
| The blow (`blast`) | The breath comes on over up to 90 thousandths of a second, wavers and falls away | shaped after the recordings |

Held beside real whistles, which are a yardstick only: a ball whistle from [VCSL](https://github.com/sgossner/VCSL) (CC0), a short and a long blow of another with a pea from the [General MIDI sound sets](https://github.com/paulrosen/midi-js-soundfonts), and of a third, lower one from [freepats](https://github.com/feross/freepats); and three blows of a Fox 40, which has no pea, recorded by a robot football team. Ours is heard in the hall.

| | Ours | Real |
|---|---|---|
| Pitch with a pea, blown firmly | 2,721 a second on average, mostly 2,637 to 2,777 | 2,670, mostly 2,555 to 2,777; 2,763, mostly 2,578 to 2,883; a lower one 2,080 |
| The pea's trill | about 70 times a second and uneven | 34 to 42; 75; 100 |
| How far the loudness strays | 3.6 dB | 3.5; 2.3; 1.5 dB |
| Tones without a pea | 2,643 and 2,748 (the two shortest pipes sound as one) | 2,602, 2,700 and 2,808 |
| Noise between the tones, with a pea | 41 dB under the note | 34 to 49 |
| Noise between the tones, without | 45 dB under | 35 to 39, in a noisy room |
| Loudness at a metre | 106 dB, blown firmly | [about 103 dB(A)](https://www.windytan.com/2015/10/pea-whistle-steganography.html) for one with a pea; peaks of [113 to 126](https://physics.byu.edu/docs/thesis/342) over 26 recordings |
| Blown harder | the note rises 11% | rises only slightly (the police whistle) |

**Not right yet**

- The noise is **set by the recordings**, and how much of theirs is the room and the microphone is not known. Without a pea ours is still 6 to 10 dB too clean.
- The three real whistles with a pea were recorded for music, and none is known to be an umpire's.
- One of the three slides into its note through an overtone in the first few hundredths of a second. This one slides, but without the overtone; the other two start as quickly as ours.
- Without a pea a real one sounds three tones; two of our pipes pull each other into one.
- One breath blown firmly lasts 1.6 seconds. That rests on the slit's height, and a whistle for sport may have a narrower one.
- That a whistle sends about 20 dB less behind the whistler is [measured](https://phys.org/news/2019-05-loud-sports.html); that it falls evenly from front to back (`facing`) is supposed.

# The echo of a cathedral

`lib/church.cap` follows sound from wall to wall through a building's plan, for seven bands of pitch, and makes from it what a clap would sound like at the listener. Any sound folded with that (convolved) is heard there. `programs/echoes` writes one out; `check_church.sh` checks it.

**Against a real one.** York Minster's chapter house was measured by others, with its size and materials ([White Rose](https://eprints.whiterose.ac.uk/id/document/1811566)). Seconds to fade by 60 dB:

| A second | 125 | 250 | 500 | 1,000 | 2,000 | 4,000 |
|---|---|---|---|---|---|---|
| Measured | 5.00 | 5.17 | 5.56 | 5.24 | 4.19 | 2.82 |
| Ours | 5.49 | 5.92 | 6.19 | 5.96 | 5.01 | 3.22 |

Ours is 10 to 19% too long everywhere. The vault's figures were tuned by those authors to their own model, so this is not a fully blind test. The echo's loudness is within half a decibel of Sabine's rule.

**St Paul's Cathedral, Melbourne.** About 5.5 seconds empty and 4.1 with 800 people at 500 a second. **No measurement of it was found**, so this is a forecast, and by York's miss it may be a tenth to a fifth too long. For comparison, Wells Cathedral, of 23,000 cubic metres, [was measured at 5.1](https://www.ioa.org.uk/system/files/proceedings/p_mapp_an_acoustic_and_audio_survey_of_some_english_churches.pdf).

| | From |
|---|---|
| Outline | (c) OpenStreetMap contributors, by way of Overture Maps, December 2026 |
| 75 ft inside; the organ raised in the eastern transept | [Organ Historical Trust of Australia](https://ohta.org.au/organs/organs/StPaulsMelb.html) |
| Limestone walls, tiled floor | [Wikipedia](https://en.wikipedia.org/wiki/St_Paul%27s_Cathedral,_Melbourne) |
| What stone, glass and tiles take | York, above; the roof and arches from [Beaulieu Abbey](https://cris.unibo.it/retrieve/b02337a2-44d2-4e5b-acf8-ae3147d9353c/acoustics-03-00018.pdf) |
| Supposed | aisles 9 m high, the middle 10 m wide, a tenth of the wall glass, a timber roof, walls a metre thick, the organ's front 6 m up, half a square metre a person, and the 8,000 band |

Left out: sound bending round pillars, and the shape of vaults and carvings.

# Broken water

`lib/plash.cap` makes the sound of a stroke, an oar or a dive from the bubbles it shuts in. `lib/splash.cap` (from the swimming work) says how many of what size are made and when; the ringing of each is the ships' `keel-k7/lib/physics/bubbles.cap`, by Minnaert's pitch and published damping. `check_plash.sh` checks it, and `programs/plash_sound` writes the sound of a list of bubbles, in the open or in an indoor pool.

| What | Beside what | Came out |
|---|---|---|
| A man's front crawl at 1.78 m/s, a metre off under water, with the surface's upside-down echo | 110 to 131 dB re 1 micropascal for swimmers, surfers and others ([Erbe and others](https://acoustics.org/1aao5-underwater-sound-from-recreational-swimmers-divers-surfers-and-kayakers-christine-erbe)) | 143 dB with the ships' figure for how hard a new bubble is squeezed; 131 with a quarter of it. **Fitted**, by that one number, to the loudest |
| Share of the sound in the octaves round 250, 500, 1,000, 2,000, 4,000 and 8,000 a second | The middle of 40 clips of waves on a beach (ESC-50, for comparison only): -9 -6 -5 -8 -12 -17 dB. Of water poured: -21 -10 -4 -8 -10 -10 | -24 -6 -4 -7 -11 -17 dB. Not fitted |

No recording of a swimmer heard from the poolside has been set beside it. Still missing: the low gulp of a big hole closing (the swimmers measured had a peak under 100 a second), the slap of a flat hand, and the sound that air already in the water swallows.

Drops that fall back are heard too (`Plash.falls`). The hole each one digs follows from its energy, but the size of the bubble left and how many drops leave one are guesses. With them, and with feet that break the surface, the quietest moments between two hands are 21 dB under the loudest; they were 28.
