# Keel organ

**Status:** experimental prototype. Not a supported contract.

Real pipe organs, played from the physics of their pipes. No recording is any part of the sound, and there is no C or JavaScript in it: the air in each pipe is worked out 96,000 times a second in Capstan, in whole numbers, and the same input gives the same sound, number for number.

Two organs are here, run by the same code:

- **St Paul's Cathedral, Melbourne**, T. C. Lewis & Co of Brixton, 1890: the Great and part of the Pedal, 11 stops. It was chosen because its stops and wind pressures are published, and because Lewis himself printed the sizes of the diapason pipe he thought ideal.
- **St Petri, Freiberg**, Gottfried Silbermann, 1735: 14 stops, tuned as Neidhardt set out, on lower wind. It is there to show that an organ of another country and century goes in from its stop list.

```
sh research/keel-organ/check.sh                                          # the checks, and every third key voiced: about a minute on four cores
sh research/keel-organ/check.sh all                                      # every key of every stop
sh research/keel-organ/play.sh st_pauls toccata full toccata.wav         # half a minute of BWV 565, about a minute to work out
sh research/keel-organ/play.sh st_petri scale 0 scale.wav dry            # toccata, scale, keys, gees; full, flues, or stops by their place in the plan, as 6 or 0.1; church, dry, some
```

They need the native compiler (`make native`). `file.py` only adds the four shares of the sound together and puts them in a WAV file.

## How it works

| File | What it is |
| --- | --- |
| `lib/wind.cap` | the air, the walls of a tube, an open end, a key's valve |
| `lib/jet.cap` | how a thin sheet of air bends and grows on its way across a pipe's mouth |
| `lib/flue.cap` | an open or stopped flue pipe |
| `lib/reed.cap` | a trumpet pipe: a curved brass tongue that rolls down onto its slot, under a cone |
| `lib/maker.cap` | families of pipes, a plan of stops, each pipe's sizes, and the voicer that cuts a pipe to its note |
| `organs/st_pauls.cap`, `organs/st_petri.cap` | the two organs: what is published and what is supposed about each |
| `lib/bellows.cap` | bellows, trunk and chest, which all the pipes draw on |
| `lib/organ.cap` | keys, stops and pedals, and the player's way in |
| `lib/place.cap` | the church: St Paul's own, from `research/keel-physics/lib/church.cap`, or one supposed |
| `lib/pieces.cap` | what is played |

Nothing sets a pipe's note directly. The voicer listens to the pipe and changes its length until it is in tune, as an organ builder does. No two pipes come out quite alike, as made by hand; one that will not speak goes back and is made plainer until it does.

To add an organ, copy `organs/st_petri.cap`: give its pitch, its tuning, its wind, how wide each family of pipes is, and its stops in feet. Add it to `sources.sh` and to `programs/play.cap`.

## What is known and what is supposed

