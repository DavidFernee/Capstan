"""Which Capstan files make up each program. One list, used by every build script."""
import sys
LIB = ["materials/materials", "core/mesh", "core/lighten", "core/noise", "core/letters", "ships/hull", "ships/planking", "ships/rigging", "ships/fittings", "ships/bell", "ships/first_rate", "ships/first_rate_ends", "ships/breach", "sails/sails", "buildings/blocks", "buildings/waterfront", "buildings/street", "buildings/towers", "buildings/works", "buildings/heritage", "land/stones", "plants/trees", "motion/skeleton", "wildlife/moving", "wildlife/wildlife", "water/spray", "people/build", "people/names", "people/person", "people/face", "people/hair", "people/anatomy", "people/figure", "people/bare", "people/covered", "people/skin", "people/motion", "people/expression", "people/feeling", "people/guests", "people/dance", "people/evening", "people/measured", "people/someone", "physics/rope", "physics/ship", "physics/berthing", "physics/oak", "physics/founder", "physics/rowing", "physics/splinters", "physics/planks", "physics/magazine"]
PACK = [f"lib/{n}.cap" for n in LIB if n != "physics/berthing"] + [f"capstan/{n}.cap" for n in ("ships", "foremast", "scenes", "coast", "williamstown_data", "channel", "bay", "docks", "boxship", "ladycutler", "castlemaine", "williamstown", "gem", "victory_form", "broadside", "redoutable_form", "engagement", "redoutable", "boats", "victory", "models", "pack")]
# The game and the voyage need the form of a hull and of a person, not their drawing.
GAME = [f"lib/{n}.cap" for n in LIB if n not in ("ships/breach", "physics/oak", "physics/founder", "physics/rowing", "physics/splinters", "physics/planks", "physics/magazine", "core/letters", "buildings/works", "buildings/heritage", "ships/bell", "ships/first_rate", "ships/first_rate_ends", "ships/planking", "people/names", "people/person", "people/face", "people/hair", "people/anatomy", "people/figure", "people/bare", "people/covered", "people/evening", "people/measured", "people/someone")] + [f"capstan/{n}.cap" for n in ("coast", "williamstown_data", "channel", "bay", "ships", "foremast", "windward", "traffic", "party", "aloft", "voyage", "hoist", "stage", "trace")]
PEOPLE = [f"lib/{n}.cap" for n in ("materials/materials", "core/mesh", "core/noise", "core/letters", "motion/skeleton", "people/build", "people/names", "people/person", "people/face", "people/hair", "people/anatomy", "people/figure", "people/bare", "people/covered", "people/skin", "people/motion", "people/expression", "people/feeling", "people/guests", "people/dance", "people/evening", "people/measured", "people/someone")]
STAND = PEOPLE + ["capstan/stand.cap"]
PARTY = PEOPLE + ["capstan/party_test.cap"]
FEELING = GAME[:-1] + ["capstan/feeling_test.cap"]
ALOFT = GAME[:-1] + ["capstan/aloft_test.cap"]
ANATOMY = PEOPLE + ["capstan/anatomy_test.cap"]
# HMS Victory: her passage on Enterprize's track, her broadside, and the film of both.
VICTORY = GAME[:-1] + ["lib/ships/first_rate.cap", "lib/physics/oak.cap", "lib/physics/founder.cap", "lib/ships/breach.cap", "lib/physics/rowing.cap", "lib/physics/splinters.cap", "lib/physics/planks.cap", "lib/physics/magazine.cap"] + [f"capstan/{n}.cap" for n in ("victory_form", "broadside", "redoutable_form", "engagement", "passage", "victory_stage", "victory_film")]
FOUNDER = VICTORY[:-3] + ["capstan/founder_trace.cap"]
SHATTERED = VICTORY[:-3] + ["capstan/shattered_trace.cap"]
VICTORY_SOUND = VICTORY + ["lib/sound/synth.cap", "lib/sound/cannon.cap", "capstan/victory_sound.cap"]
FILM = GAME[:-1] + ["capstan/film.cap"]
# One frame of the voyage drawn from Capstan alone, through the graphics driver. A trial: see GPU-CAPABILITY.md.
GPU = [f for f in PACK if f != "capstan/pack.cap"] + [f for f in GAME if f not in PACK and f != "capstan/trace.cap"] + ["lib/gpu/words.cap", "lib/gpu/device.cap", "lib/gpu/shade.cap", "lib/materials/paint.cap", "lib/materials/paint_land.cap", "lib/gpu/air_and_sea.cap", "capstan/gpu_frame.cap", "capstan/gpu_voyage.cap"]
GPU_TEST = GPU[:-1] + ["capstan/gpu_test.cap"]
MATERIALS = ["lib/materials/materials.cap", "capstan/materials_out.cap"]
SOUND = GAME[:-1] + ["lib/sound/synth.cap", "capstan/film.cap", "capstan/soundtrack.cap"]
if __name__ == "__main__": print(" ".join("research/keel-k7/" + f for f in {"pack": PACK, "game": GAME, "film": FILM + ["capstan/trace.cap"], "sound": SOUND, "victory": VICTORY + ["capstan/victory_trace.cap"], "victory_sound": VICTORY_SOUND, "founder": FOUNDER, "shattered": SHATTERED, "materials": MATERIALS, "stand": STAND, "party": PARTY, "anatomy": ANATOMY, "feeling": FEELING, "aloft": ALOFT}[sys.argv[1]]))
