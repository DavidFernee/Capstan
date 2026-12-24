# Keel medical library

**Status:** first stage of a research prototype. **Not medical.** Nobody clinical has reviewed it. Do not use it, or describe it as fit, for diagnosis, treatment, dosing, device design or teaching anatomy.

Human models drawn by the physics of light in tissue, and in time digital twins of the body's systems. All of it is Capstan. No library, imported mesh, shader or C renderer is used.

![An invented man's head, drawn by this library](head.jpg)

*Nobody in particular: the head is made from average measurements.*

## Apart from the game

The medical library uses nothing from `research/keel-k7`, and the game's build uses nothing from here. An advance made here may be offered to the game as a change of its own. `tests/check.py` fails if either build names the other's files.

## Rules

Keel's Acceptable Use Policy binds this library too (`research/keel-k7/ACCEPTABLE-USE.md`; the project-wide text is #1221).

1. **Everybody is an adult.** An age under eighteen cannot be written down.
2. **Everybody is clothed.** Below the neck there is a shirt.
3. **No real person's photographs, scans, measurements or likeness** may be put in this repository, whoever consents.

## What there is

| Folder | What it holds |
|---|---|
| `lib/core` | Whole-number arithmetic, the same to the last bit everywhere; repeatable noise |
| `lib/tissue` | `optics`: how blood, melanin, bilirubin and scattering colour a tissue. `kinds`: thirty tissues by name |
| `lib/form` | `solid`: anatomy sculpted from lumps that melt together or cut. `scan`: many solids sampled on a grid. `strand`: single hairs |
| `lib/light` | `trace`: paths of light that glance off, or go in, scatter, are absorbed and come out elsewhere |
| `lib/human` | `adult`, `head` (from nine measurements), `hair` (brows, lashes, cropped hair) |
| `lib/skin` | `record`: numbered spots at known sites, with dated sizes, and whether each is as it was |

No colour of skin is painted. The colour follows from the blood and pigment in it, so a twin whose blood loses oxygen will turn blue without anybody choosing that.

## Build and check

After `make native`, from the repository root:

```sh
python3 research/keel-medical/tests/check.py
research/keel-medical/build/portrait head 480 528 72 0 1 > head.rgb   # raw bytes, red green blue
```

The last two numbers are a band and how many bands, so that a picture can be shared among processors.

## Checked

- Thirteen tests in Capstan (`tests/library.cap`): arithmetic, absorption and scattering against the published figures, shapes, hairs, the age rule and the skin record.
- The C-free native build and the C build draw the same picture to the byte.
- The compiler refuses an age made without the constructor.

## Known limits

- **Not yet photorealistic.** The mouth, eyelids and ears need the most work, and there are no pores or wrinkles.
- **Slow and grainy.** There is no use of a graphics card yet and nothing removes noise.
- **Judged by eye:** the blood content, gloss and some pigments of each tissue; how hair lies; and how far two measurements of one spot may differ before it counts as change.
- **The nine head measurements** are round figures near the means of ANSUR II and NIOSH. They have not been checked against the tables.
- Blood is modelled at three wavelengths only. Light is not bent between tissues inside the body.
- The skin record has no storage, pictures or privacy controls. Only made-up data belongs in it.

## Next

1. The face: mouth, lids, ears, skin texture. Less noise.
2. The skeleton and the joints' limits.
3. Heart and circulation, as anatomy and as a twin, with its blood colouring the tissues.
4. The other systems, one folder each. The reproductive system waits for David's decision on how it is to be shown.
5. Skin: a body map on a plain mannequin, and a close view of one patch.

## Sources

- Haemoglobin: S. Prahl, <https://omlc.org/spectra/hemoglobin/summary.html>. Bilirubin: <https://omlc.org/classroom/ece532/class3/bilirubin.html>.
- Scattering: S. L. Jacques, *Phys. Med. Biol.* 58 (2013) R37, Table 2.
- Melanin and bloodless tissue: *J. Biomed. Opt.* 25 (2020) 085003, Table 1.
- Methods are credited at the head of each file that uses them.