**Published:** the stops, the breaks of the mixture, and the wind, 3½ inches of water for the flues and 6 for the Great reeds ([Organ Historical Trust of Australia](https://www.ohta.org.au/organs/organs/StPaulsMelb.html)); the pitch, C = 535 at 60 °F; Lewis's two-foot diapason pipe, 2 3/16 inches across with a mouth a quarter of the way round, cut up 15/32 inch, on a foot hole of 7/16 inch ([his paper of 1897](https://www.ohta.org.au/doc/articles/Lewispaper.html)).

**Published, for St Petri:** its stops, its pitch and wind ([ECHO](https://echo-organs.org/organ/silbermann-12), [Pipe Organ Map](https://pipeorganmap.com/organ/Freiberg_Petrikirche.pdf), [Sonus Paradisi](https://www.sonusparadisi.cz/en/organs/germany/freiberg-petrikirche.html)). They do not agree on the pitch: 462.5 is used. Some of Silbermann's pipe sizes are from [The Diapason](https://www.thediapason.com/content/sound-gottfried-silbermann-part-1).

**Supposed:**
- that the pipes in Melbourne are like the one Lewis printed;
- how size changes along a stop: halved every sixteenth step, Töpfer's rule;
- the width of the slit the wind leaves by, and where the lip stands;
- every size of the stopped pipes and of the reeds. The reeds' were searched for until they sounded most like a real trumpet stop, so their likeness to it is not independent evidence;
- how fast the jet's bends grow, a little over what has been measured, and where the lip stands: both set so that notes start as promptly as real ones;
- how much pipes differ from one another (up to 1 part in 100 in width, 6 in how high the mouth is cut, 8 in the slit), and how much the wind and the jet waver;
- the pedal's wider scale; one wind pressure for all the pedal's flues, and the Great reeds' for its Posaune;
- the sizes of the bellows, trunks and chests, and where St Petri's mixtures break;
- St Paul's echo is a forecast from its published outline and height, not a measurement: none was found. Where the case stands in the transept and how wide it is are supposed. St Petri plays in a church supposed whole, of 35,000 cubic metres and 3.6 seconds.

## How close it is

- Lewis's pipe comes out 554 mm long. Cavaillé-Coll's rule, found from real pipes, gives 547. The pipe's own correction for its mouth is a measured rule too (Ingerslev and Frobenius, 1947), so this shows two rules agreeing, not a proof. Lewis says "very nearly" two feet, 610 mm, which neither agrees with.
- A fifth more wind sharpens it slightly, and four times the wind makes it leap to its octave, as real pipes do. A stopped pipe of the same note is half as long and has almost no even tones.
- Against real pipes, tone by tone over the first twelve, weighted by loudness. "Neighbours" is how far two pipes next to each other in the real stop are from one another. These were measured on a trial version, before pipes were made to differ.

| | ours from a real one | real neighbours |
| --- | --- | --- |
| open diapason | 6 to 11 dB | 7 to 13 dB |
| stopped pipe | 4 to 13 dB | 3 to 7 dB |
| trumpet | 4 to 7 dB below middle C, 4 to 9 above | 6 to 9 dB |

- The full Great against a real full organ, by octaves of pitch for five keys: most of the bands that carry the sound are within 5 dB, some are up to 10 out. The deepest key has more at the very bottom than the real one. This too was before pipes were made to differ.
- Held notes, real against ours: a real diapason's second to fourth tones waver by 0.2 to 3.7 dB. Ours did by 0.0 to 0.6, and now by 0.2 to 1.8. The first tone still wavers less than a real one's. The breath between the tones has been brought down where it was too loud, above 2,000 a second.

The real pipes are from other organs than this one. Recordings were used only to measure against and are not in the repository: the Versilian Studios VSCO 2 Community Edition organ (CC0) and Lars Palo's GrandOrgue demonstration set (CC BY-SA 2.5 SE).

## Not right yet

- Low trumpet notes are still a little duller than real ones: their second to sixth tones are weak against the first. A longer search for sizes gained only 0.2 dB, less than real neighbours differ, so it was not taken.
- The lowest notes take longer to start than the real pipes measured: the lowest G 0.31 seconds, against 0.13. From the next G up they agree to about 0.02.
- Stopped pipes have too strong a third tone.
- St Paul's trumpet has flue pipes for its top three notes.
- Only St Paul's Great and part of its Pedal are here; not the Swell, Choir or Solo.
- The cases and their front pipes are not drawn: no photograph we may use has been found yet.
- Pipes share wind, but do not yet pull on one another when they stand close.

## Sources

N. H. Fletcher, "Jet-drive mechanism in organ pipes" (1976), for the jet; Rayleigh for how it grows; M.-P. Verge's thesis (1995) for the mouth; Levine and Schwinger (1948) for an open end; Kirchhoff (1868) for the walls; A. H. Benade (1976) for the cone; Sabine for the room; ISO 9613-1 for what the air takes.
