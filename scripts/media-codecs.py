#!/usr/bin/env python3
"""Which codecs a build of Halyard holds, from docs/media/CODEC-COMPLIANCE.json.

    media-codecs.py check                      is the record whole, and true of the files in lib/halyard?
    media-codecs.py files [--without ID]...    the files of a build for film, in order, with those codecs left out
    media-codecs.py files --release            the same, and leaves out every codec that nobody qualified has cleared
    media-codecs.py stage DIR [--without ID]...  puts all of lib/halyard in DIR, new or empty, for such a build
    media-codecs.py notices [--without ID]...  the notices that go with such a build

A codec that is left out has another file in its place (lib/halyard/left_out), with the same functions, that answers
"left_out" to whatever it is handed. So nothing that calls Halyard changes. A record is never a legal opinion.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = "docs/media/CODEC-COMPLIANCE.json"
HOME = "lib/halyard/"
TOP = {"schema_version", "record_version", "status", "shared_before", "shared_after", "codecs"}
FIELDS = {"id", "codec", "specification", "implementation_version", "door", "files", "conformance", "patent_licences",
          "notices", "distribution_restrictions", "legal_review", "patent_review", "licence_review", "reviewed_by"}
CONFORMANCE = {"not-assessed", "partial", "conforms"}
REVIEW = {"not-reviewed", "reviewed-clear", "restricted", "unknown"}
SEMVER = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")


def pairs(found):
    out = {}
    for key, value in found:
        if key in out:
            raise ValueError(f"the key {key!r} is there twice")
        out[key] = value
    return out


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)


def words(value):
    return isinstance(value, str) and value.strip() != ""


def listed(value):
    return isinstance(value, list) and all(words(v) for v in value) and len(set(value)) == len(value)


def exports(text):
    """What a file offers: its exported functions, structs and constants, with their types."""
    return set(" ".join(m.split()) for m in re.findall(r"^export ([^{;=]*?)\s*(?:[{;=]|$)", text, re.M))


def door_names(text):
    """The same without the names of the parameters, which may differ."""
    out = set()
    for line in exports(text):
        out.add(re.sub(r"(\w[\w<>]*) \w+(?=[,)])", r"\1", line))
    return out


def errors_of(record, root=ROOT):
    if not isinstance(record, dict):
        return ["the record is not an object"]
    bad = [f"unknown or missing: {k}" for k in sorted(set(record) ^ TOP)]
    if bad:
        return bad
    if record["schema_version"] != "1.0.0":
        bad.append("schema_version must be 1.0.0")
    if not words(record["record_version"]) or not SEMVER.fullmatch(record["record_version"]):
        bad.append("record_version must be numbers, major.minor.patch")
    if not words(record["status"]):
        bad.append("status must say what the record is")
    codecs = record["codecs"]
    if not isinstance(codecs, list) or not all(isinstance(c, dict) for c in codecs):
        return bad + ["codecs must be a list of objects"]
    seen, named = set(), []
    for part in ("shared_before", "shared_after"):
        if not listed(record[part]):
            return bad + [f"{part} must be a list of files"]
        named += record[part]
    for c in codecs:
        name = c.get("id")
        wrong = [f"{name}: unknown or missing: {k}" for k in sorted(set(c) ^ FIELDS)]
        if wrong:
            bad += wrong
            continue
        if not words(name) or not re.fullmatch(r"[a-z0-9]+", name) or name in seen:
            bad.append(f"{name}: the id must be small letters and numbers, and be there once")
        seen.add(name)
        spec = c["specification"]
        if not isinstance(spec, dict) or set(spec) != {"title", "version", "address"} or not all(map(words, spec.values())):
            bad.append(f"{name}: specification needs a title, a version and an address")
        if not words(c["codec"]) or not words(c["implementation_version"]) or not SEMVER.fullmatch(c["implementation_version"]):
            bad.append(f"{name}: codec needs words, and implementation_version numbers")
        con = c["conformance"]
        if (not isinstance(con, dict) or set(con) != {"status", "official_suite", "left_out", "evidence"} or con["status"] not in CONFORMANCE
                or not words(con["official_suite"]) or not listed(con["left_out"]) or not words(con["evidence"])):
            bad.append(f"{name}: conformance needs status, official_suite, left_out and evidence")
        elif con["status"] == "conforms" and (con["left_out"] or con["official_suite"] != "passed"):
            bad.append(f"{name}: cannot conform with parts left out, or without the official suite passed")
        lic = c["patent_licences"]
        if not isinstance(lic, list) or not lic or not all(
                isinstance(x, dict) and set(x) == {"name", "address", "conditions", "applies"} and words(x["name"]) and words(x["address"])
                and listed(x["conditions"]) and x["applies"] in ("not-reviewed", "yes", "no") for x in lic):
            bad.append(f"{name}: each patent licence needs name, address, conditions and applies")
        for k in ("notices", "distribution_restrictions", "files"):
            if not listed(c[k]):
                bad.append(f"{name}: {k} must be a list of words")
        for k in ("legal_review", "patent_review", "licence_review"):
            if not isinstance(c[k], str) or c[k] not in REVIEW:
                bad.append(f"{name}: {k} has an unknown value")
        by = c["reviewed_by"]
        if by is not None and not words(by):
            bad.append(f"{name}: reviewed_by must be words or null")
        cleared = [k for k in ("legal_review", "patent_review", "licence_review") if c[k] == "reviewed-clear"]
        if cleared and not words(by):
            bad.append(f"{name}: {cleared[0]} says reviewed-clear, and nobody is named in reviewed_by")
        if c["legal_review"] == "reviewed-clear" and len(cleared) != 3:
            bad.append(f"{name}: legal_review cannot be reviewed-clear before the other two are")
        if listed(c["files"]):
            named += c["files"]
            if c["door"] not in c["files"]:
                bad.append(f"{name}: door must be one of its files")
    for f in named:
        if not re.fullmatch(r"[a-z0-9_]+\.cap", f):
            bad.append(f"{f}: not a file's name")
        elif not (root / HOME / f).is_file():
            bad.append(f"{f}: there is no such file")
    for f in sorted(set(f for f in named if named.count(f) > 1)):
        bad.append(f"{f}: named more than once")
    if bad:
        return bad
    # What the record says is one codec's belongs to it alone: no file outside it may lean on any but its door.
    for c in codecs:
        inside = set(c["files"])
        for f in named:
            if f in inside:
                continue
            for i in re.findall(r'^import "([^"]+)";', (root / HOME / f).read_text(encoding="utf-8"), re.M):
                if i in inside and (i != c["door"] or f not in record["shared_after"]):
                    bad.append(f"{f} uses {i}, so {c['id']} cannot be left out")
        stand = root / HOME / "left_out" / c["door"]
        if not stand.is_file():
            bad.append(f"{c['id']}: there is no lib/halyard/left_out/{c['door']}")
        else:
            real = door_names((root / HOME / c["door"]).read_text(encoding="utf-8"))
            for miss in sorted(real - door_names(stand.read_text(encoding="utf-8"))):
                if not any(miss == x for x in inner(c, named, record, root)):
                    bad.append(f"left_out/{c['door']} lacks: {miss}")
    for f in named:
        for i in re.findall(r'^import "([^"]+)";', (root / HOME / f).read_text(encoding="utf-8"), re.M):
            if i not in named:
                bad.append(f"{f} uses {i}, which is not in the record")
    for f in sorted(p.name for p in (root / HOME).glob("*.cap")):
        text = (root / HOME / f).read_text(encoding="utf-8")
        for c in codecs:
            if f not in named and any(f'import "{i}";' in text for i in c["files"]):
                bad.append(f"{f} uses {c['id']} and is not in the record")
    return bad


def inner(c, named, record, root):
    """What a door offers only to its own codec's files."""
    outside = "\n".join((root / HOME / f).read_text(encoding="utf-8") for f in record["shared_after"])
    out = []
    for line in door_names((root / HOME / c["door"]).read_text(encoding="utf-8")):
        name = re.findall(r"(\w+)(?:\(|$)", line)[0]
        if not re.search(rf"\b{name}\b", outside):
            out.append(line)
    return out


