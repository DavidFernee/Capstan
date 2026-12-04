# CRP-01 — systematic vulnerability-class exclusion
Working research plan; not an anonymous manuscript or a claim of novelty.

RQ1: What precisely distinguishes semantic exclusion from diagnostic rejection and runtime containment?
RQ2: Which selected CWE predicates can be established for a frozen Capstan fragment and under what environmental assumptions?
RQ3: What security, usability and performance tradeoffs appear against equivalent idiomatic baseline implementations?

Proposed manuscript structure: motivation; related work; formal model and taxonomy; language mechanisms; selected theorems; benchmark protocol; results (pending); threats to validity; conclusion. Candidate title: Towards Systematic Vulnerability-Class Exclusion by Programming Language Design.

Literature search seeds (not verified bibliography): memory-safe languages, SPARK proof obligations, Rust ownership and unsafe boundary, information-flow type systems, capability security, language-based security, CompCert, CakeML, CWE taxonomies and benchmark validity. Search ACM DL, IEEE Xplore and primary project publications; verify DOI, author list, publication date, theorem scope and relevance before citing. Record search strings, date, inclusion criteria and negative findings.

Start with a small defensible set of predicates: uninitialised reads, checked arithmetic overflow, invalid index access and authority violations under stated semantics. Do not imply all CWE classes are excluded. Define the comparison task before observing outcomes. Use the shared protocol and evidence register.
