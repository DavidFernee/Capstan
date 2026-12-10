"""Editorial templates and explicitly scoped, informative assurance evidence.

This module does not alter the normative specification or promote tests or model
theorems into implementation guarantees. The evidence snapshot is tied to the
edition reviewed; when the edition changes the register requests a refresh.
"""
import html

PIN = "042a197b70db0753b94041049351f499f6bd4944"
REPO = "https://github.com/DavidFernee/Capstan/blob/" + PIN + "/"


def link(path, label):
    return '<a href="%s">%s</a>' % (html.escape(path, quote=True), html.escape(label))


def evidence(path, label):
    return link(REPO + path, label)


HERO = """<section class="hero-spread"><div class="hero-inner">
<div class="hero-copy"><h1>%s</h1>
<p class="hero-title">Precision by design.<span>Built for safety by construction.</span></p>
<p class="hero-lede">A security-first systems language. Its stable core is specified for defined behaviour, and its guarantees, their evidence and their known deviations are stated openly.</p>
<p class="actions"><a class="button" href="contents.html">Read the specification</a><a class="button quiet" href="assurance.html">Explore the evidence</a></p>
<p class="hero-caption">Stable core · Working draft · <a href="annex-e-deviations.html">Known deviations</a></p></div>
<figure class="chart-plate" aria-label="Capstan maritime brand artwork">
<div class="plate-top" aria-hidden="true"><span>Capstan / The art of precision</span><span>Plate 01</span></div>
<div class="plate-mark"><img src="img/capstan-mark.png" width="295" height="200" alt="Capstan with wound rope, engraved in brass and cyan"></div>
<div class="plate-ship"><img src="img/schooner.png" width="306" height="202" alt="Schooner at sunset from the original Capstan brand artwork"></div>
<figcaption class="plate-foot"><span>Precision · Performance · Safety</span><span>Build · Isolate · Trust</span></figcaption>
</figure></div></section>"""

WAYPOINTS = """<nav class="waypoints" aria-label="Explore the specification"><div class="waypoint-grid">
<a class="waypoint" href="contents.html"><span class="way-no">01</span><span><strong>Read the language <span class="way-arrow" aria-hidden="true">→</span></strong><small>Clauses, semantics and conformance</small></span></a>
<a class="waypoint" href="annex-a-grammar.html"><span class="way-no">02</span><span><strong>Navigate the grammar <span class="way-arrow" aria-hidden="true">→</span></strong><small>Cross-referenced productions and examples</small></span></a>
<a class="waypoint" href="assurance.html"><span class="way-no">03</span><span><strong>Examine the assurance <span class="way-arrow" aria-hidden="true">→</span></strong><small>Requirements, proofs, tests and limitations</small></span></a>
</div></nav>"""


def home(title, meta, prose, contents):
    return ('<article class="home">' + HERO % title + WAYPOINTS
            + '<div class="home-reading"><section class="home-prose"><p class="section-tag">About this document</p>'
            '<h2>A language with defined behaviour.</h2>' + prose
            + '<p class="home-source">The assurance register is an informative companion, not an extension of the language specification.</p></section>'
            '<aside class="home-side" aria-label="Document and contents"><p class="section-tag">Document record</p>'
            '<h2>The working draft</h2>' + meta + contents + '</aside></div></article>')


