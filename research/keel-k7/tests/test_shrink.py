"""Packs set out for sending (tools/shrink.py) come back whole in C, and damaged ones do no harm (address and undefined-behaviour checks on)."""
from pathlib import Path
import os, subprocess, sys, tempfile
H = Path(__file__).resolve().parents[1]
packs = [H / "build" / f"{n}.k7" for n in ("crew0", "westgate", "gem", "part1", "strand", "stones0", "skirt1", "dolphin")]
with tempfile.TemporaryDirectory() as d:
    d = Path(d); exe = d / "unshrink"
    subprocess.run(["cc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-fno-sanitize-recover", "-o", exe, H / "tests/unshrink.c"], check=True)
    for p in packs:
        (d / p.name).write_bytes(p.read_bytes()); (d / f"{p.name}.z").write_bytes(subprocess.run([sys.executable, H / "tools/shrink.py", p], check=True, capture_output=True).stdout)
    r = subprocess.run([exe, *(d / p.name for p in packs)], capture_output=True, text=True)
    if r.returncode or r.stdout.strip() != "ok": sys.exit(f"FAIL: {r.stdout}{r.stderr[:2000]}")
print(f"PASS: {len(packs)} packs whole to the byte; {60 * len(packs)} damaged ones kept inside their bounds\nALL PASS")
