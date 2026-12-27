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

- Hashes. A service taking a hash selector lists exactly the hashes its guard accepts;
  otherwise every SHA-2 hash its api.cap code calls or names is listed, and its SHA-3
  functions are exactly those its algorithms are specified to use (FIPS 203, 204).
- Completeness. Every comparison that an api.cap function a service reaches makes on one of
  its own arguments (a length, an int other than a selector, or an int field compared for
  order) is stated, in one of three ways: a bound (a refusal); an approval condition (in a
  statement that decides an Ok result's approval, which the check finds by following the bool
  locals the Ok reads); or a control-flow comparison of that function ("controlFlow", with a
  reason), which may not be one that returns. Each stated one must be in the code, an
  approval condition in an approval statement, and a limit held in a local names every
  constant the local is set to.
- Fixed tables. Standards' revisions, each algorithm's standards, each registration's owner,
  the hybrids' kinds and bounds' units (from their names) are also recorded here, so a
  change to the manifest alone is refused.

Not derived, and so for review: the exact hash instances behind a self-test class that a
service only reaches inside an algorithm's files; a bound's "when" condition beyond its
presence on the comparison's line; and the call graph is read from source text (top-level
functions, comments removed, calls found by name).

Broken manifests, each with one mistake, must each be refused for the expected reason.

