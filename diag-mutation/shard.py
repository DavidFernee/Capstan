#!/usr/bin/env python3
# Throwaway (never merged): replay one shard of the lexer and parser census survivors
# (diag-mutation/survivors.txt) against every oracle, and print each mutant's outcome.
import importlib.util, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("mc", os.path.join(ROOT, "tests/mutate_compiler.py"))
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
shard, nshards = int(sys.argv[1]), int(sys.argv[2])
texts, pool = mc.replay(os.path.join(ROOT, "diag-mutation/survivors.txt"))
mine = [p for i, p in enumerate(pool) if i % nshards == shard]
print(f"replay shard {shard}/{nshards}: {len(mine)} of {len(pool)} mutants", flush=True)
rc = mc.campaign(texts, mine, len(mine), 0)
print(f"replay shard {shard} rc {rc}")
