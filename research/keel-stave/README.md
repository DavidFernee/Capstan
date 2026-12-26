# Keel stave: reading Benesh Movement Notation

A library, and a small program, that reads a dance score typed as text, refuses one that no body could dance, and turns the rest
into movement. It also draws the score on its five lines, and writes a movement back down as a score. It needs no change to the
language and touches nothing outside this folder.

    build/keel-stave/stave check   < scores/dying-swan.txt     says whether it can be danced, or which lines cannot and why
    build/keel-stave/stave move    < scores/dying-swan.txt     the movement, 50 lines a second
    build/keel-stave/stave draw    < scores/dying-swan.txt     the five-line stave, as SVG
    build/keel-stave/stave figures < scores/dying-swan.txt     a plain figure in every position, as SVG
    build/keel-stave/stave back    < movement.txt              the position on every count, as a score at 60 counts a minute

`python3 research/keel-stave/check.py` builds the program (it needs `make native` first) and runs everything below.

## What cannot be written

`Score` and `Dance` are opaque. A `Score` only comes out of `read_score`, and a `Dance` only out of `perform`, so code that is handed
a `Dance` has one that was checked; `refused/*.cap` shows that building either by hand does not compile. A score is refused, with
its line and the reason, when:

- a word, number, count, bar or repeat is not one there is;
- an arm or a leg would have to be longer than it is, or a knee or elbow would bend the wrong way;
- the weight would be too far from the foot that bears it, or nothing holds the body up;
- a limb would go faster than a dancer's can, or half way round with nothing to say which way;
- a jump or a run goes too far for its time, or a hand, elbow or the head would be in the floor;
- both feet move and nothing says which one the body went from.

`refused/*.txt` has 32 such scores, each with the reason it must be given.

This is not a safety case. A `Dance` is possible for the plain body measured here, by limits that are partly set by eye. A robot
still needs its own limits and guard.

## A score

    score From fifth
    beats 4
    tempo 54
    height 165
    turnout 60
    bar 1
    1     lf flat front out 1, rf flat behind out 1, lh level out 20 shoulder, rh level out 20 shoulder
    2 1/2 lf pointe level out 13, rf flat level centre
    bar 2
    1     lf behind out 4 waist, chest bend forward 5, face left

`height` (centimetres) and `turnout` (degrees for each leg) can be left out. A line is a beat, perhaps with 1/4, 1/3, 1/2, 2/3 or 3/4,
and what is new in that position. What is not mentioned stays as it was, as on a stave. `//` starts a comment. A line `tempo 54`,
or `tempo 1350 ms` for the length of one beat, changes the tempo at the start of its bar, or `from` a beat.

| Written | Means |
|---|---|
| `lh`, `rh` SIGN [`bend` SIGN] [`wrist back`/`in` N] [`tremble`] | a hand, the elbow if it is bent, and the wrist: `back`, or `in` to the palm, in degrees. Without a SIGN the arm stays where it was. `still` ends a tremble |
| `lf`, `rf` SIGN [`bend` SIGN] | a foot in the air, and the knee if it is bent |
| `lf`, `rf` [`stays`] `flat`, `demi` or `pointe`, DEPTH ACROSS [`by` N] [`bend` SIGN] | a foot on the floor, N across-units before or behind; `stays` when it is the one the body goes from |
| `lf`, `rf` `kneel` or `sit` ACROSS | that knee is on the floor, and `sit` is back on the heel |
| `hips`, `chest`, `head` `turn` or `tilt` `left`/`right` N, `bend` `forward`/`back` N, or `straight` | degrees |
| `face` WAY [`by left`/`right` [`turns` N]] | `audience`, `left`, `back-right` and so on |
| `couru`, `jump`, `travel` `forward`/`back` N `left`/`right` N | tiny steps on pointe, a jump, and how far |
| `same` | the position is held |
| `repeat` A [`to` B] [`other side`] | those bars again, or with left and right changed over |

A SIGN is DEPTH ACROSS HEIGHT. DEPTH is `front`, `level` or `behind` the body. ACROSS is `out N`, `in N` (over the middle) or `centre`,
where 40 is the dancer's height. HEIGHT is a line of the stave, `floor`, `knee`, `waist`, `shoulder` or `head`, and tenths of the space
to the next, such as `waist+3`. That is all a flat drawing says. The third dimension follows from the length of the limb.

A stave is read from behind the dancer, so the dancer's left is on the left of the page, and on the right of what an audience sees.

## The scores

`scores/dying-swan.txt` is the whole dance. `scores/class/` has the classroom steps, each named in a comment where it begins:

- `positions`, `plies` (demi, grand, a rise), `battements` (tendu, degage, frappe, grand battement), `slow-legs` (rond de jambe,
  fondu, developpe), `arabesques` (attitudes in front and behind, three arabesques);
- `turns` (pirouette, soutenu, pique, chaines), `small-jumps` (saute, changement, entrechat quatre, echappe), `travelling` (glissade,
  assemble, jete, pas de bourree, sissonne, pas de chat, balance), `big-jump` (grand jete, and a curtsey).

