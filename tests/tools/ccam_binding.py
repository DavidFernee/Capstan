#!/usr/bin/env python3
"""Tests the binding record of the native backend's direct profile (tools/ccam_binding.py,
verification/ccam_binding.cap, docs/architecture/CCAM-BINDING.md).

    ccam_binding.py ROOT CAPSTAN-TEST

A program of three files is compiled with different sources, options and budgets. The same inputs must
give the same record and image, also from another directory; any other input must give another
record. A record or a file changed afterwards must be refused, by name of what differs. The CCAM
document in the record is read by the checked decoder (verification/ccam_decode.cap) and must give the
result the image gives.
"""
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FILES = {
    "main.cap": 'import "lib/half.cap";\nimport "lib/limit.cap";\n\n'
                "void nothing() {}\n\n"
                "int main() {\n    int n = 0;\n    nothing();\n    while (below(n)) { n += half(7) - 1; }\n    return n % 1000 * 2;\n}\n",
    "lib/half.cap": "export int half(int n) { return n / 2; }\n",
    "lib/limit.cap": 'import "half.cap";\n\nexport bool below(int n) { return !(half(n) == 21) && n < 1000; }\n',
}
VALUE = 84
failures = []


def check(ok, what, detail=""):
    if not ok:
        failures.append("%s %s" % (what, detail))


