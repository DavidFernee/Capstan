#!/usr/bin/env python3
"""Keeps the Lean model of the retired laundering analysis labelled as history.

The model describes the checker's laundering analysis, which was deleted on 25 December 2026 and
replaced by labelled types and check_choices() (docs/proposals/IMPLICIT-FLOW-V0.1.md, "As built").
The analysis it describes is kept in the fixture. This check fails if the analysis comes back to
compiler/checker.cap, which would need the model reviewed against it again, if the fixture or the
model changes, or if the correspondence document stops saying that the model is retired. No Lean
model of check_choices() exists yet.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "compiler" / "checker.cap"
MODEL = ROOT / "verification" / "lean" / "CapstanVerification" / "InjectionChecker.lean"
SINK_MODEL = ROOT / "verification" / "lean" / "CapstanVerification" / "InjectionSinks.lean"
VALUE_MODEL = ROOT / "verification" / "lean" / "CapstanVerification" / "InjectionValue.lean"
PATH_MODEL = ROOT / "verification" / "lean" / "CapstanVerification" / "F1Provenance.lean"
BASELINE = ROOT / "verification" / "lean" / "fixtures" / "injection_checker_laundering_source.cap"
SOURCE_MARKER = "// ---- laundering analysis (CWE-20)"
DOCUMENT = ROOT / "docs" / "assurance" / "INJECTION-CHECKER-CORRESPONDENCE.md"
RETIRED = "**Status:** retired."

REQUIRED_SOURCE_FRAGMENTS = (
    "bool derived(Flow f, Node e)",
    "bool aggregate_type(Type t)",
    "string binding_path(int binding_id)",
    "string path_key(Node e)",
    "string wildcard_path_key(Node e)",
    "bool path_marked(Flow f, Node e)",
    "bool aggregate_marked(Flow f, Node e)",
    "void mark_key(Flow f, string key)",
    "f.path_count >= MAX_FLOW_PATHS",
    "bool needs_aggregate_summary(Node n, int binding_id)",
    'e.k == N_METHOD && e.s == "at"',
    'e.s == "int_to_str" || e.s == "to_text"',
    'e.k == N_BIN && e.s == "+" && ty_of(e).k == TY_STR',
    'n.k == N_CALL && n.s == "char_str"',
    'n.k == N_INDEX && texty_type(ty_of(n))',
    "return t.k == TY_STR || t.k == TY_HTML || t.k == TY_LOG || t.k == TY_CSV || t.k == TY_CSRC || t.k == TY_ARG;",
    "rounds < 100",
    "rounds < 50",
)

REQUIRED_MODEL_FRAGMENTS = (
    "def checkerDerived",
    "def checkerBaseMarked",
    "def checkerWrite",
    "def checkerSummaryReturn",
    "def checkerSummarySink",
    "def checkerOptionalBranch",
    "theorem checkerDerived_agrees_on_supported",
    "theorem comparison_result_not_derived",
    "theorem struct_constructor_not_derived",
)

REQUIRED_VALUE_MODEL_FRAGMENTS = (
    "abbrev ValueStore",
    "def valueWrite",
    "def valueDerived",
    "theorem clean_reassignment_clears_mark",
    "theorem comparison_preserves_left",
    "theorem aggregate_build_preserves_field",
    "theorem selection_preserves_control",
)

REQUIRED_PATH_MODEL_FRAGMENTS = (
    "structure ProvenancePath",
    "def provenanceWildcardPath",
    "def provenancePrefix",
    "def provenancePathMarked",
    "theorem dynamic_write_marks_constant_read",
    "theorem binding_identity_separates_locals",
    "theorem map_key_value_paths_are_disjoint",
    "theorem descendant_fact_marks_aggregate",
    "def addProvenanceFactBounded",
    "theorem provenance_fact_budget_fails_closed",
)

REQUIRED_SINK_MODEL_FRAGMENTS = (
    "def checkerRejectsSink",
    "theorem char_string_derived_is_rejected",
    "theorem text_index_derived_selector_is_rejected",
    "theorem csv_index_derived_selector_is_rejected",
    "theorem optional_csv_map_get_derived_key_is_rejected",
    "theorem optional_text_map_get_derived_key_is_rejected",
    "theorem trusted_slice_derived_selector_is_rejected",
)


def fail(message: str) -> None:
    print(f"injection checker source bridge: FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if not SOURCE.is_file() or not MODEL.is_file() or not SINK_MODEL.is_file() or not VALUE_MODEL.is_file() or not PATH_MODEL.is_file():
        fail("run from a complete Capstan checkout; required source/model file missing")

    source = SOURCE.read_text(encoding="utf-8")
    model = MODEL.read_text(encoding="utf-8")
    sink_model = SINK_MODEL.read_text(encoding="utf-8")
    value_model = VALUE_MODEL.read_text(encoding="utf-8")
    path_model = PATH_MODEL.read_text(encoding="utf-8")
    baseline = BASELINE.read_text(encoding="utf-8")
    if SOURCE_MARKER in source or "check_laundering(" in source:
        fail("compiler/checker.cap has a laundering analysis again: review the Lean model against it, or remove it")
    if not baseline.startswith(SOURCE_MARKER):
        fail("the fixture no longer holds the analysis the model describes")
    if RETIRED not in DOCUMENT.read_text(encoding="utf-8"):
        fail("docs/assurance/INJECTION-CHECKER-CORRESPONDENCE.md no longer says that the model is retired")
    missing_source = [fragment for fragment in REQUIRED_SOURCE_FRAGMENTS if fragment not in baseline]
    missing_model = [fragment for fragment in REQUIRED_MODEL_FRAGMENTS if fragment not in model]
    missing_sink_model = [fragment for fragment in REQUIRED_SINK_MODEL_FRAGMENTS if fragment not in sink_model]
    missing_value_model = [fragment for fragment in REQUIRED_VALUE_MODEL_FRAGMENTS if fragment not in value_model]
    missing_path_model = [fragment for fragment in REQUIRED_PATH_MODEL_FRAGMENTS if fragment not in path_model]
    if missing_source:
        fail("expected transfer/sink/fixpoint fragment missing from the fixture: " + repr(missing_source))
    if missing_model:
        fail("expected Lean model declaration missing: " + repr(missing_model))
    if missing_path_model:
        fail("expected F1 access-path model declaration missing: " + repr(missing_path_model))
    if missing_sink_model:
        fail("expected Lean protected-sink theorem missing: " + repr(missing_sink_model))
    if missing_value_model:
        fail("expected Lean value-provenance theorem missing: " + repr(missing_value_model))

    print(
        "injection checker source bridge: PASS "
        "(the analysis is gone from the checker; its text is in the fixture; transfer, sink, value-provenance and F1 path-model declarations present)"
    )
    print(
        "LIMIT: the model describes retired code; no theorem covers check_choices(), the analysis that replaced it."
    )


if __name__ == "__main__":
    main()
