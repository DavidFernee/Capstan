"""Which Capstan files make up each program. One list, used by every build script."""
import sys
LIB = ["core/mesh", "core/noise", "core/letters", "ships/hull", "ships/planking", "ships/rigging", "ships/fittings", "sails/sails", "buildings/blocks", "buildings/waterfront", "plants/trees", "wildlife/wildlife", "people/figure", "people/motion", "physics/rope", "physics/ship", "physics/berthing"]
PACK = [f"lib/{n}.cap" for n in LIB if n != "physics/berthing"] + [f"capstan/{n}.cap" for n in ("ships", "scenes", "coast", "channel", "bay", "docks", "castlemaine", "gem", "pack")]
# The game and the voyage need the form of a hull and of a person, not their drawing.
GAME = [f"lib/{n}.cap" for n in LIB if n not in ("core/letters", "ships/planking", "people/figure")] + [f"capstan/{n}.cap" for n in ("coast", "channel", "bay", "ships", "windward", "voyage", "stage", "trace")]
if __name__ == "__main__": print(" ".join("research/keel-k7/" + f for f in {"pack": PACK, "game": GAME}[sys.argv[1]]))
