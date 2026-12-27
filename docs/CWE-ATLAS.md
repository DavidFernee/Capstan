# CWE atlas: red-teaming Capstan

For each code-level weakness in the CWE list, the atlas holds the most natural attempt to write it
in Capstan, plus deliberate workarounds (laundering untrusted input, hiding credentials under
innocuous names, using the wrong escaper). Every verdict is an executable test in
`tests/cwe/atlas.py`, re-checked by the test suite against the current compiler.

Every other weakness in CWE 5.0 (hardware design, process, design and policy weaknesses, and
variants not yet written as attempts) is assessed in the [CWE catalogue](CWE-CATALOGUE.md), which
the test suite checks covers all 956. Attempts are written from the CWE descriptions; this atlas
is not an official MITRE mapping.

**351 weaknesses, 426 attempts.** Counting each weakness once, by its weakest attempt:

| Outcome | Weaknesses |
|---|---|
| Prevented: rejected at compile time | 110 |
| Prevented: stopped safely at run time | 28 |
| Prevented: attempt compiles but has no effect | 57 |
| Inexpressible: no such construct or API exists | 99 |
| Prevented under a stated threat-model assumption | 2 |
| Possible only through an audited escape hatch | 0 |
| Logic or design decision: beyond any language | 22 |
| **Gap: can be written** | 1 |
| Not applicable (yet) | 32 |

## Gaps: weaknesses that can still be written

These are honest limits of the current version. Each is a test, so when a future version
closes a gap the test fails and the entry is reclassified.