Usage: check.py [capstanc cc flags...]   (the arguments are accepted and ignored)
"""
import copy
import datetime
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
TOP = {"schema", "release", "standards", "algorithms", "infrastructure", "services", "compositions", "indicator", "retired",
       "controlFlow"}
RELEASE = {"module", "version", "operationalEnvironments", "effective"}
STANDARD = {"title", "revision"}
ALGORITHM = {"standards", "implementation", "cast", "strength", "registration", "uses"}
SERVICE = {"functions", "algorithms", "keyPurpose", "bounds"}
BOUND = {"subject", "refuse", "limit", "unit"}
BOUND_OPTIONAL = {"when"}
COMPOSITION = {"kind", "algorithms"}
RETIRED = {"retired", "reason", "replacement"}

# Vocabularies.
ENVIRONMENTS = {"capstan-native-linux-x86-64": "Capstan native backend, Linux x86-64"}
UNITS = {"bytes", "iterations", "invocations", "secrets"}
# A bound's unit follows from its name.
UNIT_OF_NAME = [(r"Bytes(Min|Max)?$", "bytes"), (r"^iterations(Min|Max)$", "iterations"), (r"^workMax$", "iterations"),
                (r"^invocationsPerKeyMax$", "invocations"), (r"Secrets(Min|Max)$", "secrets")]
REFUSALS = {"<", ">", "<=", ">=", "!=", "=="}
PURPOSES = {"message-authentication", "authenticated-encryption", "digital-signature", "key-establishment",
            "key-derivation", "password-based-key-derivation", "key-wrapping"}
INFRASTRUCTURE_ROLES = {"service-interface", "builtin-lowering", "self-test-driver", "known-answer-data",
                        "constant-time-and-zeroisation"}
CONTROL_REASONS = {"selects-a-limit", "selects-a-failure-scope", "selects-an-allowance-charge"}
# The functions whose comparisons may choose how far a failure reaches (a test handle's own
# deliberate failure stays local): reviewed here, not stated by the manifest alone.
FAILURE_SCOPE_FUNCTIONS = {"seachest_fail_from"}
# The functions that may choose how much of the module's allowance of live secrets a session is
# charged (the more of its own secrets and the floor set aside for it): reviewed here likewise.
ALLOWANCE_CHARGE_FUNCTIONS = {"seachest_session_charge"}
COMPOSITION_KINDS = {"all-must-verify", "one-kdf-over-both-secrets"}
RETIREMENT_REASONS = {"standard-withdrawn", "strength-insufficient", "superseded"}
# The algorithm each CAVP registration entry tests, and the standards each algorithm is
# specified by: a second, independent record, so a change to either side is seen.
REGISTRATION_OWNER = {"SHA2-256": "SHA2-256", "SHA2-384": "SHA2-384", "SHA2-512": "SHA2-512", "SHA3-256": "SHA3-256",
                      "SHA3-512": "SHA3-512", "HMAC-SHA2-256": "HMAC-SHA2", "HMAC-SHA2-384": "HMAC-SHA2",
                      "HMAC-SHA2-512": "HMAC-SHA2", "KDA-HKDF": "HKDF", "KDA-OneStep": "KDA-OneStep", "PBKDF": "PBKDF2", "ACVP-AES-GCM": "AES-256-GCM", "ACVP-AES-GMAC": "AES-256-GCM", "CMAC-AES": "AES-256-CMAC", "RSA": "RSA-SigVer",
                      "ctrDRBG": "CTR_DRBG", "ECDSA": "ECDSA", "KAS-ECC-SSC": "KAS-ECC-SSC", "ML-KEM": "ML-KEM-1024",
                      "ML-DSA": "ML-DSA-87", "ACVP-AES-KW": "AES-256-KW"}
STANDARDS_OF = {"SHA2-256": ["FIPS180-4", "SP800-57p1r5"], "SHA2-384": ["FIPS180-4", "SP800-57p1r5"],
                "SHA2-512": ["FIPS180-4", "SP800-57p1r5"], "SHA3-256": ["FIPS202", "SP800-57p1r5"],
                "SHA3-512": ["FIPS202", "SP800-57p1r5"], "SHAKE128": ["FIPS202", "SP800-57p1r5"],
                "SHAKE256": ["FIPS202", "SP800-57p1r5"], "HMAC-SHA2": ["FIPS198-1", "SP800-107r1"], "HKDF": ["SP800-56Cr2"],
                "KDA-OneStep": ["SP800-56Cr2"], "AES-256-CMAC": ["FIPS197", "SP800-38B"], "RSA-SigVer": ["FIPS186-5", "SP800-57p1r5"],
                "PBKDF2": ["SP800-132"], "AES-256-GCM": ["FIPS197", "SP800-38D"], "CTR_DRBG": ["FIPS197", "SP800-90Ar1"],
                "ENTROPY": ["SP800-90B"], "ECDSA": ["FIPS186-5", "SP800-186"], "KAS-ECC-SSC": ["SP800-56Ar3", "SP800-186"],
                "ML-KEM-1024": ["FIPS203"], "ML-DSA-87": ["FIPS204"],
                "AES-256-KW": ["FIPS197", "SP800-38F"]}
REVISIONS = {"FIPS180-4": "FIPS 180-4 (2015)", "FIPS202": "FIPS 202 (2015)", "FIPS198-1": "FIPS 198-1 (2008)",
             "SP800-107r1": "SP 800-107 Rev. 1 (2012)", "FIPS197": "FIPS 197-upd1 (2023)", "SP800-38D": "SP 800-38D (2007)",
             "SP800-90Ar1": "SP 800-90A Rev. 1 (2015)", "SP800-90B": "SP 800-90B (2018)", "SP800-132": "SP 800-132 (2010)",
             "SP800-56Cr2": "SP 800-56C Rev. 2 (2020)", "SP800-56Ar3": "SP 800-56A Rev. 3 (2018)",
             "FIPS186-5": "FIPS 186-5 (2023)", "SP800-186": "SP 800-186 (2023)", "FIPS203": "FIPS 203 (2024)",
             "FIPS204": "FIPS 204 (2024)", "SP800-57p1r5": "SP 800-57 Part 1 Rev. 5 (2020)",
             "SP800-38F": "SP 800-38F (2012)", "SP800-38B": "SP 800-38B (2005, updated 2016)"}
COMPOSITION_KIND_OF = {"SEACHEST_SIG_HYBRID": "all-must-verify", "SEACHEST_KEM_HYBRID": "one-kdf-over-both-secrets"}
# The SHA-3 family functions each algorithm is specified to use (FIPS 203 and 204), and the
# constructors of the hashes.
SHA3_FAMILY = {"SHA3-256", "SHA3-512", "SHAKE128", "SHAKE256"}
SHA2_FAMILY = {"SHA2-256", "SHA2-384", "SHA2-512"}
SPECIFIED_USES = {"ML-KEM-1024": {"SHA3-256", "SHA3-512", "SHAKE128", "SHAKE256"}, "ML-DSA-87": {"SHAKE128", "SHAKE256"}}
CONSTRUCTORS = {"sc_sha256": "SHA2-256", "sc_sha384": "SHA2-384", "sc_sha512": "SHA2-512"}
# Key types whose hash is chosen when the key is made, and the service that makes them.
KEY_HASH_CREATOR = {"SeachestMacKey": "mac-key"}
# Hash selectors: an api.cap constant naming a hash, and the algorithm it selects.
SELECTORS = {"SEACHEST_SHA256": "SHA2-256", "SEACHEST_SHA384": "SHA2-384", "SEACHEST_SHA512": "SHA2-512",
             "SEACHEST_SHA3_256": "SHA3-256", "SEACHEST_SHA3_512": "SHA3-512"}
# Each indicator condition, and the function and source text that implement it.
INDICATOR = {
    "builtin-production-build": ("seachest_builtins_approved", "seachest_test_build"),
    "service-production-build": ("seachest_approved", "seachest_test_build"),
    "handle-from-open": ("seachest_approved_core", "test_mode"),
    "integrity-verified": ("seachest_approved_core", "SEACHEST_INTEGRITY_VERIFIED"),
    "key-from-same-handle": ("seachest_key_refusal", "owner"),
    "builtins-within-registration": ("seachest_builtins_approved_core", "SEACHEST_PROCESS_UNREGISTERED"),
}
# Key handle types and the purpose a service that takes or returns one serves.
KEY_TYPES = {"SeachestMacKey": "message-authentication", "SeachestCmacKey": "message-authentication", "SeachestAeadKey": "authenticated-encryption",
             "SeachestSigningKey": "digital-signature", "SeachestKemKey": "key-establishment",
             "SeachestWrapKey": "key-wrapping", "SeachestSecret": "key-derivation"}
# Purposes of services that hold no key handle, from the algorithm that defines them.
KDF_PURPOSES = {"HKDF": "key-derivation", "KDA-OneStep": "key-derivation", "PBKDF2": "password-based-key-derivation",
                "RSA-SigVer": "digital-signature"}
# Security strengths (bits). SP 800-57 Part 1 Rev. 5 Tables 2 and 3: hash functions at their
# collision resistance; FIPS 202 for the XOFs at their stated strength; elliptic curves; AES-256
# (GCM and KW);
# CTR_DRBG at AES-256's strength; ML-KEM-1024 and ML-DSA-87 at category 5.
FIXED_STRENGTH = {"SHA2-256": 128, "SHA2-384": 192, "SHA2-512": 256, "SHA3-256": 128, "SHA3-512": 256,
                  "SHAKE128": 128, "SHAKE256": 256, "AES-256-GCM": 256, "AES-256-KW": 256, "AES-256-CMAC": 256, "CTR_DRBG": 256, "RSA-SigVer": 112,
                  "ML-KEM-1024": 256, "ML-DSA-87": 256}
CURVE_STRENGTH = {"P-256": 128, "P-384": 192}
CURVE_CONSTANTS = {"ECDSA": {"P-256": "SEACHEST_ECDSA_P256", "P-384": "SEACHEST_ECDSA_P384"},
                   "KAS-ECC-SSC": {"P-256": "SEACHEST_ECDH_P256", "P-384": "SEACHEST_ECDH_P384"}}
CALLER_INPUT = {"HKDF", "KDA-OneStep", "PBKDF2"}
ENTROPY = "ENTROPY"
ENTROPY_FILES = {"entropy.cap", "jitter.cap"}
MIN_STRENGTH = 112
# The self-test machinery: reached by every service, it runs self-tests, not services.
MACHINERY = {"seachest_ready", "seachest_run_cast", "seachest_fail", "seachest_cast_name"}


def unit_of_subject(subject):
    """What a bound's subject counts: invocations of a key, iterations, secret handles (the
    input and output lists of seachest_hkdf_secrets, and the number a session is asked to hold), else bytes."""
    if subject in ("inputs.len()", "parts.len()", "secrets"):
        return "secrets"
    if subject.endswith(".uses"):
        return "invocations"
    if subject == "iterations":
        return "iterations"
    return "bytes"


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
    if set(lim) in ({"constant", "value"}, {"constant", "value", "per"}):
        if not is_str(lim["constant"]) or not is_int(lim["value"]):
            e.append("%s: a constant limit needs a name and an integer value" % where)
        if "per" in lim and not is_str(lim["per"]):
            e.append("%s: per must name the divisor" % where)
    elif set(lim) == {"local", "values"}:
        if not is_str(lim["local"]) or not isinstance(lim["values"], list) or len(lim["values"]) < 2 \
                or not all(isinstance(v, dict) and set(v) == {"constant", "value"} and is_str(v["constant"]) and is_int(v["value"]) for v in lim["values"]):
            e.append("%s: a local limit needs its name and every constant it is set to" % where)
    elif set(lim) == {"literal"}:
        if not is_int(lim["literal"]):
            e.append("%s: a literal limit must be an integer" % where)
    elif set(lim) == {"expression"}:
        if not is_str(lim["expression"]):
            e.append("%s: an expression limit must be source text" % where)
    else:
        e.append("%s: limit must be {constant, value[, per]}, {local, values}, {literal} or {expression}" % where)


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
        elif r["effective"] > datetime.date.today().isoformat():
            e.append("release.effective %s is in the future" % r["effective"])
        elif r["effective"] < "2024-08-13":
            e.append("release.effective %s is before FIPS 203 and 204 (2024-08-13), which the release implements" % r["effective"])
    stds = m["standards"] if isinstance(m["standards"], dict) else {}
    if not stds:
        e.append("standards is not a non-empty object")
    for k, s in stds.items():
        if fields(e, "standard " + k, s, STANDARD) and not (is_str(s["title"]) and is_str(s["revision"])):
            e.append("standard %s has an empty title or revision" % k)
        elif k not in REVISIONS:
            e.append("standard %s is not one this check knows" % k)
        elif s["revision"] != REVISIONS[k]:
            e.append("standard %s: revision %r is not %r" % (k, s["revision"], REVISIONS[k]))
    algs = m["algorithms"] if isinstance(m["algorithms"], dict) else {}
    if not algs:
        e.append("algorithms is not a non-empty object")
    used_std = set()
    for k, a in algs.items():
        if not fields(e, "algorithm " + k, a, ALGORITHM, {"curves"}):
            continue
        if not is_strs(a["standards"]) or not a["standards"]:
            e.append("algorithm %s: standards is not a non-empty list" % k)
        elif k in STANDARDS_OF and sorted(a["standards"]) != sorted(STANDARDS_OF[k]):
            e.append("algorithm %s: standards must be %s" % (k, STANDARDS_OF[k]))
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
        if not fields(e, "service " + k, sv, SERVICE, {"approved", "stateOnly", "approval"}):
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
        if "approval" in sv:
            if not isinstance(sv["approval"], dict) or not sv["approval"]:
                e.append("service %s: approval is not a non-empty object" % k)
            else:
                for an, b in sv["approval"].items():
                    where = "approval %s.%s" % (k, an)
                    if not fields(e, where, b, {"subject", "accept", "limit", "unit"}, BOUND_OPTIONAL):
                        continue
                    if b["accept"] not in REFUSALS:
                        e.append("%s: accept must be one of %s" % (where, sorted(REFUSALS)))
                    want_unit = [u for pat, u in UNIT_OF_NAME if re.search(pat, an)]
                    if not want_unit or want_unit[0] != b["unit"]:
                        e.append("%s: its name does not say its unit %s" % (where, b["unit"]))
                    if not is_str(b["subject"]) or unit_of_subject(b["subject"]) != b["unit"]:
                        e.append("%s: its subject is measured in %s" % (where, unit_of_subject(b["subject"]) if is_str(b["subject"]) else "?"))
                    check_limit(e, where, b["limit"])
        for bn, b in sv["bounds"].items():
            where = "bound %s.%s" % (k, bn)
            if not fields(e, where, b, BOUND, BOUND_OPTIONAL):
                continue
            if "when" in b and not is_str(b["when"]):
                e.append("%s: when is not source text" % where)
            want_unit = [u for pat, u in UNIT_OF_NAME if re.search(pat, bn)]
            by_subject = unit_of_subject(b["subject"]) if is_str(b["subject"]) else None
            if not want_unit:
                e.append("%s: its name does not say its unit" % where)
            elif b["unit"] != want_unit[0]:
                e.append("%s: unit must be %s" % (where, want_unit[0]))
            elif by_subject != b["unit"]:
                e.append("%s: its subject %s is measured in %s, not %s" % (where, b["subject"], by_subject, b["unit"]))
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
            elif k in COMPOSITION_KIND_OF and c["kind"] != COMPOSITION_KIND_OF[k]:
                e.append("composition %s: kind must be %s" % (k, COMPOSITION_KIND_OF[k]))
            if not is_strs(c["algorithms"]) or len(c["algorithms"]) < 2:
                e.append("composition %s needs at least two algorithms" % k)
            else:
                for a in c["algorithms"]:
                    if a not in algs:
                        e.append("composition %s uses unknown algorithm %s" % (k, a))
    if not is_strs(m["indicator"]) or set(m["indicator"]) != set(INDICATOR):
        e.append("indicator must list exactly the conditions %s" % sorted(INDICATOR))
    cf = m["controlFlow"]
    if not isinstance(cf, list):
        e.append("controlFlow is not a list")
    else:
        for i, c in enumerate(cf):
            if fields(e, "controlFlow[%d]" % i, c, {"function", "subject", "compare", "limit", "reason"}):
                if not all(is_str(c[x]) for x in ("function", "subject", "limit")) or c["compare"] not in REFUSALS:
                    e.append("controlFlow[%d] must name a function, a subject, a comparison and a limit" % i)
                if c["reason"] not in CONTROL_REASONS:
                    e.append("controlFlow[%d]: reason must be one of %s" % (i, sorted(CONTROL_REASONS)))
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
                one = re.match(r"^(private\s+)?[A-Za-z][A-Za-z0-9_<>, ?]*\s([a-z][a-z0-9_]*)\((.*)\)\s*\{.*\}\s*$", lines[i])
                if one:
                    self.funcs[one.group(2)] = (fn, re.sub(r"//.*", "", lines[i]))
                    if fn == "api.cap" and not one.group(1) and one.group(2).startswith("seachest_"):
                        self.public.add(one.group(2))
                    i += 1
                    continue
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
        return lim["constant"] + (" / " + lim["per"] if "per" in lim else "")
    if "literal" in lim:
        return str(lim["literal"])
    if "local" in lim:
        return lim["local"]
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
        if k in SPECIFIED_USES and set(a["uses"]) & SHA3_FAMILY != SPECIFIED_USES[k]:
            e.append("algorithm %s must use the SHA-3 functions %s" % (k, sorted(SPECIFIED_USES[k])))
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
        # stateOnly: exactly the algorithms needed to cover what the run algorithms leave.
        run = set(sv["algorithms"])
        todo = list(run)
        while todo:
            for u in algs[todo.pop()]["uses"]:
                if u not in run:
                    run.add(u)
                    todo.append(u)
        covered = set(m["infrastructure"])
        for a in run:
            covered |= set(algs[a]["implementation"])
        for a in sv.get("stateOnly", []):
            if not set(algs[a]["implementation"]) & (files - covered):
                e.append("service %s lists %s as stateOnly, but reaches none of its files beyond what it runs" % (k, a))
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
            pat = (r"(?<![A-Za-z0-9_.])" + re.escape(b["subject"]) + r"\s*" + re.escape(b["refuse"]) + r"\s*"
                   + re.escape(limit_text(lim)) + r"\s*(\)|\|\||&&)")
            lines = [ln for ln in text.split("\n") if re.search(pat, ln) and ("when" not in b or b["when"] in ln)]
            if lines and "when" not in b and all(re.search(r"\bkind\s*[!=]=", ln) for ln in lines):
                e.append("bound %s.%s applies only for some kinds; state its condition with when" % (k, bn))
            if not lines:
                e.append("bound %s.%s: no function the service reaches refuses %s %s %s%s"
                         % (k, bn, b["subject"], b["refuse"], limit_text(lim), " when " + b["when"] if "when" in b else ""))
        approval_text = []
        for g in reach:
            if src.funcs[g][0] == "api.cap":
                approval_text += approval_segments(src.funcs[g][1])
        for an, b in sv.get("approval", {}).items():
            lim = b["limit"]
            if "local" in lim:
                assigned = set()
                for g in reach:
                    if src.funcs[g][0] == "api.cap":
                        if re.search(r"\b" + re.escape(lim["local"]) + r"\s*(\+\+|--)", src.funcs[g][1]):
                            assigned.add("<++ or -->")
                        for mt in re.finditer(r"\b" + re.escape(lim["local"]) + r"\s*([+\-*/%&|^]?=)(?!=)\s*([^;]*);", src.funcs[g][1]):
                            op, rhs = mt.group(1), mt.group(2).strip()
                            if op != "=" or not re.fullmatch(r"[A-Z][A-Z0-9_]*", rhs):
                                assigned.add("<%s %s>" % (op, rhs))
                            else:
                                assigned.add(rhs)
                named = {v["constant"] for v in lim["values"]}
                if assigned != named:
                    e.append("approval %s.%s: %s is set to %s, not %s" % (k, an, lim["local"], sorted(assigned), sorted(named)))
                for v in lim["values"]:
                    if src.consts.get(v["constant"]) != v["value"]:
                        e.append("approval %s.%s: %s is %r, not %r" % (k, an, v["constant"], src.consts.get(v["constant"]), v["value"]))
            if "constant" in lim and src.consts.get(lim["constant"]) != lim["value"]:
                e.append("approval %s.%s: %s is %r, not %r" % (k, an, lim["constant"], src.consts.get(lim["constant"]), lim["value"]))
            pat = (r"(?<![A-Za-z0-9_.])" + re.escape(b["subject"]) + r"\s*" + re.escape(b["accept"]) + r"\s*"
                   + re.escape(limit_text(lim)) + r"\s*(\)|\|\||&&|;|$)")
            if not any(re.search(pat, seg) and ("when" not in b or b["when"] in seg) for seg in approval_text):
                e.append("approval %s.%s: no approval condition the service reaches is %s %s %s"
                         % (k, an, b["subject"], b["accept"], limit_text(lim)))
        e += completeness_errors(k, sv, src, m)
        e += hash_errors(k, sv, src)
        e += purpose_errors(k, sv, src)
    # For each function, the locals that limit a bound or approval of a service reaching it,
    # with the comparisons that use them.
    limit_locals = {}
    for sv in m["services"].values():
        reach_sv = src.closure([f for f in sv["functions"] if f in src.funcs])
        for b in list(sv["bounds"].values()) + list(sv.get("approval", {}).values()):
            if "local" in b["limit"]:
                op = b.get("refuse", b.get("accept"))
                for g in reach_sv:
                    limit_locals.setdefault(g, {}).setdefault(b["limit"]["local"], set()).add(b["subject"] + " " + op + " " + b["limit"]["local"])
    for c in m["controlFlow"]:
        where = "controlFlow: %s's %s %s %s" % (c["function"], c["subject"], c["compare"], c["limit"])
        if c["reason"] == "selects-a-failure-scope" and c["function"] not in FAILURE_SCOPE_FUNCTIONS:
            e.append("%s: only %s select a failure scope" % (where, sorted(FAILURE_SCOPE_FUNCTIONS)))
        if c["reason"] == "selects-an-allowance-charge" and c["function"] not in ALLOWANCE_CHARGE_FUNCTIONS:
            e.append("%s: only %s select an allowance charge" % (where, sorted(ALLOWANCE_CHARGE_FUNCTIONS)))
        body = src.funcs.get(c["function"], ("", ""))[1]
        pat = (r"(?<![A-Za-z0-9_.])" + re.escape(c["subject"]) + r"\s*" + re.escape(c["compare"]) + r"\s*"
               + re.escape(c["limit"]) + r"\s*(\)|\|\||&&|;|$)")
        lines = [ln for ln in body.split("\n") if ln.strip()]
        hits = [i for i, ln in enumerate(lines) if re.search(pat, ln)]
        if not hits:
            e.append("%s: the function makes no such comparison" % where)
        appr = " ".join(approval_segments(body))
        if re.search(pat, appr):
            e.append("%s decides approval, so it must be an approval condition" % where)
        for i in hits:
            blk = if_block(lines, i)
            if blk is None:
                if c["reason"] == "selects-a-limit":
                    e.append("%s: a comparison that selects a limit must be an if's condition" % where)
                continue
            if re.search(r"\breturn\b|\.Error\(|\.Ok\(|\bseachest_fail\(", blk):
                e.append("%s: its if returns, fails or gives a result, so it is a refusal or an approval, not control flow" % where)
            if c["reason"] == "selects-a-limit":
                body_part = blk[blk.index("{"):] if "{" in blk else ""
                set_names = set(re.findall(r"\b([a-z_][a-z0-9_]*)\s*=(?!=)", body_part))
                mine = limit_locals.get(c["function"], {})
                if not set_names or not set_names <= set(mine):
                    e.append("%s: selects-a-limit must only set locals that limit a bound or approval of a service reaching %s" % (where, c["function"]))
                    continue
                for name in set_names:
                    if not re.search(r"\bint\s+" + name + r"\s*=", body):
                        e.append("%s: %s is not declared in %s" % (where, name, c["function"]))
                    # read nowhere but in the stated limit comparisons
                    rest = re.sub(r"\b" + name + r"\s*=(?!=)", "", body)
                    rest = re.sub(r"\bint\s+" + name + r"\b", "", rest)
                    for use in mine[name]:
                        rest = re.sub(r"\s*".join(re.escape(t) for t in use.split(" ")), "", rest)
                    if re.search(r"\b" + name + r"\b", rest):
                        e.append("%s: %s is read other than in its stated limit" % (where, name))
    for f in sorted(src.public - listed):
        e.append("public function %s of api.cap is in no service" % f)
    e += composition_errors(m, src)
    for cond in m["indicator"]:
        fn, token = INDICATOR[cond]
        if fn not in src.funcs or not re.search(r"\b" + re.escape(token) + r"\b", src.funcs[fn][1]):
            e.append("indicator condition %s is not tested in %s" % (cond, fn))
    e += registration_errors(m, registration)
    return e


def params(header):
    mt = re.search(r"\((.*)\)", header)
    out = {}
    if mt:
        for p in mt.group(1).split(","):
            parts = p.strip().split()
            if len(parts) >= 2:
                out[parts[-1]] = " ".join(parts[:-1])
    return out


def if_block(lines, i):
    """The text of the if statement whose condition is on lines[i]: its condition and its block
    (with any else), as one string; None if lines[i] is not in an if condition."""
    start = i
    while start >= 0 and not re.search(r"\bif\s*\(", lines[start]):
        if lines[start].rstrip().endswith((";", "{", "}")) and start != i:
            return None
        start -= 1
    if start < 0:
        return None
    text, depth, opened = [], 0, False
    for x in range(start, len(lines)):
        text.append(lines[x])
        for ch in lines[x]:
            if ch == "{":
                depth += 1
                opened = True
            elif ch == "}":
                depth -= 1
        if opened and depth <= 0:
            # an else continues the statement
            nxt = lines[x + 1].strip() if x + 1 < len(lines) else ""
            if lines[x].strip().startswith("}") and "else" in lines[x] or nxt.startswith("else"):
                opened = False
                continue
            break
    return " ".join(t.strip() for t in text)


def approval_segments(body):
    """The text that decides an Ok result's approval: the Ok lines themselves, and every
    statement that sets a bool local they read, or that a bool so read is built from (followed
    transitively), each statement as one line."""
    lines = [ln for ln in body.split("\n")[1:] if ln.strip()]
    stmts = []
    i = 0
    while i < len(lines):
        j = i
        while not lines[j].rstrip().endswith((";", "{", "}")) and j + 1 < len(lines):
            j += 1
        stmts.append(" ".join(x.strip() for x in lines[i:j + 1]).strip())
        i = j + 1
    out = [st for st in stmts if ".Ok(" in st]
    names = set()
    changed = True
    while changed:
        changed = False
        text = " ".join(out)
        for st in stmts:
            mt = re.match(r"(?:bool\s+)?([a-z_][a-z0-9_]*)\s*(?:=|&=|\|=)(?!=)", st)
            if not mt or st in out:
                continue
            name = mt.group(1)
            declared = any(re.match(r"bool\s+" + name + r"\b", x) for x in stmts)
            if declared and re.search(r"\b" + name + r"\b", text):
                out.append(st)
                names.add(name)
                changed = True
        # an if whose block sets a followed bool decides approval through its condition
        for idx, ln in enumerate(lines):
            if re.search(r"\bif\s*\(", ln):
                blk = if_block(lines, idx)
                if blk and blk not in out and any(re.search(r"[{;]\s*" + n + r"\s*(=|&=|\|=)(?!=)", blk) for n in names):
                    out.append(blk)
                    changed = True
    return out


COMPARISON = (r"(?<![A-Za-z0-9_.])([a-z_][a-z0-9_]*)(\.len\(\)|\.[a-z_]+)?\s*(<=|>=|<|>|!=)(?![<>=])\s*"
              r"([^()|&;{]+?(?:\([^()]*\))?[^()|&;{]*?)\s*(?=\)|\|\||&&|;|$)")


def caller_comparisons(text, ps):
    """(subject, comparison, limit) for each comparison in text on a caller's argument."""
    out = []
    for mt in re.finditer(COMPARISON, text):
        name, tail, op, lim = mt.group(1), mt.group(2), mt.group(3), mt.group(4).strip()
        if name not in ps or name in ("alg", "kind"):
            continue
        if tail is None and ps[name] != "int":
            continue
        if tail not in (None, ".len()") and op in ("!=", "=="):
            continue
        out.append((name + (tail or ""), op, lim))
    return out


