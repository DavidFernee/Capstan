"""Which Capstan files make up each program. The medical library uses nothing from the game, and the game nothing from its folder."""
import sys
LIB = [f"lib/{n}.cap" for n in ("core/fixed", "tissue/optics", "tissue/kinds", "form/solid", "form/scan", "form/strand", "light/trace", "human/adult", "human/head", "human/hair", "human/likeness", "skin/record", "twin/evidence", "twin/circulation")]
PORTRAIT = LIB + ["programs/stage.cap", "programs/nobody.cap", "programs/portrait.cap"]
FIT = LIB + ["programs/fit.cap"]
TESTS = LIB + ["tests/library.cap"]
if __name__ == "__main__": print(" ".join("research/keel-medical/" + f for f in {"portrait": PORTRAIT, "tests": TESTS, "fit": FIT}[sys.argv[1]]))
