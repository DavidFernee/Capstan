#!/usr/bin/env python3
"""Fail-closed pin for the Capstan injection-checker modelled source.

This is a source-identity/coverage precondition, not a semantic refinement proof.
It prevents a checker edit from silently retaining a stale Lean model. A future
AST bridge must replace this pin with a parser-backed translation validator.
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
CONTROL_MODEL = ROOT / "verification" / "lean" / "CapstanVerification" / "InjectionControl.lean"
BASELINE = ROOT / "verification" / "lean" / "fixtures" / "injection_checker_laundering_source.cap"
SOURCE_MARKER = "// ---- laundering analysis (CWE-20)"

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
    "at.binding_id = c.next_binding_id",
    "e.binding_id = declaration.binding_id",
    "kind == 1 && (e.k == N_CALL || e.k == N_METHOD)",
    'if ((f == "hash" || f == "hash_verify") && dt.k == TY_TAINT)',
    'e.k == N_METHOD && e.s == "at"',
    'e.s == "int_to_str" || e.s == "to_text"',
    'e.k == N_BIN && e.s == "+" && ty_of(e).k == TY_STR',
    'n.k == N_CALL && n.s == "char_str"',
    'n.k == N_INDEX && texty_type(ty_of(n))',
    "return t.k == TY_STR || t.k == TY_HTML || t.k == TY_LOG || t.k == TY_CSV;",
    "rounds < 100",
    "rounds < 50",
    "void refine_equality(Flow f, Node e)",
    "bool content_derived(Flow f, Node e)",
    "void flow_walk_steered(Flow f, Node n, int first)",
    "if (f.ctl > 0) {",
    "Flow flow_fix(Map<FlowSummary> sums, Ctx ctx, Node body, int seed, bool report, bool content, Map<int> cfacts)",
)

REQUIRED_CONTROL_MODEL_FRAGMENTS = (
    "def contentDerived",
    "def steers",
    "def refineComparison",
    "def controlWrite",
    "def controlReturn",
    "theorem comparison_with_byte_marks_counter",
    "theorem comparison_with_literal_marks_nothing",
    "theorem length_bound_does_not_steer",
    "theorem steered_write_marks",
    "theorem steered_return_is_derived",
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
    if not SOURCE.is_file() or not MODEL.is_file() or not SINK_MODEL.is_file() or not VALUE_MODEL.is_file() or not PATH_MODEL.is_file() or not CONTROL_MODEL.is_file():
        fail("run from a complete Capstan checkout; required source/model file missing")

    source = SOURCE.read_text(encoding="utf-8")
    model = MODEL.read_text(encoding="utf-8")
    sink_model = SINK_MODEL.read_text(encoding="utf-8")
    value_model = VALUE_MODEL.read_text(encoding="utf-8")
    path_model = PATH_MODEL.read_text(encoding="utf-8")
    control_model = CONTROL_MODEL.read_text(encoding="utf-8")
    baseline = BASELINE.read_text(encoding="utf-8")
    if SOURCE_MARKER not in source:
        fail("checker laundering-analysis section marker is missing")
    section = source[source.index(SOURCE_MARKER):]
    if section != baseline:
        fail(
            "compiler/checker.cap laundering-analysis section differs from "
            "the reviewed source fixture; inspect transfer/sink/fixpoint changes "
            "and update the model and fixture together"
        )
    missing_source = [fragment for fragment in REQUIRED_SOURCE_FRAGMENTS if fragment not in source]
    missing_model = [fragment for fragment in REQUIRED_MODEL_FRAGMENTS if fragment not in model]
    missing_sink_model = [fragment for fragment in REQUIRED_SINK_MODEL_FRAGMENTS if fragment not in sink_model]
    missing_value_model = [fragment for fragment in REQUIRED_VALUE_MODEL_FRAGMENTS if fragment not in value_model]
    missing_path_model = [fragment for fragment in REQUIRED_PATH_MODEL_FRAGMENTS if fragment not in path_model]
    missing_control_model = [fragment for fragment in REQUIRED_CONTROL_MODEL_FRAGMENTS if fragment not in control_model]
    if missing_source:
        fail("expected checker transfer/sink/fixpoint fragment missing: " + repr(missing_source))
    if missing_model:
        fail("expected Lean model declaration missing: " + repr(missing_model))
    if missing_path_model:
        fail("expected F1 access-path model declaration missing: " + repr(missing_path_model))
    if missing_control_model:
        fail("expected Lean control-dependency model declaration missing: " + repr(missing_control_model))
    if missing_sink_model:
        fail("expected Lean protected-sink theorem missing: " + repr(missing_sink_model))
    if missing_value_model:
        fail("expected Lean value-provenance theorem missing: " + repr(missing_value_model))

    print(
        "injection checker source bridge: PASS "
        "(checker access-path section matches fixture; transfer, sink, value-provenance and F1 path-model declarations present)"
    )
    print(
        "LIMIT: source identity and declaration-presence checks only; "
        "no AST translation or semantic refinement theorem is established."
    )


if __name__ == "__main__":
    main()
