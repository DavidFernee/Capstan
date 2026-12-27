#!/usr/bin/env python3
"""Build the Capstan pack compiler twice (native backend and C reference
backend), run both, and require byte-identical packs."""
from pathlib import Path
import hashlib, subprocess, sys, time
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; REL = HERE.relative_to(ROOT)
OUT = HERE / "build"; (OUT / "light").mkdir(parents=True, exist_ok=True); (OUT / "first").mkdir(exist_ok=True)
sys.path.insert(0, str(HERE)); from sources import CREW_PACK, PACK, VICTORY_PACK
def run(*c):
    print("RUN", *c, flush=True); subprocess.run([str(x) for x in c], cwd=ROOT, check=True, timeout=300)
def made(name, files):   # one of the programs that make packs, by both back ends
    src = [f"{REL}/" + n for n in files]   # not REL / n: a file beside this folder says where it is when it is added on
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", REL / f"build/{name}-native", *src); (OUT / f"{name}-native").chmod(0o700)
    run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", REL / f"build/{name}.c", *src)
    run("cc", "-O2", "-std=gnu11", "-Iruntime", *(["-DCAP_ARENA=0"] if name in ("crew_pack", "victory-pack") else []), REL / f"build/{name}.c", "-o", REL / f"build/{name}-c")
LIGHT = "bay docks gem fleet cargo street westgate almarest hullrig port fast boxship tug ladycutler set0 set6 set7 set8 set9 run6 stones0 stones1 stones2 crew0 crew1 crew2 crew3 crew4 crew5 crew6 crew7 jacket0 jacket1 jacket2 jacket3 jacket4 jacket5 jacket6 jacket7".split()   # also in fewer triangles, for a telephone (lib/core/lighten)
FIRST = ["bay", "docks", "hullrig", "set0"] + [f"crew{i}" for i in range(8)]   # and in fewer still, to begin with while the rest comes
ALL = ("enterprize", "alma", "westgate", "bay", "standing", "mark", "dolphin", "albatross", "star0", "star1", "star2", "port0", "port1", "port2", *(f"crew{i}" for i in range(8)), "splash0", "splash1", "splash2", "docks", "gem", "fleet", "cargo", "street", "port", "hullrig", *(f"set{i}" for i in (0, 6, 7, 8, 9)), *(f"part{i}" for i in range(16)), "run6", "almarest", "tiller", "fender", "board", "strand", "eye", "fast", "boxship", "tug", "cup0", "cup1", "mini0", "mini1", *(f"spray{i}" for i in range(12)), "stones0", "stones1", "stones2", "ladycutler", "harness0", "harness1", "harness2", "harness3", *(f"jacket{i}" for i in range(8)), "heaving", "coil", "fist", "eyesplice", "slackline", "slackheaving", "concertina", "reef0", "reef1", "reef2", "lid", "slackfall", "hung", "allhung", "hanging", "fall", "laidby", *(f"guest{i}" for i in range(14)), *(f"skirt{i}" for i in (1, 2, 4, 6, 8, 10, 11, 12, 13)))
# HMS Victory, whole and in the pieces capstan/victory_stage.cap draws; and Docklands without Bolte Bridge, which she could not pass.
ALL += ("docksopen", "streetopen"); HERS = ("victory", "vicship", "vicupper", "vichoused", "vicjibs", "vicdriver", "vicbrailed", "vicguns", "vicsmoke", "vicspouts", "vicopen", "vicquarter", "slaps0", "slaps1", *(f"vicrun{b}" for b in range(6)), *(f"viclid{b}{w}{i}" for b in range(6) for w in ("up", "down") for i in range(66)), *(f"{n}{i}" for n in ("vicyard", "vicsail", "vicbat") for i in range(12)), "redship", "redsails", "redflag", "redlow", *(f"{n}{i}" for n in ("mastup", "stump", "mastoff") for i in range(3)), *(f"loose{i}" for i in range(6)), *(f"surge{i}" for i in range(5)), *(f"redhull{i}" for i in range(22)), *(f"redslow{i}" for i in range(192)), "redspray0", "redspray1", *(f"sticks{i}" for i in range(4)), "flotsam", "redfore", "redaft", "redmast0", "redmast1", "redblast", "redfire", *(f"beams{i}" for i in range(4)), "longboat", "oarwash", *(f"rowers{i}" for i in range(60)), *(f"swim{i}" for i in range(40)))
ALL += HERS   # from a program of their own (sources.py)
PEOPLE = [n for n in ALL if n.startswith(("crew", "harness", "jacket", "guest", "skirt"))]   # from the tables that tools/crew_down.sh writes, where there are any
MADE_BY = {**{n: "victory-pack" for n in HERS}, **{n: "crew_pack" for n in PEOPLE}}
for name, files, packs in (("pack", PACK, [n for n in ALL if n not in MADE_BY]), ("crew_pack", CREW_PACK, PEOPLE), ("victory-pack", VICTORY_PACK, HERS)):
    if not sys.argv[1:] or set(sys.argv[1:]) & set(packs): made(name, files)
for scene, light in [(n, w) for n in ALL for w in ("", *(["light"] if n in LIGHT else []), *(["first"] if n in FIRST else []))]:
    if sys.argv[1:] and scene not in sys.argv[1:]: continue   # name some to build only those
    got = []
    for kind in ("native", "c"):
        t = time.monotonic(); got.append(subprocess.run([OUT / f"{MADE_BY.get(scene, 'pack')}-{kind}", scene, *([light] if light else [])], check=True, capture_output=True, timeout=400, cwd=HERE).stdout)
        print(f"{scene} {kind}: {len(got[-1])} bytes in {time.monotonic()-t:.2f}s")
    if got[0] != got[1]: sys.exit(f"FAIL: {scene} native and C packs differ")
    if len(got[0]) > 40 << 20: sys.exit(f"FAIL: {scene} is {len(got[0])/2**20:.1f} MiB; the host takes 40 at most (K7_MAX_PACK)")
    file = (light + "/" if light else "") + scene; (OUT / f"{file}.k7").write_bytes(got[0])
    h = [int.from_bytes(got[0][i*4:i*4+4], "little") for i in range(10)]
    print(f"PASS: {file} byte-identical; {h[3]} meshes, {h[6]//3} triangles, {h[8]} soup vertices -> {h[5]} indexed ({h[8]/h[5]:.2f}x fewer), {h[9]} degenerate dropped, sha256 {hashlib.sha256(got[0]).hexdigest()[:16]}")
if not sys.argv[1:] or "redcloth" in sys.argv[1:]: run("sh", REL / "tests/topsails.sh")   # Redoutable's topsails, every frame of her last minute, from one run
