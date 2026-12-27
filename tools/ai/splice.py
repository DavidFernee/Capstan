#!/usr/bin/env python3
"""Makes a candidate from task.cap and a helper model's reply, for bin/capstan-ai.

    splice.py TASK.cap REPLY.txt > candidate.cap

Takes the first ```capstan (or ```) block of the reply, or the whole reply if it has none. A helper
usually repeats the task's last lines (the function's header) before continuing, so the candidate
is the task up to the first of its lines that the block repeats, then the block.
"""
import re
import sys


def main() -> int:
    task = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    reply = open(sys.argv[2], encoding="utf-8", errors="replace").read()
    m = re.search(r"```[a-zA-Z]*\n(.*?)```", reply, re.S)
    code = m.group(1) if m else reply
    lines = task.splitlines(keepends=True)
    cut = len(lines)
    stripped = {l.strip() for l in code.splitlines() if l.strip()}
    for i, line in enumerate(lines):
        if line.strip() and not line.strip().startswith("//") and line.strip() in stripped:
            cut = i
            break
    sys.stdout.write("".join(lines[:cut]) + code)
    return 0


if __name__ == "__main__":
    sys.exit(main())
