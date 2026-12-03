#!/usr/bin/env python3
"""Seachest's policy manifest (docs/seachest/policy/manifest.json) agrees with the module.

The manifest is the release's reviewable policy record (CRYPTOGRAPHIC-ADMISSIBILITY.md §2,
CA-01): standards and revisions, algorithms with their implementation files, self-tests and
strengths, every service with its algorithms, key purpose and parameter bounds, the hybrid
compositions, the approved-service indicator's conditions and retired algorithms. Wherever
the module's source can say it, this check derives the fact from the source and requires the
manifest to state the same, rather than trusting what it states:

- Schema. Closed: every object has exactly the fields named, with the right types; every
  reference resolves; free text is limited to standards' titles, and everything else is from
  a fixed vocabulary.
- Canonical form. The file must be exactly json.dumps(manifest, indent=2, sort_keys=True,
  ensure_ascii=True) plus a newline, so its identity, the SHA-256 of its bytes, is
  reproducible without a JSON library's choices.
- Services. Every public function of lib/seachest/api.cap is in exactly one service.
- Algorithms of each service. The self-tests a service's functions demand (every
  SEACHEST_CAST_* reachable from them through the module's own functions, outside the
  self-test machinery) are exactly the self-tests of the algorithms the service lists, and
  every lib/seachest/ file they reach is an implementation file of a listed algorithm or
  infrastructure. The entropy source is listed exactly when its files are reached.
- Bounds. Each bound says how the code refuses a value: a subject, a comparison and a limit
  (a constant, whose value must match, a literal, or an expression). That comparison must
  appear in a function the service reaches.
- Strengths. Derived, not trusted: hash and XOF strengths from SP 800-57 Part 1 (collision
  resistance) and FIPS 202, curves from SP 800-57 and 186, HMAC from its minimum key length,
  and the KDFs marked as taking their strength from the caller's input. The entropy source
  states its min-entropy per sample, which must be the constant the health tests use.
- Key purposes. Derived from the key types in the services' signatures.
- Compositions. Their self-tests are exactly what seachest_sig_casts and seachest_kem_casts
  demand for the hybrid kinds.
- Indicator. Each condition must be tested in the function that implements it.
- Registration. Every algorithm of the CAVP registration
  (tools/seachest/acvp/registration.json) belongs to exactly one manifest algorithm, its
  ranges lie within the services' bounds, and its operational environment is the manifest's.

Broken manifests, each with one mistake, must each be refused for the expected reason.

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
LIB = os.path.join(ROOT, "lib", "seachest")
REGISTRATION = os.path.join(ROOT, "tools", "seachest", "acvp", "registration.json")

SCHEMA = "seachest-policy/2"
TOP = {"schema", "release", "standards", "algorithms", "infrastructure", "services", "compositions", "indicator", "retired"}
RELEASE = {"module", "version", "operationalEnvironments", "effective"}
STANDARD = {"title", "revision"}
ALGORITHM = {"standards", "implementation", "cast", "strength", "registration", "uses"}
SERVICE = {"functions", "algorithms", "keyPurpose", "bounds"}
BOUND = {"subject", "refuse", "limit", "unit"}
COMPOSITION = {"kind", "algorithms"}
RETIRED = {"retired", "reason", "replacement"}

# Vocabularies.
ENVIRONMENTS = {"capstan-native-linux-x86-64": "Capstan native backend, Linux x86-64"}
UNITS = {"bytes", "iterations", "invocations", "iterations-times-blocks"}
REFUSALS = {"<", ">", "<=", ">=", "!=", "=="}
PURPOSES = {"message-authentication", "authenticated-encryption", "digital-signature", "key-establishment",
            "key-derivation", "password-based-key-derivation"}
INFRASTRUCTURE_ROLES = {"service-interface", "builtin-lowering", "self-test-driver", "known-answer-data",
                        "constant-time-and-zeroisation"}
COMPOSITION_KINDS = {"all-must-verify", "one-kdf-over-both-secrets"}
RETIREMENT_REASONS = {"standard-withdrawn", "strength-insufficient", "superseded"}
# Each indicator condition, and the function and source text that implement it.
INDICATOR = {
    "handle-from-open": ("seachest_approved", "test_mode"),
    "integrity-verified": ("seachest_approved", "SEACHEST_INTEGRITY_VERIFIED"),
    "key-from-same-handle": ("seachest_key_refusal", "owner"),
    "builtins-within-registration": ("seachest_builtins_approved", "SEACHEST_PROCESS_UNREGISTERED"),
}
# Key handle types and the purpose a service that takes or returns one serves.
KEY_TYPES = {"SeachestMacKey": "message-authentication", "SeachestAeadKey": "authenticated-encryption",
             "SeachestSigningKey": "digital-signature", "SeachestKemKey": "key-establishment"}
# Purposes of services that hold no key handle, from the algorithm that defines them.
KDF_PURPOSES = {"HKDF": "key-derivation", "PBKDF2": "password-based-key-derivation"}
# Security strengths (bits). SP 800-57 Part 1 Rev. 5 Tables 2 and 3: hash functions at their
# collision resistance; FIPS 202 for the XOFs at their stated strength; elliptic curves; AES-256;
# HMAC_DRBG at its hash's strength (SHA-512); ML-KEM-1024 and ML-DSA-87 at category 5.
FIXED_STRENGTH = {"SHA2-256": 128, "SHA2-384": 192, "SHA2-512": 256, "SHA3-256": 128, "SHA3-512": 256,
                  "SHAKE128": 128, "SHAKE256": 256, "AES-256-GCM": 256, "HMAC_DRBG": 256,
                  "ML-KEM-1024": 256, "ML-DSA-87": 256}
CURVE_STRENGTH = {"P-256": 128, "P-384": 192}
CURVE_CONSTANTS = {"ECDSA": {"P-256": "SEACHEST_ECDSA_P256", "P-384": "SEACHEST_ECDSA_P384"},
                   "KAS-ECC-SSC": {"P-256": "SEACHEST_ECDH_P256", "P-384": "SEACHEST_ECDH_P384"}}
CALLER_INPUT = {"HKDF", "PBKDF2"}
ENTROPY = "ENTROPY"
ENTROPY_FILES = {"entropy.cap", "jitter.cap"}
MIN_STRENGTH = 112
# The self-test machinery: reached by every service, it runs self-tests, not services.
MACHINERY = {"seachest_ready", "seachest_run_cast", "seachest_fail", "seachest_cast_name"}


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


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def check_limit(e, where, lim):
    if not isinstance(lim, dict) or len(lim) == 0:
        e.append("%s: limit is not an object" % where)
        return
    if set(lim) == {"constant", "value"}:
        if not is_str(lim["constant"]) or not is_int(lim["value"]):
            e.append("%s: a constant limit needs a name and an integer value" % where)
    elif set(lim) == {"literal"}:
        if not is_int(lim["literal"]):
            e.append("%s: a literal limit must be an integer" % where)
    elif set(lim) == {"expression"}:
        if not is_str(lim["expression"]):
            e.append("%s: an expression limit must be source text" % where)
    else:
        e.append("%s: limit must be {constant, value}, {literal} or {expression}" % where)


def schema(m):
    """Errors in the manifest's shape, vocabulary and internal references."""
    e = []
    if not fields(e, "the manifest", m, TOP):
        return e
    if m["schema"] != SCHEMA:
        e.append("unknown schema %r" % (m["schema"],))
    r = m["release"]
    if fields(e, "release", r, RELEASE):
        if not is_str(r["module"]) or not is_str(r["version"]):
            e.append("release.module and release.version must be names")
        if not is_strs(r["operationalEnvironments"]) or not r["operationalEnvironments"]:
            e.append("release.operationalEnvironments is not a non-empty list")
        else:
            for env in r["operationalEnvironments"]:
                if env not in ENVIRONMENTS:
                    e.append("unknown operational environment %r" % env)
        if not (is_str(r["effective"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["effective"])):
            e.append("release.effective is not a date")
    stds = m["standards"] if isinstance(m["standards"], dict) else {}
    if not stds:
        e.append("standards is not a non-empty object")
    for k, s in stds.items():
        if fields(e, "standard " + k, s, STANDARD) and not (is_str(s["title"]) and is_str(s["revision"])):
            e.append("standard %s has an empty title or revision" % k)
    algs = m["algorithms"] if isinstance(m["algorithms"], dict) else {}
    if not algs:
        e.append("algorithms is not a non-empty object")
    used_std = set()
    for k, a in algs.items():
        if not fields(e, "algorithm " + k, a, ALGORITHM, {"curves"}):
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
        if a["cast"] is None:
            if k != ENTROPY:
                e.append("algorithm %s has no self-test" % k)
        elif not (is_str(a["cast"]) and a["cast"].startswith("SEACHEST_CAST_")):
            e.append("algorithm %s: cast must be a SEACHEST_CAST_* constant" % k)
        st = a["strength"]
        if not isinstance(st, dict) or len(st) != 1:
            e.append("algorithm %s: strength must be {bits}, {basis} or {minEntropyPerSample}" % k)
        elif "bits" in st:
            if not is_int(st["bits"]) or st["bits"] < MIN_STRENGTH:
                e.append("algorithm %s: strength below %d bits" % (k, MIN_STRENGTH))
        elif "basis" in st:
            if st["basis"] != "caller-input":
                e.append("algorithm %s: unknown strength basis %r" % (k, st["basis"]))
        elif "minEntropyPerSample" in st:
            check_limit(e, "algorithm %s strength" % k, st["minEntropyPerSample"])
        else:
            e.append("algorithm %s: unknown strength form" % k)
        if not is_strs(a["registration"]):
            e.append("algorithm %s: registration is not a list of names" % k)
        if not is_strs(a["uses"]) or k in a["uses"]:
            e.append("algorithm %s: uses is not a list of other algorithms" % k)
        else:
            for u in a["uses"]:
                if u not in algs:
                    e.append("algorithm %s uses unknown algorithm %s" % (k, u))
        if "curves" in a:
            if not is_strs(a["curves"]) or not a["curves"] or any(c not in CURVE_STRENGTH for c in a["curves"]):
                e.append("algorithm %s: curves must be a non-empty list of %s" % (k, sorted(CURVE_STRENGTH)))
    for s in sorted(set(stds) - used_std):
        e.append("standard %s is cited by no algorithm" % s)
    infra = m["infrastructure"]
    if not isinstance(infra, dict) or not all(is_str(k) and v in INFRASTRUCTURE_ROLES for k, v in infra.items()):
        e.append("infrastructure must map file names to roles from %s" % sorted(INFRASTRUCTURE_ROLES))
    svcs = m["services"] if isinstance(m["services"], dict) else {}
    if not svcs:
        e.append("services is not a non-empty object")
    seen = {}
    for k, sv in svcs.items():
        if not fields(e, "service " + k, sv, SERVICE, {"approved", "stateOnly"}):
            continue
        if "approved" in sv and sv["approved"] is not False:
            e.append("service %s: approved may only be given as false" % k)
        if not is_strs(sv["functions"]) or not sv["functions"]:
            e.append("service %s: functions is not a non-empty list" % k)
        else:
            for f in sv["functions"]:
                if f in seen:
                    e.append("function %s is in services %s and %s" % (f, seen[f], k))
                seen[f] = k
        if not is_strs(sv["algorithms"]):
            e.append("service %s: algorithms is not a list of names" % k)
        else:
            for a in sv["algorithms"]:
                if a not in algs:
                    e.append("service %s uses unknown algorithm %s" % (k, a))
        if "stateOnly" in sv:
            if not is_strs(sv["stateOnly"]) or not sv["stateOnly"] or any(a not in algs for a in sv["stateOnly"]):
                e.append("service %s: stateOnly is not a non-empty list of algorithms" % k)
            elif is_strs(sv["algorithms"]) and set(sv["stateOnly"]) & set(sv["algorithms"]):
                e.append("service %s lists an algorithm as both run and stateOnly" % k)
        if sv["keyPurpose"] is not None and sv["keyPurpose"] not in PURPOSES:
            e.append("service %s: keyPurpose %r is not one of %s" % (k, sv["keyPurpose"], sorted(PURPOSES)))
        if not isinstance(sv["bounds"], dict):
            e.append("service %s: bounds is not an object" % k)
            continue
        for bn, b in sv["bounds"].items():
            where = "bound %s.%s" % (k, bn)
            if not fields(e, where, b, BOUND):
                continue
            if not is_str(b["subject"]):
                e.append("%s: subject is not source text" % where)
            if b["refuse"] not in REFUSALS:
                e.append("%s: refuse must be one of %s" % (where, sorted(REFUSALS)))
            if b["unit"] not in UNITS:
                e.append("%s: unknown unit %r" % (where, b["unit"]))
            check_limit(e, where, b["limit"])
    comps = m["compositions"] if isinstance(m["compositions"], dict) else {}
    for k, c in comps.items():
        if fields(e, "composition " + k, c, COMPOSITION):
            if c["kind"] not in COMPOSITION_KINDS:
                e.append("composition %s: unknown kind %r" % (k, c["kind"]))
            if not is_strs(c["algorithms"]) or len(c["algorithms"]) < 2:
                e.append("composition %s needs at least two algorithms" % k)
            else:
                for a in c["algorithms"]:
                    if a not in algs:
                        e.append("composition %s uses unknown algorithm %s" % (k, a))
    if not is_strs(m["indicator"]) or set(m["indicator"]) != set(INDICATOR):
        e.append("indicator must list exactly the conditions %s" % sorted(INDICATOR))
    ret = m["retired"] if isinstance(m["retired"], dict) else None
    if ret is None:
        e.append("retired is not an object")
        ret = {}
    for k, rt in ret.items():
        if fields(e, "retired " + k, rt, RETIRED):
            if not (is_str(rt["retired"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rt["retired"])):
                e.append("retired %s: retired is not a date" % k)
            if rt["reason"] not in RETIREMENT_REASONS:
                e.append("retired %s: reason must be one of %s" % (k, sorted(RETIREMENT_REASONS)))
            if rt["replacement"] is not None and rt["replacement"] not in algs:
                e.append("retired %s: replacement is not an algorithm of the release" % k)
            if k in algs:
                e.append("retired %s is still an algorithm of the release" % k)
    return e


class Source:
    """lib/seachest/: its functions (with their files and bodies), constants and api.cap's
    public functions, read from the source text."""

    def __init__(self, lib):
        self.funcs = {}
        self.consts = {}
        self.public = set()
        self.files = set()
        for fn in sorted(os.listdir(lib)):
            if not fn.endswith(".cap"):
                continue
            self.files.add(fn)
            with open(os.path.join(lib, fn)) as f:
                text = f.read()
            for mt in re.finditer(r"^const\s+(int|string)\s+([A-Z0-9_]+)\s*=\s*(.+?);\s*$", text, re.M):
                kind, name, val = mt.groups()
                self.consts[name] = int(val, 0) if kind == "int" else json.loads(val)
            lines = text.split("\n")
            i = 0
            while i < len(lines):
                mt = re.match(r"^(private\s+)?[A-Za-z][A-Za-z0-9_<>, ?]*\s([a-z][a-z0-9_]*)\((.*)\)\s*\{\s*$", lines[i])
                if mt:
                    j = i + 1
                    while j < len(lines) and lines[j] != "}":
                        j += 1
                    body = "\n".join(re.sub(r"//.*", "", ln) for ln in lines[i:j + 1])
                    self.funcs[mt.group(2)] = (fn, body)
                    if fn == "api.cap" and not mt.group(1) and mt.group(2).startswith("seachest_"):
                        self.public.add(mt.group(2))
                    i = j
                i += 1

    def closure(self, roots):
        seen, todo = set(), list(roots)
        while todo:
            f = todo.pop()
            if f in seen or f not in self.funcs or f in MACHINERY or f.startswith("seachest_cast_"):
                continue
            seen.add(f)
            for name in set(re.findall(r"\b([a-z][a-z0-9_]*)\(", self.funcs[f][1])):
                if name in self.funcs and name != f:
                    todo.append(name)
        return seen

    def casts(self, names):
        out = set()
        for g in names:
            out |= set(re.findall(r"\bSEACHEST_CAST_[A-Z0-9]+\b", self.funcs[g][1]))
        if "SEACHEST_CAST_ALL" in out:
            out.discard("SEACHEST_CAST_ALL")
            out |= {"ALL"}
        out -= {"SEACHEST_CAST_COUNT"}
        return out


def limit_text(lim):
    if "constant" in lim:
        return lim["constant"]
    if "literal" in lim:
        return str(lim["literal"])
    return lim["expression"]


def against_module(m, src, registration):
    """Errors in the manifest's agreement with the module's source and registration."""
    e = []
    r = m["release"]
    if src.consts.get("SEACHEST_VERSION") != r["version"]:
        e.append("release.version %r is not SEACHEST_VERSION (%r)" % (r["version"], src.consts.get("SEACHEST_VERSION")))
    if src.consts.get("SEACHEST_NAME") != r["module"]:
        e.append("release.module %r is not SEACHEST_NAME (%r)" % (r["module"], src.consts.get("SEACHEST_NAME")))
    envs = {ENVIRONMENTS[x] for x in r["operationalEnvironments"]}
    if registration["module"]["operationalEnvironment"] not in envs:
        e.append("the registration's operational environment %r is not one of the manifest's"
                 % registration["module"]["operationalEnvironment"])
    algs = m["algorithms"]
    all_casts = {a["cast"] for a in algs.values() if a["cast"]}
    # Algorithms: self-tests exist, strengths derive, files exist.
    claimed = set(m["infrastructure"])
    for k, a in algs.items():
        claimed |= set(a["implementation"])
        if a["cast"] is not None and a["cast"] not in src.consts:
            e.append("algorithm %s: self-test %s is not a constant of the module" % (k, a["cast"]))
        e += strength_errors(m, k, a, src)
    for f in sorted(claimed - src.files):
        e.append("%s is claimed but is not a file of lib/seachest/" % f)
    for f in sorted(src.files - claimed):
        e.append("lib/seachest/%s is claimed by no algorithm and is not infrastructure" % f)
    owners = {}
    for k, a in algs.items():
        for f in a["implementation"]:
            owners.setdefault(f, set()).add(k)
    infra = set(m["infrastructure"])
    for k, a in algs.items():
        own = set(a["implementation"])
        reached = {src.funcs[g][0] for g in src.closure([f for f, (fn, _) in src.funcs.items() if fn in own])} - own - infra
        for f in sorted(reached):
            if not owners.get(f, set()) & set(a["uses"]):
                e.append("algorithm %s reaches lib/seachest/%s, which no algorithm it uses implements" % (k, f))
        for u in a["uses"]:
            if not set(algs[u]["implementation"]) & reached:
                e.append("algorithm %s uses %s, whose files its code never reaches" % (k, u))
    defined_casts = {c for c in src.consts if c.startswith("SEACHEST_CAST_") and c not in ("SEACHEST_CAST_ALL", "SEACHEST_CAST_COUNT")}
    for c in sorted(defined_casts - all_casts):
        e.append("self-test %s belongs to no algorithm" % c)
    # Services.
    listed = set()
    for k, sv in m["services"].items():
        for f in sv["functions"]:
            listed.add(f)
            if f not in src.public:
                e.append("service %s names %s, which is not a public function of api.cap" % (k, f))
        roots = [f for f in sv["functions"] if f in src.funcs]
        reach = src.closure(roots)
        demanded = src.casts(reach)
        if "ALL" in demanded:
            demanded = (demanded - {"ALL"}) | all_casts
        mine = {algs[a]["cast"] for a in sv["algorithms"] if algs[a]["cast"]}
        for c in sorted(demanded - mine):
            e.append("service %s demands self-test %s, which none of its algorithms has" % (k, c))
        for c in sorted(mine - demanded):
            e.append("service %s lists an algorithm with self-test %s, which its functions never demand" % (k, c))
        files = {src.funcs[g][0] for g in reach}
        effective = set(sv["algorithms"]) | set(sv.get("stateOnly", []))
        todo = list(effective)
        while todo:
            for u in algs[todo.pop()]["uses"]:
                if u not in effective:
                    effective.add(u)
                    todo.append(u)
        own = set(m["infrastructure"])
        for a in effective:
            own |= set(algs[a]["implementation"])
        for f in sorted(files - own):
            e.append("service %s reaches lib/seachest/%s, which is no implementation file of its algorithms" % (k, f))
        if (ENTROPY in effective) != bool(files & ENTROPY_FILES):
            e.append("service %s must run %s, directly or through an algorithm it uses, exactly when it reaches the entropy source" % (k, ENTROPY))
        text = "\n".join(src.funcs[g][1] for g in reach)
        for bn, b in sv["bounds"].items():
            lim = b["limit"]
            if "constant" in lim:
                if lim["constant"] not in src.consts:
                    e.append("bound %s.%s names %s, which the module does not define" % (k, bn, lim["constant"]))
                elif src.consts[lim["constant"]] != lim["value"]:
                    e.append("bound %s.%s is %d, but %s is %r" % (k, bn, lim["value"], lim["constant"], src.consts[lim["constant"]]))
            pat = re.escape(b["subject"]) + r"\s*" + re.escape(b["refuse"]) + r"\s*" + re.escape(limit_text(lim)) + r"(?![A-Za-z0-9_])"
            if not re.search(pat, text):
                e.append("bound %s.%s: no function the service reaches refuses %s %s %s"
                         % (k, bn, b["subject"], b["refuse"], limit_text(lim)))
        e += purpose_errors(k, sv, src)
    for f in sorted(src.public - listed):
        e.append("public function %s of api.cap is in no service" % f)
    e += composition_errors(m, src)
    for cond in m["indicator"]:
        fn, token = INDICATOR[cond]
        if fn not in src.funcs or not re.search(r"\b" + re.escape(token) + r"\b", src.funcs[fn][1]):
            e.append("indicator condition %s is not tested in %s" % (cond, fn))
    e += registration_errors(m, registration)
    return e


def strength_errors(m, k, a, src):
    st = a["strength"]
    if k == ENTROPY:
        lim = st.get("minEntropyPerSample")
        if not lim or "constant" not in lim:
            return ["algorithm %s must state its min-entropy per sample as the health tests' constant" % k]
        if src.consts.get(lim["constant"]) != lim["value"]:
            return ["algorithm %s: min-entropy %r is not %s (%r)" % (k, lim["value"], lim["constant"], src.consts.get(lim["constant"]))]
        return []
    if k in CALLER_INPUT:
        return [] if st == {"basis": "caller-input"} else ["algorithm %s takes its strength from the caller's input; state basis caller-input" % k]
    if k in FIXED_STRENGTH:
        want = FIXED_STRENGTH[k]
    elif k in CURVE_CONSTANTS:
        curves = a.get("curves") or []
        if not curves:
            return ["algorithm %s must list its curves" % k]
        for c in curves:
            if CURVE_CONSTANTS[k][c] not in src.consts:
                return ["algorithm %s: curve %s has no constant %s in the module" % (k, c, CURVE_CONSTANTS[k][c])]
        offered = {c for c, name in CURVE_CONSTANTS[k].items() if name in src.consts}
        if set(curves) != offered:
            return ["algorithm %s: curves %s are not the module's %s" % (k, sorted(curves), sorted(offered))]
        want = min(CURVE_STRENGTH[c] for c in curves)
    elif k == "HMAC-SHA2":
        want = 8 * m["services"]["mac-key"]["bounds"]["keyBytesMin"]["limit"]["value"]
    else:
        return ["algorithm %s has no rule for its strength" % k]
    if st != {"bits": want}:
        return ["algorithm %s: strength must be %d bits, not %r" % (k, want, st)]
    return []


def purpose_errors(k, sv, src):
    types = set()
    for f in sv["functions"]:
        if f in src.funcs:
            header = src.funcs[f][1].split("\n", 1)[0]
            types |= {t for t in KEY_TYPES if re.search(r"\b" + t + r"(Result)?\b", header)}
    if len(types) == 1:
        want = KEY_TYPES[types.pop()]
    elif len(types) > 1:
        want = None
    else:
        kdfs = {KDF_PURPOSES[a] for a in sv["algorithms"] if a in KDF_PURPOSES}
        want = kdfs.pop() if len(kdfs) == 1 else None
    if sv["keyPurpose"] != want:
        return ["service %s: keyPurpose must be %r, from its functions' key types and algorithms" % (k, want)]
    return []


def composition_errors(m, src):
    e = []
    helpers = {"SEACHEST_SIG_HYBRID": "seachest_sig_casts", "SEACHEST_KEM_HYBRID": "seachest_kem_casts"}
    comps = m["compositions"]
    for kind, fn in helpers.items():
        if kind not in src.consts:
            continue
        if kind not in comps:
            e.append("the hybrid kind %s has no composition" % kind)
            continue
        body = src.funcs[fn][1]
        mt = re.search(r"if \(kind == " + kind + r"\) \{ return ([^;]+); \}", body)
        if not mt:
            e.append("%s's hybrid branch could not be read" % fn)
            continue
        expr = mt.group(1)
        for var, val in re.findall(r"int (\w+) = ([^;]+);", body):
            expr = re.sub(r"\b" + var + r"\b", val, expr)
        want = set(re.findall(r"\bSEACHEST_CAST_[A-Z0-9]+\b", expr))
        have = {m["algorithms"][a]["cast"] for a in comps[kind]["algorithms"]}
        if want != have:
            e.append("composition %s's self-tests %s are not what %s demands %s" % (kind, sorted(have), fn, sorted(want)))
    for kind in comps:
        if kind not in helpers:
            e.append("composition %s is not a hybrid kind of the module" % kind)
    return e


def bound(m, service, name):
    lim = m["services"][service]["bounds"][name]["limit"]
    return lim["value"] if "value" in lim else lim["literal"]


def registration_errors(m, registration):
    e = []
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
                for rg in a["payloadLen"]:
                    within("AES-GCM payloadLen (bits)", rg["min"], rg["max"], 0, 8 * bound(m, "aead", "textBytesMax"))
                for rg in a["aadLen"]:
                    within("AES-GCM aadLen (bits)", rg["min"], rg["max"], 0, 8 * bound(m, "aead", "aadBytesMax"))
            elif name == "PBKDF":
                for cap in a["capabilities"]:
                    for rg in cap["iterationCount"]:
                        within("PBKDF iterationCount", rg["min"], rg["max"], bound(m, "pbkdf2", "iterationsMin"), bound(m, "pbkdf2", "workMax"))
                    for rg in cap["keyLen"]:
                        within("PBKDF keyLen (bits)", rg["min"], rg["max"], 8 * bound(m, "pbkdf2", "outputBytesMin"), 8 * bound(m, "pbkdf2", "outputBytesMax"))
                    for rg in cap["passwordLen"]:
                        within("PBKDF passwordLen (bytes)", rg["min"], rg["max"], 0, bound(m, "pbkdf2", "passwordBytesMax"))
                    for rg in cap["saltLen"]:
                        within("PBKDF saltLen (bits)", rg["min"], rg["max"], 8 * bound(m, "pbkdf2", "saltBytesMin"), 8 * bound(m, "pbkdf2", "saltBytesMax"))
            elif name == "ML-DSA" and a["mode"] in ("sigGen", "sigVer"):
                for cap in a["capabilities"]:
                    for rg in cap["contextLength"]:
                        within("ML-DSA contextLength (bits)", rg["min"], rg["max"], 0, 8 * bound(m, "sign", "contextBytesMax"))
                    for rg in cap["messageLength"]:
                        within("ML-DSA messageLength (bits)", rg["min"], rg["max"], 0, 8 * bound(m, "sign", "messageBytesMax"))
    except (KeyError, TypeError) as x:
        e.append("registration or policy lacks a field this check reads: %r" % (x,))
    return e


def canonical(m):
    return (json.dumps(m, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode()


def admit(m, src, registration):
    e = schema(m)
    if not e:
        e = against_module(m, src, registration)
    return e


def broken(m):
    """Manifests that must be refused: (what is wrong, the manifest, text the refusal must contain)."""
    out = []

    def mut(what, expect, f):
        c = copy.deepcopy(m)
        f(c)
        out.append((what, c, expect))

    S, A = "services", "algorithms"
    mut("an unknown top-level field", "unknown fields extra", lambda c: c.__setitem__("extra", 1))
    mut("an unknown field in an algorithm", "unknown fields mode", lambda c: c[A]["SHA2-256"].__setitem__("mode", "x"))
    mut("a service using an unknown algorithm", "unknown algorithm MD5", lambda c: c[S]["digest"]["algorithms"].append("MD5"))
    mut("an algorithm citing an unknown standard", "unknown standard FIPS180-2", lambda c: c[A]["SHA2-256"]["standards"].append("FIPS180-2"))
    mut("a bound off by its constant", "but SEACHEST_MIN_MAC_KEY is 14", lambda c: c[S]["mac-key"]["bounds"]["keyBytesMin"]["limit"].__setitem__("value", 8))
    mut("a bound naming another constant of the same value", "no function the service reaches refuses key.len() < SEACHEST_MIN_MAC_KEY_X",
        lambda c: c[S]["mac-key"]["bounds"]["keyBytesMin"]["limit"].__setitem__("constant", "SEACHEST_MIN_MAC_KEY_X"))
    mut("a bound the code does not enforce", "no function the service reaches refuses msg.len() > 1024",
        lambda c: c[S]["mac"]["bounds"]["messageBytesMax"].__setitem__("limit", {"literal": 1024}))
    mut("a public function in no service", "public function seachest_mac_verify", lambda c: c[S]["mac"]["functions"].remove("seachest_mac_verify"))
    mut("a function in two services", "function seachest_mac is in services", lambda c: c[S]["random"]["functions"].append("seachest_mac"))
    mut("a function api.cap does not define", "seachest_random_unchecked, which is not a public function", lambda c: c[S]["random"]["functions"].append("seachest_random_unchecked"))
    mut("an unclaimed lib/seachest/ file", "lib/seachest/ct.cap is claimed by no algorithm", lambda c: c["infrastructure"].pop("ct.cap"))
    mut("a registration nobody owns", "registration algorithm KDA belongs to no manifest algorithm", lambda c: c[A]["HKDF"].__setitem__("registration", []))
    mut("a wrong version", "is not SEACHEST_VERSION", lambda c: c["release"].__setitem__("version", "9.9.9"))
    mut("a service marked approved: true", "approved may only be given as false", lambda c: c[S]["digest"].__setitem__("approved", True))
    mut("a strength below 112 bits", "strength below 112 bits", lambda c: c[A]["SHA2-256"]["strength"].__setitem__("bits", 80))
    mut("an overstated strength", "strength must be 128 bits", lambda c: c[A]["ECDSA"]["strength"].__setitem__("bits", 256))
    mut("a retired algorithm still in the release", "is still an algorithm of the release",
        lambda c: c["retired"].__setitem__("SHA2-256", {"retired": "2026-01-01", "reason": "superseded", "replacement": "SHA2-512"}))
    mut("a policy bound tighter than the registration", "below the policy's 2000",
        lambda c: c[S]["pbkdf2"]["bounds"]["iterationsMin"].__setitem__("limit", {"literal": 2000}))
    mut("sign without the DRBG", "demands self-test SEACHEST_CAST_DRBG", lambda c: c[S]["sign"]["algorithms"].remove("HMAC_DRBG"))
    mut("sign without ML-DSA", "demands self-test SEACHEST_CAST_MLDSA", lambda c: c[S]["sign"]["algorithms"].remove("ML-DSA-87"))
    mut("kem without HKDF", "demands self-test SEACHEST_CAST_HKDF", lambda c: c[S]["kem"]["algorithms"].remove("HKDF"))
    mut("digest with no algorithms", "demands self-test SEACHEST_CAST_SHA256", lambda c: c[S]["digest"].__setitem__("algorithms", []))
    mut("an algorithm a service never demands", "never demand", lambda c: c[S]["random"]["algorithms"].append("ML-KEM-1024"))
    mut("a self-test that is not a CAST", "cast must be a SEACHEST_CAST_* constant", lambda c: c[A]["SHA2-256"].__setitem__("cast", "SEACHEST_MAX_MESSAGE"))
    mut("an implementation file moved to another algorithm", "reaches lib/seachest/aes.cap",
        lambda c: (c[A]["AES-256-GCM"].__setitem__("implementation", ["gcm.cap"]), c[A]["SHA2-256"]["implementation"].append("aes.cap")))
    mut("a wrong key purpose", "keyPurpose must be 'authenticated-encryption'", lambda c: c[S]["aead"].__setitem__("keyPurpose", "key-establishment"))
    mut("a purpose outside the vocabulary", "is not one of", lambda c: c[S]["aead"].__setitem__("keyPurpose", "encryption"))
    mut("a hybrid composed of the wrong algorithms", "are not what seachest_sig_casts demands",
        lambda c: c["compositions"]["SEACHEST_SIG_HYBRID"].__setitem__("algorithms", ["ECDSA", "ML-KEM-1024"]))
    mut("an indicator that always approves", "indicator must list exactly", lambda c: c.__setitem__("indicator", ["always-approved"]))
    mut("another operational environment", "unknown operational environment", lambda c: c["release"].__setitem__("operationalEnvironments", ["windows"]))
    mut("open without the entropy source", "exactly when it reaches the entropy source",
        lambda c: (c[S]["open"]["algorithms"].remove("ENTROPY"), c[A]["HMAC_DRBG"]["uses"].remove("HMAC-SHA2")))
    mut("an algorithm that hides a dependency", "which no algorithm it uses implements", lambda c: c[A]["HMAC_DRBG"]["uses"].remove("HMAC-SHA2"))
    mut("an algorithm claiming a dependency it lacks", "whose files its code never reaches", lambda c: c[A]["AES-256-GCM"]["uses"].append("SHA2-256"))
    mut("a wrong min-entropy", "min-entropy 8 is not SC_ENTROPY_H", lambda c: c[A]["ENTROPY"]["strength"]["minEntropyPerSample"].__setitem__("value", 8))
    mut("a KDF with a claimed fixed strength", "takes its strength from the caller's input", lambda c: c[A]["HKDF"].__setitem__("strength", {"bits": 256}))
    mut("a curve the module does not offer", "are not the module's", lambda c: c[A]["ECDSA"].__setitem__("curves", ["P-384"]))
    return out


def main():
    with open(MANIFEST, "rb") as f:
        raw = f.read()
    m = json.loads(raw)
    with open(REGISTRATION) as f:
        registration = json.load(f)
    src = Source(LIB)
    errors = admit(m, src, registration)
    if errors:
        print("FAIL the Seachest policy manifest is not admitted:\n  " + "\n  ".join(errors))
        return 1
    if raw != canonical(m):
        print("FAIL docs/seachest/policy/manifest.json is not in canonical form (json.dumps(m, indent=2, sort_keys=True, ensure_ascii=True) and a newline)")
        return 1
    cases = broken(m)
    for what, bad, expect in cases:
        errs = admit(bad, src, registration)
        if not errs:
            print("FAIL a manifest with %s was admitted" % what)
            return 1
        if not any(expect in x for x in errs):
            print("FAIL a manifest with %s was refused, but not for that reason: %s" % (what, errs[:3]))
            return 1
    print("seachest policy manifest %s: %d algorithms, %d services covering all %d public functions, their self-tests, "
          "files, bounds, strengths and key purposes derived from lib/seachest/ and the CAVP registration; %d broken "
          "manifests refused, each for its reason" % (hashlib.sha256(raw).hexdigest()[:16], len(m["algorithms"]),
                                                      len(m["services"]), len(src.public), len(cases)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
