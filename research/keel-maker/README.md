# The game maker

Say what game you want, in your own words, and play it. *"A sunset harbour where I row a boat and collect crates while three giant sharks chase me"* is a game a moment later. Change it with more words, or by hand.

**Status:** a trial, research. **There is no AI model in it yet.** What is typed is read by a fixed list of about 600 words. It is built so that a model can take that place, and `model/` is where free models are tried at it.

```java
// uses: game-maker
MkWords words = mk_words();
MkAsk asked = mk_ask(words, mk_sheet(), typed, true);      // `typed` is untrusted text; false, to change a sheet
KeelGame<MkMade> game = mk_game(words, asked.sheet());     // a game on the shared frame, with saves, replays, keys, gamepads and touch
```

`research/keel/examples/game-maker.cap` is all of it. `page.sh` makes the page, `build/maker.html`.

## A game is a sheet of words

```
keel-sheet-1
place sea
light sunset
weather clear
player boat
pace steady
challenge fair
goal collect
shoots no
seconds 120
lives 3
thing 10 crate stands collect normal
thing 3 shark chases hurts giant
```

That is the whole game. A person can read it, copy it, change it and send it to somebody.

**Whoever writes a sheet, a person, a model or a stranger, can only write a game.** A model here does not write a program. `mk_sheet_from` is the one way in: each line has its place, every word is one of a fixed list and every number has limits, or there is no sheet at all. There are no words for a file, an address or a program, so there is no sheet that asks for one, and none that is too large to play. A word from outside is only compared with ours; what goes on is the number of ours that it is the same as. The compiler refuses a program that shows what was typed, uses it as a sheet, or changes a sheet past its limits (`refused/`).

What this costs: a game can only be what the words allow. New things come from us adding words, shapes and rules, and not from the model.

## What there is

| | |
|---|---|
| Places, light, weather | sea, meadow, desert, snow; day, sunset, night; clear, rain, fog |
| You drive | a boat, a buggy or a plane |
| Things | 28 kinds, from coins to icebergs, up to 40 of each, 10 kinds and 160 things in all |
| What they do and are for | stand, wander, chase, flee, cross; to collect, dangerous, in the way, just there, to shoot |
| To win | collect them all, last the time, get the most, shoot them all |

| File | What it does |
|---|---|
| `lib/words.cap` | Every word, in one place. It needs nothing that is about games, so other makers can use it |
| `lib/sheet.cap` | The sheet: its limits, how it is written and read |
| `lib/asks.cap` | The reader of words. It says which words it did not know |
| `lib/made.cap` | The rules, and a trial player that presses the same keys as anybody and says whether the game can be won |
| `lib/forms.cap`, `lib/seen.cap` | Our own toy shapes, and the picture, for the shared renderer |
| `web/` | The page. It holds no rule of any game |

## Checks

`check.sh`, about a minute: sheets read back as written; one spoiled in any letter is refused or says exactly what it now says; 1,500 asks made of words in any order all give games; altered saves do no harm; and the page's module gives the same sheets and the same ends of games as the native program.

It needs `make native` and `pip install 'ziglang<0.16'`. Ziglang 0.17 does not link the shared renderer's module.

## Trying models

`model/try.py` asks a free model on this computer for sheets, and holds it and the word reader to the same dozen asks, `model/asks.json`. We wrote those before trying any of them, in wording that the word reader was not made for. Between them they name 43 things a game should have. On four processor cores, 27 December 2026:

| Who writes the sheet | Valid sheets | Things asked for that are there | Asks met in full | Time each |
|---|---|---|---|---|
| The word reader | 12 of 12 | 26 of 43 | 2 | at once |
| Qwen2.5-Coder 1.5B, writing freely | 0 of 12 | none, as nothing was accepted | 0 | 7 s |
| The same, held to the sheet's words | 12 of 12 | 30 of 43 | 3 | 8 s |
| Qwen2.5-Coder 7B, held to the sheet's words | 12 of 12 | 34 of 43 | 5 | 19 s |

So a small free model already reads free wording better than the list does, but only when a grammar keeps it to our words. The first run of the grammar let a boat go on land and a kind of thing come twice, and half the sheets were refused; `try.py` now rules out the first and drops the second. A dozen asks is a small test, and both models still get more than half of them partly wrong. A model's sheet can also be a game with nothing to win, which `mk_can_be_won` mends for the word reader and would have to here.

## Limits

- Small arcade games of one kind: go about, get things, keep clear of things. No levels, stories, people, two players or sound.
- People come only from Keel's shared classes, and joining those is the next piece of work here. Sound waits for the shared physical sound.
- A game being played holds about 8 MB, of which the frame's replay tape is 1.6 MB. Schooner gives a program 1 MiB today, so this does not run there yet.
- The page's drawing goes through the browser, its graphics driver and a small JavaScript layer, which are outside what Capstan can check.
- `lib/asks.cap` cuts what is typed into words with `at`, as train 5's compiler allows. Train 6 wants `text_byte` there; that change is made when this branch takes it in.
