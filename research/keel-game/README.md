# The shared game frame

What every Capstan game has, whatever it is about: a world with things in it, a clock, controls, cameras, saves and replays. It is step 2 of the plan for the Capstan Games Engine. A game says what it is made of, what happens in one tick and what a save holds. Everything else is here.

**Status:** research. Two games use it: Flotsam, made for it, and Enterprize's Windward. Pictures, people, physics and sound are other libraries' work.

```java
// uses: game
struct Cart { int place; int speed; }
impl KeelRules<Cart> for Cart {
    void tick(Cart self, KeelHands hands) { ... }                        // one tick of the rules
    void keep(Cart self, KeelSave save) {                                // one function saves, loads and checks
        self.place = save.number(self.place, -100000, 100000);           // its value, the least it can be, the most
        self.speed = save.number(self.speed, -100, 100);
    }
}
```

`research/keel/examples/game.cap` is all of it, to run with `keel build`. `programs/flotsam.cap` is a game to play; `flotsam/` has what it looks like.

## What there is

| Kind | What it does |
|---|---|
| `KeelGame<T>` | A game: `pass(millionths)`, `rules()`, `saved()`, `load(text)`, `taped()`, `watch(text)`, `replay()`, `play_from_here()`, `begin(seed, players)` |
| `KeelClock` | Uneven time on a screen into equal ticks, 1 to 240 a second. A machine that falls behind owes at most five. Pause, and 10 to 800 per cent of the pace |
| `KeelControls` | Keys, gamepads, mouse and touch buttons to a game's own 32 actions, for up to four players. `held`, `tap`, `lever`, `stick`, `button`, `drag`, `eased`, `touch` |
| `KeelHands` | What was asked in one tick. A game's rules are shown nothing else of the outside |
| `KeelWorld` | Up to 4,096 things that come and go. The name of one that has gone never reaches the next in its place. Chance that is the same in a replay |
| `KeelCamera` | Behind, through somebody's eyes, around, beside the way, above. Never below the ground. `tell` gives the shared renderer its thirteen numbers |
| `KeelSave` | `number`, `flag`, `numbers`, `row`, `part`, `must`, and `version` for a game that has changed |
| `KeelSea` | Waves on open water, for the rules to float boats on and for the shared renderer to draw. Nothing of it is saved: the time says how it stands |
| `KeelStage` | A game's shapes, once, and where everything is at each picture, for the shared renderer (`research/keel-draw`) |
| `KeelSketch` | Plain shapes, to see a game by before it is drawn properly, and the words on the picture |

Lengths are whole millimetres, angles 65,536 to a full turn, presses -1000 to 1000.

## A save may come from anybody

A game cannot read a saved number without saying how large it may be: there is no other function, and the numbers themselves are private. A file is read into a new game, and that game takes the old one's place only if every number was in range, in its part, and none was left over. So a bad file changes nothing. The whole text is `Tainted` until then, and the compiler refuses a program that prints it, or that ignores whether a file was opened. A file over 8 million characters is not looked at.

`keep` also has `must`, for what has to be true of several numbers together. **What a game forgets to say there is not checked.** Saves are not signed either: somebody can give themselves more crates. They cannot give the game a number that its author ruled out.

`keel_withstands(game, text, tape, with, every)` spoils a game's own save or replay one character at a time and plays whatever opens. Every game should call it in its checks.

## A replay is what was asked, not what came of it

So it is small: two minutes of Flotsam are about 21 KB with steering at nearly every tick. Every ten seconds, and at the end, the frame marks how the game stood. A replay that does not come to the same marks says so, which also finds a game whose rules look at something they do not keep. Only the version that made a replay can show it. A tape holds 200,000 presses or four hours, and then keeps its beginning.

## Phones

`touch("Row", "ArrowUp")` puts a button on the page that presses that key. The page puts the game by as soon as it is out of sight, because a phone may close it and say nothing, and has it ready next time. Saves are small: Windward's is under 200 characters and Flotsam's about 1,200 characters. `show_by(KeelEdition.Mobile)` tells whatever draws that this is the mobile edition and asks for 30 pictures a second. The rules are not told, and the ticks stay as they were, so a phone and a computer play the same game.

## Rules for a game's tick

1. It changes only what `keep` names, and looks at nothing else that changes.
2. It makes nothing new: no list, text, struct or enum (even comparing with `Some.Choice` makes one, so use numbered choices). Make them when the game begins. In a page, a tick that tries is stopped.

A camera follows through a function that says how high the ground is. Make that function when the game begins too, and hold it in the game.

## On a page

```sh
research/keel-game/page.sh flotsam Flotsam "Flotsam" "How it is played" research/keel-game/programs/flotsam.cap       # build/flotsam.html
```

One file with nothing to fetch. The game gives `flotsam_game()` and `flotsam_show(game, sketch)`; the part that joins them to the page is made for it. The page passes on time, keys and fingers, and holds no rule. It uses the runtime stand-in of `research/keel-live`, which keeps every check but carries none of the Capstan runtime's assurance.

If the game also gives `flotsam_forms(stage)` and `flotsam_stage(game, stage)`, the page draws it with the shared renderer, between ticks, and takes only the words from the sketch. Where a browser has no WebGL 2 it draws the whole sketch instead, and the game is the same. `flotsam/make.sh` makes Flotsam's page.

## Flotsam, and what it takes from the other libraries

| From | What |
|---|---|
| `keel-draw` | The picture: light, shadow, sky, materials and the sea |
| `keel-rowing` | How somebody sits and swings through a stroke, worked out by `lib/seated` for this dinghy (`flotsam/seats.cap`), 0 mm from handles and stretcher. `lib/seated.cap` and `lib/shell.cap` are that branch's files, unchanged |
| `keel-people` | The rower, an invented person made from the shared classes. The file is too large for the repository: `flotsam/make.sh rower` makes it |
| `keel-k7` | Building shapes out of boxes, tubes and planks |

The oars do the work. A blade in the water pushes by the square of how fast it slips, the hull drags by the square of how fast she goes, and one oar alone turns her. She floats on the waves that are drawn. **Not measured:** the push, drag and weight are set so that she makes about two metres a second, and every size of boat, ferry and crate is an ordinary one we chose. Nobody's boat was copied.

## Checked, by `check.sh`

- Sixty-two checks of the clock, controls, world, cameras, sea, saves and replays.
- Thousands of spoiled saves and replays, each refused with the game unchanged, or played on.
- Seven programs in `refused/` that try what a game must not do. Each is refused, for the reason it gives.
- Windward on the frame against Windward as it was: the same at every one of 30,000 ticks, through four saves. Its trace is line for line the one that its own program prints. None of its files was changed.
- A game played natively, watched in WebAssembly: the same save at the end, to the last number.

Not tried: a real phone, a real gamepad, or a game with more than one player on a page. The page starts a game for one.
