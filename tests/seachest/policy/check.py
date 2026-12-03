#!/usr/bin/env python3
"""Seachest's policy manifest (docs/seachest/policy/manifest.json) agrees with the module.

The manifest is the release's reviewable policy record (CRYPTOGRAPHIC-ADMISSIBILITY.md §2,
CA-01): the standards and their revisions, the algorithms with their implementation files
and self-tests, every service with its algorithms, key purpose and parameter bounds, the
hybrid compositions, the approved-service indicator's conditions and retired algorithms.
This check admits it only if:

- its schema is closed: every object has exactly the fields the schema names, with the
  right types; an unknown algorithm, standard or service reference is refused;
- every public function of lib/seachest/api.cap is in exactly one service, and every function
  a service names is public there;
- every bound that names an api.cap constant has that constant's value, and every self-test
  and the version name constants that exist with the stated values;
- every lib/seachest/ file is claimed, by an algorithm's implementation or as
  infrastructure, and every claimed file exists;
- every algorithm of the CAVP registration (tools/seachest/acvp/registration.json) belongs to
  exactly one manifest algorithm, and its ranges lie within the services' bounds.

It also refuses a set of deliberately broken manifests, so a check that silently passes is
noticed. The manifest's identity is the SHA-256 of its canonical form (keys sorted, no
whitespace); it is printed.

Usage: check.py [capstanc cc flags...]   (the arguments are accepted and ignored)
"""
import copy
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
MANIFEST = os.path.join(ROOT, "docs", "seachest", "policy", "manifest.json")
API = os.path.join(ROOT, "lib", "seachest", "api.cap")
LIB = os.path.join(ROOT, "lib", "seachest")
REGISTRATION = os.path.join(ROOT, "tools", "seachest", "acvp", "registration.json")

TOP = {"schema", "release", "standards", "algorithms", "infrastructure", "services", "compositions", "indicator", "retired"}
RELEASE = {"module", "version", "versionConstant", "operationalEnvironments", "effective"}
STANDARD = {"title", "revision"}
ALGORITHM = {"standards", "implementation", "cast", "securityStrengthBits", "registration"}
SERVICE = {"functions", "algorithms", "keyPurpose", "bounds"}
SERVICE_OPTIONAL = {"approved"}
BOUND = {"constant", "value", "unit"}
UNITS = {"bytes", "iterations", "invocations"}
COMPOSITION = {"algorithms", "rule"}
RETIRED = {"retired", "reason", "replacement"}
STRENGTHS = {112, 128, 192, 256}


def is_str(x):
    return isinstance(x, str) and x != ""


def is_strs(x):
    return isinstance(x, list) and all(is_str(v) for v in x) and len(set(x)) == len(x)


def fields(errors, where, obj, required, optional=frozenset()):
    if not isinstance(obj, dict):
        errors.append("%s is not an object" % where)
        return False
    missing = required - set(obj)
    extra = set(obj) - required - set(optional)
    if missing:
        errors.append("%s lacks %s" % (where, ", ".join(sorted(missing))))
    if extra:
        errors.append("%s has unknown fields %s" % (where, ", ".join(sorted(extra))))
    return not missing and not extra


