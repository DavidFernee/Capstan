"""Which Capstan files make up each program. The medical library uses nothing from the game, and the game nothing from its folder."""
import sys
LIB = [f"lib/{n}.cap" for n in ("core/fixed", "tissue/optics", "tissue/kinds", "form/solid", "form/scan", "form/strand", "form/atlas", "light/trace", "human/adult", "human/plan", "human/expression", "human/head", "human/hair", "human/likeness", "skeleton/bones", "skeleton/joints", "clinic/reach", "skeleton/stature", "skeleton/arm", "skeleton/pose", "skeleton/jaw",
    "motion/weight", "motion/ballet", "motion/form", "motion/dance", "motion/walk", "motion/travel", "motion/balance", "motion/jump", "motion/glide", "motion/kneel", "motion/placed", "motion/swan", "motion/record", "motion/pull", "motion/drive", "skin/record", "skin/body_map", "skin/patch", "twin/evidence", "twin/circulation", "twin/breathing", "twin/kidneys", "twin/sugar", "twin/warmth", "twin/body", "heart/heart", "organs/chest", "organs/belly", "organs/nerves", "organs/muscles", "organs/senses", "organs/lymph", "person")]
PORTRAIT = LIB + ["programs/stage.cap", "programs/nobody.cap", "programs/portrait.cap"]
ANATOMY = LIB + ["programs/figures.cap", "programs/anatomy.cap"]
FIT = LIB + ["programs/fit.cap"]
SKIN = LIB + ["programs/skin.cap"]
TESTS = LIB + ["tests/library.cap"]
if __name__ == "__main__": print(" ".join("research/keel-medical/" + f for f in {"portrait": PORTRAIT, "tests": TESTS, "fit": FIT, "anatomy": ANATOMY, "skin": SKIN}[sys.argv[1]]))
