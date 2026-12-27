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

Only fingertip presses on things that stand still are used so far, by [keel-robot](../keel-robot/README.md). The rest was agreed with the instruments work and is checked for sense, but nothing performs it yet.