def call_args(text, name):
    """The argument lists (top-level comma-separated texts) of each call of name in text."""
    out = []
    for mt in re.finditer(r"\b" + re.escape(name) + r"\s*\(", text):
        depth, i, start, args = 1, mt.end(), mt.end(), []
        while i < len(text) and depth > 0:
            ch = text[i]
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
                if depth == 0:
                    args.append(text[start:i].strip())
                    break
            elif ch == "," and depth == 1:
                args.append(text[start:i].strip())
                start = i + 1
            i += 1
        out.append(args)
    return out


def fixed_params(src, reach, f):
    """The parameters of the private function f that every call of it within reach passes a
    literal or a named constant: no caller chooses them, so they are not a caller's argument."""
    body = src.funcs[f][1]
    if not body.lstrip().startswith("private"):
        return set()
    names = list(params(body.split("\n", 1)[0]).keys())
    calls = []
    for g in reach:
        if g != f:
            calls += call_args(src.funcs[g][1], f)
    if not calls:
        return set()
    def literal(a):
        # a number, or one of the module's own constants (a local merely spelt in capitals is not)
        return bool(re.fullmatch(r"-?(0x[0-9A-Fa-f]+|[0-9]+)", a)) or a in src.consts

    rest = body.split("\n", 1)[1] if "\n" in body else ""
    fixed = set()
    for idx, nm in enumerate(names):
        # a parameter the helper assigns to is no longer the value its callers passed
        assigned = re.search(r"(?<![A-Za-z0-9_.])" + nm + r"\s*([-+*/%&|^]|<<|>>|>>>)?=(?!=)|(\+\+|--)\s*" + nm + r"\b|\b" + nm + r"\s*(\+\+|--)", rest)
        if assigned:
            continue
        if all(idx < len(a) and literal(a[idx]) for a in calls):
            fixed.add(nm)
    return fixed


