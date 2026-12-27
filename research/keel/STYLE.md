# How a Keel library is made

For everybody who writes one. The aim is that somebody who has never seen the library can use it in five minutes, and read it in an hour.

## A way in

1. **Each library has a card**, in `research/keel/libraries/`, named after what a person would call it: `people`, `physics`. The card says in one line what it is for, and where its files are.
2. **Each has a front door**, one short file in `doors/`, for the few things most people want. It only calls the library, so the library's own names go on working for programs that use them.
3. **Each has an example** in `examples/` that builds, runs, and fits on one screen.
4. **A front door's names begin with `keel_`**, or `Keel` for a kind of thing. Capstan allows a name only once in a whole program, private ones too, so this is what lets any two front doors be used together.

## How a front door reads

```java
KeelPerson anna = keel_person(12)
    .woman()
    .tall(1690)
    .doing(KeelPose.Running)
    .wearing(0xE9573F, 0x20242C);
```

- **Begin with a plain noun, then describe it.** Each call takes one thing, is named for what it says, and gives the same object back.
- **Everything has a sensible default.** The shortest program that says nothing still makes something good.
- **Everyday units, the same everywhere:** millimetres, grams (kilograms for a person's weight), milliseconds, degrees, per cent. Say the unit where the call is declared. The engine's own units stay inside.
- **Choices are named**, as `KeelPose.Running` is. Do not ask for a number that stands for something.
- **No bare `true` or `false` in a call.** Nobody can read what it means.
- **Say what is slow.** If a call takes minutes, its comment says so.

## One level upon another

A kind of person made out of another kind holds the one before it. When Capstan has inheritance, only the declaration should need to change, so:

- Hold one parent, in a field used for nothing else.
- Give no two levels a member of the same name, unless the upper one hides the lower.
- Reach the lower level from outside through a method, as `wing.athlete()` is.
- Make the lower level on the spot, and keep no other name for it. If somebody could change a person after handing it to an athlete, the athlete would change behind its training.

## Private names

Capstan keeps every name of a whole program apart, private ones too, so two libraries that each have a helper called `apart_` cannot be used together. Begin a helper's name, and a constant's, with
a few letters of the library's own: `f_apart_` in physics. `keel together` finds the clashes.

## Friendly is not loose

- Whatever a call gives back to be drawn has been through the limits of a body, `lib/limits.cap` in keel-athletes. A front door never hands out a `Rig` to be bent by hand.
- What nobody may do stays impossible to write: nobody under 18, nobody undressed, nobody stronger than their body and training. A front door must not open a way round a sealed limit, and hands out nothing the library keeps private.
- A number out of range is brought to the nearest that is allowed, and the comment says what the range is.
- What a library will not do is shown in its `refused/` folder, and the compiler must go on refusing it.

## Names

- Whole words. `shoulder_width`, not `sw_`. The usual short ones are fine: `i`, `x`, `mm`, `ms`.
- **Begin a private name with the library's own word**: `shoe_sole`, `f_length`. Before adding a library to a program that has others, ask `keel together movement physics`.
- To change a name that others use: add the new one, keep the old one calling it, tell the threads that use it, and take the old one away only when nobody does.

## Layout

One statement to a line. `keel tidy FILE` does it and changes no word: it compares the words before and after, and leaves the file alone if any differs. Then
the program is the same; only the line numbers in its failure messages move. A comment above a function says what it is for, in words that need no other file open.

**Merging a branch that is tidied with one that is not** makes conflicts all over, unless their spacing is made the same first. Use `research/keel/keel merge BRANCH` in place of
`git merge BRANCH`. It tidies both versions of a file that both sides changed, and then joins them, so only real differences are conflicts. New files the other branch brought are not tidied by it; run `keel tidy` on them afterwards.

## Before it is shared

- The example builds and runs. The library's own `check.sh` passes.
- The card, the front door and the README agree.
- Threads whose programs are touched were told first: what changes, in which commit, and what to do.
