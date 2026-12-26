# Keel, for people

Keel is a set of libraries for making things that look and behave as they do in the world: people, cloth, furniture, ships, and the physics that moves them. This folder is the way in.

**Status:** research. Names here may still change.

## Your first program

Build the compiler once: `make native`. Then put this in `research/hello.cap`:

```java
// uses: physics
int main() {
    KeelYard yard = keel_yard();                          // level ground, and the Earth's gravity
    KeelThing ball = yard.ball(600, 120)                  // 600 grams, 120 mm from middle to edge
        .at(0, 2000, 0)                                   // two metres up
        .bouncy(75);
    yard.wait(600);                                       // milliseconds
    println($"{ball.height()} mm off the ground");
    return 0;
}
```

```sh
research/keel/keel build research/hello.cap
research/hello                                            # 235 mm off the ground
```

The line `// uses: physics` is how a program says which libraries it wants. Several are written with commas: `// uses: movement, furniture`.

## Finding what there is

| To | Type |
|---|---|
| see every library | `research/keel/keel list` |
| read about one | `research/keel/keel show people` |
| ask whether two can share a program | `research/keel/keel together movement furniture` |
| look for mistakes without building | `research/keel/keel check my.cap` |

## Three front doors so far

**People** (`doors/people.cap`). Say what matters to you, and the rest comes from the number:

```java
KeelPerson anna = keel_person(12).woman().tall(1690).aged(26).doing(KeelPose.Running);
Pixmap picture = anna.photo(KeelCare.Quick);              // several minutes, even so
```

**Athletes** (`doors/athletes.cap`, on the athletes' branch until it joins this one). What somebody can do, and how they move when they do it:

```java
KeelAthlete ava = keel_athlete(7).woman().tall(1720).trains(KeelTraining.Sprinting, 100);      // weeks
KeelMotion kick = ava.plays(KeelMove.DropPunt, KeelEffort.FlatOut);
```

An effort is a share of her own best, so there is nowhere to ask for more than she has.

**Physics** (`doors/physics.cap`). Balls and boxes on level or sloping ground, in grams, millimetres and milliseconds.

The other libraries can be named in `// uses:` today and are used by their own names; their guides are in their folders. `keel show NAME` says where.

## What it cannot do yet

- **Some libraries cannot share a program.** The compiler takes 250,000 pieces of a program and no more, and drawing a whole person comes near that alone, so `people` does not fit with
  `physics` or `furniture`. `people-still` is the same people without what lets them move from picture to picture, and fits beside `physics` once the physics branch (41a95dbc2 or later) is joined, which gives up the names the two shared. `movement`, which draws nobody, fits with more. Other pairs give two things the same name, `movement` and `physics` among them; `keel together` says which names.
- **Not every library is here.** Those marked `*` in `keel list` are on branches of their own.

[STYLE.md](STYLE.md) says how a library is made friendly, for whoever is writing one.