def completeness_errors(k, sv, src, m):
    """Every comparison that a function of api.cap the service reaches makes on one of its own
    arguments (a length, an int other than a selector, or an int field compared for order) is
    stated: as a bound (a refusal), an approval condition, or a control-flow comparison of
    that function (manifest "controlFlow"). A stated bound may not be an approval condition."""
    e = []
    stated = {(b["subject"], b["refuse"], limit_text(b["limit"])) for b in sv["bounds"].values()}
    approved = {(b["subject"], b["accept"], limit_text(b["limit"])) for b in sv.get("approval", {}).values()}
    reach = src.closure([f for f in sv["functions"] if f in src.funcs])
    for f in sorted(reach):
        if src.funcs[f][0] != "api.cap":
            continue
        body = src.funcs[f][1]
        ps = params(body.split("\n", 1)[0])
        for nm in fixed_params(src, reach, f):
            ps.pop(nm, None)
        controls = {(c["subject"], c["compare"], c["limit"]) for c in m["controlFlow"] if c["function"] == f}
        appr = " ".join(approval_segments(body))
        for c in caller_comparisons(body.split("\n", 1)[1] if "\n" in body else body, ps):
            if c in stated or c in approved or c in controls:
                if c in stated and c not in approved and c in caller_comparisons(appr, ps) and c not in controls:
                    e.append("service %s: %s decides approval with %s %s %s, which is stated as a bound" % ((k, f) + c))
                continue
            e.append("service %s: %s compares %s %s %s, which is no stated bound, approval condition or control-flow comparison" % ((k, f) + c))
    return e


