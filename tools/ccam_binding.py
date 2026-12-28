"""The binding record of a CCAM direct image: which source, imports, options, checker, target
profile, CCAM program and budget an executable was made from, all by digest (G1 item X12;
contracts I01 section 3 and I07 sections 3.4 and 4; docs/architecture/CCAM-BINDING.md).

  python3 -I -S tools/ccam_binding.py publish RECORD --root DIR --compiler FILE IMAGE
      bin/capstan runs this before an image is published. RECORD is what tools/native_driver.cap
      wrote and IMAGE is the emitter's image. Everything the record states is computed again from
      the files; then the start-up check is added to IMAGE (tools/ccam_startup.py) and the
      published image and the compiler's own binary are added to RECORD.
  python3 -I -S tools/ccam_binding.py verify RECORD --root DIR [--compiler FILE] IMAGE
      status 0 if a finished record still describes these files and this published image.

Every digest is computed here from the framing rule, not read from the driver. What a record
cannot show by itself is that the checker and the emitter named in it, run on these sources, give
this program and this image. To know that, compile again and compare: the record and the image are
the same bytes every time (tests/tools/ccam_binding.py does it).
"""
import hashlib
import importlib.util
import json
import os
import re
import stat
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "capstan-binding/0.1.0"
CONTRACT = "programme/native-compiler/G1-WP6-I06-CONTRACT.md"
PROFILE = {"contract": "I06/0.1.0", "layout": "S", "address": "fixed"}
CALL_DEPTH = 16
MAX_STEPS = 10_000_000
MAX_RECORD = 64 << 20
MAX_FILE = 256 << 20
# The files without which a driver is not this checker and emitter; the record's list of the
# driver's files must have each of them, as it is in this repository, and no file from outside it.
CHECKER = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
           "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap",
           "compiler/privileged_pin.cap", "build/privileged_table.cap", "verification/ccam_core.cap",
           "verification/ccam_calls.cap", "verification/ccam_lowering.cap", "verification/ccam_native_x64.cap",
           "verification/ccam_direct_elf.cap", "verification/ccam_binding.cap", "tools/native_driver.cap"]
DRIVER_KEYS = ["schema", "sources", "sources_sha256", "imports", "imports_sha256", "options", "options_sha256",
               "checker", "checker_sha256", "profile", "profile_sha256", "checked_program_sha256", "ccam",
               "ccam_sha256", "budget", "budget_sha256", "emitted"]
PUBLISHED_KEYS = ["compiler_binary_sha256", "published", "binding_sha256"]


class Refused(Exception):
    pass


def digest(kind, fields):
    """SHA-256 over the frames of the version, the kind, the number of fields and each field."""
    fields = [f if isinstance(f, bytes) else f.encode("ascii") for f in fields]
    h = hashlib.sha256()
    for part in (VERSION.encode(), kind.encode()):
        h.update(struct.pack(">Q", len(part)) + part)
    h.update(struct.pack(">Q", len(fields)))
    for f in fields:
        h.update(struct.pack(">Q", len(f)))
        h.update(f)
    return h.hexdigest()


def canonical(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True)


def need(ok, why):
    if not ok:
        raise Refused(why)


def read_beneath(root, path):
    """The bytes of a file under root, reached through no link."""
    parts = path.split("/")
    need(all(p not in ("", ".", "..") for p in parts), "%r is not a path inside the workspace" % path)
    at = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for i, part in enumerate(parts):
            last = i == len(parts) - 1
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | (os.O_NONBLOCK if last else os.O_DIRECTORY)
            below = os.open(part, flags, dir_fd=at)
            os.close(at)
            at = below
        need(stat.S_ISREG(os.fstat(at).st_mode), "%s is not a file" % path)
        return read_descriptor(at, path)
    finally:
        os.close(at)


def read_descriptor(fd, name):
    with os.fdopen(os.dup(fd), "rb") as f:
        data = f.read(MAX_FILE + 1)
    need(len(data) <= MAX_FILE, "%s is too large" % name)
    return data


def read_file(path, most=MAX_FILE):
    with open(path, "rb") as f:
        data = f.read(most + 1)
    need(len(data) <= most, "%s is too large" % path)
    return data


def load_record(path, keys):
    """The record, only if it is in the one spelling: so no key is there twice or unknown."""
    text = read_file(path, MAX_RECORD)
    try:
        record = json.loads(text)
        same = (canonical(record) + "\n").encode("ascii") == text
    except (ValueError, RecursionError):
        raise Refused("the record is not JSON")
    need(same, "the record is not in its one spelling")
    need(isinstance(record, dict) and list(record) == keys, "the record's fields are not the ones expected here")
    need(record["schema"] == VERSION, "the record's version is not known")
    return record


