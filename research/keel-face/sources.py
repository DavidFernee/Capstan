"""Which Capstan files make up each program, from the repository root. Keel's medical library is used as it stands."""
MEDICAL = [f"research/keel-medical/lib/{n}.cap" for n in ("core/fixed", "tissue/optics", "tissue/kinds", "form/solid", "human/adult")]
here = lambda *n: [f"research/keel-face/{x}.cap" for x in n]
LIB = MEDICAL + here("lib/clay", "lib/tress", "lib/bricks", "lib/ear", "lib/looks", "lib/lips", "lib/muscle", "lib/face", "lib/mouth", "lib/view", "lib/folk", "lib/measure")
PROGRAMS = {
    "look": LIB + here("programs/people", "programs/look"),
    "portrait": LIB + here("lib/skin", "lib/light", "lib/film", "lib/locks", "lib/hairs", "lib/sitting", "programs/people", "programs/portrait"),
    "list": LIB + here("programs/list"),
    "survey": LIB + here("programs/people", "programs/survey"),
    "tests": LIB + here("lib/skin", "lib/locks", "lib/hairs", "programs/people", "tests/library"),
}