src_manifest = [None]


def algs_uses(m, a):
    return m["algorithms"][a]["uses"] if a in m["algorithms"] else []


def hash_errors(k, sv, src):
    """A service whose functions take a hash selector lists exactly the hashes they accept."""
    accepted = set()
    takes = False
    m = src_manifest[0]
    for f in sv["functions"]:
        if f not in src.funcs:
            continue
        body = src.funcs[f][1]
        header = body.split("\n", 1)[0]
        # A function taking a key whose hash its creator chose accepts what the creator does.
        for ty, creator in KEY_HASH_CREATOR.items():
            if re.search(r"\b" + ty + r"\s+key\b", header) and "key.alg" in body and creator in m["services"]:
                takes = True
                accepted |= {c for c, a in SELECTORS.items() if a in m["services"][creator]["algorithms"]}
        if "int alg" not in header:
            continue
        takes = True
        found = set(re.findall(r"\balg\s*[!=]=\s*(SEACHEST_SHA[0-9_]+)\b", body))
        if "seachest_sha2_alg(alg)" in body:
            found |= set(re.findall(r"\b(SEACHEST_SHA[0-9_]+)\b", src.funcs["seachest_sha2_alg"][1]))
        accepted |= found
    if takes:
        want = {SELECTORS[c] for c in accepted if c in SELECTORS}
        have = {a for a in sv["algorithms"] if a in SHA2_FAMILY | SHA3_FAMILY}
        if want != have:
            return ["service %s accepts the hashes %s, but lists %s" % (k, sorted(want), sorted(have))]
        return []
    e = []
    # Without a selector: the SHA-3 family is what the listed algorithms are specified to use,
    # and every SHA-2 hash the service's own api.cap code calls or names is listed.
    sha3 = set()
    for a in sv["algorithms"]:
        sha3 |= SPECIFIED_USES.get(a, set())
    listed3 = set(sv["algorithms"]) & SHA3_FAMILY
    reach = src.closure([f for f in sv["functions"] if f in src.funcs])
    if "ALL" in src.casts(reach):
        return []
    if listed3 != sha3:
        e.append("service %s lists the SHA-3 functions %s, but its algorithms use %s" % (k, sorted(listed3), sorted(sha3)))
    used2 = set()
    for g in reach:
        if src.funcs[g][0] != "api.cap":
            continue
        body = src.funcs[g][1]
        used2 |= {CONSTRUCTORS[x] for x in re.findall(r"\b(sc_sha[0-9]+)\(", body) if x in CONSTRUCTORS}
        used2 |= {SELECTORS[x] for x in re.findall(r"\b(SEACHEST_SHA[0-9]+)\b", body) if x in SELECTORS and SELECTORS[x] in SHA2_FAMILY}
    for a in sorted(used2 - set(sv["algorithms"])):
        e.append("service %s uses %s, which it does not list" % (k, a))
    # ...and every SHA-2 hash it lists is one it uses, directly or through its algorithms.
    via = set()
    todo = [x for x in sv["algorithms"] if x not in SHA2_FAMILY]
    seen = set()
    while todo:
        x = todo.pop()
        if x in seen:
            continue
        seen.add(x)
        via |= set(algs_uses(src_manifest[0], x))
        todo += list(algs_uses(src_manifest[0], x))
    for a in sorted((set(sv["algorithms"]) & SHA2_FAMILY) - used2 - via):
        e.append("service %s lists %s, which neither it nor its algorithms use" % (k, a))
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
        try:
            want = 8 * m["services"]["mac-key"]["bounds"]["keyBytesMin"]["limit"]["value"]
        except (KeyError, TypeError):
            return ["algorithm %s: its strength rests on the mac-key service's keyBytesMin bound, which is missing" % k]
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


