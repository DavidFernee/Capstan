# Keel organ

**Status:** experimental prototype. Not a supported contract.

Real pipe organs, played from the physics of their pipes. No recording is any part of the sound, and there is no C or JavaScript in it: the air in each pipe is worked out 96,000 times a second in Capstan, in whole numbers, and the same input gives the same sound, number for number.

The first is the organ of **St Paul's Cathedral, Melbourne**, built by T. C. Lewis & Co of Brixton in 1890. It was chosen because its stops and wind pressures are published, and because Lewis himself printed the sizes of the diapason pipe he thought ideal.

```
sh research/keel-organ/check.sh                                 # the checks, and every pipe voiced: about a minute on four cores
sh research/keel-organ/play.sh toccata full toccata.wav         # half a minute of BWV 565, about a minute to work out
sh research/keel-organ/play.sh scale trumpet scale.wav dry      # toccata, scale, keys; full, diapasons, flute, trumpet; church, dry
```

They need the native compiler (`make native`). `file.py` only adds the four shares of the sound together and puts them in a WAV file.

## How it works

| File | What it is |
| --- | --- |
| `lib/wind.cap` | the air, the walls of a tube, an open end, a key's valve |
| `lib/jet.cap` | how a thin sheet of air bends and grows on its way across a pipe's mouth |
| `lib/flue.cap` | an open or stopped flue pipe |
| `lib/reed.cap` | a trumpet pipe: a curved brass tongue that rolls down onto its slot, under a cone |
| `lib/lewis.cap` | the stops, each pipe's sizes, and the voicer that cuts a pipe to its note |
| `lib/place.cap` | the church |
| `lib/pieces.cap` | what is played |

Nothing sets a pipe's note directly. The voicer listens to the pipe and changes its length until it is in tune, as an organ builder does.

## What is known and what is supposed

**Published:** the stops, the breaks of the mixture, and the wind, 3½ inches of water for the flues and 6 for the Great reeds ([Organ Historical Trust of Australia](https://www.ohta.org.au/organs/organs/StPaulsMelb.html)); the pitch, C = 535 at 60 °F; Lewis's two-foot diapason pipe, 2 3/16 inches across with a mouth a quarter of the way round, cut up 15/32 inch, on a foot hole of 7/16 inch ([his paper of 1897](https://www.ohta.org.au/doc/articles/Lewispaper.html)).

**Supposed:**
- that the pipes in Melbourne are like the one Lewis printed;
- how size changes along a stop: halved every sixteenth step, Töpfer's rule;
- the width of the slit the wind leaves by, and where the lip stands;
- every size of the stopped pipes and of the reeds. The reeds' were searched for until they sounded most like a real trumpet stop, so their likeness to it is not independent evidence;
- the pedal's wider scale; one wind pressure for all the pedal's flues, and the Great reeds' for its Posaune;
- the cathedral: 35,000 cubic metres and 3.6 seconds of echo. No measurement was found.

## How close it is

- Lewis's pipe comes out 552 mm long. Cavaillé-Coll's rule, found from real pipes, gives 547. The pipe's own correction for its mouth is a measured rule too (Ingerslev and Frobenius, 1947), so this shows two rules agreeing, not a proof. Lewis says "very nearly" two feet, 610 mm, which neither agrees with.
- A fifth more wind sharpens it slightly, and four times the wind makes it leap to its octave, as real pipes do. A stopped pipe of the same note is half as long and has almost no even tones.
- Against real pipes, tone by tone over the first twelve, weighted by loudness. "Neighbours" is how far two pipes next to each other in the real stop are from one another. These were measured on the trial version this was written from, which it matches to within a few decibels.

| | ours from a real one | real neighbours |
| --- | --- | --- |
| open diapason | 6 to 11 dB | 7 to 13 dB |
| stopped pipe | 4 to 13 dB | 3 to 7 dB |
| trumpet | 4 to 7 dB below middle C, 4 to 9 above | 6 to 9 dB |

- The full Great against a real full organ, by octaves of pitch for five keys: most of the bands that carry the sound are within 5 dB, some are up to 10 out. The deepest key has more at the very bottom than the real one.

The real pipes are from other organs than this one. Recordings were used only to measure against and are not in the repository: the Versilian Studios VSCO 2 Community Edition organ (CC0) and Lars Palo's GrandOrgue demonstration set (CC BY-SA 2.5 SE).

## Not right yet

- Low trumpet notes are still a little duller than real ones: their second to sixth tones are weak against the first.
- Pipes above about 4,700 Hz do not speak and are left out of the mixture. The trumpet's top three notes are flue pipes.
- Only the Great and part of the Pedal are here; not the Swell, Choir or Solo.
- The case and its painted front pipes are not drawn: no photograph we may use has been found yet.
- Pipes do not yet share wind, or pull on one another when they stand close.

## Sources

N. H. Fletcher, "Jet-drive mechanism in organ pipes" (1976), for the jet; Rayleigh for how it grows; M.-P. Verge's thesis (1995) for the mouth; Levine and Schwinger (1948) for an open end; Kirchhoff (1868) for the walls; A. H. Benade (1976) for the cone; Sabine for the room; ISO 9613-1 for what the air takes.