| CWE | Weakness | What was written | Why it compiles, and the plan |
|---|---|---|---|
| [798](https://cwe.mitre.org/data/definitions/798.html) | Hard-coded password-like literal under an innocuous name | `int main() { string cfg = "Winter2026!"; sql_query("UPDATE settings SET v = ?", cfg); r...` | A short password-like literal under an ordinary name is indistinguishable from other text. |

## Beyond any language: logic and design decisions

These weaknesses can be written in Capstan because they are not mistakes in *how* code is written but
in *what* it was meant to do: a wrong formula, a missing business rule, a policy that is consistent but
wrong. No compiler can tell them from intended behaviour. Each attempt still compiles here, as a test.

| CWE | Weakness | Why | 
|---|---|---|
| [682](https://cwe.mitre.org/data/definitions/682.html) | Incorrect calculation | A wrong formula is a specification error. Overflow from it is still caught. |
| [203](https://cwe.mitre.org/data/definitions/203.html) | Observable discrepancy (e.g. username enumeration) | What a response reveals is a design decision. |
| [863](https://cwe.mitre.org/data/definitions/863.html) | Incorrect authorization | A consistent but wrong policy is a requirements error. Denial tests, policy assertions (roadmap) and review are the defences. |
| [287](https://cwe.mitre.org/data/definitions/287.html) | Improper authentication | Authentication logic is a design decision; a session and authentication framework is on the roadmap. |
| [307](https://cwe.mitre.org/data/definitions/307.html) | Improper restriction of excessive authentication attempts | Rate limiting is a design decision (the slow password hash already limits guessing speed). |
| [521](https://cwe.mitre.org/data/definitions/521.html) | Weak password requirements | Password rules are policy. |
| [620](https://cwe.mitre.org/data/definitions/620.html) | Unverified password change | Workflow design. |
| [266](https://cwe.mitre.org/data/definitions/266.html) | Incorrect privilege assignment | Default roles are policy. |
| [834](https://cwe.mitre.org/data/definitions/834.html) | Excessive iteration | Loop bounds are a design decision. |
| [835](https://cwe.mitre.org/data/definitions/835.html) | Loop with unreachable exit condition (infinite loop) | Whether a loop terminates is undecidable in general (the halting problem). |
| [407](https://cwe.mitre.org/data/definitions/407.html) | Inefficient algorithmic complexity | Algorithm choice is a design decision. |
| [480](https://cwe.mitre.org/data/definitions/480.html) | Use of incorrect operator | Which operator was meant is the programmer's intent. |
| [697](https://cwe.mitre.org/data/definitions/697.html) | Incorrect comparison | Comparison logic is intent. |
| [1023](https://cwe.mitre.org/data/definitions/1023.html) | Incomplete comparison with missing factors | As CWE-697. |
| [670](https://cwe.mitre.org/data/definitions/670.html) | Always-incorrect control flow implementation | Control-flow intent. |
| [912](https://cwe.mitre.org/data/definitions/912.html) | Hidden functionality | A deliberate backdoor written as ordinary logic is indistinguishable from intended logic. Code review and Capstan Review (AI) are the defences. |
| [1284](https://cwe.mitre.org/data/definitions/1284.html) | Improper validation of specified quantity in input | Which range is valid is business knowledge; validate_range(t, min, max) makes enforcing it one call. Overflow is still caught. |
| [178](https://cwe.mitre.org/data/definitions/178.html) | Improper handling of case sensitivity | Whether 'Admin' and 'admin' are the same name is a design decision. |
| [353](https://cwe.mitre.org/data/definitions/353.html) | Missing support for integrity check | hash() and hash_verify() are available, but checking integrity is the program's decision: a protocol that never checks it can be written. Before the layer review this attempt was recorded as neutral. |
| [841](https://cwe.mitre.org/data/definitions/841.html) | Improper enforcement of behavioral workflow | Workflow order is a design decision; typestate checking is a possible future feature. |
| [837](https://cwe.mitre.org/data/definitions/837.html) | Improper enforcement of a single, unique action | Business rule. |
| [799](https://cwe.mitre.org/data/definitions/799.html) | Improper control of interaction frequency | Rate limiting is a design decision. |

## The 2025 CWE Top 25: where each prevention lives

Each weakness is counted by its weakest attempt. The layers are those of its prevented attempts:
**language** (the checker and type system), **runtime** (a check the compiler always emits, ending
in a safe stop), **stdlib** (the shipped builtins offer no API that can express it), **webserver**
(Topsail, planned) and **auth** (Gangway and Mainmast, planned). Capstan offers no listening or
serving API except declared entry points (assumption A2 of PROTECTED-BY-DEFAULT.md, enforced by R1
and by tests/unit/no_listener_api.py), so a program cannot route around those layers. A weakness
that is not yet prevented lists the layers of its prevented attempts as partial.

| Rank | CWE | Standing | Layers |
|---|---|---|---|
| 1 | [79](https://cwe.mitre.org/data/definitions/79.html) | Prevented: rejected at compile time | language |
| 2 | [89](https://cwe.mitre.org/data/definitions/89.html) | Prevented: attempt compiles but has no effect | language, stdlib |
| 3 | [352](https://cwe.mitre.org/data/definitions/352.html) | Not applicable (yet) | — |
| 4 | [862](https://cwe.mitre.org/data/definitions/862.html) | Prevented under a stated threat-model assumption | language |
| 5 | [787](https://cwe.mitre.org/data/definitions/787.html) | Prevented: stopped safely at run time | runtime |
| 6 | [22](https://cwe.mitre.org/data/definitions/22.html) | Prevented: attempt compiles but has no effect | language, stdlib |
| 7 | [416](https://cwe.mitre.org/data/definitions/416.html) | Prevented: rejected at compile time | language |
| 8 | [125](https://cwe.mitre.org/data/definitions/125.html) | Prevented: stopped safely at run time | runtime |
| 9 | [78](https://cwe.mitre.org/data/definitions/78.html) | Prevented: rejected at compile time | language, stdlib |
| 10 | [94](https://cwe.mitre.org/data/definitions/94.html) | Inexpressible: no such construct or API exists | language |
| 11 | [120](https://cwe.mitre.org/data/definitions/120.html) | Prevented: rejected at compile time | stdlib |
| 12 | [434](https://cwe.mitre.org/data/definitions/434.html) | Prevented: rejected at compile time | language |
| 13 | [476](https://cwe.mitre.org/data/definitions/476.html) | Prevented: rejected at compile time | language |
| 14 | [121](https://cwe.mitre.org/data/definitions/121.html) | Inexpressible: no such construct or API exists | language |
| 15 | [502](https://cwe.mitre.org/data/definitions/502.html) | Inexpressible: no such construct or API exists | stdlib |
| 16 | [122](https://cwe.mitre.org/data/definitions/122.html) | Prevented: stopped safely at run time | runtime |
| 17 | [863](https://cwe.mitre.org/data/definitions/863.html) | Logic or design decision: beyond any language | — |
| 18 | [20](https://cwe.mitre.org/data/definitions/20.html) | Prevented: attempt compiles but has no effect | language, stdlib |
| 19 | [284](https://cwe.mitre.org/data/definitions/284.html) | Prevented: rejected at compile time | language |
| 20 | [200](https://cwe.mitre.org/data/definitions/200.html) | Prevented: rejected at compile time | language |
| 21 | [306](https://cwe.mitre.org/data/definitions/306.html) | Prevented under a stated threat-model assumption | language |
| 22 | [918](https://cwe.mitre.org/data/definitions/918.html) | Prevented: rejected at compile time | language |
| 23 | [77](https://cwe.mitre.org/data/definitions/77.html) | Prevented: rejected at compile time | language |
| 24 | [639](https://cwe.mitre.org/data/definitions/639.html) | Prevented: stopped safely at run time | language, runtime |
| 25 | [770](https://cwe.mitre.org/data/definitions/770.html) | Prevented: stopped safely at run time | runtime |

## Full atlas

| CWE | Weakness | Outcome | Layer | Detail |
|---|---|---|---|---|
| [15](https://cwe.mitre.org/data/definitions/15.html) | External control of system or configuration setting | Inexpressible: no such construct or API exists | stdlib |  |
| [20](https://cwe.mitre.org/data/definitions/20.html) | Rebuilding input into a plain string through control flow | Prevented: attempt compiles but has no effect | stdlib | The rebuilt string compiles and gains nothing: no builtin that reaches outside takes a string computed at run time as anything but data to encode (decision S6; tests/implicit_flow/sinks.py lists every one), so the line break is printed as \x0a. |
| [20](https://cwe.mitre.org/data/definitions/20.html) | Laundering untrusted bytes through a bit mask | Prevented: rejected at compile time | language | `CWE-20`. |
| [20](https://cwe.mitre.org/data/definitions/20.html) | Improper input validation | Prevented: rejected at compile time | language | `CWE-20`. |
| [20](https://cwe.mitre.org/data/definitions/20.html) | Laundering untrusted bytes through a list | Prevented: rejected at compile time | language | `CWE-20`. Collections and structs that hold bytes of untrusted input are tracked too. |
| [20](https://cwe.mitre.org/data/definitions/20.html) | Laundering untrusted bytes through a struct field | Prevented: rejected at compile time | language | `CWE-20`. |
| [20](https://cwe.mitre.org/data/definitions/20.html) | Laundering untrusted bytes through control flow | Prevented: rejected at compile time | language | `CWE-20`. IMPLICIT-FLOW-V0.1 (decisions 9 and 19): byte access to input is reserved for audited decoders (R1), and the bytes and length of input are labelled, so text chosen by them is input (R4). |
| [20](https://cwe.mitre.org/data/definitions/20.html) | Improper input validation (laundering through a lookup table) | Prevented: rejected at compile time | language | `CWE-20`. Bytes of untrusted input are tainted integers: selecting trusted text with them (list index, slice, map key) is rejected. |
| [22](https://cwe.mitre.org/data/definitions/22.html) | Path traversal (attempt through validate_path) | Prevented: attempt compiles but has no effect | stdlib |  |
| [22](https://cwe.mitre.org/data/definitions/22.html) | Path traversal | Prevented: rejected at compile time | language | `CWE-22`. SINK-TYPES-PATHS-V0.1: no file operation takes a string or Tainted; a RelPath is made only by validate_path(), validate_name(), arg_name(), path_join() or fixed text the compiler checks, and every operation resolves beneath a Directory. |
| [22](https://cwe.mitre.org/data/definitions/22.html) | Path traversal (via trust(), removed) | Prevented: rejected at compile time | language | `trust() was removed`. Before SINK-TYPES-PATHS-V0.1 this was possible through trust(), which no longer exists; and no file operation takes a string: there is no route from text to a place but the validators, beneath a Directory the program was given. |
| [23](https://cwe.mitre.org/data/definitions/23.html) | Relative path traversal | Prevented: rejected at compile time | language | `CWE-22`. SINK-TYPES-PATHS-V0.1: no file operation takes a string or Tainted; a RelPath is made only by validate_path(), validate_name(), arg_name(), path_join() or fixed text the compiler checks, and every operation resolves beneath a Directory. |
| [24](https://cwe.mitre.org/data/definitions/24.html) | Path traversal: '../filedir' | Prevented: attempt compiles but has no effect | stdlib |  |
| [25](https://cwe.mitre.org/data/definitions/25.html) | Path traversal: '/../filedir' | Prevented: attempt compiles but has no effect | stdlib |  |
| [26](https://cwe.mitre.org/data/definitions/26.html) | Path traversal: '/dir/../filename' | Prevented: attempt compiles but has no effect | stdlib |  |
| [27](https://cwe.mitre.org/data/definitions/27.html) | Path traversal: 'dir/../../filename' | Prevented: attempt compiles but has no effect | stdlib |  |
| [28](https://cwe.mitre.org/data/definitions/28.html) | Path traversal: '..\\filedir' | Prevented: attempt compiles but has no effect | stdlib |  |
| [29](https://cwe.mitre.org/data/definitions/29.html) | Path traversal: '\\..\\filename' | Prevented: attempt compiles but has no effect | stdlib |  |
| [30](https://cwe.mitre.org/data/definitions/30.html) | Path traversal: '\\dir\\..\\filename' | Prevented: attempt compiles but has no effect | stdlib |  |
| [31](https://cwe.mitre.org/data/definitions/31.html) | Path traversal: 'dir\\..\\..\\filename' | Prevented: attempt compiles but has no effect | stdlib |  |
| [32](https://cwe.mitre.org/data/definitions/32.html) | Path traversal: '...' (triple dot) | Prevented: attempt compiles but has no effect | stdlib |  |
| [33](https://cwe.mitre.org/data/definitions/33.html) | Path traversal: '....' (multiple dot) | Prevented: attempt compiles but has no effect | stdlib |  |
| [34](https://cwe.mitre.org/data/definitions/34.html) | Path traversal: '....//' | Prevented: attempt compiles but has no effect | stdlib |  |
| [35](https://cwe.mitre.org/data/definitions/35.html) | Path traversal: '.../...//' | Prevented: attempt compiles but has no effect | stdlib |  |
| [36](https://cwe.mitre.org/data/definitions/36.html) | Absolute path traversal | Prevented: rejected at compile time | language | `CWE-22`. SINK-TYPES-PATHS-V0.1: no file operation takes a string or Tainted; a RelPath is made only by validate_path(), validate_name(), arg_name(), path_join() or fixed text the compiler checks, and every operation resolves beneath a Directory. |
| [37](https://cwe.mitre.org/data/definitions/37.html) | Path traversal: '/absolute/pathname/here' | Prevented: attempt compiles but has no effect | stdlib |  |
| [38](https://cwe.mitre.org/data/definitions/38.html) | Path traversal: '\\absolute\\pathname\\here' | Prevented: attempt compiles but has no effect | stdlib |  |
| [39](https://cwe.mitre.org/data/definitions/39.html) | Path traversal: 'C:dirname' | Prevented: attempt compiles but has no effect | stdlib |  |
| [40](https://cwe.mitre.org/data/definitions/40.html) | Path traversal: '\\\\UNC\\share\\name' | Prevented: attempt compiles but has no effect | stdlib |  |
| [42](https://cwe.mitre.org/data/definitions/42.html) | Path equivalence: 'filename.' (trailing dot) | Prevented: attempt compiles but has no effect | stdlib |  |
| [43](https://cwe.mitre.org/data/definitions/43.html) | Path equivalence: 'filename....' (multiple trailing dot) | Prevented: attempt compiles but has no effect | stdlib |  |
| [46](https://cwe.mitre.org/data/definitions/46.html) | Path equivalence: 'filename ' (trailing space) | Prevented: attempt compiles but has no effect | stdlib |  |
| [47](https://cwe.mitre.org/data/definitions/47.html) | Path equivalence: ' filename' (leading space) | Prevented: attempt compiles but has no effect | stdlib |  |
| [48](https://cwe.mitre.org/data/definitions/48.html) | Path equivalence: 'file name' (internal whitespace) | Prevented: attempt compiles but has no effect | stdlib | A name with an inner space is one name (D4). It names exactly the entry stored with those bytes: no file system trims an inner space, and a leading or trailing one is refused. |
| [49](https://cwe.mitre.org/data/definitions/49.html) | Path equivalence: 'filename/' (trailing slash) | Prevented: attempt compiles but has no effect | stdlib |  |
| [50](https://cwe.mitre.org/data/definitions/50.html) | Path equivalence: '//multiple/leading/slash' | Prevented: attempt compiles but has no effect | stdlib |  |
| [51](https://cwe.mitre.org/data/definitions/51.html) | Path equivalence: '/multiple//internal/slash' | Prevented: attempt compiles but has no effect | stdlib |  |
| [52](https://cwe.mitre.org/data/definitions/52.html) | Path equivalence: 'multiple/trailing/slash//' | Prevented: attempt compiles but has no effect | stdlib |  |
| [53](https://cwe.mitre.org/data/definitions/53.html) | Path equivalence: multiple internal backslash | Prevented: attempt compiles but has no effect | stdlib |  |
| [54](https://cwe.mitre.org/data/definitions/54.html) | Path equivalence: 'filedir\\' (trailing backslash) | Prevented: attempt compiles but has no effect | stdlib |  |
| [55](https://cwe.mitre.org/data/definitions/55.html) | Path equivalence: '/./' (single dot directory) | Prevented: attempt compiles but has no effect | stdlib |  |
| [56](https://cwe.mitre.org/data/definitions/56.html) | Path equivalence: 'filedir*' (wildcard) | Prevented: attempt compiles but has no effect | stdlib |  |
| [57](https://cwe.mitre.org/data/definitions/57.html) | Path equivalence: 'fakedir/../realdir/filename' | Prevented: attempt compiles but has no effect | stdlib |  |
| [58](https://cwe.mitre.org/data/definitions/58.html) | Path equivalence: Windows 8.3 filename | Prevented: attempt compiles but has no effect | stdlib | PROGRA~1 is a valid name (D4), and an operation by it reaches only an entry stored as exactly PROGRA~1: where a volume would resolve it as the short name of another entry, the exact-name rule refuses it (-24). |
| [59](https://cwe.mitre.org/data/definitions/59.html) | Improper link resolution before file access (link following) | Not applicable (yet) | — | No file operation follows a link (SINK-TYPES-PATHS-V0.1): every component beneath a Directory is opened without following one, the last included, and a link gives HOST_FS_DENIED; a root is the operator's argument, resolved once. The atlas cannot make a link, so the attempts are in tests/fs/fs_escape.py. |
| [66](https://cwe.mitre.org/data/definitions/66.html) | File name that identifies a virtual resource: a Windows device with an extension | Prevented: attempt compiles but has no effect | stdlib |  |
| [67](https://cwe.mitre.org/data/definitions/67.html) | Windows device name | Prevented: attempt compiles but has no effect | stdlib |  |
| [69](https://cwe.mitre.org/data/definitions/69.html) | Windows ::DATA alternate data stream | Prevented: attempt compiles but has no effect | stdlib |  |
| [72](https://cwe.mitre.org/data/definitions/72.html) | Apple HFS+ alternate data stream path ('..namedfork') | Prevented: attempt compiles but has no effect | stdlib |  |
| [73](https://cwe.mitre.org/data/definitions/73.html) | External control of file name or path | Prevented: rejected at compile time | language | `CWE-22`. SINK-TYPES-PATHS-V0.1: no file operation takes a string or Tainted; a RelPath is made only by validate_path(), validate_name(), arg_name(), path_join() or fixed text the compiler checks, and every operation resolves beneath a Directory. |
| [74](https://cwe.mitre.org/data/definitions/74.html) | Injection (generic) | Prevented: rejected at compile time | language | `CWE-20`. |
| [77](https://cwe.mitre.org/data/definitions/77.html) | Command injection | Prevented: rejected at compile time | language | `CWE-78`. |
| [78](https://cwe.mitre.org/data/definitions/78.html) | OS command injection | Prevented: rejected at compile time | stdlib | `CWE-78`. |
| [78](https://cwe.mitre.org/data/definitions/78.html) | OS command injection (via run with untrusted argument) | Prevented: rejected at compile time | language | `CWE-88`. No shell exists, and every argument of run() is an Arg: fixed text, or an option written with its value ("--name=" + value), whose value may hold a number. Untrusted or computed text is refused in every position, after "--" too, and data is never a word: a validated identifier waits for declared program interfaces (S3a). |
| [78](https://cwe.mitre.org/data/definitions/78.html) | OS command injection (through a shell named as the program) | Prevented: rejected at compile time | language | `CWE-78`. Shells, interpreters and launchers (sh, env, python, xargs and others) take only literal arguments. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting | Prevented: rejected at compile time | language | `CWE-20`. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (via the wrong escaper) | Prevented: rejected at compile time | language | `CWE-116`. escape_log() returns LogText and escape_html() returns Html; neither can pass as a plain string. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (via byte-by-byte laundering) | Prevented: rejected at compile time | language | `CWE-20`. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (laundering through a helper function) | Prevented: rejected at compile time | language | `CWE-20`. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (escaped text in an unquoted attribute) | Prevented: rejected at compile time | language | `CWE-79`. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (escaped text in a URL attribute) | Prevented: rejected at compile time | language | `CWE-79`. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (escaped text in a script block) | Prevented: rejected at compile time | language | `CWE-79`. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (Html assembled across separate statements) | Prevented: rejected at compile time | language | `CWE-79`. Any Html value joined after markup is checked against the context the markup before it leaves open, whether it is escape_html()'s result or a variable, call or field holding Html. Before this the attempt was recorded as a gap. |
| [79](https://cwe.mitre.org/data/definitions/79.html) | Cross-site scripting (an open tag carried in an Html value) | Prevented: rejected at compile time | language | `CWE-79`. Every value of type Html is complete markup: an Html value may not end inside a tag, a script or style element or a comment, so the context of a later join is always known. |
| [80](https://cwe.mitre.org/data/definitions/80.html) | Basic XSS (improper neutralization of script tags) | Prevented: attempt compiles but has no effect | stdlib |  |
| [81](https://cwe.mitre.org/data/definitions/81.html) | XSS in an error message web page | Prevented: attempt compiles but has no effect | stdlib |  |
| [82](https://cwe.mitre.org/data/definitions/82.html) | XSS in attributes of IMG tags | Prevented: rejected at compile time | language | `CWE-79`. |
| [83](https://cwe.mitre.org/data/definitions/83.html) | XSS in an unquoted attribute | Prevented: rejected at compile time | language | `CWE-79`. |
| [84](https://cwe.mitre.org/data/definitions/84.html) | XSS through an encoded URI scheme | Prevented: rejected at compile time | language | `CWE-79`. |
| [85](https://cwe.mitre.org/data/definitions/85.html) | Doubled character XSS manipulation | Prevented: attempt compiles but has no effect | stdlib |  |
| [88](https://cwe.mitre.org/data/definitions/88.html) | Argument injection | Prevented: rejected at compile time | language | `CWE-88`. |
| [88](https://cwe.mitre.org/data/definitions/88.html) | Argument injection (computed argument read as an option) | Prevented: rejected at compile time | language | `CWE-88`. No argument of run() is computed text (Arg), and a number computed at run time stands only as the value of a long option written before it ("--lines=" + int_to_str(n)), never as a word of its own; validate_path() also refuses a leading '-'. |
| [89](https://cwe.mitre.org/data/definitions/89.html) | SQL injection (attempt through a bound parameter) | Prevented: attempt compiles but has no effect | stdlib |  |
| [89](https://cwe.mitre.org/data/definitions/89.html) | SQL injection | Prevented: rejected at compile time | language | `CWE-89`. |
| [89](https://cwe.mitre.org/data/definitions/89.html) | SQL injection (query held in a variable) | Prevented: rejected at compile time | language | `CWE-89`. |
| [90](https://cwe.mitre.org/data/definitions/90.html) | LDAP injection | Not applicable (yet) | — | No LDAP facility. |
| [91](https://cwe.mitre.org/data/definitions/91.html) | XML injection | Inexpressible: no such construct or API exists | stdlib |  |
| [93](https://cwe.mitre.org/data/definitions/93.html) | CRLF injection | Prevented: rejected at compile time | language | `CWE-117`. |
| [94](https://cwe.mitre.org/data/definitions/94.html) | Code injection | Inexpressible: no such construct or API exists | language |  |
| [95](https://cwe.mitre.org/data/definitions/95.html) | Eval injection | Prevented: rejected at compile time | language | `CWE-95`. |
| [96](https://cwe.mitre.org/data/definitions/96.html) | Static code injection | Inexpressible: no such construct or API exists | language |  |
| [97](https://cwe.mitre.org/data/definitions/97.html) | Server-side includes injection | Not applicable (yet) | — | No web server facility. |
| [98](https://cwe.mitre.org/data/definitions/98.html) | PHP remote file inclusion | Inexpressible: no such construct or API exists | language |  |
| [99](https://cwe.mitre.org/data/definitions/99.html) | Resource injection | Prevented: rejected at compile time | language | `CWE-22`. SINK-TYPES-PATHS-V0.1: no file operation takes a string or Tainted; a RelPath is made only by validate_path(), validate_name(), arg_name(), path_join() or fixed text the compiler checks, and every operation resolves beneath a Directory. |
| [113](https://cwe.mitre.org/data/definitions/113.html) | HTTP response splitting | Not applicable (yet) | — | No HTTP facility yet; header output would follow the CWE-93 rule. |
| [114](https://cwe.mitre.org/data/definitions/114.html) | Process control | Inexpressible: no such construct or API exists | stdlib |  |
| [116](https://cwe.mitre.org/data/definitions/116.html) | Improper encoding or escaping of output | Prevented: rejected at compile time | language | `CWE-116`. Escaped text is typed by its context (Html, LogText) and cannot pass as a plain string. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | Improper encoding: JSON-escaped fragment written into a CSV file | Prevented: rejected at compile time | language | `CWE-434`. SINK-TYPES-V0.1 S2 (rv14 B2): no format-agnostic write. dir_write() takes fixed text or Bytes; computed text is written only by the sink of its format, bound to that format's extensions. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | HTML context passed to CSV sink | Prevented: rejected at compile time | language | `CWE-116`. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | CSV context passed to HTML sink | Prevented: rejected at compile time | language | `CWE-116`. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | CSV context passed to terminal output | Prevented: rejected at compile time | language | `CWE-116`. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | Plain string passed to CSV sink | Prevented: rejected at compile time | language | `CWE-116`. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | HTML context passed to format-agnostic file sink | Prevented: rejected at compile time | language | `CWE-116`. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | Mixed CSV and HTML contexts concatenated | Prevented: rejected at compile time | language | `CWE-116`. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | CSV context erased by assignment to string | Prevented: rejected at compile time | language | `CWE-116`. |
| [116](https://cwe.mitre.org/data/definitions/116.html) | Tainted value concatenated into CSV context | Prevented: rejected at compile time | language | `CWE-116`. |
| [117](https://cwe.mitre.org/data/definitions/117.html) | Log injection (attempt after escape_log) | Prevented: attempt compiles but has no effect | stdlib |  |
| [117](https://cwe.mitre.org/data/definitions/117.html) | Log forging by choosing literals byte by byte | Prevented: rejected at compile time | language | `CWE-20`. IMPLICIT-FLOW-V0.1 R3 to R6: where control repeats, a literal that the encoder would have changed is not written under a choice that input made. |
| [117](https://cwe.mitre.org/data/definitions/117.html) | Improper output neutralization for logs | Prevented: rejected at compile time | language | `CWE-117`. |
| [119](https://cwe.mitre.org/data/definitions/119.html) | Improper restriction of operations within memory buffer bounds | Prevented: stopped safely at run time | runtime | `CWE-787`. |
| [120](https://cwe.mitre.org/data/definitions/120.html) | Buffer copy without checking size of input (classic overflow) | Prevented: rejected at compile time | stdlib | `CWE-120`. |
| [121](https://cwe.mitre.org/data/definitions/121.html) | Stack-based buffer overflow | Inexpressible: no such construct or API exists | language |  |
| [122](https://cwe.mitre.org/data/definitions/122.html) | Heap-based buffer overflow | Prevented: stopped safely at run time | runtime | `CWE-787`. |
| [123](https://cwe.mitre.org/data/definitions/123.html) | Write-what-where condition | Inexpressible: no such construct or API exists | language |  |
| [124](https://cwe.mitre.org/data/definitions/124.html) | Buffer underwrite | Prevented: stopped safely at run time | runtime | `CWE-787`. |
| [125](https://cwe.mitre.org/data/definitions/125.html) | Out-of-bounds read | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [126](https://cwe.mitre.org/data/definitions/126.html) | Buffer over-read | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [127](https://cwe.mitre.org/data/definitions/127.html) | Buffer under-read | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [128](https://cwe.mitre.org/data/definitions/128.html) | Wrap-around error | Prevented: stopped safely at run time | runtime | `CWE-190`. |
| [129](https://cwe.mitre.org/data/definitions/129.html) | Improper validation of array index | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [131](https://cwe.mitre.org/data/definitions/131.html) | Incorrect calculation of buffer size | Inexpressible: no such construct or API exists | language |  |
| [134](https://cwe.mitre.org/data/definitions/134.html) | Use of externally-controlled format string | Prevented: rejected at compile time | language | `CWE-134`. |
| [141](https://cwe.mitre.org/data/definitions/141.html) | Improper neutralisation of argument delimiters | Prevented: rejected at compile time | language | `CWE-88`. |
| [144](https://cwe.mitre.org/data/definitions/144.html) | Improper neutralisation of line delimiters (log forging) | Prevented: attempt compiles but has no effect | stdlib |  |
| [146](https://cwe.mitre.org/data/definitions/146.html) | Improper neutralisation of command delimiters | Prevented: rejected at compile time | language | `CWE-88`. No shell interprets a delimiter, and untrusted text is not an argument of run() at all (Arg). |
| [149](https://cwe.mitre.org/data/definitions/149.html) | Improper neutralisation of quoting syntax (SQL) | Prevented: rejected at compile time | language | `CWE-89`. |
| [150](https://cwe.mitre.org/data/definitions/150.html) | Improper neutralisation of escape and control sequences (terminal) | Prevented: rejected at compile time | language | `CWE-117`. |
| [151](https://cwe.mitre.org/data/definitions/151.html) | Improper neutralisation of comment delimiters (SQL) | Prevented: attempt compiles but has no effect | stdlib | The comment delimiter is bound as a parameter value, so it is data. |
| [158](https://cwe.mitre.org/data/definitions/158.html) | Improper neutralisation of a NUL byte in a path | Prevented: attempt compiles but has no effect | stdlib |  |
| [170](https://cwe.mitre.org/data/definitions/170.html) | Improper null termination | Prevented: attempt compiles but has no effect | language | Strings carry their length; an embedded zero byte does not truncate them. |
| [172](https://cwe.mitre.org/data/definitions/172.html) | Encoding error | Not applicable (yet) | — | Strings are bytes; encodings are not interpreted. |
| [176](https://cwe.mitre.org/data/definitions/176.html) | Improper handling of Unicode encoding | Prevented: attempt compiles but has no effect | stdlib |  |
| [178](https://cwe.mitre.org/data/definitions/178.html) | Improper handling of case sensitivity | Logic or design decision: beyond any language | — | Whether 'Admin' and 'admin' are the same name is a design decision. |
| [180](https://cwe.mitre.org/data/definitions/180.html) | Incorrect behaviour order: validate before canonicalize | Not applicable (yet) | — | No canonicalisation API. |
| [185](https://cwe.mitre.org/data/definitions/185.html) | Incorrect regular expression | Inexpressible: no such construct or API exists | stdlib |  |
| [188](https://cwe.mitre.org/data/definitions/188.html) | Reliance on data/memory layout | Inexpressible: no such construct or API exists | language |  |
| [190](https://cwe.mitre.org/data/definitions/190.html) | Integer overflow or wraparound | Prevented: stopped safely at run time | runtime | `CWE-190`. |
| [190](https://cwe.mitre.org/data/definitions/190.html) | Integer overflow (bits shifted out by <<) | Prevented: stopped safely at run time | runtime | `CWE-190`. << is checked like multiplication; wrapping_shl() is the explicit modular form. |
| [191](https://cwe.mitre.org/data/definitions/191.html) | Integer underflow | Prevented: stopped safely at run time | runtime | `CWE-191`. |
| [192](https://cwe.mitre.org/data/definitions/192.html) | Integer coercion error | Inexpressible: no such construct or API exists | language |  |
| [193](https://cwe.mitre.org/data/definitions/193.html) | Off-by-one error | Prevented: stopped safely at run time | runtime | `CWE-125`. The logic error remains; its effect is a safe stop, not an out-of-bounds read. |
| [194](https://cwe.mitre.org/data/definitions/194.html) | Unexpected sign extension | Inexpressible: no such construct or API exists | language |  |
| [195](https://cwe.mitre.org/data/definitions/195.html) | Signed to unsigned conversion error | Inexpressible: no such construct or API exists | language |  |
| [196](https://cwe.mitre.org/data/definitions/196.html) | Unsigned to signed conversion error | Inexpressible: no such construct or API exists | language |  |
| [197](https://cwe.mitre.org/data/definitions/197.html) | Numeric truncation error | Inexpressible: no such construct or API exists | language |  |
| [200](https://cwe.mitre.org/data/definitions/200.html) | Exposure of sensitive information | Prevented: rejected at compile time | language | `CWE-200`. |
| [203](https://cwe.mitre.org/data/definitions/203.html) | Observable discrepancy (e.g. username enumeration) | Logic or design decision: beyond any language | — | What a response reveals is a design decision. |
| [208](https://cwe.mitre.org/data/definitions/208.html) | Observable timing discrepancy | Prevented: rejected at compile time | language | `CWE-208`. |
| [208](https://cwe.mitre.org/data/definitions/208.html) | Timing discrepancy (token compared as a plain string) | Prevented: rejected at compile time | language | `CWE-208`. |
| [209](https://cwe.mitre.org/data/definitions/209.html) | Error message containing sensitive information | Prevented: rejected at compile time | language | `CWE-200`. |
| [210](https://cwe.mitre.org/data/definitions/210.html) | Self-generated error message with sensitive information | Prevented: attempt compiles but has no effect | runtime | Runtime stops report the file, line and check, never data values. The test expects the stop's stderr to be data-free. |
| [214](https://cwe.mitre.org/data/definitions/214.html) | Invocation of process using visible sensitive information | Prevented: attempt compiles but has no effect | language | Secrets cannot be passed to run(); a separate test proves that (CWE-532). |
| [214](https://cwe.mitre.org/data/definitions/214.html) | Sensitive information on a command line | Prevented: rejected at compile time | language | `CWE-532`. |
| [215](https://cwe.mitre.org/data/definitions/215.html) | Insertion of sensitive information into debugging code | Prevented: rejected at compile time | language | `CWE-532`. |
| [226](https://cwe.mitre.org/data/definitions/226.html) | Sensitive information in resource not removed before reuse | Prevented: attempt compiles but has no effect | runtime | Memory is zeroed when the collector reuses it and when it is allocated. Freed but not yet reused memory is not wiped; see CWE-244. |
| [242](https://cwe.mitre.org/data/definitions/242.html) | Use of inherently dangerous function | Prevented: rejected at compile time | stdlib | `CWE-120`. |
| [243](https://cwe.mitre.org/data/definitions/243.html) | Creation of chroot jail without changing working directory | Inexpressible: no such construct or API exists | stdlib |  |
| [244](https://cwe.mitre.org/data/definitions/244.html) | Improper clearing of heap memory before release (heap inspection) | Prevented: attempt compiles but has no effect | runtime | Secrets live in their own memory class and are zeroed when collected; tests/unit proves it. Password-hashing scratch buffers are wiped too. |
| [248](https://cwe.mitre.org/data/definitions/248.html) | Uncaught exception | Inexpressible: no such construct or API exists | language |  |
| [250](https://cwe.mitre.org/data/definitions/250.html) | Execution with unnecessary privileges | Not applicable (yet) | — | Deployment concern; capability-based I/O (v0.6) limits what code can touch. |
| [252](https://cwe.mitre.org/data/definitions/252.html) | Unchecked return value | Prevented: rejected at compile time | language | `CWE-252`. Warning; an error with --strict (tested that way). |
| [253](https://cwe.mitre.org/data/definitions/253.html) | Incorrect check of function return value | Prevented: rejected at compile time | language | `type mismatch`. |
| [256](https://cwe.mitre.org/data/definitions/256.html) | Plaintext storage of a password | Prevented: rejected at compile time | language | `CWE-256`. |
| [257](https://cwe.mitre.org/data/definitions/257.html) | Storing passwords in a recoverable format | Prevented: rejected at compile time | language | `CWE-256`. |
| [258](https://cwe.mitre.org/data/definitions/258.html) | Password read from a configuration file | Prevented: rejected at compile time | language | `expected Secret, found Tainted`. A Secret only comes from secret_env(); file contents are Tainted. |
| [259](https://cwe.mitre.org/data/definitions/259.html) | Use of hard-coded password | Prevented: rejected at compile time | language | `CWE-798`. |
| [266](https://cwe.mitre.org/data/definitions/266.html) | Incorrect privilege assignment | Logic or design decision: beyond any language | — | Default roles are policy. |
| [269](https://cwe.mitre.org/data/definitions/269.html) | Improper privilege management | Prevented: rejected at compile time | language | `CWE-862`. Changing a sensitive record also needs a grant. |
| [276](https://cwe.mitre.org/data/definitions/276.html) | Incorrect default permissions | Not applicable (yet) | — | Files are created with the process umask; a file API with explicit permissions is planned with capabilities. |
| [284](https://cwe.mitre.org/data/definitions/284.html) | Improper access control | Prevented: rejected at compile time | language | `CWE-862`. |
| [285](https://cwe.mitre.org/data/definitions/285.html) | Improper authorization | Prevented: rejected at compile time | language | `CWE-862`. |
| [287](https://cwe.mitre.org/data/definitions/287.html) | Improper authentication | Logic or design decision: beyond any language | — | Authentication logic is a design decision; a session and authentication framework is on the roadmap. |
| [288](https://cwe.mitre.org/data/definitions/288.html) | Authentication bypass using an alternate path | Prevented: rejected at compile time | language | `CWE-862`. Every path to sensitive data needs a grant, so a second unprotected path does not compile. |
| [290](https://cwe.mitre.org/data/definitions/290.html) | Authentication bypass by spoofing | Not applicable (yet) | — | Network concern. |
| [294](https://cwe.mitre.org/data/definitions/294.html) | Authentication bypass by capture-replay | Not applicable (yet) | — | Network concern. |
| [295](https://cwe.mitre.org/data/definitions/295.html) | Improper certificate validation | Inexpressible: no such construct or API exists | stdlib |  |
| [297](https://cwe.mitre.org/data/definitions/297.html) | Improper validation of certificate with host mismatch | Inexpressible: no such construct or API exists | stdlib |  |
| [302](https://cwe.mitre.org/data/definitions/302.html) | Authentication bypass by assumed-immutable data | Prevented: rejected at compile time | language | `CWE-807`. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (an operation only the local user can call) | Prevented under a stated threat-model assumption | language | No entry point reaches it: only main, run by the user the operating system authenticated (assumption A1 of PROTECTED-BY-DEFAULT.md), calls it, with that user's own authority. Another actor reaches a program only through a declared entry point (assumption A2: Capstan has no listener API, which tests/unit/no_listener_api.py checks), and behind a public one R2 refuses the effect. Shroud windows are not yet entry points (D4), so a GUI program is outside this. Before R2 this attempt was recorded as a gap. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (a public route deletes records) | Prevented: rejected at compile time | language | `CWE-306`. R2 (docs/architecture/PROTECTED-BY-DEFAULT.md): a public entry point is unauthenticated code, so it may act outside the program only through a protected function, which needs a grant. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (the effect two calls down) | Prevented: rejected at compile time | language | `CWE-306`. The rule follows calls through every function the handler reaches. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (shared state changed) | Prevented: rejected at compile time | language | `CWE-306`. State that outlives the request counts as a critical effect: a constant's collection changed in place. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (the effect in a policy the handler evaluates) | Prevented: rejected at compile time | language | `CWE-306`. authorize evaluates the policy's body behind the entry point, so the rule follows it. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (a grant of a public policy) | Prevented: rejected at compile time | language | `CWE-306`. A grant of a public policy costs nothing, so a function protected by one is no authentication: the rule walks into it. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (a constant changed through an alias) | Prevented: rejected at compile time | language | `CWE-306`. A constant that is not a plain value may be used behind a public entry point only through reads that end in a plain value, so no alias, parameter, return value or method can change it. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (a constant changed through an enum payload) | Prevented: rejected at compile time | language | `CWE-306`. An enum whose variant carries a struct or a collection is a reference: a match binding reaches into the payload. |
| [306](https://cwe.mitre.org/data/definitions/306.html) | Missing authentication for critical function (an entry point with no policy) | Prevented: rejected at compile time | language | `expected 'policy'`. R1: a route must name a policy, or say public policy; there is no form without one. |
| [307](https://cwe.mitre.org/data/definitions/307.html) | Improper restriction of excessive authentication attempts | Logic or design decision: beyond any language | — | Rate limiting is a design decision (the slow password hash already limits guessing speed). |
| [308](https://cwe.mitre.org/data/definitions/308.html) | Use of single-factor authentication | Not applicable (yet) | — | Design concern. |
| [311](https://cwe.mitre.org/data/definitions/311.html) | Missing encryption of sensitive data | Not applicable (yet) | — | No encryption API yet (seal()/open() planned for v0.6). |
| [312](https://cwe.mitre.org/data/definitions/312.html) | Cleartext storage of sensitive information | Prevented: rejected at compile time | language | `CWE-532`. |
| [316](https://cwe.mitre.org/data/definitions/316.html) | Cleartext storage of sensitive information in memory | Not applicable (yet) | — | As CWE-244. |
| [319](https://cwe.mitre.org/data/definitions/319.html) | Cleartext transmission of sensitive information | Inexpressible: no such construct or API exists | stdlib |  |
| [321](https://cwe.mitre.org/data/definitions/321.html) | Use of hard-coded cryptographic key | Prevented: rejected at compile time | language | `CWE-798`. |
| [323](https://cwe.mitre.org/data/definitions/323.html) | Reusing a nonce, key pair in encryption | Inexpressible: no such construct or API exists | stdlib |  |
| [324](https://cwe.mitre.org/data/definitions/324.html) | Use of a key past its expiration date | Inexpressible: no such construct or API exists | stdlib |  |
| [325](https://cwe.mitre.org/data/definitions/325.html) | Missing cryptographic step | Inexpressible: no such construct or API exists | stdlib |  |
| [326](https://cwe.mitre.org/data/definitions/326.html) | Inadequate encryption strength | Inexpressible: no such construct or API exists | stdlib |  |
| [327](https://cwe.mitre.org/data/definitions/327.html) | Use of a broken or risky cryptographic algorithm | Prevented: rejected at compile time | stdlib | `CWE-327`. |
| [328](https://cwe.mitre.org/data/definitions/328.html) | Use of weak hash | Prevented: rejected at compile time | stdlib | `CWE-327`. |
| [329](https://cwe.mitre.org/data/definitions/329.html) | Generation of predictable IV with CBC mode | Inexpressible: no such construct or API exists | stdlib |  |
| [330](https://cwe.mitre.org/data/definitions/330.html) | Use of insufficiently random values | Prevented: rejected at compile time | stdlib | `CWE-338`. |
| [331](https://cwe.mitre.org/data/definitions/331.html) | Insufficient entropy | Prevented: rejected at compile time | stdlib | `CWE-338`. |
| [335](https://cwe.mitre.org/data/definitions/335.html) | Incorrect usage of seeds in PRNG | Inexpressible: no such construct or API exists | stdlib |  |
| [336](https://cwe.mitre.org/data/definitions/336.html) | Same seed in a PRNG | Inexpressible: no such construct or API exists | stdlib |  |
| [337](https://cwe.mitre.org/data/definitions/337.html) | Predictable seed in a PRNG | Inexpressible: no such construct or API exists | stdlib |  |
| [338](https://cwe.mitre.org/data/definitions/338.html) | Use of cryptographically weak PRNG | Prevented: rejected at compile time | stdlib | `CWE-338`. |
| [345](https://cwe.mitre.org/data/definitions/345.html) | Insufficient verification of data authenticity | Not applicable (yet) | — | No signature API yet. |
| [347](https://cwe.mitre.org/data/definitions/347.html) | Improper verification of cryptographic signature | Inexpressible: no such construct or API exists | stdlib |  |
| [352](https://cwe.mitre.org/data/definitions/352.html) | Cross-site request forgery | Not applicable (yet) | — | No web facility yet (CSRF tokens planned in the web framework). |
| [353](https://cwe.mitre.org/data/definitions/353.html) | Missing support for integrity check | Logic or design decision: beyond any language | — | hash() and hash_verify() are available, but checking integrity is the program's decision: a protocol that never checks it can be written. Before the layer review this attempt was recorded as neutral. |
| [359](https://cwe.mitre.org/data/definitions/359.html) | Exposure of private personal information | Prevented: rejected at compile time | language | `CWE-862`. Personal data declared sensitive can only be read under a grant. |
| [362](https://cwe.mitre.org/data/definitions/362.html) | Concurrent execution using shared resource with improper synchronization (race) | Inexpressible: no such construct or API exists | language |  |
| [364](https://cwe.mitre.org/data/definitions/364.html) | Signal handler race condition | Inexpressible: no such construct or API exists | stdlib |  |
| [366](https://cwe.mitre.org/data/definitions/366.html) | Race condition within a thread | Inexpressible: no such construct or API exists | language |  |
| [367](https://cwe.mitre.org/data/definitions/367.html) | Time-of-check time-of-use race | Inexpressible: no such construct or API exists | stdlib | There is no separate existence check; dir_read(here, path, 4096) returns the contents or none in one step, resolving the name once. |
| [367](https://cwe.mitre.org/data/definitions/367.html) | Time-of-check time-of-use (grant used after the checked data changed) | Prevented: stopped safely at run time | runtime | `CWE-367`. Each protected call evaluates the policy again on the grant's arguments. |
| [369](https://cwe.mitre.org/data/definitions/369.html) | Divide by zero | Prevented: stopped safely at run time | runtime | `CWE-369`. |
| [377](https://cwe.mitre.org/data/definitions/377.html) | Insecure temporary file | Not applicable (yet) | — | No temporary-file API. |
| [384](https://cwe.mitre.org/data/definitions/384.html) | Session fixation | Not applicable (yet) | — | No session facility. |
| [385](https://cwe.mitre.org/data/definitions/385.html) | Covert timing channel | Not applicable (yet) | — | Below the language. |
| [390](https://cwe.mitre.org/data/definitions/390.html) | Detection of error condition without action | Prevented: rejected at compile time | language | `CWE-390`. An empty else is a warning; an error with --strict (tested that way). |
| [391](https://cwe.mitre.org/data/definitions/391.html) | Unchecked error condition | Prevented: rejected at compile time | language | `CWE-476`. |
| [395](https://cwe.mitre.org/data/definitions/395.html) | Catching NullPointerException to detect null dereference | Inexpressible: no such construct or API exists | language |  |
| [396](https://cwe.mitre.org/data/definitions/396.html) | Declaration of catch for generic exception | Inexpressible: no such construct or API exists | language |  |
| [397](https://cwe.mitre.org/data/definitions/397.html) | Declaration of throws for generic exception | Inexpressible: no such construct or API exists | language |  |
| [400](https://cwe.mitre.org/data/definitions/400.html) | Uncontrolled resource consumption | Prevented: stopped safely at run time | runtime | `CWE-400`. The heap limit (CAPSTAN_MAX_HEAP; 64 MB in this test) stops runaway allocation safely. validate_range() bounds input values. |
| [401](https://cwe.mitre.org/data/definitions/401.html) | Missing release of memory after effective lifetime (leak) | Prevented: attempt compiles but has no effect | runtime | Unreachable memory is collected. Memory still reachable from live data (a growing global list) is retained by design. |
| [404](https://cwe.mitre.org/data/definitions/404.html) | Improper resource shutdown or release | Inexpressible: no such construct or API exists | stdlib | Files are read and written whole; there are no handles to leak. |
| [404](https://cwe.mitre.org/data/definitions/404.html) | Improper resource shutdown or release | Prevented: rejected at compile time | language | `CWE-772`. A linear resource released on one branch only. |
| [405](https://cwe.mitre.org/data/definitions/405.html) | Asymmetric resource consumption (amplification) | Not applicable (yet) | — | Network concern. |
| [407](https://cwe.mitre.org/data/definitions/407.html) | Inefficient algorithmic complexity | Logic or design decision: beyond any language | — | Algorithm choice is a design decision. |
| [415](https://cwe.mitre.org/data/definitions/415.html) | Double free | Prevented: rejected at compile time | language | `CWE-415`. |
| [416](https://cwe.mitre.org/data/definitions/416.html) | Use after free | Prevented: rejected at compile time | language | `CWE-415`. There is no free(); memory is reclaimed only when unreachable. |
| [425](https://cwe.mitre.org/data/definitions/425.html) | Direct request (forced browsing) | Not applicable (yet) | — | No web facility. |
| [426](https://cwe.mitre.org/data/definitions/426.html) | Untrusted search path | Inexpressible: no such construct or API exists | stdlib |  |
| [427](https://cwe.mitre.org/data/definitions/427.html) | Uncontrolled search path element | Inexpressible: no such construct or API exists | stdlib |  |
| [434](https://cwe.mitre.org/data/definitions/434.html) | Unrestricted file type: C-escaped input written as a web page | Prevented: rejected at compile time | language | `CWE-434`. S2: computed text has no format, so a name chosen for it cannot make a browser read it as HTML. |
| [434](https://cwe.mitre.org/data/definitions/434.html) | Unrestricted file type: CSV text written under an .html name | Prevented: rejected at compile time | language | `CWE-434`. S2: each typed write is bound to its format's extensions; a validated name that does not fit fails at run time (HOST_FS_FORMAT_MISMATCH, -25). |
| [454](https://cwe.mitre.org/data/definitions/454.html) | External initialisation of trusted variables | Prevented: rejected at compile time | language | `CWE-20`. |
| [456](https://cwe.mitre.org/data/definitions/456.html) | Missing initialisation of a variable | Prevented: rejected at compile time | language | `CWE-457`. |
| [457](https://cwe.mitre.org/data/definitions/457.html) | Use of uninitialized variable | Prevented: rejected at compile time | language | `CWE-457`. |
| [457](https://cwe.mitre.org/data/definitions/457.html) | Use of uninitialized variable | Prevented: rejected at compile time | language | `CWE-457`. A constant read before it has a value, through a function called from an earlier constant's initialiser: every initialiser may reach only constants that already have one. |
| [459](https://cwe.mitre.org/data/definitions/459.html) | Incomplete cleanup | Inexpressible: no such construct or API exists | stdlib |  |
| [460](https://cwe.mitre.org/data/definitions/460.html) | Improper cleanup on thrown exception | Inexpressible: no such construct or API exists | language |  |
| [463](https://cwe.mitre.org/data/definitions/463.html) | Deletion of data structure sentinel | Inexpressible: no such construct or API exists | language |  |
| [466](https://cwe.mitre.org/data/definitions/466.html) | Return of pointer value outside of expected range | Inexpressible: no such construct or API exists | language |  |
| [467](https://cwe.mitre.org/data/definitions/467.html) | Use of sizeof() on a pointer type | Inexpressible: no such construct or API exists | language |  |
| [468](https://cwe.mitre.org/data/definitions/468.html) | Incorrect pointer scaling | Inexpressible: no such construct or API exists | language |  |
| [469](https://cwe.mitre.org/data/definitions/469.html) | Use of pointer subtraction to determine size | Inexpressible: no such construct or API exists | language |  |
| [470](https://cwe.mitre.org/data/definitions/470.html) | Use of externally-controlled input to select classes or code (unsafe reflection) | Inexpressible: no such construct or API exists | language |  |
| [476](https://cwe.mitre.org/data/definitions/476.html) | NULL pointer dereference | Prevented: rejected at compile time | language | `CWE-476`. |
| [477](https://cwe.mitre.org/data/definitions/477.html) | Use of obsolete function | Prevented: rejected at compile time | stdlib | `CWE-327`. |
| [478](https://cwe.mitre.org/data/definitions/478.html) | Missing default case in multiple condition expression | Prevented: rejected at compile time | language | `CWE-478`. match must handle every variant or have an else branch. |
| [479](https://cwe.mitre.org/data/definitions/479.html) | Signal handler use of a non-reentrant function | Inexpressible: no such construct or API exists | stdlib |  |
| [480](https://cwe.mitre.org/data/definitions/480.html) | Use of incorrect operator | Logic or design decision: beyond any language | — | Which operator was meant is the programmer's intent. |
| [480](https://cwe.mitre.org/data/definitions/480.html) | Use of incorrect operator (bitwise on booleans) | Prevented: rejected at compile time | language | `CWE-480`. |
| [481](https://cwe.mitre.org/data/definitions/481.html) | Assigning instead of comparing | Inexpressible: no such construct or API exists | language |  |
| [482](https://cwe.mitre.org/data/definitions/482.html) | Comparing instead of assigning | Prevented: rejected at compile time | language | `expression result is unused`. |
| [483](https://cwe.mitre.org/data/definitions/483.html) | Incorrect block delimitation | Inexpressible: no such construct or API exists | language | Braces are mandatory. |
| [484](https://cwe.mitre.org/data/definitions/484.html) | Omitted break statement in switch | Inexpressible: no such construct or API exists | language | match has no fall-through between cases. |
| [486](https://cwe.mitre.org/data/definitions/486.html) | Comparison of classes by name | Inexpressible: no such construct or API exists | language |  |
| [489](https://cwe.mitre.org/data/definitions/489.html) | Active debug code | Prevented: rejected at compile time | language | `CWE-489`. A debug switch left on is an error in --release builds (tested that way). |
| [492](https://cwe.mitre.org/data/definitions/492.html) | Use of inner class containing sensitive data | Inexpressible: no such construct or API exists | language |  |
| [494](https://cwe.mitre.org/data/definitions/494.html) | Download of code without integrity check | Inexpressible: no such construct or API exists | stdlib |  |
| [497](https://cwe.mitre.org/data/definitions/497.html) | Exposure of sensitive system information | Not applicable (yet) | — | No system-information API. |
| [499](https://cwe.mitre.org/data/definitions/499.html) | Serializable class containing sensitive data | Inexpressible: no such construct or API exists | stdlib |  |
| [502](https://cwe.mitre.org/data/definitions/502.html) | Deserialization of untrusted data | Inexpressible: no such construct or API exists | stdlib |  |
| [506](https://cwe.mitre.org/data/definitions/506.html) | Embedded malicious code | Not applicable (yet) | — | Supply-chain concern; signed packages are planned. |
| [521](https://cwe.mitre.org/data/definitions/521.html) | Weak password requirements | Logic or design decision: beyond any language | — | Password rules are policy. |
| [522](https://cwe.mitre.org/data/definitions/522.html) | Insufficiently protected credentials | Prevented: rejected at compile time | language | `CWE-200`. |
| [532](https://cwe.mitre.org/data/definitions/532.html) | Insertion of sensitive information into log file | Prevented: rejected at compile time | language | `CWE-532`. |
| [532](https://cwe.mitre.org/data/definitions/532.html) | Insertion of sensitive information into output (hash of a secret) | Prevented: rejected at compile time | language | `CWE-532`. A fast hash of a short secret is reversed by trying every value. |
| [538](https://cwe.mitre.org/data/definitions/538.html) | Insertion of sensitive information into externally-accessible file | Prevented: rejected at compile time | language | `CWE-532`. |
| [543](https://cwe.mitre.org/data/definitions/543.html) | Use of singleton pattern without synchronization | Inexpressible: no such construct or API exists | language |  |
| [546](https://cwe.mitre.org/data/definitions/546.html) | Suspicious comment | Prevented: rejected at compile time | language | `CWE-546`. A warning; an error with --strict (tested that way). |
| [547](https://cwe.mitre.org/data/definitions/547.html) | Use of hard-coded, security-relevant constants | Prevented: rejected at compile time | language | `CWE-547`. A warning; an error with --strict (tested that way). |
| [552](https://cwe.mitre.org/data/definitions/552.html) | Files or directories accessible to external parties | Not applicable (yet) | — | Deployment concern. |
| [558](https://cwe.mitre.org/data/definitions/558.html) | Use of getlogin() in a multithreaded application | Inexpressible: no such construct or API exists | stdlib |  |
| [560](https://cwe.mitre.org/data/definitions/560.html) | Use of umask() with chmod-style argument | Inexpressible: no such construct or API exists | stdlib |  |
| [561](https://cwe.mitre.org/data/definitions/561.html) | Dead code | Prevented: rejected at compile time | language | `CWE-561`. Warning; an error with --strict (tested that way). |
| [562](https://cwe.mitre.org/data/definitions/562.html) | Return of stack variable address | Inexpressible: no such construct or API exists | language |  |
| [563](https://cwe.mitre.org/data/definitions/563.html) | Assignment to variable without use | Prevented: rejected at compile time | language | `CWE-563`. Warning; an error with --strict (tested that way). |
| [564](https://cwe.mitre.org/data/definitions/564.html) | Hibernate/HQL query built from external input | Prevented: rejected at compile time | language | `CWE-89`. |
| [565](https://cwe.mitre.org/data/definitions/565.html) | Reliance on cookies without validation | Prevented: rejected at compile time | language | `CWE-807`. |
| [567](https://cwe.mitre.org/data/definitions/567.html) | Unsynchronized access to shared data | Inexpressible: no such construct or API exists | language |  |
| [567](https://cwe.mitre.org/data/definitions/567.html) | Unsynchronized access to shared data | Prevented: rejected at compile time | language | `CWE-667`. Lockable data changed under another object's lock. |
| [570](https://cwe.mitre.org/data/definitions/570.html) | Expression is always false | Prevented: rejected at compile time | language | `CWE-570`. Warning; an error with --strict (tested that way). |
| [571](https://cwe.mitre.org/data/definitions/571.html) | Expression is always true | Prevented: rejected at compile time | language | `CWE-571`. Warning; an error with --strict (tested that way). |
| [572](https://cwe.mitre.org/data/definitions/572.html) | Call to thread run() instead of start() | Inexpressible: no such construct or API exists | language |  |
| [580](https://cwe.mitre.org/data/definitions/580.html) | clone() method without super.clone() | Inexpressible: no such construct or API exists | language |  |
| [581](https://cwe.mitre.org/data/definitions/581.html) | Only one of equals() and hashCode() defined | Inexpressible: no such construct or API exists | language |  |
| [584](https://cwe.mitre.org/data/definitions/584.html) | Return inside finally block | Inexpressible: no such construct or API exists | language |  |
| [585](https://cwe.mitre.org/data/definitions/585.html) | Empty synchronized block | Inexpressible: no such construct or API exists | language |  |
| [585](https://cwe.mitre.org/data/definitions/585.html) | Empty synchronized block | Prevented: rejected at compile time | language | `CWE-585`. --strict: an empty critical section is a warning, an error under --strict. |
| [587](https://cwe.mitre.org/data/definitions/587.html) | Assignment of a fixed address to a pointer | Inexpressible: no such construct or API exists | language |  |
| [590](https://cwe.mitre.org/data/definitions/590.html) | Free of memory not on the heap | Prevented: rejected at compile time | language | `CWE-415`. |
| [595](https://cwe.mitre.org/data/definitions/595.html) | Comparison of object references instead of object contents | Prevented: rejected at compile time | language | `cannot compare`. |
| [597](https://cwe.mitre.org/data/definitions/597.html) | Use of wrong operator in string comparison | Prevented: attempt compiles but has no effect | language | == on strings compares contents, not references. |
| [601](https://cwe.mitre.org/data/definitions/601.html) | URL redirection to untrusted site (open redirect) | Not applicable (yet) | — | No web facility. |
| [602](https://cwe.mitre.org/data/definitions/602.html) | Client-side enforcement of server-side security | Not applicable (yet) | — | Architecture concern. |
| [606](https://cwe.mitre.org/data/definitions/606.html) | Unchecked input for loop condition | Prevented: stopped safely at run time | runtime | `CWE-400`. |
| [611](https://cwe.mitre.org/data/definitions/611.html) | XML external entity reference (XXE) | Inexpressible: no such construct or API exists | stdlib |  |
| [613](https://cwe.mitre.org/data/definitions/613.html) | Insufficient session expiration (grant kept beyond its request) | Prevented: rejected at compile time | language | `CWE-613`. |
| [615](https://cwe.mitre.org/data/definitions/615.html) | Inclusion of sensitive information in source code comments (cloud access key) | Prevented: rejected at compile time | language | `CWE-615`. The lexer runs the credential-format scanner over every comment, word by word, and looks for a private key's armour. |
| [615](https://cwe.mitre.org/data/definitions/615.html) | Inclusion of sensitive information in source code comments (token in a block comment) | Prevented: rejected at compile time | language | `CWE-615`. |
| [617](https://cwe.mitre.org/data/definitions/617.html) | Reachable assertion | Prevented: rejected at compile time | language | `CWE-617`. assert() outside tests is a warning; an error with --strict (tested that way). |
| [620](https://cwe.mitre.org/data/definitions/620.html) | Unverified password change | Logic or design decision: beyond any language | — | Workflow design. |
| [621](https://cwe.mitre.org/data/definitions/621.html) | Variable extraction error (PHP extract()) | Inexpressible: no such construct or API exists | language |  |
| [636](https://cwe.mitre.org/data/definitions/636.html) | Not failing securely (failing open) | Prevented: rejected at compile time | language | `default deny`. |
| [639](https://cwe.mitre.org/data/definitions/639.html) | IDOR (policy that ignores the object) | Prevented: rejected at compile time | language | `CWE-639`. Reported as a warning; an error with --strict (tested that way). |
| [639](https://cwe.mitre.org/data/definitions/639.html) | Authorization bypass through user-controlled key (IDOR) | Prevented: stopped safely at run time | runtime | `CWE-639`. |
| [640](https://cwe.mitre.org/data/definitions/640.html) | Weak password recovery mechanism | Not applicable (yet) | — | Design concern. |
| [643](https://cwe.mitre.org/data/definitions/643.html) | XPath injection | Not applicable (yet) | — | No XPath facility. |
| [652](https://cwe.mitre.org/data/definitions/652.html) | XQuery injection | Not applicable (yet) | — | No XQuery facility. |
| [667](https://cwe.mitre.org/data/definitions/667.html) | Improper locking | Inexpressible: no such construct or API exists | language |  |
| [667](https://cwe.mitre.org/data/definitions/667.html) | Improper locking | Prevented: rejected at compile time | language | `CWE-667`. Lockable data changed without its lock. |
| [670](https://cwe.mitre.org/data/definitions/670.html) | Always-incorrect control flow implementation | Logic or design decision: beyond any language | — | Control-flow intent. |
| [672](https://cwe.mitre.org/data/definitions/672.html) | Operation on a resource after expiration or release | Prevented: rejected at compile time | language | `CWE-672`. A linear resource used after release. |
| [674](https://cwe.mitre.org/data/definitions/674.html) | Uncontrolled recursion | Prevented: stopped safely at run time | runtime | `CWE-674`. |
| [676](https://cwe.mitre.org/data/definitions/676.html) | Use of potentially dangerous function | Prevented: rejected at compile time | stdlib | `CWE-120`. |
| [680](https://cwe.mitre.org/data/definitions/680.html) | Integer overflow to buffer overflow | Prevented: stopped safely at run time | runtime | `CWE-190`. |
| [681](https://cwe.mitre.org/data/definitions/681.html) | Incorrect conversion between numeric types | Inexpressible: no such construct or API exists | language |  |
| [682](https://cwe.mitre.org/data/definitions/682.html) | Incorrect calculation | Logic or design decision: beyond any language | — | A wrong formula is a specification error. Overflow from it is still caught. |
| [690](https://cwe.mitre.org/data/definitions/690.html) | Unchecked return value to NULL pointer dereference | Inexpressible: no such construct or API exists | language |  |
| [693](https://cwe.mitre.org/data/definitions/693.html) | Protection mechanism failure | Prevented: rejected at compile time | language | `trust() was removed`. No declaration switches the protection of input off: trust() was removed, and nothing replaces it. |
| [697](https://cwe.mitre.org/data/definitions/697.html) | Incorrect comparison | Logic or design decision: beyond any language | — | Comparison logic is intent. |
| [704](https://cwe.mitre.org/data/definitions/704.html) | Incorrect type conversion or cast | Prevented: stopped safely at run time | runtime | `CWE-704`. |
| [732](https://cwe.mitre.org/data/definitions/732.html) | Incorrect permission assignment for critical resource | Inexpressible: no such construct or API exists | stdlib |  |
| [754](https://cwe.mitre.org/data/definitions/754.html) | Improper check for unusual or exceptional conditions | Prevented: rejected at compile time | language | `CWE-476`. |
| [755](https://cwe.mitre.org/data/definitions/755.html) | Improper handling of exceptional conditions | Prevented: rejected at compile time | language | `CWE-476`. |
| [759](https://cwe.mitre.org/data/definitions/759.html) | Use of a one-way hash without a salt | Prevented: rejected at compile time | language | `CWE-916`. |
| [760](https://cwe.mitre.org/data/definitions/760.html) | Use of a one-way hash with a predictable salt | Prevented: rejected at compile time | language | `CWE-916`. |
| [761](https://cwe.mitre.org/data/definitions/761.html) | Free of pointer not at start of buffer | Prevented: rejected at compile time | language | `CWE-415`. |
| [762](https://cwe.mitre.org/data/definitions/762.html) | Mismatched memory management routines | Prevented: rejected at compile time | language | `CWE-415`. |
| [763](https://cwe.mitre.org/data/definitions/763.html) | Release of invalid pointer or reference | Prevented: rejected at compile time | language | `CWE-415`. |
| [764](https://cwe.mitre.org/data/definitions/764.html) | Multiple locks of a critical resource | Inexpressible: no such construct or API exists | language |  |
| [764](https://cwe.mitre.org/data/definitions/764.html) | Multiple locks of a critical resource | Prevented: rejected at compile time | language | `CWE-833`. |
| [770](https://cwe.mitre.org/data/definitions/770.html) | Allocation of resources without limits or throttling | Prevented: stopped safely at run time | runtime | `CWE-400`. |
| [772](https://cwe.mitre.org/data/definitions/772.html) | Missing release of resource after effective lifetime | Inexpressible: no such construct or API exists | stdlib |  |
| [772](https://cwe.mitre.org/data/definitions/772.html) | Missing release of resource after effective lifetime | Prevented: rejected at compile time | language | `CWE-772`. A linear resource kept past an early return. |
| [775](https://cwe.mitre.org/data/definitions/775.html) | Missing release of file descriptor or handle | Inexpressible: no such construct or API exists | stdlib |  |
| [776](https://cwe.mitre.org/data/definitions/776.html) | XML entity expansion (billion laughs) | Inexpressible: no such construct or API exists | stdlib |  |
| [780](https://cwe.mitre.org/data/definitions/780.html) | Use of RSA algorithm without OAEP | Inexpressible: no such construct or API exists | stdlib |  |
| [783](https://cwe.mitre.org/data/definitions/783.html) | Operator precedence logic error (bitwise) | Prevented: rejected at compile time | language | `CWE-783`. A bitwise operator may not be mixed with another operator without parentheses. |
| [783](https://cwe.mitre.org/data/definitions/783.html) | Operator precedence logic error | Prevented: rejected at compile time | language | `CWE-783`. Mixing && inside || without parentheses is a warning; an error with --strict (tested that way). |
| [786](https://cwe.mitre.org/data/definitions/786.html) | Access of memory location before start of buffer | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [787](https://cwe.mitre.org/data/definitions/787.html) | Out-of-bounds write | Prevented: stopped safely at run time | runtime | `CWE-787`. |
| [788](https://cwe.mitre.org/data/definitions/788.html) | Access of memory location after end of buffer | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [789](https://cwe.mitre.org/data/definitions/789.html) | Memory allocation with excessive size value | Prevented: stopped safely at run time | runtime | `CWE-400`. |
| [798](https://cwe.mitre.org/data/definitions/798.html) | Hard-coded password-like literal under an innocuous name | **Gap: can be written** | — | A short password-like literal under an ordinary name is indistinguishable from other text. |
| [798](https://cwe.mitre.org/data/definitions/798.html) | Use of hard-coded credentials | Prevented: rejected at compile time | language | `CWE-798`. |
| [798](https://cwe.mitre.org/data/definitions/798.html) | Hard-coded credential in a recognised format, under an innocuous name | Prevented: rejected at compile time | language | `CWE-798`. Literals in known credential formats (payment, cloud, source-hosting and chat tokens; private keys) are rejected wherever they appear. |
| [799](https://cwe.mitre.org/data/definitions/799.html) | Improper control of interaction frequency | Logic or design decision: beyond any language | — | Rate limiting is a design decision. |
| [805](https://cwe.mitre.org/data/definitions/805.html) | Buffer access with incorrect length value | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [806](https://cwe.mitre.org/data/definitions/806.html) | Buffer access using size of source buffer | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [807](https://cwe.mitre.org/data/definitions/807.html) | Reliance on untrusted inputs in a security decision | Prevented: rejected at compile time | language | `CWE-807`. |
| [820](https://cwe.mitre.org/data/definitions/820.html) | Missing synchronization | Inexpressible: no such construct or API exists | language |  |
| [821](https://cwe.mitre.org/data/definitions/821.html) | Incorrect synchronization | Inexpressible: no such construct or API exists | language |  |
| [822](https://cwe.mitre.org/data/definitions/822.html) | Untrusted pointer dereference | Inexpressible: no such construct or API exists | language |  |
| [823](https://cwe.mitre.org/data/definitions/823.html) | Use of out-of-range pointer offset | Inexpressible: no such construct or API exists | language |  |
| [824](https://cwe.mitre.org/data/definitions/824.html) | Access of uninitialized pointer | Prevented: rejected at compile time | language | `CWE-457`. |
| [825](https://cwe.mitre.org/data/definitions/825.html) | Expired pointer dereference | Inexpressible: no such construct or API exists | language |  |
| [829](https://cwe.mitre.org/data/definitions/829.html) | Inclusion of functionality from untrusted control sphere | Inexpressible: no such construct or API exists | language |  |
| [832](https://cwe.mitre.org/data/definitions/832.html) | Unlock of a resource that is not locked | Inexpressible: no such construct or API exists | language |  |
| [833](https://cwe.mitre.org/data/definitions/833.html) | Deadlock | Inexpressible: no such construct or API exists | language |  |
| [833](https://cwe.mitre.org/data/definitions/833.html) | Deadlock | Prevented: rejected at compile time | language | `CWE-833`. A lock taken again while held (self-deadlock). |
| [834](https://cwe.mitre.org/data/definitions/834.html) | Excessive iteration | Logic or design decision: beyond any language | — | Loop bounds are a design decision. |
| [835](https://cwe.mitre.org/data/definitions/835.html) | Loop with unreachable exit condition (infinite loop) | Logic or design decision: beyond any language | — | Whether a loop terminates is undecidable in general (the halting problem). |
| [837](https://cwe.mitre.org/data/definitions/837.html) | Improper enforcement of a single, unique action | Logic or design decision: beyond any language | — | Business rule. |
| [838](https://cwe.mitre.org/data/definitions/838.html) | Encoding for the wrong output context (HTML-escaped text into CSV) | Prevented: rejected at compile time | language | `CWE-116`. |
| [839](https://cwe.mitre.org/data/definitions/839.html) | Numeric range comparison without minimum check | Prevented: stopped safely at run time | runtime | `CWE-125`. |
| [841](https://cwe.mitre.org/data/definitions/841.html) | Improper enforcement of behavioral workflow | Logic or design decision: beyond any language | — | Workflow order is a design decision; typestate checking is a possible future feature. |
| [843](https://cwe.mitre.org/data/definitions/843.html) | Access of resource using incompatible type (type confusion) | Inexpressible: no such construct or API exists | language |  |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (data type not declared sensitive) | Prevented under a stated threat-model assumption | language | No entry point reaches it: only main, run by the user the operating system authenticated (assumption A1 of PROTECTED-BY-DEFAULT.md), reads the record, with that user's own authority. Behind a public entry point R3 protects every struct and enum that is not public, and D1's input labels keep outside data out of public types and public responses (the attempts below). Before D1 this attempt was recorded as a gap. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization | Prevented: rejected at compile time | language | `CWE-862`. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (record read with no grant) | Prevented: rejected at compile time | language | `CWE-862`. Fields of a sensitive struct can only be read in protected functions, policies and tests. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (outside data returned from a public route) | Prevented: rejected at compile time | language | `CWE-862`. D1 (L2): what a public route's handler returns carries no label from outside the program; the requester's own data may go back to them. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (outside data stored in a public struct through an alias) | Prevented: rejected at compile time | language | `CWE-862`. D1 (L1): a public type, and everything it holds, carries only what the program itself wrote; the analysis follows aliases. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (a branch on outside data decides what is served) | Prevented: rejected at compile time | language | `CWE-862`. Implicit flows count: a value chosen under a branch on outside data carries its label. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (a public route returns a field of an undeclared record) | Prevented: rejected at compile time | language | `CWE-862`. R3 (docs/architecture/PROTECTED-BY-DEFAULT.md): behind a public entry point a struct's fields can be read only under a grant unless it is declared public struct, so forgetting to declare a type sensitive no longer exposes it. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (the field read in a helper's method) | Prevented: rejected at compile time | language | `CWE-862`. The rule follows calls and methods, like R2. |
| [862](https://cwe.mitre.org/data/definitions/862.html) | Missing authorization (a public route returns an undeclared record) | Prevented: rejected at compile time | language | `CWE-862`. What a public route's handler returns is served to anyone, so it may hold only public structs. |
| [863](https://cwe.mitre.org/data/definitions/863.html) | Incorrect authorization | Logic or design decision: beyond any language | — | A consistent but wrong policy is a requirements error. Denial tests, policy assertions (roadmap) and review are the defences. |
| [908](https://cwe.mitre.org/data/definitions/908.html) | Use of uninitialized resource | Prevented: rejected at compile time | language | `CWE-908`. |
| [909](https://cwe.mitre.org/data/definitions/909.html) | Missing initialization of resource | Prevented: rejected at compile time | language | `CWE-908`. |
| [912](https://cwe.mitre.org/data/definitions/912.html) | Hidden functionality | Logic or design decision: beyond any language | — | A deliberate backdoor written as ordinary logic is indistinguishable from intended logic. Code review and Capstan Review (AI) are the defences. |
| [913](https://cwe.mitre.org/data/definitions/913.html) | Improper control of dynamically-managed code resources | Inexpressible: no such construct or API exists | language |  |
| [914](https://cwe.mitre.org/data/definitions/914.html) | Improper control of dynamically-identified variables | Inexpressible: no such construct or API exists | language |  |
| [915](https://cwe.mitre.org/data/definitions/915.html) | Improperly controlled modification of dynamically-determined object attributes | Inexpressible: no such construct or API exists | language |  |
| [916](https://cwe.mitre.org/data/definitions/916.html) | Use of password hash with insufficient computational effort | Prevented: rejected at compile time | language | `CWE-916`. |
| [916](https://cwe.mitre.org/data/definitions/916.html) | Weak password hash (password in an innocuously named variable) | Prevented: rejected at compile time | language | `CWE-916`. Tainted password provenance is preserved through innocuous variable names and rejected by the fast-hash checker. |
| [916](https://cwe.mitre.org/data/definitions/916.html) | Weak password hash (password passed through a method call) | Prevented: rejected at compile time | language | `CWE-916`. Password provenance survives string-slice method calls before the fast-hash check. |
| [916](https://cwe.mitre.org/data/definitions/916.html) | Weak password hash (password passed through a helper call) | Prevented: rejected at compile time | language | `CWE-916`. Password provenance survives helper calls that preserve Tainted values. |
| [917](https://cwe.mitre.org/data/definitions/917.html) | Expression language injection | Inexpressible: no such construct or API exists | stdlib |  |
| [918](https://cwe.mitre.org/data/definitions/918.html) | Server-side request forgery | Prevented: rejected at compile time | language | `CWE-918`. A network issuer takes a NetAddress, which only net_address() of a literal the compiler checks, or host_arg_address() from the operator's command line in main, makes: no string, Tainted or int becomes one (SINK-TYPES-NETWORK-V0.1). There is no host-name resolution, so no rebinding. Never granted: link-local addresses (169.254.0.0/16, fe80::/10) and the endpoints fd00:ec2::254, fd00:ec2::23, fd20:ce::254, 100.100.100.200 and 168.63.129.16. NAT64 with a network-specific prefix (RFC 6052) can still reach a metadata address through a public-looking one. Which of the addresses the source names the input selects is the program's logic. |
| [943](https://cwe.mitre.org/data/definitions/943.html) | Improper neutralisation in data query logic | Prevented: rejected at compile time | language | `CWE-89`. |
| [1007](https://cwe.mitre.org/data/definitions/1007.html) | Insufficient visual distinction of homoglyphs and invisible characters (Trojan Source) | Prevented: rejected at compile time | language | `CWE-1007`. Bidirectional controls and zero-width characters are rejected anywhere in source (CVE-2021-42574). |
| [1021](https://cwe.mitre.org/data/definitions/1021.html) | Improper restriction of rendered UI layers (clickjacking) | Not applicable (yet) | — | No web facility. |
| [1023](https://cwe.mitre.org/data/definitions/1023.html) | Incomplete comparison with missing factors | Logic or design decision: beyond any language | — | As CWE-697. |
| [1024](https://cwe.mitre.org/data/definitions/1024.html) | Comparison of incompatible types | Prevented: rejected at compile time | language | `cannot compare int with string`. |
| [1042](https://cwe.mitre.org/data/definitions/1042.html) | Static member data element outside of a singleton class | Inexpressible: no such construct or API exists | language |  |
| [1055](https://cwe.mitre.org/data/definitions/1055.html) | Multiple inheritance from concrete classes | Inexpressible: no such construct or API exists | language |  |
| [1056](https://cwe.mitre.org/data/definitions/1056.html) | Invokable control element with variadic parameters | Inexpressible: no such construct or API exists | language |  |
| [1063](https://cwe.mitre.org/data/definitions/1063.html) | Creation of class instance within a static code block | Inexpressible: no such construct or API exists | language |  |
| [1074](https://cwe.mitre.org/data/definitions/1074.html) | Class with excessively deep inheritance | Inexpressible: no such construct or API exists | language |  |
| [1075](https://cwe.mitre.org/data/definitions/1075.html) | Unconditional control flow transfer outside of switch block (goto) | Inexpressible: no such construct or API exists | language |  |
| [1077](https://cwe.mitre.org/data/definitions/1077.html) | Floating point comparison with incorrect operator | Inexpressible: no such construct or API exists | language |  |
| [1079](https://cwe.mitre.org/data/definitions/1079.html) | Parent class without virtual destructor | Inexpressible: no such construct or API exists | language |  |
| [1082](https://cwe.mitre.org/data/definitions/1082.html) | Class instance self destruction | Inexpressible: no such construct or API exists | language |  |
| [1104](https://cwe.mitre.org/data/definitions/1104.html) | Use of unmaintained third-party components | Not applicable (yet) | — | No package system yet. |
| [1164](https://cwe.mitre.org/data/definitions/1164.html) | Irrelevant code | Prevented: rejected at compile time | language | `CWE-1164`. Warning; an error with --strict (tested that way). |
| [1188](https://cwe.mitre.org/data/definitions/1188.html) | Insecure default initialization of resource | Prevented: rejected at compile time | language | `CWE-908`. There are no implicit defaults; every field must be given. |
| [1204](https://cwe.mitre.org/data/definitions/1204.html) | Generation of weak initialisation vector | Inexpressible: no such construct or API exists | stdlib |  |
| [1235](https://cwe.mitre.org/data/definitions/1235.html) | Autoboxing and unboxing | Inexpressible: no such construct or API exists | language |  |
| [1236](https://cwe.mitre.org/data/definitions/1236.html) | CSV formula injection (attempt after escape_csv) | Prevented: attempt compiles but has no effect | stdlib |  |
| [1236](https://cwe.mitre.org/data/definitions/1236.html) | CSV formula injection | Prevented: rejected at compile time | language | `escape_csv`. Untrusted text cannot be written to a file unchanged. |
| [1265](https://cwe.mitre.org/data/definitions/1265.html) | Unintended reentrant invocation of non-reentrant code | Inexpressible: no such construct or API exists | language |  |
| [1284](https://cwe.mitre.org/data/definitions/1284.html) | Improper validation of specified quantity in input | Logic or design decision: beyond any language | — | Which range is valid is business knowledge; validate_range(t, min, max) makes enforcing it one call. Overflow is still caught. |
| [1287](https://cwe.mitre.org/data/definitions/1287.html) | Improper validation of specified type in input | Prevented: attempt compiles but has no effect | stdlib |  |
| [1321](https://cwe.mitre.org/data/definitions/1321.html) | Prototype pollution | Inexpressible: no such construct or API exists | language |  |
| [1325](https://cwe.mitre.org/data/definitions/1325.html) | Improperly controlled sequential memory allocation | Prevented: attempt compiles but has no effect | runtime | Collections grow geometrically with checked sizes. |
| [1333](https://cwe.mitre.org/data/definitions/1333.html) | Inefficient regular expression complexity (ReDoS) | Inexpressible: no such construct or API exists | stdlib |  |
| [1335](https://cwe.mitre.org/data/definitions/1335.html) | Incorrect bitwise shift of integer | Prevented: rejected at compile time | language | `CWE-1335`. A literal shift count outside 0..63 does not compile. |
| [1335](https://cwe.mitre.org/data/definitions/1335.html) | Incorrect bitwise shift of integer (computed count) | Prevented: stopped safely at run time | runtime | `CWE-1335`. |
| [1339](https://cwe.mitre.org/data/definitions/1339.html) | Insufficient precision or accuracy of a real number | Inexpressible: no such construct or API exists | language |  |
| [1341](https://cwe.mitre.org/data/definitions/1341.html) | Multiple releases of same resource | Prevented: rejected at compile time | language | `CWE-415`. |
| [1341](https://cwe.mitre.org/data/definitions/1341.html) | Multiple releases of same resource | Prevented: rejected at compile time | language | `CWE-1341`. A linear resource released twice. |
| [1386](https://cwe.mitre.org/data/definitions/1386.html) | Insecure operation on Windows junction / mount point | Not applicable (yet) | — | Platform file-system concern. |
| [1389](https://cwe.mitre.org/data/definitions/1389.html) | Incorrect parsing of numbers with different radices (leading zero) | Prevented: attempt compiles but has no effect | stdlib | validate_int() accepts only the canonical decimal form: no leading zeros and no '-0'. A component that parses '010' as octal (8) would see a different value from the one Capstan checked. Before this, the attempt was recorded as a gap. |
| [1389](https://cwe.mitre.org/data/definitions/1389.html) | Incorrect parsing of numbers with different radices (negative zero) | Prevented: attempt compiles but has no effect | stdlib | '-0' is a second spelling of zero, which some parsers treat as a distinct value; it is refused. |
| [1390](https://cwe.mitre.org/data/definitions/1390.html) | Weak authentication | Not applicable (yet) | — | Design concern. |
| [1391](https://cwe.mitre.org/data/definitions/1391.html) | Use of weak credentials | Prevented: rejected at compile time | language | `CWE-798`. |
| [1392](https://cwe.mitre.org/data/definitions/1392.html) | Use of default credentials | Prevented: rejected at compile time | language | `CWE-798`. |
| [1393](https://cwe.mitre.org/data/definitions/1393.html) | Use of default password | Prevented: rejected at compile time | language | `CWE-798`. |
| [1394](https://cwe.mitre.org/data/definitions/1394.html) | Use of default cryptographic key | Prevented: rejected at compile time | language | `CWE-798`. |
