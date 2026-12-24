# Keel medical library

**Status:** first stage of a research prototype. **Not medical.** Nobody clinical has reviewed it. Do not use it, or describe it as fit, for diagnosis, treatment, dosing, device design or teaching anatomy.

Human models drawn by the physics of light in tissue, and in time digital twins of the body's systems. All of it is Capstan. No library, imported mesh, shader or C renderer is used.

![An invented man's head, drawn by this library](head.jpg)

*Nobody in particular: the head is made from average measurements.*

![The same man at rest, in thin air, after losing blood, and with jaundice](blood.jpg)

*The same man four times: at rest, breathing air at 330 mmHg, after losing 1.1 litres of blood, and with 250 micromoles of bilirubin a litre. Only the blood differs. The first three come from the circulation twin; the bilirubin is set by hand. The colours have not been compared with patients.*

## Apart from the game

The medical library uses nothing from `research/keel-k7`, and the game's build uses nothing from here. An advance made here may be offered to the game as a change of its own. `tests/check.py` fails if either build names the other's files.

## Rules

Keel's Acceptable Use Policy binds this library too (`research/keel-k7/ACCEPTABLE-USE.md`; the project-wide text is #1221).

1. **Everybody is an adult.** An age under eighteen cannot be written down.
2. **Everybody is clothed.** Below the neck there is a shirt, and a test fails if skin shows through it.
3. **No real person's photographs, scans, measurements or likeness** may be put in this repository, whoever consents.

## What there is

| Folder | What it holds |
|---|---|
| `lib/core` | Whole-number arithmetic, the same to the last bit everywhere; repeatable noise |
| `lib/tissue` | `optics`: how blood, melanin, bilirubin and scattering colour a tissue. `kinds`: thirty tissues by name |
| `lib/form` | `solid`: anatomy sculpted from lumps that melt together or cut. `scan`: many solids sampled on a grid. `strand`: single hairs |
| `lib/light` | `trace`: paths of light that glance off, or go in, scatter, are absorbed and come out elsewhere |
| `lib/human` | `adult`, `head` (from nine measurements and eight features, such as how low and thick the brows are), `hair` (brows, lashes, cropped hair), `likeness` (those measurements worked out from points marked on two or more photographs) |
| `lib/twin` | `circulation`: heart and blood vessels as a closed loop, with the quick reflex that holds the pressure up, and the oxygen the blood carries. `evidence`: what was measured and what was simulated, as different types |
| `lib/skin` | `record`: numbered spots at known sites, with dated sizes, and whether each is as it was |

No colour of skin is painted. The colour follows from the blood and pigment in it, so a twin whose blood loses oxygen turns blue without anybody choosing that.

## A likeness from photographs

`likeness(photos, agreement, age, pupils)` in `lib/human/likeness.cap` takes points marked on photographs, works out each camera and the head together, and answers `Done`, or says why not. It does not find faces in pictures or recognise anybody: the points are marked by hand. Whoever asks must say whose agreement there is, which nothing here can check. A number the photographs do not settle stays at the average, and `settled()` says so. Size comes from the distance between the pupils; without it the photographs give proportions only.

`programs/fit.cap` runs it, and keeps back each photograph in turn to see how well the others foretell it. Tried on six photographs of one consenting adult, kept out of this repository, the marks in the photograph kept back were missed by 3.3 mm, middling, against 4.3 mm for the average head. That is one person, with marks placed by eye. It settles proportions, not looks: the features, the hair and the skin are still set by hand.

## Build and check

After `make native`, from the repository root:

```sh
python3 research/keel-medical/tests/check.py
research/keel-medical/build/portrait head 480 528 72 0 1 > head.rgb   # raw bytes, red green blue
```

The first word is one of `head`, `front`, `side`, `thin-air`, `bled` or `jaundiced`.

The last two numbers are a band and how many bands, so that a picture can be shared among processors.

## Checked

- Twenty-four tests in Capstan (`tests/library.cap`): arithmetic, absorption and scattering against the published figures, shapes, hairs, the age rule, the shirt covering everything below its neck, the skin record, the circulation, and finding a made-up head again from marks.
- At rest the twin settles at 111/74 mmHg, 68 beats and 5.3 litres a minute, inside the ordinary ranges the test sets. After losing 900 ml it settles at 86/71 and 109 beats. Its strengths were chosen to give a normal rest, so that is not evidence that it is right about anything else.
- Blood is neither made nor lost, to the last bit.
- The C-free native build and the C build draw the same picture to the byte.
- The compiler refuses an age made without the constructor.

## Known limits

- **Not yet photorealistic.** The mouth and eyelids need the most work, and there are no pores or wrinkles.
- **Slow and grainy.** There is no use of a graphics card yet and nothing removes noise.
- **Judged by eye:** the blood content, gloss and some pigments of each tissue; how hair lies; and how far two measurements of one spot may differ before it counts as change.
- **The nine head measurements** are round figures near the means of ANSUR II and NIOSH. They have not been checked against the tables, and nor has how much people differ, in `likeness`.
- **The circulation** has no atria, breathing, exercise or slow control by the kidneys, and is fitted to nobody. How far bilirubin stains the skin is by eye.
- Blood is modelled at three wavelengths only. Light is not bent between tissues inside the body.
- The skin record has no storage, pictures or privacy controls. Only made-up data belongs in it.

## Next

1. The face: mouth, lids, ears, skin texture. Less noise.
2. The skeleton and the joints' limits.
3. The heart as anatomy, beating by the twin.
4. The other systems, one folder each. The reproductive system waits for David's decision on how it is to be shown.
5. Skin: a body map on a plain mannequin, and a close view of one patch.

## Sources

- Circulation: the ventricle's stiffening is from the model of Simaan and others as given in arXiv:2403.00177, equation 15; oxygen on haemoglobin from J. Severinghaus (1979).
- Haemoglobin: S. Prahl, <https://omlc.org/spectra/hemoglobin/summary.html>. Bilirubin: <https://omlc.org/classroom/ece532/class3/bilirubin.html>.
- Scattering: S. L. Jacques, *Phys. Med. Biol.* 58 (2013) R37, Table 2.
- Melanin and bloodless tissue: *J. Biomed. Opt.* 25 (2020) 085003, Table 1.
- Methods are credited at the head of each file that uses them.
