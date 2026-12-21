#!/usr/bin/env python3
# Throwaway (never merged): run one shard of a census of every compiler mutation site that
# tests/run.sh's compiler-mutation gate samples from, and print each mutant's outcome.
import importlib.util, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("mc", os.path.join(ROOT, "tests/mutate_compiler.py"))
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
shard, nshards = int(sys.argv[1]), int(sys.argv[2])
texts = {n: open(os.path.join(ROOT, f"compiler/{n}.cap")).read() for n in mc.NAMES}
pool, seen = [], set()
for name in ("ranges", "checker", "lexer", "parser", "codegen"):
    for site in mc.sites(texts[name]):
        k = (name, *site[:3])
        if k not in seen:
            seen.add(k); pool.append((name, site))
mine = [p for i, p in enumerate(pool) if i % nshards == shard]
print(f"census shard {shard}/{nshards}: {len(mine)} of {len(pool)} sites", flush=True)
for name, site in mine:
    print(f"  SITE {name} {mc.site_key(name, texts[name], site)} {site[3]}", flush=True)
rc = mc.campaign(texts, mine, len(mine), 0)
print(f"census shard {shard} rc {rc}")