OBLIGATIONS = evidence("formal/SECURITY-OBLIGATIONS.md", "Security obligation matrix")
MANIFEST = evidence("docs/architecture/KEY-THEOREMS.md", "Pinned HOL theorem manifest")
RECORDS = [
    ("01 / SEC-ARITH-01", "Checked arithmetic", "Model-level evidence · implementation open",
     "Representable integer operations must return their exact result; overflow and underflow stop the program.",
     [("Rule", link("expressions.html#s13.6", "§13.6 Arithmetic operators") + " · " + link("annex-b-stops.html#sB.2", "Annex B stops")),
      ("Proof", evidence("docs/architecture/KEY-THEOREMS.md#t4ce_correct", "T4.ce_correct — model compiler expressions") + "; " + evidence("formal/README.md", "Abstract checked arithmetic results")),
      ("Compiler", evidence("runtime/capstan_rt.h", "Reference runtime source") + " · " + OBLIGATIONS),
      ("Test", evidence("tests/runtime/integer_overflow.cap", "Integer overflow") + " · " + evidence("tests/runtime/integer_underflow.cap", "Integer underflow"))],
     "Model compiler and abstract arithmetic results are not whole-compiler proofs. Concrete source-to-runtime refinement remains open.", "model"),
    ("02 / SEC-MEM-01, 02", "Collection bounds", "Tested in repository · proof open",
     "An invalid collection index must stop before an out-of-range read or write.",
     [("Rule", link("expressions.html#s13.4", "§13.4 Postfix expressions") + " · " + link("statements.html#s12.3", "§12.3 Assignment")),
      ("Proof", OBLIGATIONS + " — SEC-MEM-01 / SEC-MEM-02; no end-to-end theorem claimed."),
      ("Compiler", link("annex-b-stops.html#sB.2", "CWE-125 and CWE-787 stops") + " · " + evidence("runtime/capstan_rt.h", "Reference runtime source")),
      ("Test", evidence("tests/runtime/out_of_bounds_read.cap", "Out-of-bounds read") + " · " + evidence("tests/runtime/out_of_bounds_write.cap", "Out-of-bounds write"))],
     "The obligation matrix records tested cases. Range-check elimination and logical-length-to-storage correspondence still require proof.", "tested"),
    ("03 / DEFINED BEHAVIOUR", "Definite initialisation", "Known exception at pinned revision",
     "Variables and fields must hold a value of their declared type from the moment they exist.",
     [("Rule", link("statements.html#s12.2", "§12.2 Definite initialisation") + " · " + link("conformance.html#s4.3", "§4.3 Defined behaviour")),
      ("Proof", OBLIGATIONS + " — no whole-compiler exclusion theorem is assigned here."),
      ("Compiler", evidence("compiler/checker.cap", "Compiler checker source") + " · " + link("annex-e-deviations.html#sE.1.1", "Constant-read deviation")),
      ("Test", evidence("tests/reject/uninitialised_variable.cap", "Uninitialised variable rejection") + " · " + link("annex-e-deviations.html#sE.1.1", "Reproduced deviation example"))],
     "The specification records an early constant-read defect at this pin. This entry does not assert that later revisions still have the defect.", "open"),
    ("04 / T6.fn_ovf", "Stack and resource limits", "Model-level evidence · implementation open",
     "A conforming implementation stops execution when its documented call-depth or storage limits are exceeded.",
     [("Rule", link("execution.html#s15.3", "§15.3 Stops") + " · " + link("annex-b-stops.html#sB.3", "Annex B resource stops")),
      ("Proof", evidence("docs/architecture/KEY-THEOREMS.md#t6fn_ovf", "T6.fn_ovf — model function prologue")),
      ("Compiler", evidence("compiler/native.cap", "Native compiler source") + " · " + link("annex-c-implementation-defined.html#sC.2", "Implementation limits") + " · " + link("annex-e-deviations.html#sE.2", "Stage 0 differences")),
      ("Test", evidence("tests/runtime/stack_overflow.cap", "Stack overflow") + " · " + evidence("tests/runtime/heap_limit.cap", "Heap limit"))],
     "The theorem concerns a model stack check; it does not prove every backend or a universal storage bound. Stage 0 has different behaviour.", "model")
]


def record(entry):
    index, title, status, claim, stages, limit, level = entry
    return ('<section class="evidence-record"><p class="record-index">%s</p><h2>%s</h2>'
            '<p class="record-status %s"><span class="state-dot" aria-hidden="true"></span>%s</p>'
            '<p class="record-claim">%s</p><ol class="evidence-chain">%s</ol>'
            '<p class="record-limit"><strong>Scope:</strong> %s</p></section>'
            % (html.escape(index), html.escape(title), level, html.escape(status), html.escape(claim),
               "".join('<li><span class="stage">%s</span><span>%s</span></li>' % (html.escape(name), value)
                       for name, value in stages), html.escape(limit)))


def assurance(doc):
    if doc["verified_commit"] not in (PIN, PIN[:8]):
        return ('<article class="assurance"><h1>Assurance register</h1><p class="note">'
                '<strong>Evidence refresh required.</strong> This edition differs from the reviewed evidence snapshot. '
                'The register is withheld until the evidence has been rechecked against the new edition.</p>'
                '<p><a href="contents.html">Read the current specification</a>.</p></article>')
    return ("""<article class="assurance"><div class="assurance-head"><div><p class="section-tag">Assurance / Evidence register</p>
<h1>Trust is traceable.</h1><p>Follow the requirement, formal result, implementation evidence and executable test — without confusing one for another.</p></div>
<p class="assurance-scope"><strong>Evidence snapshot · 042a197b</strong><br>Informative companion to the 9 December 2026 working draft. Repository evidence is linked at the same revision; tests and proofs have not been independently rerun for this register.</p></div>
<div class="evidence-key" aria-label="Evidence levels"><span class="key-tested"><i aria-hidden="true"></i> Tested evidence</span><span class="key-model"><i aria-hidden="true"></i> Model-level result</span><span class="key-open"><i aria-hidden="true"></i> Open proof or known deviation</span></div><div class="evidence-grid">"""
            + "".join(record(r) for r in RECORDS)
            + '</div><div class="assurance-end"><p><strong>How to read this register.</strong> A requirement is normative text, not a proof. A test demonstrates a case, not universal exclusion. Model-level theorems are not implementation theorems unless a checked refinement establishes the connection. This register does not assert complete CWE exclusion.</p><p>Primary sources: '
            + MANIFEST + " · " + OBLIGATIONS + ' · <a href="annex-d-conformance-areas.html">Conformance areas and tests</a> · <a href="annex-e-deviations.html">Known deviations</a> · <a href="not-yet-stable.html">Features outside the stable core</a>.</p></div></article>')