The shapes are written from general knowledge of the steps and not from any syllabus. No teacher has checked them.

## The movement

The first line is `rate 50 stature 1650 leg 810` (lines a second, and millimetres). Then every line is 81 whole numbers:

1. the time in ms;
2. the middle of the hips, x y z, in thousandths of the hip-to-ankle length, with y from the floor;
3. yaw, lean and roll of the pelvis, the chest and the head, in tenths of a degree, each in the room;
4. for the left side and then the right, nine directions in thousandths: upper arm, forearm, hand, the way the palm faces, thigh,
   shin, foot, toes, the way the knee faces;
5. for each side, finger curl, spread and thumb, 0 to 1000;
6. for each foot, 0 in the air, 1 on the tip, 2 on the ball, 3 flat, and the x z of the point it stands on;
7. for each knee, 1 when it is on the floor.

y is up, +z is to the audience and +x is to the left of a dancer who faces it. Directions and shares of a length carry no body with
them, so the same file moves a body of any size.

## What was checked

`check.py`: 17 tests of the parts; the refusals above; the same movement, to the digit, from the native and the C build; no bone going
faster than 1300 degrees a second in our scores, or changing its pace by 10 degrees from one fiftieth of a second to the next; and two scores danced, written back down from the movement alone
and danced again, with every arm and leg within 18 degrees (simple positions) and 1 degree (the arabesque) in all 18 positions.
Depth is the weak part: near full length, a pen's width on the page is many degrees out of it.

### Legs and arms never go through each other

Two good positions can have a leg on either side of the other, so that the straight way between them goes through it. `perform` takes
the leg that travels round the one that stands, by the smallest way that is clear, and in front or behind as the signs at the two ends
have it (`lib/apart.cap`, `gone_round`). A foot that stands is never moved for it. Tiny steps are put down a little further apart
where the feet would meet. A position with one limb inside another, or a way from one to the next that cannot be cleared, is refused.
Limbs are rods with round ends, as thick as a slim adult's by eye, and flesh gives 20 mm. `check.py` measures it again from the
movement alone.

It found faults of ours: the turnout was read as tenths of a degree, so dancers stood 6 degrees turned out instead of 60, and the
soutenu turned the way that ties the legs together. Both are put right.

## What it does not do yet

- It reads typed signs, not a picture of a score.
- Signs for fingers, the quality of a movement, partners and groups are not read. How fast and how far a hand trembles is set by eye.
- Heads do not stay on a spot in turns, though a dancer's does.
- Movement lines are drawn from the movement and not read. The path between two positions is ours.
- `back` is for positions that are held or arrived at. On a count that falls inside a movement it can write a position that is then
  refused, as it does for some of ours. A movement made for a body of other proportions is refused more often.
- Arms are read relative to the chest. Balance is not worked out on the knees. One foot can pass through the other.
- Limits marked "by eye" in the code have no measurement behind them.
- No dancer or notator has read these scores.

## Where the signs come from, and the rights

The signs follow open descriptions: [Singh's 1982 thesis](https://www.cs.ubc.ca/~ksbooth/PUB/docs/BSingh1982.pdf), a dancer's
[introduction](https://balletalert.invisionzone.com/topic/10827-benesh-101-the-basics/), a page of
[worksheets](https://dancewrite.com/B4B_Book1_Worksheets.pdf), a
[University of Cape Town thesis](https://open.uct.ac.za/bitstreams/d27f4e95-ed0c-45b6-a69f-2fb68ed4a312/download) and
[Wikipedia](https://en.wikipedia.org/wiki/Benesh_Movement_Notation). We found no open description of these, so their look is ours:
the arrow for facing, the figures for travel, the wavy line for tiny steps, counts written as numbers, the tent over a knee on
the floor, the hook for a bent wrist and the small wave for a tremble. A Benesh notator would write them differently.

This is what we read, and not legal advice:

- **The system.** The Royal Academy of Dance looks after the notation today. Its
  [2026 notating standards](https://assets.royalacademyofdance.org/wp-content/uploads/2026/07/Benesh_UK_ScoreNotatingStandards_2026.pdf)
  (section 1.5.2) say its legal advice was that the old "Benesh Movement Notation copyright notice" has no legal meaning, and that the
  TM sign should not be used in its place. In the United States a system or method cannot be copyrighted
  ([17 USC 102(b)](https://www.law.cornell.edu/uscode/17/102.shtml)). So we take the system and its signs to be free to use.
- **What is not free.** Published scores, books, courses and the notation editor belong to their owners. None were copied or used.
- **The name.** We say that this reads Benesh Movement Notation, because it does. It is called Keel stave, and has no connection
  with the Royal Academy of Dance or Benesh International.
- **The scores.** All are our own. The Dying Swan follows Michel Fokine's own account in words of his dance
  ([New York, 1925](https://archive.org/details/thedyingswan00foki), marked public domain there; Fokine died in 1942). It has all
  53 of his movements. He gives no bars; ours are those of Keel's medical dancer, so that both go with the same music. The words for
  his 23 to 25 and 30 could not be read in the scan, so those are guesses.