def build(record, without):
    out = [HOME + f for f in record["shared_before"]]
    for c in record["codecs"]:
        out += [HOME + "left_out/" + c["door"]] if c["id"] in without else [HOME + f for f in c["files"]]
    return out + [HOME + f for f in record["shared_after"]]


def stage(record, without, to):
    """Every file of lib/halyard but those of the codecs left out, with their stand-ins under the doors' names."""
    if to.exists() and (not to.is_dir() or any(to.iterdir())):
        raise ValueError(f"{to} is there and is not an empty directory")
    to.mkdir(parents=True, exist_ok=True)
    gone = {f for c in record["codecs"] if c["id"] in without for f in c["files"]}
    for f in sorted((ROOT / HOME).glob("*.cap")):
        if f.name not in gone:
            (to / f.name).write_bytes(f.read_bytes())
    for c in record["codecs"]:
        if c["id"] in without:
            (to / c["door"]).write_bytes((ROOT / HOME / "left_out" / c["door"]).read_bytes())


def main(argv):
    if len(argv) < 2 or argv[1] not in ("check", "files", "stage", "notices") or (argv[1] == "stage" and len(argv) < 3):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        record = load(ROOT / RECORD)
    except (OSError, ValueError) as e:
        print(f"{RECORD}: {e}", file=sys.stderr)
        return 1
    bad = errors_of(record)
    if bad:
        print("\n".join(bad), file=sys.stderr)
        return 1
    ids = [c["id"] for c in record["codecs"]]
    without, rest = set(), argv[3:] if argv[1] == "stage" else argv[2:]
    while rest:
        if rest[0] == "--release":
            without |= {c["id"] for c in record["codecs"] if c["legal_review"] != "reviewed-clear"}
            rest = rest[1:]
        elif rest[0] == "--without" and len(rest) > 1 and rest[1] in ids:
            without.add(rest[1])
            rest = rest[2:]
        else:
            print(f"not understood: {' '.join(rest)} (the codecs are {', '.join(ids)})", file=sys.stderr)
            return 2
    if argv[1] == "check":
        print(f"{len(ids)} codecs, and each can be left out: {', '.join(ids)}")
    elif argv[1] == "files":
        print("\n".join(build(record, without)))
    elif argv[1] == "stage":
        try:
            stage(record, without, Path(argv[2]))
        except (OSError, ValueError) as e:
            print(e, file=sys.stderr)
            return 1
    else:
        for c in record["codecs"]:
            if c["id"] not in without:
                print("\n".join([c["codec"]] + ["  " + n for n in c["notices"]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