def shaped(value, shape):
    """Does a JSON value have this shape? {key: shape} in order, [shape], or a type (bool is no int)."""
    if isinstance(shape, dict):
        return isinstance(value, dict) and list(value) == list(shape) and all(shaped(value[k], shape[k]) for k in shape)
    if isinstance(shape, list):
        return isinstance(value, list) and all(shaped(v, shape[0]) for v in value)
    return type(value) is shape


def yes(value):
    return "true" if value else "false"


def repository_files():
    """The plain SHA-256 of each .cap file a driver may be built from, with its path."""
    found = {}
    for top in ("compiler", "lib", "verification", "tools", "build"):
        for where, dirs, names in os.walk(os.path.join(ROOT, top)):
            dirs[:] = [d for d in dirs if top != "build"]     # of build/, only the generated modules
            for name in names:
                if name.endswith(".cap"):
                    path = os.path.join(where, name)
                    found.setdefault(hashlib.sha256(read_file(path)).hexdigest(), os.path.relpath(path, ROOT))
    return found


def check_sources(record):
    files = record["sources"]
    need(shaped(files, [{"path": str, "sha256": str}]) and files, "the list of sources is malformed")
    paths = [f["path"] for f in files]
    need(len(set(paths)) == len(paths), "a source is listed twice")
    need(digest("sources", [f["sha256"] for f in files]) == record["sources_sha256"], "the sources' digest is wrong")
    return paths


def check_imports(record, paths):
    imports = record["imports"]
    need(shaped(imports, {"roots": [str], "declared": [list]}) and imports["roots"]
         and all(len(e) == 2 and type(e[0]) is int and type(e[1]) is str and 0 <= e[0] < len(paths) for e in imports["declared"]),
         "the import manifest is malformed")
    named = set(imports["roots"]) | {path for _, path in imports["declared"]}
    need(named == set(paths), "the import manifest does not name exactly the sources")
    manifest = [str(len(imports["roots"]))] + imports["roots"]
    for index, path in imports["declared"]:
        manifest += [str(index), path]
    need(digest("imports", manifest) == record["imports_sha256"], "the import manifest's digest is wrong")


def check_program(record):
    """The CCAM document's digest, and its shape as far as the record launcher uses it. Whether it is a
    valid program is for verification/ccam_decode.cap, which reads this same document."""
    ccam = record["ccam"]
    need(isinstance(ccam, dict) and list(ccam) == ["entry", "functions"], "the CCAM program is malformed")
    need(digest("ccam-program", [canonical(ccam)]) == record["ccam_sha256"], "the CCAM program's digest is wrong")
    functions = ccam["functions"]
    need(isinstance(functions, list) and functions, "the CCAM program is malformed")
    for f in functions:
        need(isinstance(f, dict) and type(f.get("name")) is str and f["name"]
             and isinstance(f.get("instructions"), list) and f["instructions"], "the CCAM program is malformed")
    names = [f["name"] for f in functions]
    need(len(set(names)) == len(names) and ccam["entry"] in names, "the CCAM program is malformed")


def check_itself(record):
    """Every part of a record against the digest it states for that part, and the digests of digests. It
    needs no file, so everyone who reads a record does it, the launcher included."""
    need(all(type(record[k]) is str for k in record if k.endswith("_sha256")), "a digest is malformed")
    check_imports(record, check_sources(record))
    options = record["options"]
    need(shaped(options, {"strict": bool, "release": bool, "keep_checks": bool}), "the options are malformed")
    need(digest("options", [yes(v) for v in options.values()]) == record["options_sha256"], "the options' digest is wrong")
    need(type(record["checker"]) is str, "the checker's identity is malformed")
    pins = record["checker"].split(",")
    need(pins == sorted(pins) and all(re.fullmatch("[0-9a-f]{64}", p) for p in pins), "the checker's identity is malformed")
    need(digest("checker", [record["checker"]]) == record["checker_sha256"], "the checker's digest is wrong")
    need(shaped(record["profile"], dict.fromkeys([*PROFILE, "contract_file_sha256"], str)), "the profile is malformed")
    need(digest("profile", list(record["profile"].values())) == record["profile_sha256"], "the profile's digest is wrong")
    need(digest("checked-program", [record[k] for k in ("sources_sha256", "imports_sha256", "options_sha256",
                                                        "checker_sha256", "profile_sha256")])
         == record["checked_program_sha256"], "the checked program's digest is wrong")
    check_program(record)
    budget = record["budget"]
    need(shaped(budget, {"max_steps": int, "max_call_depth": int, "reports_record": bool})
         and 0 <= budget["max_steps"] <= MAX_STEPS and budget["max_call_depth"] == CALL_DEPTH, "the budget is malformed")
    need(digest("budget", [str(budget["max_steps"]), str(budget["max_call_depth"]), yes(budget["reports_record"])])
         == record["budget_sha256"], "the budget's digest is wrong")
    need(shaped(record["emitted"], {"size": int, "sha256": str}), "the emitter's image is malformed")


