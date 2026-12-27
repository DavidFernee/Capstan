# The film maker

A script, or a few plain sentences, becomes a short animated film: who is in it, what they do, how they feel, where the camera is, and captions for what they say. Every shot can then be changed by hand.

**Status:** research, a first small version. Words are read by a fixed list, not by an AI model yet. There is no sound, and a film cannot be saved as a video yet.

```
EXT. LIGHTHOUSE - NIGHT - RAIN

WICK, a wombat in a yellow raincoat, walks up the path with a lantern.

WICK
(worried)
Is anybody out there?
```

is seven seconds: a wide shot of Wick coming up the path, and a close one of the line. `page.sh` makes the page, `build/film.html`.

## What it knows

- **Characters:** a wombat and a penguin, in nine colours, up to four at once, with a lantern or without. They are our own designs. People will come from the shared Keel person.
- **Places:** a lighthouse headland, a meadow, a desert and a snowy wood, by day, at sunset or at night, fine, in rain (snow, where it is cold) or in fog.
- **Actions:** stand, walk in, run in, wave, jump, turn, look, nod, shake their head, point, dance, laugh, sleep, leave. **Feelings:** calm, happy, worried, sad, surprised, angry, sleepy.
- **Cameras:** wide, medium or close; still, closer, back, around or sideways.

The page shows which words were passed over.

## How it is put together

| File | What it does |
|---|---|
| `lib/mould.cap` | soft shapes: lumps grown together, things turned on a lathe, bars |
| `lib/cast.cap` | the characters, and how a list of 34 numbers holds them |
| `lib/place.cap` | the places, their sky, and what moves by itself |
| `lib/film.cap` | what a film is, as text of fixed words, and the only reader of one |
| `lib/script.cap` | scripts and plain sentences into films |
| `lib/acting.cap` | what they do at any moment, as a sum of the time alone |
| `lib/shots.cap` | cameras, and the list that the shared renderer draws |
| `lib/backdrop.cap` | a film's first scene as a moving picture behind a desktop |

## As a desktop's background

**Desktop background** on the page turns the first scene into one: a still, and whoever is there drawn 48 times, a tenth of a second apart, going round with no end. `node programs/backdrop.mjs script.txt out_folder` writes the same as `list.txt`, `0.webp` and `1.webp`, in the form that `examples/shroud/schooner/pilot/BACKGROUNDS.md` gives (on the home screen's own branch for now). The list holds only numbers and fixed words, so nothing that anybody typed gets into it.

What moves is whoever is there, rain and snow, and the tower's lamp. Clouds, grass and sea stand still. Whoever walks in has already come. The page's own preview is `web/desktop.js`; Schooner draws it with `living.cap`.

## What cannot be said

A film has no words for a file, an address or a program. Every word in one is from a fixed list and every number has a least and a most; anything else and there is no film. Names and spoken lines are the only free text. Capstan keeps only where they are in what was typed, how long they are, and the shape that each letter gives a mouth; the page shows its own copy, as text and never as markup. The compiler refuses the programs in `refused/`.

Outside Capstan's protection: the page's JavaScript (`web/film.js`, `web/stage.js`, `web/desktop.js`), its C glue (`web/film.c`), and all that the shared renderer's README lists.

## Checks

`check.sh`, after `make native`: about a minute. It spoils a film one letter at a time, makes films of 700 scripts of words in any order, looks for whoever each shot is about in its picture, looks for leaps between two pictures, and compares the browser's module with the native one, number for number.

To look at stills: `node programs/stills.mjs script.txt out.jpg 3 480 each`.

## Known limits

- The reader takes one line at a time and does not understand a story. An animal, place or action that it has no word for is passed over.
- Everybody in a scene stands in a row, and nobody touches or carries anything but the lantern.
- Mouths follow the letters of a line, not its sounds.
- A background keeps to the first scene and to one action.
- Not timed on a real graphics card. The page draws fewer dots if it falls behind.
