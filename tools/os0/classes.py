"""OS0 attack classes: the taxonomy used to classify operating-system vulnerabilities.

Each class names the attack, the CWE weaknesses that belong to it, the Schooner closure
mechanism that removes it (an identifier in docs/schooner/RFC-schooner-attack-class-closure.md)
and the kind of closure claimed. Classification is by CWE first (the CNA's own judgement), then by
patterns over the record's description; the first matching class wins, and the order puts
consequences before causes, as K0 does ("a race leads to a use-after-free" is a use-after-free).

Closure kinds, strongest first:

  construction  the weakness cannot be written in Capstan, or the Schooner interface that would
                carry it does not exist (refused at compile time or absent by design)
  proof         removed by a theorem about the system checked against its specification
                (the S0 security theorem or a component contract); only as good as the
                specification, which section 7 of S0 guards
  contained     can still occur, but is stopped safely at run time and cannot cross a domain
                boundary; the residual is denial of service to the faulting component
  hardware      depends on the processor, memory or device behaving as specified; Schooner
                narrows it (certified hardware, isolation policy, flushing) but cannot remove it
  human         an authorised person does the harmful thing (social engineering, insider,
                coerced approval); Schooner can bound and record it, not prevent it
"""

import re

# (id, name, closure kind, mechanism id, CWEs, description patterns)
CLASSES = [
    # --- memory safety: consequences ------------------------------------------------------
    ("M1", "use-after-free or double free", "construction", "C-MEM",
     ["CWE-416", "CWE-415", "CWE-825", "CWE-672", "CWE-763", "CWE-761", "CWE-590"],
     [r"use[- ]after[- ]free", r"double[- ]free", r"\buaf\b", r"freed memory", r"dangling"]),
    ("M2", "type confusion", "construction", "C-MEM",
     ["CWE-843", "CWE-704", "CWE-588"],
     [r"type confusion", r"type-confusion", r"incompatible type"]),
    ("M0", "memory corruption, kind not stated", "construction", "C-MEM",
     ["CWE-134", "CWE-1173"],
     [r"memory corruption", r"corrupt\w* (kernel )?memory", r"handles? objects in memory", r"objects in memory",
      r"format string", r"memory (overflow|safety)", r"arbitrary read and write", r"read and write kernel memory"]),
    ("M3", "out-of-bounds write", "construction", "C-MEM",
     ["CWE-787", "CWE-122", "CWE-121", "CWE-120", "CWE-124", "CWE-123", "CWE-680", "CWE-131", "CWE-193"],
     [r"out[- ]of[- ]bounds write", r"buffer overflow", r"heap overflow", r"stack overflow",
      r"heap-based buffer", r"stack-based buffer", r"buffer overrun", r"write-what-where",
      r"arbitrary (kernel )?(memory )?write"]),
    ("M4", "out-of-bounds read", "construction", "C-MEM",
     ["CWE-125", "CWE-126", "CWE-127", "CWE-129", "CWE-119", "CWE-118", "CWE-805", "CWE-823", "CWE-822", "CWE-824"],
     [r"out[- ]of[- ]bounds", r"\boob\b", r"over-?read", r"untrusted pointer", r"arbitrary (kernel )?(memory )?read",
      r"improper restriction of operations within the bounds", r"memory (handling|access)"]),
    ("M5", "uninitialised memory", "construction", "C-MEM",
     ["CWE-908", "CWE-457", "CWE-909", "CWE-665", "CWE-456"],
     [r"uninitiali[sz]ed", r"not initiali[sz]ed"]),
    ("M6", "integer overflow or wraparound", "construction", "C-MEM",
     ["CWE-190", "CWE-191", "CWE-681", "CWE-197", "CWE-128", "CWE-369"],
     [r"integer (overflow|underflow)", r"wraparound", r"truncation", r"divide by zero"]),
    ("M7", "NULL dereference", "construction", "C-MEM",
     ["CWE-476"],
     [r"null pointer", r"null dereference"]),
    # --- concurrency -------------------------------------------------------------------------
    ("R1", "race condition or TOCTOU", "construction", "C-CONC",
     ["CWE-362", "CWE-367", "CWE-366", "CWE-364", "CWE-667", "CWE-833", "CWE-820", "CWE-821"],
     [r"race condition", r"time-of-check", r"toctou", r"concurrent", r"\brace\b"]),
    # --- injection and parsing ---------------------------------------------------------------
    ("I1", "command or code injection", "construction", "C-INJ",
     ["CWE-78", "CWE-77", "CWE-94", "CWE-95", "CWE-96", "CWE-917", "CWE-1336", "CWE-88", "CWE-91", "CWE-473"],
     [r"command injection", r"os command", r"code injection", r"inject\w* (arbitrary )?(os |shell )?commands?",
      r"execute arbitrary (os |shell |system )?commands", r"template injection", r"expression language",
      r"argument injection"]),
    ("I2", "SQL and query injection", "construction", "C-INJ",
     ["CWE-89", "CWE-90", "CWE-643", "CWE-943"],
     [r"sql injection", r"ldap injection", r"xpath injection"]),
    ("I3", "path traversal and link following", "construction", "C-FS",
     ["CWE-22", "CWE-23", "CWE-24", "CWE-35", "CWE-36", "CWE-59", "CWE-61", "CWE-73", "CWE-427", "CWE-426", "CWE-428", "CWE-41", "CWE-65", "CWE-64", "CWE-1386", "CWE-40"],
     [r"path traversal", r"directory traversal", r"\.\./", r"link following", r"symbolic link", r"symlink",
      r"junction", r"hard link", r"search path", r"dll (hijack|search|planting|loading)", r"untrusted search path",
      r"unquoted"]),
    ("I4", "unsafe deserialisation", "construction", "C-INJ",
     ["CWE-502", "CWE-915"],
     [r"deserializ", r"deserialis"]),
    ("I5", "cross-site scripting and web response injection", "construction", "C-WEB",
     ["CWE-79", "CWE-80", "CWE-113", "CWE-116", "CWE-93", "CWE-352", "CWE-601", "CWE-1021"],
     [r"cross-site scripting", r"\bxss\b", r"cross-site request forgery", r"\bcsrf\b", r"open redirect", r"crlf"]),
    ("I6", "server-side request forgery", "construction", "C-NET",
     ["CWE-918"],
     [r"server-side request forgery", r"\bssrf\b"]),
    ("I7", "XML external entity and parser abuse", "construction", "C-INJ",
     ["CWE-611", "CWE-776", "CWE-827"],
     [r"xml external entit", r"\bxxe\b"]),
    ("I8", "unrestricted upload or dangerous file type", "construction", "C-FS",
     ["CWE-434", "CWE-430"],
     [r"unrestricted (file )?upload", r"upload arbitrary file", r"dangerous type"]),
    # --- authority ---------------------------------------------------------------------------
    ("A1", "missing or bypassable authentication", "construction", "C-AUTHN",
     ["CWE-287", "CWE-306", "CWE-288", "CWE-290", "CWE-294", "CWE-302", "CWE-303", "CWE-304", "CWE-305", "CWE-307", "CWE-1390", "CWE-640", "CWE-620", "CWE-308"],
     [r"authentication bypass", r"bypass authentication",
      r"missing authentication", r"improper authentication", r"auth(entication)? bypass", r"bypass (the )?login",
      r"bypass\w* (saml )?authentication", r"create an account"]),
    ("A2", "hard-coded or default credentials", "construction", "C-AUTHN",
     ["CWE-798", "CWE-259", "CWE-321", "CWE-1392", "CWE-1393", "CWE-521", "CWE-522", "CWE-256", "CWE-257", "CWE-260", "CWE-312", "CWE-313", "CWE-319"],
     [r"hard-?coded", r"default (password|credential)", r"cleartext", r"plaintext password", r"credentials? (are )?stored"]),
    ("A3", "missing or incorrect authorisation", "construction", "C-AUTHZ",
     ["CWE-862", "CWE-863", "CWE-285", "CWE-639", "CWE-425", "CWE-284", "CWE-749", "CWE-732", "CWE-276", "CWE-277", "CWE-281", "CWE-282", "CWE-283", "CWE-266", "CWE-267", "CWE-268", "CWE-250", "CWE-272", "CWE-648", "CWE-1220", "CWE-552", "CWE-538", "CWE-530", "CWE-548"],
     [r"missing authori[sz]ation", r"improper authori[sz]ation", r"incorrect authori[sz]ation", r"access control",
      r"incorrect (default )?permission", r"insecure permission", r"improper access", r"privilege management",
      r"incorrect privilege", r"unnecessary privilege", r"exposed dangerous"]),
    ("A4", "confused deputy and privilege escalation by logic", "proof", "C-DEPUTY",
     ["CWE-441", "CWE-269", "CWE-264", "CWE-270", "CWE-271", "CWE-274", "CWE-273", "CWE-648", "CWE-610", "CWE-923", "CWE-940", "CWE-346", "CWE-345", "CWE-924"],
     [r"confused deputy", r"sandbox escape", r"escape (the |its )?sandbox", r"break out of the",
      r"privileged file operations", r"improperly allows com", r"trusts messages", r"mismanages",
      r"origin validation", r"bypass\w* (the )?(transparency|tcc|privacy|consent)"]),
    ("A5", "security-feature and trust-decision bypass", "construction", "C-TRUST",
     ["CWE-693", "CWE-358", "CWE-807", "CWE-1188", "CWE-1068", "CWE-424", "CWE-436", "CWE-357", "CWE-451"],
     [r"security feature bypass", r"mark of the web", r"smartscreen", r"secure boot (bypass)?", r"gatekeeper",
      r"protection mechanism failure", r"bypass\w* (a |the )?(security|protection|mitigation|code signing|signature)",
      r"bypass\w* .{0,40}(prompt|warning)", r"user interface (\(ui\) )?misrepresentation", r"spoof"]),
    ("A6", "information disclosure", "proof", "C-INFO",
     ["CWE-200", "CWE-201", "CWE-203", "CWE-209", "CWE-532", "CWE-497", "CWE-359", "CWE-226", "CWE-212", "CWE-1230", "CWE-215"],
     [r"information disclosure", r"disclos\w* (sensitive )?(information|memory|data)", r"leak\w* (sensitive )?(information|memory|kernel|data|address)",
      r"exposure of sensitive", r"obtain sensitive", r"read sensitive", r"kernel (address|memory) layout", r"\bkaslr\b"]),
    # --- cryptography and trust ----------------------------------------------------------------
    ("T1", "certificate, signature or cryptographic failure", "construction", "C-CRYPTO",
     ["CWE-295", "CWE-296", "CWE-297", "CWE-298", "CWE-299", "CWE-347", "CWE-327", "CWE-326", "CWE-328", "CWE-330", "CWE-331", "CWE-335", "CWE-338", "CWE-325", "CWE-310", "CWE-311", "CWE-354", "CWE-353", "CWE-494", "CWE-340", "CWE-829", "CWE-1395"],
     [r"certificate validation", r"signature (verification|validation|check)", r"improper (certificate|signature)",
      r"weak (crypto|cipher|encryption)", r"cryptographic", r"integrity check", r"download of code without",
      r"verify\w* (the )?signature"]),
    # --- resource and availability --------------------------------------------------------------
    ("D2", "crash or hang from crafted input", "proof", "C-RES",
     ["CWE-835", "CWE-834", "CWE-674", "CWE-617", "CWE-248", "CWE-755", "CWE-754", "CWE-703", "CWE-252",
      "CWE-390", "CWE-391", "CWE-460", "CWE-244"],
     [r"infinite loop", r"reachable assertion", r"uncaught exception", r"\bcrash\b", r"reload", r"reboot",
      r"kernel panic", r"\bhang\b"]),
    ("D3", "resource exhaustion by a sender", "construction", "C-RES",
     ["CWE-400", "CWE-770", "CWE-401", "CWE-772", "CWE-789", "CWE-1325", "CWE-920", "CWE-404", "CWE-459"],
     [r"resource exhaustion", r"uncontrolled resource", r"memory leak", r"memory exhaustion", r"high cpu",
      r"exhaust"]),
    ("D1", "denial of service, mechanism not stated", "contained", "C-RES",
     ["CWE-399"],
     [r"denial of service", r"denial-of-service"]),
    # --- below the operating system -------------------------------------------------------------
    ("H1", "transient execution and microarchitectural side channel", "hardware", "C-HW",
     ["CWE-1037", "CWE-1303", "CWE-1264", "CWE-1342", "CWE-1420", "CWE-1421", "CWE-1422", "CWE-1423", "CWE-385", "CWE-208"],
     [r"speculative", r"transient execution", r"side[- ]channel", r"spectre", r"meltdown", r"branch (target|history)",
      r"microarchitectural", r"cache timing"]),
    ("H2", "memory integrity fault (Rowhammer and fault injection)", "hardware", "C-HW",
     ["CWE-1260", "CWE-1247", "CWE-1248", "CWE-1256", "CWE-1332", "CWE-1338"],
     [r"rowhammer", r"row hammer", r"bit flip", r"fault injection", r"voltage glitch", r"undervolt"]),
    ("H3", "firmware, boot chain and device", "hardware", "C-BOOT",
     ["CWE-1326", "CWE-1277", "CWE-1328", "CWE-1191", "CWE-1244", "CWE-1233", "CWE-1234", "CWE-1262", "CWE-1274", "CWE-1283", "CWE-1299", "CWE-1310", "CWE-1329"],
     [r"\buefi\b", r"\bbios\b", r"bootloader", r"boot (chain|loader)", r"firmware", r"\bsmm\b", r"system management mode",
      r"\bdma\b", r"thunderbolt", r"baseband", r"secure enclave", r"trustzone", r"\btee\b"]),
    # --- design --------------------------------------------------------------------------------
    ("L1", "logic or design error", "proof", "C-SPEC",
     ["CWE-670", "CWE-691", "CWE-697", "CWE-840", "CWE-841", "CWE-20", "CWE-1284", "CWE-1287", "CWE-1286", "CWE-1285", "CWE-184", "CWE-183", "CWE-178", "CWE-179", "CWE-180", "CWE-436", "CWE-115", "CWE-436", "CWE-684", "CWE-573", "CWE-628", "CWE-688", "CWE-694", "CWE-1021", "CWE-74", "CWE-707", "CWE-172", "CWE-176", "CWE-838", "CWE-641", "CWE-1050"],
     [r"logic (error|flaw|issue)", r"improper input validation", r"insufficient validation", r"improper validation",
      r"state management", r"improper check", r"incorrect (check|comparison|calculation)", r"design flaw"]),
    ("U1", "undisclosed by the vendor", "unknown", "-",
     ["NVD-CWE-noinfo", "NVD-CWE-Other"],
     []),
]