def check_files(record, root):
    """The record against the sources under root and against this repository's checker and contract."""
    for f in record["sources"]:
        try:
            plain = hashlib.sha256(read_beneath(root, f["path"])).hexdigest()
        except OSError as e:
            raise Refused("source %s cannot be read (%s)" % (f["path"], e.strerror))
        need(digest("source-file", [f["path"], plain]) == f["sha256"],
             "source %s is not the file that was compiled" % f["path"])
    pins, found = record["checker"].split(","), repository_files()
    need(all(p in found for p in pins), "the checker has a source file that is not in this repository")
    for path in CHECKER:
        need(hashlib.sha256(read_file(os.path.join(ROOT, path))).hexdigest() in pins,
             "the checker was not built from this repository's %s" % path)
    contract = hashlib.sha256(read_file(os.path.join(ROOT, CONTRACT))).hexdigest()
    need(record["profile"] == dict(PROFILE, contract_file_sha256=contract),
         "the profile is not %(contract)s, layout %(layout)s, %(address)s address, with " % PROFILE
         + "this repository's text of the contract (verification/ccam_binding.cap, BINDING_CONTRACT_SHA256)")


def whole(record):
    """The one digest that names the whole binding."""
    return digest("binding", [record["checked_program_sha256"], record["ccam_sha256"], record["budget_sha256"],
                              record["emitted"]["sha256"], record["compiler_binary_sha256"], record["published"]["sha256"]])


def image_entry(kind, data):
    return {"size": len(data), "sha256": digest(kind, [data])}


def compiler_binary(path):
    return digest("compiler-binary", [read_file(path)])


def startup():
    spec = importlib.util.spec_from_file_location("ccam_startup", os.path.join(ROOT, "tools", "ccam_startup.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def publish(path, root, compiler, image):
    record = load_record(path, DRIVER_KEYS)
    check_itself(record)
    check_files(record, root)
    need(image_entry("emitted-image", read_file(image)) == record["emitted"], "the image is not the one the emitter returned")
    tool = startup()
    try:
        tool.wrap(image)
    except tool.Refused as e:
        raise Refused("the start-up check cannot be added: %s" % e)
    record["compiler_binary_sha256"] = compiler_binary(compiler)
    record["published"] = image_entry("published-image", read_file(image))
    record["binding_sha256"] = whole(record)
    with open(path + ".new", "wb") as f:
        f.write((canonical(record) + "\n").encode("ascii"))
    os.replace(path + ".new", path)


def read_published(path):
    """A finished record whose own parts agree, for a caller that has the image but not the sources."""
    record = load_record(path, DRIVER_KEYS + PUBLISHED_KEYS)
    check_itself(record)
    need(shaped(record["published"], {"size": int, "sha256": str}), "the published image is malformed")
    need(whole(record) == record["binding_sha256"], "the binding's digest is wrong")
    return record


def emitted_part(data, size):
    """The emitter's image inside a published one: the wrap appends to it and changes only the entry
    point and the load segment's two sizes (I06 section 3.1)."""
    need(176 < size <= len(data), "the image is not the one the record names")
    part = bytearray(data[:size])
    struct.pack_into("<Q", part, 24, 0x4000B0)
    struct.pack_into("<QQ", part, 64 + 32, size, size)
    return bytes(part)


def verify(path, root, compiler, image):
    record = read_published(path)
    check_files(record, root)
    if compiler:
        need(compiler_binary(compiler) == record["compiler_binary_sha256"], "the compiler is not the one that was used")
    data = read_file(image)
    need(image_entry("published-image", data) == record["published"], "the image is not the one the record names")
    need(image_entry("emitted-image", emitted_part(data, record["emitted"]["size"])) == record["emitted"],
         "the published image does not hold the emitter's image")
    tool = startup()
    try:
        tool.verify(data, record["emitted"]["size"])
    except tool.Refused as e:
        raise Refused("the published image: %s" % e)


def main(argv):
    options, rest = {}, []
    at = 1
    while at < len(argv):
        if argv[at] in ("--root", "--compiler") and at + 1 < len(argv) and argv[at] not in options:
            options[argv[at]] = argv[at + 1]
            at += 2
        else:
            rest.append(argv[at])
            at += 1
    wanted = argv[:1] == ["publish"] and "--compiler" in options or argv[:1] == ["verify"]
    if not wanted or "--root" not in options or len(rest) != 2 or any(r.startswith("--") for r in rest):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        {"publish": publish, "verify": verify}[argv[0]](rest[0], options["--root"], options.get("--compiler"), rest[1])
    except Refused as e:
        print("capstan: the binding record is refused: %s" % e, file=sys.stderr)
        return 1
    except OSError as e:
        print("capstan: the binding record is refused: %s: %s" % (e.filename, e.strerror), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
