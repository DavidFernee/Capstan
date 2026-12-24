# The charge at Beersheba, in sound

On 31 October 1917, near dusk, the 4th and 12th Australian Light Horse Regiments charged the
trenches in front of Beersheba. This is that charge as a rider might have heard it, in just under two
minutes. **Nothing in it was recorded.** Every sample is worked out by a Capstan program of about 700 lines.

**Listen** (GitHub will offer each file to play or download; headphones are best):

| | |
|---|---|
| [**The charge**](sounds/the-charge.mp3) | 1 min 58 s: the ridge, the trot, the gallop, the guns, the trenches, the town |
| [The bugle calls](sounds/bugle-calls.mp3) | Forward, Walk, Trot, Gallop, Charge, from the War Office's book of 1914 |
| [Guns](sounds/guns.mp3) | field gun, shrapnel, high explosive, Maxim, rifles, hand bomb and demolition |
| [Horses](sounds/horses.mp3) | walk, trot and gallop, then neighs and snorts |
| [Men](sounds/men.mp3) | cooees, shouted words, and the line yelling |

## What it shows about Capstan

- **The same sound from two compilers.** Built through C, or by Capstan's own compiler with no C compiler at
  all, the program writes the same 22 MB file, bit for bit. `build.sh --check` tries it. That holds because there is
  no floating point: filters, resonances and square roots are whole-number arithmetic.
- **Arithmetic that cannot go wrong quietly.** A sum that overflows stops the program; it does not wrap round into noise.
- **Real numerical work.** The charge is 5.6 million stereo samples with thousands of overlapping sounds. The version
  built without C made it in about a minute on one core of a small cloud machine.
- **A file format with a guard on it.** Only modules the compiler pins by their text may write binary files, so
  the WAV encoder is one small module, [`lib/halyard/wave_write.cap`](../../lib/halyard/wave_write.cap), and nothing else here can.

## How the sounds are made

Nothing is a stored sample or an imitation by ear. Each sound starts from what makes it.

| File | |
|---|---|
| [`lib/bugle.cap`](lib/bugle.cap) | a player's lips on a spring, driven by breath, against the air in a bugle's tube. No line of it says what a note is made of: the lips find the tube's own notes, and could crack them |
| [`lib/guns.cap`](lib/guns.cap) | the pressure wave of a blast, its length set by the weapon; bullets faster than sound, so the crack arrives before the thump; shells whose howl follows from their speed and path |
| [`lib/horses.cap`](lib/horses.cap) | hoof on dust, clay or stone, heel then toe; the footfalls of walk, trot and gallop; harness, leather and breath |
| [`lib/men.cap`](lib/men.cap) | a larynx, the throat and mouth, and breath from the lips, for men who each have their own voice; whole words as well as cries |
| [`lib/stage.cap`](lib/stage.cap) | two ears a head's width apart, open ground, and a limiter |
| [`lib/scene.cap`](lib/scene.cap) | what happens when |
| [`lib/signal.cap`](lib/signal.cap) | whole-number filters, chance and tables |

What is documented and what is guesswork is set out in [SOURCES.md](SOURCES.md).

## Making it yourself

    make bootstrap
    research/beersheba-sound/build.sh 0            # the charge, as build/s0.wav, with a cue sheet
    make native
    research/beersheba-sound/build.sh --native 0   # the same, with no C compiler
    research/beersheba-sound/build.sh --check      # both, compared

    research/beersheba-sound/build.sh --test       # the checks of the libraries

The [checks](programs/checks.cap) are fifty-four, in Capstan. Most are there because the fault was once made: a filter that rang without end,
guns whose echoes were as loud as the shot, hooves that rang like a drum, a bugle that growled beside its own note.
Each of those four faults was put back to see that the checks refuse it.

Numbers 1 to 17 are the single sounds, and 18 to 22 the charge in layers (plain and far guns, horses, bugles, guns,
men) for setting to pictures. The MP3s in `sounds/` were encoded from the program's WAV files with ffmpeg, only so that
they are small enough to keep here; they are renewed when a change can be heard.