def schema(m):
    """Errors in the manifest's shape and internal references (no source needed)."""
    e = []
    if not fields(e, "the manifest", m, TOP):
        return e
    if m["schema"] != "seachest-policy/1":
        e.append("unknown schema %r" % m["schema"])
    r = m["release"]
    if fields(e, "release", r, RELEASE):
        for k in ("module", "version", "versionConstant", "effective"):
            if not is_str(r[k]):
                e.append("release.%s is not a non-empty string" % k)
        if not is_strs(r["operationalEnvironments"]) or not r["operationalEnvironments"]:
            e.append("release.operationalEnvironments is not a non-empty list of names")
        if is_str(r["effective"]) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["effective"]):
            e.append("release.effective is not a date")
    stds = m["standards"]
    if not isinstance(stds, dict) or not stds:
        e.append("standards is not a non-empty object")
        stds = {}
    for k, s in stds.items():
        if fields(e, "standard " + k, s, STANDARD) and not (is_str(s["title"]) and is_str(s["revision"])):
            e.append("standard %s has an empty title or revision" % k)
    algs = m["algorithms"]
    if not isinstance(algs, dict) or not algs:
        e.append("algorithms is not a non-empty object")
        algs = {}
    used_std = set()
    for k, a in algs.items():
        if not fields(e, "algorithm " + k, a, ALGORITHM):
            continue
        if not is_strs(a["standards"]) or not a["standards"]:
            e.append("algorithm %s: standards is not a non-empty list" % k)
        else:
            for s in a["standards"]:
                used_std.add(s)
                if s not in stds:
                    e.append("algorithm %s cites unknown standard %s" % (k, s))
        if not is_strs(a["implementation"]) or not a["implementation"]:
            e.append("algorithm %s: implementation is not a non-empty list of files" % k)
        if a["cast"] is not None and not is_str(a["cast"]):
            e.append("algorithm %s: cast is neither a constant name nor null" % k)
        if a["securityStrengthBits"] not in STRENGTHS:
            e.append("algorithm %s: securityStrengthBits must be one of %s" % (k, sorted(STRENGTHS)))
        if not is_strs(a["registration"]):
            e.append("algorithm %s: registration is not a list of names" % k)
    for s in set(stds) - used_std:
        e.append("standard %s is cited by no algorithm" % s)
    infra = m["infrastructure"]
    if not isinstance(infra, dict) or not all(is_str(k) and is_str(v) for k, v in infra.items()):
        e.append("infrastructure is not an object of file names to descriptions")
    svcs = m["services"]
    if not isinstance(svcs, dict) or not svcs:
        e.append("services is not a non-empty object")
        svcs = {}
    seen = {}
    for k, sv in svcs.items():
        if not fields(e, "service " + k, sv, SERVICE, SERVICE_OPTIONAL):
            continue
        if "approved" in sv and sv["approved"] is not False:
            e.append("service %s: approved may only be given as false (a service outside the approved set)" % k)
        if not is_strs(sv["functions"]) or not sv["functions"]:
            e.append("service %s: functions is not a non-empty list" % k)
        else:
            for f in sv["functions"]:
                if f in seen:
                    e.append("function %s is in services %s and %s" % (f, seen[f], k))
                seen[f] = k
        if not is_strs(sv["algorithms"]):
            e.append("service %s: algorithms is not a list" % k)
        else:
            for a in sv["algorithms"]:
                if a not in algs:
                    e.append("service %s uses unknown algorithm %s" % (k, a))
        if sv["keyPurpose"] is not None and not is_str(sv["keyPurpose"]):
            e.append("service %s: keyPurpose is neither a purpose nor null" % k)
        if not isinstance(sv["bounds"], dict):
            e.append("service %s: bounds is not an object" % k)
            continue
        for bn, b in sv["bounds"].items():
            if not fields(e, "bound %s.%s" % (k, bn), b, BOUND):
                continue
            if b["constant"] is not None and not is_str(b["constant"]):
                e.append("bound %s.%s: constant is neither a name nor null" % (k, bn))
            if not isinstance(b["value"], int) or isinstance(b["value"], bool) or b["value"] < 0:
                e.append("bound %s.%s: value is not a non-negative integer" % (k, bn))
            if b["unit"] not in UNITS:
                e.append("bound %s.%s: unknown unit %r" % (k, bn, b["unit"]))
    comps = m["compositions"]
    if not isinstance(comps, dict):
        e.append("compositions is not an object")
        comps = {}
    for k, c in comps.items():
        if fields(e, "composition " + k, c, COMPOSITION):
            if not is_strs(c["algorithms"]) or len(c["algorithms"]) < 2:
                e.append("composition %s needs at least two algorithms" % k)
            else:
                for a in c["algorithms"]:
                    if a not in algs:
                        e.append("composition %s uses unknown algorithm %s" % (k, a))
            if not is_str(c["rule"]):
                e.append("composition %s has no rule" % k)
    if not is_strs(m["indicator"]) or not m["indicator"]:
        e.append("indicator is not a non-empty list of conditions")
    ret = m["retired"]
    if not isinstance(ret, dict):
        e.append("retired is not an object")
        ret = {}
    for k, rt in ret.items():
        if fields(e, "retired " + k, rt, RETIRED):
            if not (is_str(rt["retired"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rt["retired"])):
                e.append("retired %s: retired is not a date" % k)
            if k in algs:
                e.append("retired %s is still an algorithm of the release" % k)
    return e


def api_source():
    with open(API) as f:
        src = f.read()
    public = set()
    for line in src.splitlines():
        mt = re.match(r"^(private\s+)?[A-Za-z][A-Za-z0-9_<>, ?]*\s(seachest_[a-z0-9_]+)\(", line)
        if mt and not mt.group(1):
            public.add(mt.group(2))
    consts = {}
    for mt in re.finditer(r"^const\s+(int|string)\s+([A-Z0-9_]+)\s*=\s*(.+?);\s*$", src, re.M):
        kind, name, val = mt.groups()
        consts[name] = int(val) if kind == "int" else json.loads(val)
    return public, consts


def against_module(m, public, consts, files, registration):
    """Errors in the manifest's agreement with the module's source and registration."""
    e = []
    r = m["release"]
    if consts.get(r["versionConstant"]) != r["version"]:
        e.append("release.version %r is not %s (%r)" % (r["version"], r["versionConstant"], consts.get(r["versionConstant"])))
    if consts.get("SEACHEST_NAME") != r["module"]:
        e.append("release.module %r is not SEACHEST_NAME (%r)" % (r["module"], consts.get("SEACHEST_NAME")))
    listed = set()
    for k, sv in m["services"].items():
        for f in sv["functions"]:
            listed.add(f)
            if f not in public:
                e.append("service %s names %s, which is not a public function of api.cap" % (k, f))
        for bn, b in sv["bounds"].items():
            if b["constant"] is not None:
                if b["constant"] not in consts:
                    e.append("bound %s.%s names %s, which api.cap does not define" % (k, bn, b["constant"]))
                elif consts[b["constant"]] != b["value"]:
                    e.append("bound %s.%s is %d, but %s is %r" % (k, bn, b["value"], b["constant"], consts[b["constant"]]))
    for f in sorted(public - listed):
        e.append("public function %s of api.cap is in no service" % f)
    claimed = set(m["infrastructure"])
    for k, a in m["algorithms"].items():
        claimed |= set(a["implementation"])
        if a["cast"] is not None and a["cast"] not in consts:
            e.append("algorithm %s: self-test %s is not an api.cap constant" % (k, a["cast"]))
    for f in sorted(claimed - files):
        e.append("%s is claimed but is not a file of lib/seachest/" % f)
    for f in sorted(files - claimed):
        e.append("lib/seachest/%s is claimed by no algorithm and is not listed as infrastructure" % f)
    owner = {}
    for k, a in m["algorithms"].items():
        for name in a["registration"]:
            if name in owner:
                e.append("registration algorithm %s belongs to both %s and %s" % (name, owner[name], k))
            owner[name] = k
    names = {a["algorithm"] for a in registration["algorithms"]}
    for n in sorted(names - set(owner)):
        e.append("registration algorithm %s belongs to no manifest algorithm" % n)
    for n in sorted(set(owner) - names):
        e.append("manifest algorithm %s claims registration %s, which is not registered" % (owner[n], n))
    e += registration_bounds(m, registration)
    return e


def bound(m, service, name):
    return m["services"][service]["bounds"][name]["value"]


def registration_bounds(m, registration):
    """The registered ranges lie within the services' bounds."""
    e = []

    def within(what, lo, hi, minimum=None, maximum=None):
        if minimum is not None and lo < minimum:
            e.append("registration %s starts at %d, below the policy's %d" % (what, lo, minimum))
        if maximum is not None and hi > maximum:
            e.append("registration %s reaches %d, above the policy's %d" % (what, hi, maximum))

    try:
        for a in registration["algorithms"]:
            name = a["algorithm"]
            if name.startswith("SHA"):
                for rg in a["messageLength"]:
                    within(name + " messageLength (bits)", rg["min"], rg["max"], 0, 8 * bound(m, "digest", "inputBytesMax"))
            elif name.startswith("HMAC-"):
                for rg in a["keyLen"]:
                    within(name + " keyLen (bits)", rg["min"], rg["max"], 8 * bound(m, "mac-key", "keyBytesMin"), 8 * bound(m, "mac-key", "keyBytesMax"))
                for rg in a["macLen"]:
                    within(name + " macLen (bits)", rg["min"], rg["max"], 8 * bound(m, "mac-key", "tagBytesMin"))
            elif name == "ACVP-AES-GCM":
                if a["keyLen"] != [8 * bound(m, "aead-key", "keyBytes")]:
                    e.append("registration AES-GCM keyLen %s is not the policy's key size" % a["keyLen"])
                if a["ivLen"] != [8 * bound(m, "aead", "ivBytes")]:
                    e.append("registration AES-GCM ivLen %s is not the policy's IV size" % a["ivLen"])
            elif name == "PBKDF":
                for cap in a["capabilities"]:
                    for rg in cap["iterationCount"]:
                        within("PBKDF iterationCount", rg["min"], rg["max"], bound(m, "pbkdf2", "iterationsMin"))
                    for rg in cap["keyLen"]:
                        within("PBKDF keyLen (bits)", rg["min"], rg["max"], 8 * bound(m, "pbkdf2", "outputBytesMin"))
            elif name == "ML-DSA" and a["mode"] in ("sigGen", "sigVer"):
                for cap in a["capabilities"]:
                    for rg in cap["contextLength"]:
                        within("ML-DSA contextLength (bits)", rg["min"], rg["max"], 0, 8 * bound(m, "sign", "contextBytesMax"))
                    for rg in cap["messageLength"]:
                        within("ML-DSA messageLength (bits)", rg["min"], rg["max"], 0, 8 * bound(m, "sign", "messageBytesMax"))
    except (KeyError, TypeError) as x:
        e.append("registration or policy lacks a field this check reads: %r" % (x,))
    return e


def broken(m):
    """Manifests that must be refused, each with what is wrong."""
    out = []

    def mut(what, f):
        c = copy.deepcopy(m)
        f(c)
        out.append((what, c))
    mut("an unknown top-level field", lambda c: c.__setitem__("extra", 1))
    mut("an unknown field in an algorithm", lambda c: c["algorithms"]["SHA2-256"].__setitem__("mode", "x"))
    mut("a service using an unknown algorithm", lambda c: c["services"]["digest"]["algorithms"].append("MD5"))
    mut("an algorithm citing an unknown standard", lambda c: c["algorithms"]["SHA2-256"]["standards"].append("FIPS180-2"))
    mut("a bound that disagrees with its constant", lambda c: c["services"]["mac-key"]["bounds"]["keyBytesMin"].__setitem__("value", 8))
    mut("a public function in no service", lambda c: c["services"]["mac"]["functions"].remove("seachest_mac_verify"))
    mut("a function in two services", lambda c: c["services"]["random"]["functions"].append("seachest_mac"))
    mut("a function api.cap does not define", lambda c: c["services"]["random"]["functions"].append("seachest_random_unchecked"))
    mut("a lib/seachest/ file nobody claims", lambda c: c["infrastructure"].pop("ct.cap"))
    mut("a registration algorithm nobody owns", lambda c: c["algorithms"]["HKDF"].__setitem__("registration", []))
    mut("a wrong version", lambda c: c["release"].__setitem__("version", "9.9.9"))
    mut("a service marked approved: true", lambda c: c["services"]["digest"].__setitem__("approved", True))
    mut("a security strength below 112 bits", lambda c: c["algorithms"]["SHA2-256"].__setitem__("securityStrengthBits", 80))
    mut("a retired algorithm still in the release", lambda c: c["retired"].__setitem__("SHA2-256", {"retired": "2026-01-01", "reason": "x", "replacement": "SHA2-512"}))
    mut("a policy bound tighter than the registration", lambda c: c["services"]["pbkdf2"]["bounds"]["iterationsMin"].__setitem__("value", 2000) or c["services"]["pbkdf2"]["bounds"]["iterationsMin"].__setitem__("constant", None))
    return out


def admit(m, public, consts, files, registration):
    e = schema(m)
    if not e:
        e = against_module(m, public, consts, files, registration)
    return e


def main():
    with open(MANIFEST) as f:
        m = json.load(f)
    with open(REGISTRATION) as f:
        registration = json.load(f)
    public, consts = api_source()
    files = {f for f in os.listdir(LIB) if f.endswith(".cap")}
    errors = admit(m, public, consts, files, registration)
    if errors:
        print("FAIL the Seachest policy manifest is not admitted:\n  " + "\n  ".join(errors))
        return 1
    for what, bad in broken(m):
        if not admit(bad, public, consts, files, registration):
            print("FAIL a manifest with %s was admitted" % what)
            return 1
    canonical = json.dumps(m, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    print("seachest policy manifest %s: %d algorithms, %d services covering all %d public functions, %d standards; "
          "bounds agree with api.cap and the CAVP registration; %d broken manifests refused"
          % (hashlib.sha256(canonical).hexdigest()[:16], len(m["algorithms"]), len(m["services"]), len(public),
             len(m["standards"]), len(broken(m))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