def registration_name(a):
    """A registration entry's name: its algorithm, and for KDA (one algorithm name, several
    KDFs) its mode as well, as the manifest's algorithms list them."""
    return a["algorithm"] + ("-" + a["mode"] if a["algorithm"] == "KDA" else "")


def registration_errors(m, registration):
    e = []
    owner = {}
    for k, a in m["algorithms"].items():
        for name in a["registration"]:
            if name in owner:
                e.append("registration algorithm %s belongs to both %s and %s" % (name, owner[name], k))
            owner[name] = k
    for name, k in owner.items():
        if REGISTRATION_OWNER.get(name) != k:
            e.append("registration %s is %s's, not %s's" % (name, REGISTRATION_OWNER.get(name), k))
    names = {registration_name(a) for a in registration["algorithms"]}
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
            elif name == "ACVP-AES-KW":
                # The wrap services use a 256-bit KEK and the forward cipher to wrap, on a payload
                # of the wrapped key less one semiblock, which the registered range must cover.
                if a["keyLen"] != [8 * bound(m, "wrap-key", "keyBytes")]:
                    e.append("registration AES-KW keyLen %s is not the policy's key size" % a["keyLen"])
                if a["kwCipher"] != ["cipher"]:
                    e.append("registration AES-KW kwCipher %s is not the module's (the forward cipher wraps)" % a["kwCipher"])
                used = 8 * (bound(m, "wrap-key", "wrappedBytes") - 8)
                if not any(rg["min"] <= used <= rg["max"] and (used - rg["min"]) % rg["increment"] == 0 for rg in a["payloadLen"]):
                    e.append("registration AES-KW payloadLen does not cover the services' %d-bit payload" % used)
            elif name == "PBKDF":
                for cap in a["capabilities"]:
                    hashes = {"SHA2-" + h.split("-")[-1] for h in cap["hmacAlg"]}
                    listed = {x for x in m["services"]["pbkdf2"]["algorithms"] if x in SELECTORS.values()}
                    if hashes != listed:
                        e.append("registration PBKDF hashes %s are not the policy's %s" % (sorted(hashes), sorted(listed)))
                    max_key = max(rg["max"] for rg in cap["keyLen"]) // 8
                    blocks = -(-max_key // 32)
                    for rg in cap["iterationCount"]:
                        within("PBKDF iterationCount", rg["min"], rg["max"], bound(m, "pbkdf2", "iterationsMin"), bound(m, "pbkdf2", "workMax") // blocks)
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
    src_manifest[0] = m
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
    mut("an algorithm citing an unknown standard", "standards must be", lambda c: c[A]["SHA2-256"]["standards"].append("FIPS180-2"))
    mut("a bound off by its constant", "but SEACHEST_MIN_MAC_KEY is 14", lambda c: c[S]["mac-key"]["bounds"]["keyBytesMin"]["limit"].__setitem__("value", 8))
    mut("a bound naming another constant of the same value", "no function the service reaches refuses key.len() < SEACHEST_MIN_MAC_KEY_X",
        lambda c: c[S]["mac-key"]["bounds"]["keyBytesMin"]["limit"].__setitem__("constant", "SEACHEST_MIN_MAC_KEY_X"))
    mut("a bound the code does not enforce", "no function the service reaches refuses msg.len() > 1024",
        lambda c: c[S]["mac"]["bounds"]["messageBytesMax"].__setitem__("limit", {"literal": 1024}))
    mut("a key-wrapping key size the KW registration does not test", "registration AES-KW keyLen [256] is not the policy's key size",
        lambda c: c[S]["wrap-key"]["bounds"]["keyBytes"]["limit"].__setitem__("literal", 16))
    mut("a wrapped-key size outside the KW registration", "registration AES-KW payloadLen does not cover the services' 4152-bit payload",
        lambda c: c[S]["wrap-key"]["bounds"]["wrappedBytes"]["limit"].__setitem__("value", 527))
    mut("key wrapping without its self-test", "demands self-test SEACHEST_CAST_KW",
        lambda c: c[S]["aead-wrap"]["algorithms"].remove("AES-256-KW"))
    mut("a public function in no service", "public function seachest_mac_verify", lambda c: c[S]["mac"]["functions"].remove("seachest_mac_verify"))
    mut("a function in two services", "function seachest_mac is in services", lambda c: c[S]["random"]["functions"].append("seachest_mac"))
    mut("a function api.cap does not define", "seachest_random_unchecked, which is not a public function", lambda c: c[S]["random"]["functions"].append("seachest_random_unchecked"))
    mut("an unclaimed lib/seachest/ file", "lib/seachest/ct.cap is claimed by no algorithm", lambda c: c["infrastructure"].pop("ct.cap"))
    mut("a registration nobody owns", "registration algorithm KDA-HKDF belongs to no manifest algorithm", lambda c: c[A]["HKDF"].__setitem__("registration", []))
    mut("a wrong version", "is not SEACHEST_VERSION", lambda c: c["release"].__setitem__("version", "9.9.9"))
    mut("a service marked approved: true", "approved may only be given as false", lambda c: c[S]["digest"].__setitem__("approved", True))
    mut("a strength below 112 bits", "strength below 112 bits", lambda c: c[A]["SHA2-256"]["strength"].__setitem__("bits", 80))
    mut("an overstated strength", "strength must be 128 bits", lambda c: c[A]["ECDSA"]["strength"].__setitem__("bits", 256))
    mut("a retired algorithm still in the release", "is still an algorithm of the release",
        lambda c: c["retired"].__setitem__("SHA2-256", {"retired": "2026-01-01", "reason": "superseded", "replacement": "SHA2-512"}))
    mut("a policy bound tighter than the registration", "below the policy's 2000",
        lambda c: c[S]["pbkdf2"]["bounds"]["iterationsMin"].__setitem__("limit", {"literal": 2000}))
    mut("sign without the DRBG", "demands self-test SEACHEST_CAST_DRBG", lambda c: c[S]["sign"]["algorithms"].remove("CTR_DRBG"))
    mut("sign without ML-DSA", "demands self-test SEACHEST_CAST_MLDSA", lambda c: c[S]["sign"]["algorithms"].remove("ML-DSA-87"))
    mut("kem without the one-step KDF", "demands self-test SEACHEST_CAST_KDA", lambda c: c[S]["kem"]["algorithms"].remove("KDA-OneStep"))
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
        lambda c: c[S]["open"]["algorithms"].remove("ENTROPY"))
    mut("an algorithm that hides a dependency", "which no algorithm it uses implements", lambda c: c[A]["HKDF"]["uses"].remove("HMAC-SHA2"))
    mut("an algorithm claiming a dependency it lacks", "whose files its code never reaches", lambda c: c[A]["AES-256-GCM"]["uses"].append("SHA2-256"))
    mut("a wrong min-entropy", "min-entropy 8 is not SC_ENTROPY_H", lambda c: c[A]["ENTROPY"]["strength"]["minEntropyPerSample"].__setitem__("value", 8))
    mut("a KDF with a claimed fixed strength", "takes its strength from the caller's input", lambda c: c[A]["HKDF"].__setitem__("strength", {"bits": 256}))
    mut("a curve the module does not offer", "are not the module's", lambda c: c[A]["ECDSA"].__setitem__("curves", ["P-384"]))
    mut("a refusal left out of the bounds", "length > SEACHEST_MAX_DERIVED, which is no stated bound", lambda c: c[S]["hkdf"]["bounds"].pop("outputBytesMax"))
    mut("a service's bounds all dropped", "msg.len() > SEACHEST_MAX_MESSAGE, which is no stated bound", lambda c: c[S]["mac"].__setitem__("bounds", {}))
    mut("the test handles' bounds dropped", "entropy.len() < 32, which is no stated bound", lambda c: c[S]["test-handles"].__setitem__("bounds", {}))
    mut("a wrong unit", "unit must be bytes", lambda c: c[S]["mac"]["bounds"]["messageBytesMax"].__setitem__("unit", "iterations"))
    mut("SHA2-512 for SHA2-384 in sign", "uses SHA2-384, which it does not list",
        lambda c: (c[S]["sign"]["algorithms"].remove("SHA2-384"), c[S]["sign"]["algorithms"].append("SHA2-512")))
    mut("a SHA-3 function sign does not use", "lists the SHA-3 functions", lambda c: c[S]["sign"]["algorithms"].append("SHA3-512"))
    mut("a hash digest accepts left out", "accepts the hashes", lambda c: c[S]["digest"]["algorithms"].remove("SHA3-512"))
    mut("a hash pbkdf2 refuses listed", "accepts the hashes", lambda c: c[S]["pbkdf2"]["algorithms"].append("SHA2-384"))
    mut("two registrations swapped", "registration SHA2-384 is SHA2-384's",
        lambda c: (c[A]["SHA2-384"].__setitem__("registration", ["SHA2-512"]), c[A]["SHA2-512"].__setitem__("registration", ["SHA2-384"])))
    mut("the HMAC registrations on SHA2-512", "is HMAC-SHA2's",
        lambda c: (c[A]["SHA2-512"]["registration"].extend(c[A]["HMAC-SHA2"]["registration"]), c[A]["HMAC-SHA2"].__setitem__("registration", [])))
    mut("an older revision of a standard", "revision", lambda c: c["standards"]["FIPS186-5"].__setitem__("revision", "FIPS 186-4 (2013)"))
    mut("a stateOnly algorithm the service never touches", "lists ML-KEM-1024 as stateOnly", lambda c: c[S]["status"]["stateOnly"].append("ML-KEM-1024"))
    mut("a SHA-3 function dropped from ML-KEM's uses", "must use the SHA-3 functions", lambda c: c[A]["ML-KEM-1024"]["uses"].remove("SHA3-512"))
    mut("a hybrid of the wrong kind", "kind must be all-must-verify", lambda c: c["compositions"]["SEACHEST_SIG_HYBRID"].__setitem__("kind", "one-kdf-over-both-secrets"))
    mut("an effective date before the standards", "is before FIPS 203", lambda c: c["release"].__setitem__("effective", "1999-01-01"))
    mut("a SHA-2 hash open never uses", "lists SHA2-384, which neither it nor its algorithms use", lambda c: c[S]["open"]["algorithms"].append("SHA2-384"))
    mut("a SHAKE function digest does not accept", "accepts the hashes", lambda c: c[S]["digest"]["algorithms"].append("SHAKE128"))
    mut("a conditional bound without its condition", "state its condition with when", lambda c: c[S]["sign"]["bounds"]["ecdsaContextBytes"].pop("when"))
    mut("a bound renamed to dodge its unit", "is measured in bytes", lambda c: c[S]["mac"]["bounds"].__setitem__("iterationsMax", dict(c[S]["mac"]["bounds"].pop("messageBytesMax"), unit="iterations")))
    mut("the GCM invocation limit dropped", "key.uses >= SEACHEST_GCM_MAX_USES, which is no stated bound", lambda c: c[S]["aead"]["bounds"].pop("invocationsPerKeyMax"))
    mut("a bound in a private helper dropped", "info.len() > SEACHEST_MAX_INFO, which is no stated bound", lambda c: c[S]["kem"]["bounds"].pop("infoBytesMax"))
    mut("an effective date in the future", "is in the future", lambda c: c["release"].__setitem__("effective", "2099-01-01"))
    mut("the HMAC key minimum dropped", "keyBytesMin bound, which is missing", lambda c: c[S]["mac-key"]["bounds"].pop("keyBytesMin"))
    mut("an approval condition the code does not have", "no approval condition the service reaches is ikm.len() >= 28",
        lambda c: c[S]["hkdf"].__setitem__("approval", {"inputBytesMin": {"subject": "ikm.len()", "accept": ">=", "limit": {"literal": 28}, "unit": "bytes"}}))
    mut("a control-flow comparison the code does not make", "makes no such comparison",
        lambda c: c["controlFlow"].append({"function": "seachest_random", "subject": "n", "compare": ">", "limit": "7", "reason": "selects-a-limit"}))
    mut("a control-flow comparison with an unknown reason", "reason must be one of",
        lambda c: c["controlFlow"].append({"function": "seachest_random", "subject": "n", "compare": "<", "limit": "1", "reason": "because"}))
    mut("a refusal stated as control flow instead of a bound", "so it is a refusal or an approval",
        lambda c: (c[S]["random"]["bounds"].pop("outputBytesMax"),
                   c["controlFlow"].append({"function": "seachest_random", "subject": "n", "compare": ">", "limit": "SEACHEST_MAX_RANDOM", "reason": "selects-a-limit"})))
    mut("a test-handle refusal relabelled as control flow", "so it is a refusal or an approval",
        lambda c: (c[S]["test-handles"]["bounds"].pop("entropyBytesMin"),
                   c["controlFlow"].append({"function": "seachest_open_known_answer_test", "subject": "entropy.len()", "compare": "<", "limit": "32", "reason": "selects-a-limit"})))
    mut("a failure scope chosen outside the reviewed functions", "only ['seachest_fail_from'] select a failure scope",
        lambda c: c["controlFlow"].append({"function": "seachest_random", "subject": "n", "compare": "<", "limit": "1", "reason": "selects-a-failure-scope"}))
    mut("an allowance charge chosen outside the reviewed functions", "only ['seachest_session_charge'] select an allowance charge",
        lambda c: c["controlFlow"].append({"function": "seachest_random", "subject": "n", "compare": "<", "limit": "1", "reason": "selects-an-allowance-charge"}))
    mut("the work limit without its divisor", "refuses iterations > SC_PBKDF2_MAX_WORK",
        lambda c: c[S]["pbkdf2"]["bounds"]["workMax"]["limit"].pop("per"))
    return out


HELPER_SOURCE = """
private string sc_example_refusal(List<Tainted int> info, int length) {
    if (info.len() > SEACHEST_MAX_INFO) { return "info too long"; }
    if (length < SEACHEST_MIN_DERIVED || length > SEACHEST_MAX_DERIVED) { return "bad length"; }
    return "";
}
"""


def helper_param_errors():
    """The rule that a private helper's parameter is a caller's argument only when some call site
    passes it one, checked on a synthetic source: a service that fixes the helper's length with a
    literal needs no length bound, and one that passes its own length still does."""
    fixed = "SeachestOut seachest_fixed(List<Tainted int> info) {\n    string bad = sc_example_refusal(info, 32);\n}"
    passed = "SeachestOut seachest_passed(List<Tainted int> info, int length) {\n    string bad = sc_example_refusal(info, length);\n}"
    src = Source.__new__(Source)
    src.consts, src.files = {}, {"api.cap"}
    src.funcs = {"sc_example_refusal": ("api.cap", HELPER_SOURCE.strip()), "seachest_fixed": ("api.cap", fixed),
                 "seachest_passed": ("api.cap", passed)}
    src.public = {"seachest_fixed", "seachest_passed"}
    info = {"subject": "info.len()", "refuse": ">", "limit": {"constant": "SEACHEST_MAX_INFO", "value": 1024}, "unit": "bytes"}
    m = {"controlFlow": []}
    out = []
    e1 = completeness_errors("fixed", {"functions": ["seachest_fixed"], "bounds": {"info": info}}, src, m)
    if e1:
        out.append("a helper's length fixed by its only caller was read as a caller's argument: %s" % e1[:2])
    e2 = completeness_errors("passed", {"functions": ["seachest_passed"], "bounds": {"info": info}}, src, m)
    if not any("length" in x for x in e2):
        out.append("a helper's length passed on from a caller's argument was not required to be stated")
    # a local spelt in capitals is not one of the module's constants
    src.funcs["seachest_local"] = ("api.cap", "SeachestOut seachest_local(List<Tainted int> info, int length) {\n    int LEN = length;\n    string bad = sc_example_refusal(info, LEN);\n}")
    src.public.add("seachest_local")
    e3 = completeness_errors("local", {"functions": ["seachest_local"], "bounds": {"info": info}}, src, m)
    if not any("length" in x for x in e3):
        out.append("a helper's length passed an ALL_CAPS local was read as fixed")
    # a helper that reassigns its parameter compares a value no caller fixed
    src.funcs["sc_example_refusal"] = ("api.cap", HELPER_SOURCE.strip().replace("    if (info.len()", "    length = info.len();\n    if (info.len()"))
    e4 = completeness_errors("fixed", {"functions": ["seachest_fixed"], "bounds": {"info": info}}, src, m)
    if not any("length" in x for x in e4):
        out.append("a helper parameter reassigned inside the helper was read as fixed")
    return out


def main():
    bad_rule = helper_param_errors()
    if bad_rule:
        print("FAIL " + "; ".join(bad_rule))
        return 1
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
          "manifests refused, each for its reason; a helper's literal argument is not a caller's" % (hashlib.sha256(raw).hexdigest()[:16], len(m["algorithms"]),
                                                      len(m["services"]), len(src.public), len(cases)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
