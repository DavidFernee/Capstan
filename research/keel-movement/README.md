# Keel movement

**Status:** research prototype. Not a supported contract; fields may still change.

One description of what hands are to do, read by an animated hand and by a robot alike. `lib/movement.cap` has no imports.

```
List<Contact> l=new List<Contact>();
l.push(press_at(1200,300,HAND_RIGHT,2,5290,250,250));     // at 1.2 s, for 0.3 s, right index finger, key at 529 mm, 25 mm in, at 250 mm/s
match(checked(l,new List<Track>())){case Fine(m){...}case Wrong(why){...}}
```

| Part | What it says |
|---|---|
| `Contact` | Which part of which hand touches, when, for how long, where, in what direction, how fast, how hard |
| `Track` | Where a moving thing is to be, for contacts made on it: a concertina's end, a knife's handle, a ball |
| `Movement` | A checked, closed list of both. `checked` is the only way to have one |

- **It never says how.** Joints, muscles, motors and the path of the wrist belong to whoever performs it, because a robot's differ from a person's.
- **Letting go of something moving**, as in a throw, is a contact that ends while its track is moving.
- **Units:** milliseconds, tenths of a millimetre, millimetres a second, thousandths of a newton and of a radian.
- **It is no promise of safety.** A checked movement makes sense; whether a robot can or may do it is for the robot to decide.

[keel-robot](../keel-robot/README.md) performs fingertip presses on things that stand still, holds between the thumb and fingers on a thing that is carried or hauled (a `Track`), the holes of a whistle that both hands hold up, and the buttons and bellows of a concertina strapped between them. The rest was agreed with the instruments work and is checked for sense, but the robot does not perform it yet.

`lib/carry_asked.cap` writes such a hold from a few words: take a block of this size and weight from here, put it there, turned so far. `errands_asked` does several, for one hand or two.

`lib/haul_asked.cap` hauls a light line down hand under hand and lets it back up the same way: how high to take hold, how far in front it hangs and how many holds. One hand always has it. Each holds it between the thumb and three fingers, which stand either side of it and make a groove.

`lib/slice_asked.cap` slices a vegetable on a board: the left hand holds it and the right draws a knife to and fro through it, going down slowly, and sweeps each slice aside. The knife's handle is right above its blade, as on an ulu.

`lib/whistle_asked.cap` does the same for a tin whistle in D: a list of notes becomes which fingertip shuts which hole, when and how hard, with the thumbs beneath. `as_played` is *Amazing Grace* touch for touch as #1312's animated hands play it. The two were compared, and all 47 touches are the same.

`lib/shanty_asked.cap` is for an Anglo concertina: which button, when, for how long, and how hard the ends are to be pulled or pressed, since that decides which note a button gives. `shanty_as_played` is *The Drunken Sailor* as #1312's animated hands play it, 119 touches and the one time their thumb lets air by. `squeezed` does any other tune, and works out where the ends will go from the air that its buttons let by.

## Bach's fingering

`lib/bach.cap` holds the fingerings of C. P. E. Bach's *Versuch über die wahre Art das Clavier zu spielen* (Berlin, 1753), plate Tab. I, figures I to XXXIX: 134 of them, for scales in every key and the short passages that show when to use which. It needs `lib/movement.cap` and says only which finger plays which note, for any hand.

- **Every alternative is kept**, because Bach says each is good for something.
- **How it was read:** by program from the engraving at [versuch.cpebach.org](https://versuch.cpebach.org/v-html/part-I/chapter-1/I-1-p30.html), then the 35 scales by eye against the photograph of the 1753 plate there. The short passages have not had that second reading. Only the notes and finger numbers are copied.
- **One test of the reading:** in no scale does the thumb or little finger fall on a black key, or one finger play two notes running.
- **The two whole pieces** that end the chapter (figure LXVII) are in `bach_pieces()`, 78 notes in G major and 135 in D minor, fingered throughout for either hand, with how long each note lasts. Every note and number was compared by eye with the 1753 plate.
- **Chords, thirds, held notes and broken chords,** figures XL to LXVI, are in `lib/bach_passages.cap`: 295 more, each with when every finger goes down, how long it stays, and where one takes over a key that another holds. They were read by program and again by eye, and each was compared with the 1753 plates. The top of that file says what is not Bach's: the numbers of five broken chords he leaves to the reader, one finger he left out, and one number the edition corrects.