def main(root, capstan):
    tool_path = os.path.join(root, "tools", "ccam_binding.py")
    spec = importlib.util.spec_from_file_location("ccam_binding", tool_path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)

    # The framing rule, written out once by hand.
    text = (b"\0\0\0\0\0\0\0\x15capstan-binding/0.1.0" b"\0\0\0\0\0\0\0\x04kind" b"\0\0\0\0\0\0\0\x02"
            b"\0\0\0\0\0\0\0\x02ab" b"\0\0\0\0\0\0\0\x00")
    check(tool.digest("kind", ["ab", ""]) == hashlib.sha256(text).hexdigest(), "the framing rule")
    others = [("kind", ["a", "b"]), ("kind", ["", "ab"]), ("kind", ["ab"]), ("kin", ["dab", ""]), ("kind", ["ab", "", ""])]
    check(len({tool.digest(k, f) for k, f in others + [("kind", ["ab", ""])]}) == 6, "two framings with one digest")

    with tempfile.TemporaryDirectory(prefix="capstan-binding-") as work:
        work = Path(work)

        def workspace(name, **changed):
            for path, source in {**FILES, **changed.get("files", {})}.items():
                (work / name / path).parent.mkdir(parents=True, exist_ok=True)
                (work / name / path).write_text(source)
            return work / name

        def build(name, extra=(), **changed):
            at = workspace(name, **changed)
            r = subprocess.run([capstan, "native", "--direct", "--root", str(at), *extra, "--binding", str(work / (name + ".json")),
                                "-o", str(work / (name + ".elf")), "main.cap"], capture_output=True, text=True, timeout=600)
            if r.returncode:
                sys.exit("FAIL %s did not build: %s%s" % (name, r.stdout, r.stderr))
            return (work / (name + ".json")).read_bytes(), (work / (name + ".elf")).read_bytes()

        def tool_run(what, record, at, image, compiler=None):
            command = [sys.executable, "-I", "-S", tool_path, what, str(record), "--root", str(at)]
            return subprocess.run(command + (["--compiler", str(compiler)] if compiler else []) + [str(image)],
                                  capture_output=True, text=True, timeout=120)

        refusals = []

        def refused(what, reason, r):
            refusals.append(what)
            check(r.returncode == 1 and reason in r.stderr, what, "gave %d: %s" % (r.returncode, r.stderr.strip()))

        same = ["--direct-record"]
        other_text = {"files": {"lib/half.cap": FILES["lib/half.cap"].replace("n / 2;", "n / 2 ;")}}
        jobs = {
            "base": (same, {}), "again": (same, {}), "text": (same, other_text), "strict": (same + ["--strict"], {}),
            "steps": (same + ["--direct-steps", "999999"], {}), "plain": ([], {}),
            "edge": (same, {"files": {"lib/half.cap": 'import "limit.cap";\n' + FILES["lib/half.cap"]}}),
        }
        with ThreadPoolExecutor(4) as pool:
            started = {name: pool.submit(build, name, extra, **changed) for name, (extra, changed) in jobs.items()}
            decoder = pool.submit(build_decoder, root, work)
            built = {name: job.result() for name, job in started.items()}
            decoder = decoder.result()

        record_text, image = built["base"]
        record = json.loads(record_text)
        check(built["again"] == built["base"], "the same inputs in another directory gave another record or image")
        differ = {
            "text": {"sources", "sources_sha256"}, "strict": {"options", "options_sha256"},
            "steps": {"budget", "budget_sha256"}, "plain": {"budget", "budget_sha256"},
            "edge": {"sources", "sources_sha256", "imports", "imports_sha256"},
        }
        for name, parts in differ.items():
            now = json.loads(built[name][0])
            if name not in ("steps", "plain"):
                parts = parts | {"checked_program_sha256"}
            else:
                parts = parts | {"emitted", "published"}
            got = {k for k in record if now[k] != record[k]}
            check(got == parts | {"binding_sha256"}, "build %r changed" % name, sorted(got))
        check([s["path"] for s in record["sources"]] == ["main.cap", "lib/half.cap", "lib/limit.cap"], "the sources")
        check(record["imports"] == {"roots": ["main.cap"], "declared": [[0, "lib/half.cap"], [0, "lib/limit.cap"], [2, "lib/half.cap"]]},
              "the import manifest", record["imports"])

        # The finished record still describes the files; anything changed since is refused.
        base, elf = work / "base.json", work / "base.elf"
        compiler = Path(root) / "build" / "capstanc.bin"
        ok = tool_run("verify", base, work / "base", elf, compiler)
        check(ok.returncode == 0, "the finished record is refused:", ok.stderr)
        refused("a changed source", "source lib/half.cap is not the file that was compiled", tool_run("verify", base, work / "text", elf))
        gone = workspace("gone")
        (gone / "lib" / "half.cap").unlink()
        refused("a missing source", "source lib/half.cap cannot be read", tool_run("verify", base, gone, elf))
        (gone / "lib" / "half.cap").symlink_to(work / "base" / "lib" / "half.cap")
        refused("a source that became a link", "source lib/half.cap cannot be read", tool_run("verify", base, gone, elf))
        refused("another compiler", "the compiler is not the one", tool_run("verify", base, work / "base", elf, elf))
        refused("another program's image", "the image is not the one", tool_run("verify", base, work / "base", work / "steps.elf"))
        refused("a finished record published again", "fields are not the ones", tool_run("publish", base, work / "base", elf, compiler))

        launcher = os.path.join(root, "bin", "capstan-record")

        def launch(binding, elf_file):
            return subprocess.run([launcher, "--binding", str(binding), str(elf_file)], capture_output=True, text=True, timeout=60)

        def altered(change, redo=(), inside=True):
            """The record with one change, and the digests in `redo` computed again to hide it."""
            new = copy.deepcopy(record)
            change(new)
            for part in redo:
                part(new)
            path = work / "altered.json"
            path.write_text(tool.canonical(new) + "\n")
            # The launcher reads the same record without the sources: what is wrong inside it, it must see too.
            launched = launch(path, elf)
            if inside:
                check(launched.returncode == 2 and not launched.stdout, "launching with an altered record", launched.stdout)
            return tool_run("verify", path, work / "base", elf)

        def redo_checked(r):
            r["checked_program_sha256"] = tool.digest("checked-program", [r[k] for k in (
                "sources_sha256", "imports_sha256", "options_sha256", "checker_sha256", "profile_sha256")])

        def redo_whole(r):
            r["binding_sha256"] = tool.whole(r)

        def redo_program(r):
            r["ccam_sha256"] = tool.digest("ccam-program", [tool.canonical(r["ccam"])])

        def put(value, *path):
            def change(r):
                for key in path[:-1]:
                    r = r[key]
                r[path[-1]] = value
            return change

        zero = "0" * 64
        def redo_part(key, kind, fields):
            def redo(r):
                r[key] = tool.digest(kind, fields(r))
            return redo

        redo_sources = redo_part("sources_sha256", "sources", lambda r: [s["sha256"] for s in r["sources"]])
        redo_checker = redo_part("checker_sha256", "checker", lambda r: [r["checker"]])
        redo_profile = redo_part("profile_sha256", "profile", lambda r: list(r["profile"].values()))
        outer = (redo_checked, redo_whole)

        # A part changed, with none or some of the digests over it computed again.
        for what, reason, change, redo in [
            ("a source's digest", "the sources' digest", put(zero, "sources", 0, "sha256"), ()),
            ("the sources' digest", "the sources' digest", put(zero, "sources_sha256"), outer),
            ("a source left out", "does not name exactly",
             lambda r: (r["sources"].pop(), r["imports"]["declared"].pop()), (redo_sources, *outer)),
            ("an import left out", "the import manifest's digest", lambda r: r["imports"]["declared"].pop(), ()),
            ("an import from no file", "the import manifest is malformed", put(3, "imports", "declared", 0, 0), ()),
            ("an option", "the options' digest", put(True, "options", "strict"), ()),
            ("an option of another type", "the options are malformed", put(1, "options", "strict"), ()),
            ("the checker's list", "the checker's digest", lambda r: put(r["checker"][65:], "checker")(r), ()),
            ("the checker's list out of order", "the checker's identity is malformed",
             lambda r: put(r["checker"][65:] + "," + r["checker"][:64], "checker")(r), ()),
            ("the checker's digest", "the checker's digest", put(zero, "checker_sha256"), outer),
            ("another layout", "the profile's digest", put("P", "profile", "layout"), ()),
            ("a profile of another type", "the profile is malformed", put(1, "profile", "layout"), ()),
            ("the profile's digest", "the profile's digest", put(zero, "profile_sha256"), outer),
            ("the checked program's digest", "the checked program's digest", put(zero, "checked_program_sha256"), (redo_whole,)),
            ("a digest that is no text", "a digest is malformed", put(None, "checked_program_sha256"), ()),
            ("the CCAM program", "the CCAM program's digest", put("bool", "ccam", "functions", 0, "return_type"), (redo_whole,)),
            ("the CCAM program and its digest", "the binding's digest", put("bool", "ccam", "functions", 0, "return_type"), (redo_program,)),
            ("the budget", "the budget's digest", put(9_999_999, "budget", "max_steps"), ()),
            ("the budget, with the whole digest", "the budget's digest", put(9_999_999, "budget", "max_steps"), (redo_whole,)),
            ("a budget over the ceiling", "the budget is malformed", put(10_000_001, "budget", "max_steps"), ()),
            ("another call depth", "the budget is malformed", put(17, "budget", "max_call_depth"), ()),
            ("a true/false budget", "the budget is malformed", put(True, "budget", "max_steps"), ()),
            ("a budget in letters", "the budget is malformed", put("x", "budget", "max_steps"), ()),
            ("the emitter's image", "the binding's digest", put(zero, "emitted", "sha256"), ()),
            ("the published image", "the binding's digest", put(zero, "published", "sha256"), ()),
            ("the compiler's binary", "the binding's digest", put(zero, "compiler_binary_sha256"), ()),
            ("another version", "version is not known", put("capstan-binding/0.2.0", "schema"), ()),
            ("an extra field", "fields are not the ones", put(1, "extra"), ()),
            ("a missing field", "fields are not the ones", lambda r: r.pop("budget"), ()),
        ]:
            refused(what, reason, altered(change, redo))
        # A record that agrees with itself, against the files and the image it names.
        for what, reason, change, redo in [
            ("another source", "main.cap is not the file", put(zero, "sources", 0, "sha256"), (redo_sources, *outer)),
            ("an unknown checker file", "not in this repository",
             lambda r: put(",".join(sorted(r["checker"].split(",") + [zero])), "checker")(r), (redo_checker, *outer)),
            ("a checker without one of its files", "was not built from this repository's compiler/checker.cap",
             lambda r: put(",".join(p for p in r["checker"].split(",") if p != hashlib.sha256(
                 (Path(root) / "compiler" / "checker.cap").read_bytes()).hexdigest()), "checker")(r), (redo_checker, *outer)),
            ("another layout throughout", "the profile is not", put("P", "profile", "layout"), (redo_profile, *outer)),
            ("a conforming address form", "the profile is not", put("relative", "profile", "address"), (redo_profile, *outer)),
            ("another contract text", "the profile is not", put(zero, "profile", "contract_file_sha256"), (redo_profile, *outer)),
            ("another emitter's image", "does not hold the emitter's image", put(zero, "emitted", "sha256"), (redo_whole,)),
            ("the emitter's image's size", "does not hold the emitter's image",
             lambda r: put(r["emitted"]["size"] - 1, "emitted", "size")(r), (redo_whole,)),
            ("another published image", "the image is not the one", put(zero, "published", "sha256"), (redo_whole,)),
        ]:
            refused(what, reason, altered(change, redo, inside=False))
        for what, text in [("a key twice", record_text.replace(b'{"schema"', b'{"schema":"x","schema"', 1)),
                           ("a space", record_text.replace(b":", b": ", 1)), ("no newline", record_text[:-1]),
                           ("not JSON", b"{\n"), ("nesting", b"[" * 200000)]:
            (work / "altered.json").write_bytes(text)
            refused(what, "one spelling" if what in ("a key twice", "a space", "no newline") else "not JSON",
                    tool_run("verify", work / "altered.json", work / "base", elf))
        for at in (0, 176, record["emitted"]["size"] + 40, len(image) - 1):
            (work / "bad.elf").write_bytes(image[:at] + bytes([image[at] ^ 1]) + image[at + 1:])
            refused("the image's byte %d" % at, "the image is not the one", tool_run("verify", base, work / "base", work / "bad.elf"))

        # A record forged throughout agrees with itself; compiling again shows it.
        forged = json.loads(record_text)
        forged["budget"]["max_steps"] = 999999
        forged["budget_sha256"] = tool.digest("budget", ["999999", "16", "true"])
        redo_whole(forged)
        check((tool.canonical(forged) + "\n").encode() not in [b[0] for b in built.values()], "a forged record equals a compiled one")

        # The publishing step: the driver's part of the record and the emitter's image give the same again.
        first = {k: record[k] for k in tool.DRIVER_KEYS}
        size = record["emitted"]["size"]
        raw = bytearray(image[:size])
        struct.pack_into("<Q", raw, 24, 0x4000B0)
        struct.pack_into("<QQ", raw, 96, size, size)

        def publish(at, data=raw):
            (work / "part.json").write_text(tool.canonical(first) + "\n")
            (work / "part.elf").write_bytes(data)
            r = tool_run("publish", work / "part.json", at, work / "part.elf", compiler)
            return r, (work / "part.json").read_bytes(), (work / "part.elf").read_bytes()

        r, new_record, new_image = publish(work / "base")
        check((r.returncode, new_record, new_image) == (0, record_text, image), "publishing the same parts again", r.stderr)
        r, _, left = publish(work / "text")
        refused("publishing after a source changed", "is not the file that was compiled", r)
        check(left == raw, "a refused image was changed")
        r, _, left = publish(work / "base", raw[:-1] + bytes([raw[-1] ^ 1]))
        refused("publishing another image", "not the one the emitter returned", r)

        # The record launcher takes the function table and the budget from the record.
        r = launch(base, elf)
        answer = json.loads(r.stdout or "{}")
        check(r.returncode == 0 and answer.get("result") == "return" and answer.get("value") == VALUE
              and answer.get("binding_sha256") == record["binding_sha256"], "the launched image", r.stdout + r.stderr)
        for what, binding, elf_file, reason in [
                ("another image", base, work / "steps.elf", "the image is not the one"),
                ("an image that reports no record", work / "plain.json", work / "plain.elf", "reports no record"),
                ("a malformed record", work / "altered.json", elf, "the binding record is refused")]:
            r = launch(binding, elf_file)
            check(r.returncode == 2 and not r.stdout and reason in r.stderr, "launching " + what, r.stdout + r.stderr)

        # The document in the record is the program: the decoder accepts it, and it runs to the same answer.
        document = tool.canonical(record["ccam"])
        header = [1, 0, record["budget"]["max_steps"]] + [-1] * 14
        r = subprocess.run([decoder], input="".join("%d\n" % n for n in header) + document + "\n",
                           capture_output=True, text=True, timeout=60)
        check(r.returncode == 0 and " halt %d steps %s\n" % (VALUE, answer.get("steps")) in r.stdout,
              "the decoder on the record's CCAM document", r.stdout[-300:] + r.stderr)

    if failures:
        sys.exit("\n".join("FAIL " + f for f in failures))
    print("binding records: %d builds, %d changed records, files or images refused, the decoder and the launcher agree"
          % (len(jobs), len(refusals)))


def build_decoder(root, work):
    exe = work / "decoder"
    subprocess.run([os.path.join(root, "bin", "capstan"), "build", os.path.join(root, "verification", "ccam_decode_driver.cap"),
                    "--release", "-o", str(exe)], check=True, stdout=subprocess.DEVNULL, timeout=600)
    return str(exe)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*(os.path.abspath(a) for a in sys.argv[1:]))
