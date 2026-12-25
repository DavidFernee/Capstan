# Keel image: an object from one picture

Status: research prototype. One interface that any Keel library can take up, and three things that use it: cloth, a skirt and a
whole gown. Built on Keel cloth (`research/keel-cloth`). All Capstan; no trained model, and nothing from outside.

```
match(from_file(whole_gown(cotton_poplin()),here,"dress.jpg",told().high(1410))){
    case Built(gown,notes){notes.print_();if(!gown.put_on(outfit)){println("It would be too short to wear.");}}
    case NotBuilt(why){println(why);}
}
```

## How it works

- **Start from the usual thing.** The first argument is an ordinary object of the library, such as `silk_satin()` or
  `whole_gown(linen())`. The picture changes only what a picture shows. Weight, stiffness and friction stay as they were.
- **Say what you know.** `told()` holds what the picture cannot say or the program gets wrong: `across(mm)`, `high(mm)`,
  `within(left,top,right,bottom)` and `waist_at(...)`, the last two in thousandths of the picture.
- **Read the notes.** Every property is recorded as SEEN, JUDGED (worked out with a guess, which is given), TOLD or USUAL. The
  compiler refuses a program that takes the object and never looks at its notes.
- `from_image` takes a `Photo` already in memory; `from_file` takes a directory and a file name within it.

A library takes it up by implementing `FromImage<T>` for its own type: one function, `take_from`, which changes the usual object,
writes its notes, and returns a reason if it cannot.

**People are separate.** `FromImage` is for things. A likeness of a person goes through `FromLikeness`, which cannot be called
without a statement that the person is an adult and agrees: `MyselfAnAdult` or `AnAdultWhoAgreed`. David decided on 25 December 2026
that adults who agree may be made from a photograph. The statement is only that: nothing here can check it. Never a child, and never a
sexual likeness. Nothing implements it yet; the first will be the face of the game's people, once there is one shared face.

## What one picture cannot say

| Not in the picture | What is done | How to change it |
|---|---|---|
| The back | the front again | no way yet |
| Depth | as deep as it is wide | no way yet |
| Real size | a garment is made to fit its wearer; cloth is given a usual width | `high()`, `across()` |
| A waist, in a gown cut in one | put where the wearer's is | `waist_at()` |
| Sleeves | long, and cut from the same cloth | no way yet |
| Weight, stiffness, friction | those of the usual cloth | start from another cloth |
| How it moves | it does not: held as it stood on its stand | no way yet |

## Limits

- It needs a plain ground, one garment, seen from in front. Baseline JPEG and PNG only; no progressive JPEG or HEIC, and a
  picture that a camera marked as turned is not turned back.
- Folds keep the light they were photographed in, so they can disagree with the light of the scene.
- What lies in front of the garment is painted on to it: the hands of a stand can be seen on the skirts of two of the examples.
- Relief is read from shading only in a close picture of cloth. In one taken from further off, dark is taken to be dyed and not deep.
- Letting a gown hang by its own weight was tried and taken out: the skirt crumpled to the knee. A gown needs its petticoats.
- Not immediate yet. For a gown, about 9 seconds to read the picture and make the garment, and about 25 more to draw three views, on
  one core.

## Pictures as untrusted input

A file is reached only through a directory capability and a checked relative path, so text cannot name a file (CWE-22,
`refused/a_file_by_text.cap`). Its bytes are `Tainted`. A file may be 32 MB, 16,384 pixels on a side and a hundred million pixels in
all; it is reduced as it is read, so memory does not grow with its size. The checks spoil a real photograph in sixty ways.

## Checks

`check.sh`, after `make native`. One of them compares with a measurement: the museum gives 1410 mm for the length of the back of
the dress in `images/dress.jpg`. Never told that, the prototype makes it 1321 mm, 6 percent short. That is one dress;
another could be further out.

## Picture credits

From The Metropolitan Museum of Art's Open Access collection, which marks each as public domain (CC0). Only the first is in
this folder, made smaller.

- `images/dress.jpg`: morning dress, American, about 1840, cotton. Object 108066.
- Also tried: petticoat, French, 1795 (159475); morning dress, American, early 1860s, C.I.60.6.10 (107871); hanging, cotton, about
  1785 to 1790, 26.233.10 (221840).
- `images/too_large.png` is not a picture: a file of about a hundred bytes that claims to be 16,384 pixels square.
