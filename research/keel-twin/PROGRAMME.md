# The digital twin programme

There is a long way to go. This says how far, in the order the work depends on. A stage is done when its test passes, not when its code exists.

**Where it stands:** published dimensions, a calm-water model of nine classes, one estimated quantity on synthetic data, and pictures. A twin in the full sense follows a particular ship through her life with her own data. Nothing here does that yet.

| Stage | What it adds | Done when |
|---|---|---|
| **T0** Foundations (here) | Quantities, evidence, hull form, resistance, telemetry, one estimator, yard, sea, renderer | Checks in the README pass |
| **P** Pictures (begun) | Photorealism: truer upperworks from drawings and photographs David may use, foam and spray that follow the hull, people close to, denoising | People shown a trace and a photograph cannot reliably tell which is which |
| **T1** Propulsion | Propeller curves, gears, engines and fuel maps, so shaft speed, power and fuel are three measurements and not one | A published engine and propeller example is reproduced; speed errors for Arafura and Huon are explained |
| **T2** Motion | Six degrees of freedom in the waves of `water/sea`; the ship heaves, pitches and rolls in the picture | A published seakeeping benchmark is reproduced, and the drawn motion is the calculated one |
| **T3** Handling | Turning, stopping, wind and shallow water; #1219's lines, fenders and berthing carried to any ship | A published manoeuvring benchmark is reproduced |
| **T4** Many things at once | Several states estimated together (growth, propeller, each engine, log error), able to say when two cannot be told apart | Held-out synthetic voyages with several faults at once |
| **T5** A real ship's data | A named ship whose owner agrees, with the data governed by them | Foretells what it has not seen, better than a simple rule does |
| **T6** Structure and upkeep | Loads, fatigue, corrosion, parts and their histories | Compared with inspection records |
| **T7** Live drawing | The same scenes through #1219's Capstan graphics path once the permission in #1220 is settled | Sixty pictures a second on a named card, matching the processor's |

## In the air

The same libraries, begun with the F-35A at David's choice; all fifteen types in service are now drawn. In order: a published supersonic example, and a better girth for the F-35A; a propeller and turboprop model for the PC-21, C-130J and C-27J; the rise of drag near the speed of sound for the airliners. A runway and an undercarriage come before any picture on the ground.

## The airlines

Twenty-five airliners and eleven airports are drawn. In order: drag that rises near the speed of sound, and range with a given load, for every type; flaps, doors and flight decks; truer noses for the wide bodies; terminals from photographs that may be used; an aircraft that taxis from her stand to the runway by the way already worked out, and leaves.

## The Army

Three helicopters are drawn with working rotors. In order: blade pitch that changes round the disc, and blades that bend; the tail rotor by the same physics; landing, dust and spray under the downwash. The Bushmaster, Hawkei, Boxer and Abrams stand on springs that answer to the ground. Next for them: bevelled edges, truer shapes, crew, dust behind the wheels, and driving, once the separate physics engine has wheels and tyres.

## On the road

Eighteen kinds of civil vehicle are drawn, with clear glass and cabins, and their fuel, turning and springs foretold from published figures. In order: tyres that bear weight; bonnets, boots, tailgates and bus doors that open; lamps that light; lighter copies for traffic; trailers that swing at their couplings, with the physics engine of #1241. A road car is also the easiest first subject for T5: somebody who owns one can agree to it.

## Buildings

Beersheba stands ready for the horses, riders and garrison. Ten Victorian buildings stand, and domes can be tried. Next, in order: vaults; mortar, bluestone and old brick as the materials library gets them; experiments that break something, with the physics engine; then the Victorian Heritage Register by kinds ([victoria/REGISTER.md](victoria/REGISTER.md)).

## Libraries first

Every stage should leave the next ship cheaper. Measures to keep: characters to describe a ship (now about 400 to 1,000), published figures needed, seconds to a picture, and how much of a new ship needed new library code. When a ship needs something the yard has no word for, the word goes into the yard.

## Beyond the Navy

Nothing in `lib/` knows about warships. T5 does not need one, and a civilian or heritage ship may be the better first subject: her owner can agree, and her data can be shown.

## Decisions for David

1. Whether T5 should start with a ship whose owner you can ask.
2. When `lib/science` and `lib/render` should leave `research/` for `lib/keel`, and through what review.
