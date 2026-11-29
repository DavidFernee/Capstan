#!/usr/bin/env python3
"""Native CWE experiment: run the existing atlas with isolated per-case workspaces.

Run inside a disposable, network-disabled Linux x86-64 container as an
unprivileged user, with no credentials or sensitive mounts. This runner is
opt-in; it does not itself provide OS-level sandboxing.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import atlas

ROOT = Path(__file__).resolve().parents[2]


def invoke(argv, cwd, env, timeout):
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=timeout)
        return {"status": p.returncode,
                "stdout": p.stdout.decode("utf-8", "backslashreplace"),
                "stderr": p.stderr.decode("utf-8", "backslashreplace")}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": None, "error": str(exc), "stdout": "", "stderr": ""}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def trial(e, index, compiler, stress, timeout):
    row = {"index": index, "cwe": e["cwe"], "name": e["name"],
           "expected": e["verdict"], "diagnostic": e["expect"],
           "gc_stress": stress, "backend": "native-x64"}
    if e["code"] is None:
        return dict(row, observed="not_applicable")
    code = e["code"]
    if "int main(" not in code and "void main(" not in code:
        code += atlas.MAIN
    row["source_sha256"] = hashlib.sha256(code.encode()).hexdigest()
    with tempfile.TemporaryDirectory(prefix="capstan-cwe-") as tmp:
        d = Path(tmp)
        src, exe = d / "a.cap", d / "a"
        src.write_text(code, encoding="utf-8")
        env = {"PATH": "/usr/bin:/bin", "HOME": tmp, "LC_ALL": "C",
               "CAPSTAN_MAX_HEAP": "64M", "KEY": "k", "API_KEY": "k",
               "TOKEN": "t", "DB_KEY": "k", "DB_PASSWORD": "p"}
        if stress:
            env["CAPSTAN_GC_STRESS"] = "1"
        flags = [f for f in ("--strict", "--release") if f in e["note"]]
        c = invoke([str(compiler), "native", "-o", str(exe), "--rt",
                    str(ROOT / "lib/native/rt.cap"), *flags, str(src)],
                   d, env, timeout)
        row["compile"] = c
        row["artifact_emitted"] = exe.exists()
        v = e["verdict"]
        diag = c["stdout"] + c["stderr"]
        if c["status"] is None:
            return dict(row, observed="inconclusive")
        if v in ("reject", "absent"):
            ok = c["status"] == 1 and not exe.exists()
            if v == "reject":
                ok = ok and e["expect"] in diag
            return dict(row, observed="expected_rejection" if ok else "mismatch")
        if c["status"] != 0 or not exe.is_file():
            return dict(row, observed="mismatch")
        if v in ("gap", "logic"):
            return dict(row, observed="accepted_not_exploit_proof")
        if v == "audited":
            return dict(row, observed="audit_warning" if "AUDIT" in diag else "mismatch")
        # Execute only memory/arithmetic boundary fixtures; other cases need
        # individually reviewed side-effect and semantic oracles.
        if v != "runtime" or e["cwe"] not in {
                119, 122, 124, 125, 126, 127, 128, 129, 190, 191,
                369, 704, 786, 787, 788, 805, 806, 1335}:
            return dict(row, observed="compiled_execution_not_assessed")
        exe.chmod(0o700)
        r = invoke([str(exe)], d, env, timeout)
        row["run"] = r
        if r["status"] is None:
            return dict(row, observed="inconclusive")
        ok = r["status"] == 101 and e["expect"] in r["stderr"]
        return dict(row, observed="expected_runtime_stop" if ok else "mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--gc-stress", action="store_true")
    p.add_argument("--timeout", type=int, default=60)
    args = p.parse_args()
    compiler = args.compiler.resolve(strict=True)
    with args.output.open("w", encoding="utf-8") as out:
        out.write(json.dumps({"kind": "manifest", "compiler_sha256": digest(compiler),
                              "runtime_sha256": digest(ROOT / "lib/native/rt.cap"),
                              "atlas_sha256": digest(Path(atlas.__file__)),
                              "attempt_count": len(atlas.E)}) + "\n")
        counts = {}
        for i, e in enumerate(atlas.E):
            row = trial(e, i, compiler, args.gc_stress, args.timeout)
            out.write(json.dumps(row) + "\n")
            out.flush()
            k = row["observed"]
            counts[k] = counts.get(k, 0) + 1
    print(json.dumps(counts, sort_keys=True))
    return int(bool(counts.get("mismatch") or counts.get("inconclusive")))


if __name__ == "__main__":
    raise SystemExit(main())
