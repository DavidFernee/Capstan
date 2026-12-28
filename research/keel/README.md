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

## Five front doors so far

**People** (`doors/people.cap`). Say what matters to you, and the rest comes from the number:

```java
KeelPerson anna = keel_person(12).woman().tall(1690).aged(26).doing(KeelPose.Running);
Pixmap picture = anna.photo(KeelCare.Quick);              // several minutes, even so
```

**People on their feet** (`doors/walkers.cap`). Say where somebody should go and let time pass; they do the rest, one planted foot after another:

```
KeelWalker anna = keel_on_foot(keel_person(12), 0, 0, 0);
anna.goes_to(3000, 12000, KeelPace.Strolling);
anna.lives(40);                                   // 40 ms later
```

There is no way to put anybody anywhere, so nobody glides, and nobody stands like a post. Somebody of whom a program says nothing stands at ease, each in their own way (`keel-athletes/lib/at_ease.cap`). For a crowd or a page: [keel-people](../keel-people/README.md).

**Athletes** (`doors/athletes.cap`). What somebody can do, and how they move when they do it:

```java
KeelAthlete ava = keel_athlete(7).woman().tall(1720).trains(KeelTraining.Sprinting, 100);      // weeks
KeelMotion kick = ava.plays(KeelMove.DropPunt, KeelEffort.FlatOut);
```

An effort is a share of her own best, so there is nowhere to ask for more than she has.

Some things she does without being told, so every sport has them. If a move leaves her on the ground she gets up again, whichever way she lies; and if she stops, puffing hard, she bends over with her hands on her knees until she has breath enough. A sport only speaks up when it wants something else:

```java
KeelMotion dive = ava.performs(our_dive);                                       // and up again
KeelMotion try_ = ava.performs_and(our_dive, KeelWhenDown.StaysDown);           // our own celebration comes next
run.when_spent(KeelWhenSpent.StandsTall);                                       // run = ava.sets_off()
```

**Players** (`doors/players.cap`). An athlete with a place in a team and its colours, who can be photographed at any moment of what they do.

```java
KeelKit ours = keel_kit(KeelUniform.Guernsey, 0x7A1F2B, 0xF2E3C6, 0x20242C);      // its colour, trim and shorts
KeelPlayer wing = keel_player(ava, 7).called("wing").wears(ours.numbered(14));
Pixmap picture = wing.photo(kick, kick.strikes_at(), KeelCare.Quick);
```

A kit (`doors/kits.cap`) is a list of plain garments from `keel-wardrobe`: a shirt, a singlet, a guernsey, a basketball vest, a netball dress or a training top, in a team's colours. `keel_team` numbers a whole squad in one.

**Physics** (`doors/physics.cap`). Balls and boxes on level or sloping ground, in grams, millimetres and milliseconds.

The other libraries can be named in `// uses:` today and are used by their own names; their guides are in their folders. `keel show NAME` says where.

## One set of people, for every program

Every person, garment and head of hair in every program comes from the same files, so a program is never edited to have better people. It is built again.

| | Holds | Adds | Looked after by |
|---|---|---|---|
| `KeelPerson` | | a body, face, skin, hair and clothes | human rendering, with muscles, clothes, hair and hands each looking after their own part |
| `KeelAthlete` | the body its training has made | what that body can do, and how it moves | athletes |
| `KeelPlayer` | one athlete | a place in a team, its colours, the moves of one sport | each sport |

Capstan has no inheritance yet, so each **holds** the one before it. A game asks for players, and makes no body, walk, clothes or hair of its own.

**Before a picture.** `research/keel/keel current` says whether the people in your copy are the newest that are out, and if not, which commit to merge and what it brings. Building with `making.sh` or `keel check` says it too. `research/keel/keel bodies` lists every file that draws skin by itself; the shared people are always properly dressed, so a program asks for one of them and draws nobody of its own (`research/keel/bodies`).

**Down: when the shared files improve.** `research/keel/keel stale` says which programs were built from older files, and why; `research/keel/keel rebuild` builds and checks those; one that fails is said to have failed and is not marked as built. A program is known by its card in `programs/`.

**Up: when a program improves its people.** Mend the shared file, not a copy in the program's folder. `research/keel/keel lacks BRANCH` lists what a branch changed in the shared folders that is not here yet, and who looks after each ([shared](shared) is that list). The one who looks after it takes it in, it is joined here, and everybody else has it at their next rebuild. The list shows changes by commit, so one that was taken in by hand, or left behind for something better, can still be on it.

## What it cannot do yet

- **Some libraries cannot share a program.** The compiler takes 250,000 pieces of a program and no more. `keel build` leaves out what a program never uses when it is too large, which helps, but drawing a whole person comes near that alone, so `people` does not fit with
  `physics` or `furniture`. `people-still` is the same people without what lets them move from picture to picture, and fits beside `physics` once the physics branch (41a95dbc2 or later) is joined, which gives up the names the two shared. `movement`, which draws nobody, fits with more. Other pairs give two things the same name, `movement` and `physics` among them; `keel together` says which names.
- **Plain forms.** A library's card can say `plain: balls whiskers`: it then has `lib/no_balls` and `lib/no_whiskers` in place of the full files, which leaves a program more room.
- **Not every library is here.** Those marked `*` in `keel list` are on branches of their own.

[STYLE.md](STYLE.md) says how a library is made friendly, for whoever is writing one.