KINDS = ["construction", "proof", "contained", "hardware", "human", "unknown"]

_BY_ID = {c[0]: c for c in CLASSES}
_CWE_TO_CLASS = {}
for _c in CLASSES:
    for _w in _c[4]:
        _CWE_TO_CLASS.setdefault(_w, _c[0])
_COMPILED = [(c[0], [re.compile(p, re.I) for p in c[5]]) for c in CLASSES]

# CWEs so generic that the description, when it is more specific, overrides them.
GENERIC_CWES = {"CWE-20", "CWE-119", "CWE-264", "CWE-284", "CWE-399", "CWE-693", "CWE-noinfo",
                "NVD-CWE-noinfo", "NVD-CWE-Other", "CWE-74", "CWE-707", "CWE-703", "CWE-noinfo", "CWE-269",
                "CWE-200", "CWE-404", "CWE-754", "CWE-755", "CWE-noinfo", "CWE-399"}


def by_id(class_id):
    return _BY_ID[class_id]


def from_text(text):
    for cid, pats in _COMPILED:
        if any(p.search(text) for p in pats):
            return cid
    return None


def classify(cwes, text):
    """Return (class id, basis) for a record with the given CWE list and description text."""
    cwes = [w for w in (cwes or []) if w]
    specific = [w for w in cwes if w not in GENERIC_CWES and w in _CWE_TO_CLASS]
    if specific:
        # Several CWEs: take the one whose class comes first (consequences before causes).
        order = {c[0]: i for i, c in enumerate(CLASSES)}
        best = min((_CWE_TO_CLASS[w] for w in specific), key=order.get)
        return best, "cwe"
    by_text = from_text(text or "")
    if by_text:
        return by_text, "text"
    generic = [w for w in cwes if w in _CWE_TO_CLASS]
    if generic:
        return _CWE_TO_CLASS[generic[0]], "cwe-generic"
    return "U1", "none"
