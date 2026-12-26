#!/usr/bin/env python3
"""The CCAM v0.2-M closed schema agrees with the Capstan validator (verification/ccam_m.cap).

The validator is the authority; this test keeps the published schema from drifting from it:
the opcodes the schema gives an instruction object are exactly those the validator checks
(admitted, or rejected only as undecided or by label admission), the register type pattern
accepts and refuses the same sample tags, and every object is closed. When the jsonschema
package is installed, the schema is also checked against the draft 2020-12 metaschema and run
on a sample document and negative controls.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs" / "architecture" / "ccam-v0.2-m.schema.json"
VALIDATOR = ROOT / "verification" / "ccam_m.cap"

# Opcodes the validator rejects as undecided and that therefore have no schema object yet: none.
# (Of `intrinsic`, the schema and the validator admit the same names, test_intrinsics_match.)
UNDECIDED_WITHOUT_OBJECT: set[str] = set()


def schema() -> dict:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


def schema_ops(s: dict) -> set[str]:
    ops: set[str] = set()
    for alt in s["$defs"]["instruction"]["oneOf"]:
        op = alt["properties"]["op"]
        ops.update([op["const"]] if "const" in op else op["enum"])
    return ops


def validator_ops() -> set[str]:
    text = VALIDATOR.read_text(encoding="utf-8")
    body = text[text.index("bool ccam_m_validate_instruction("):text.index("bool ccam_m_terminal(")]
    return set(re.findall(r'op == "([a-z_0-9]+)"', body))


def walk(node, path="$"):
    if isinstance(node, dict):
        yield path, node
        for key, value in node.items():
            yield from walk(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from walk(value, f"{path}[{i}]")


class SchemaAgreesWithValidator(unittest.TestCase):
    def test_opcode_sets_match(self):
        self.assertEqual(schema_ops(schema()) | UNDECIDED_WITHOUT_OBJECT, validator_ops())

    def test_intrinsics_match(self):
        text = VALIDATOR.read_text(encoding="utf-8")
        body = text[text.index("List<string> ccam_m_intrinsic_names() {"):]
        admitted = re.findall(r'l\.push\("([a-z_]+)"\);', body[:body.index("\n}\n")])
        self.assertIn('if (ccam_m_intrinsic_index(ins.name) < 0) { return ccam_m_fail(c, "undecided:Q-I1"); }', text)
        given = [alt["properties"]["name"]["enum"] for alt in schema()["$defs"]["instruction"]["oneOf"]
                 if alt["properties"]["op"].get("const") == "intrinsic"]
        self.assertEqual([admitted], given)

    def test_every_object_is_closed(self):
        for path, node in walk(schema()):
            if node.get("type") == "object":
                self.assertIs(node.get("additionalProperties"), False, path)
                self.assertEqual(set(node["required"]), set(node["properties"]), path)

    def test_register_type_pattern(self):
        pattern = re.compile(schema()["$defs"]["type"]["pattern"])
        for good in ["int", "bool?", "ref Pt", "ref m.Pt?", "bytes tainted?", "cap stdin", "cap host", "cap directory", "cap directory?"]:
            self.assertTrue(pattern.match(good), good)
        for bad in ["Int", "int ?", "ref", "ref  Pt", "void", "cap stdout?", "cap host?", "cap out", "cap fs_read", "int??", "",
                    "bytes untrusted", "cap net", "ref 9x"]:
            self.assertIsNone(pattern.match(bad), bad)

    def test_profile_is_pinned(self):
        self.assertEqual(schema()["properties"]["profile"], {"const": "ccam-0.2-m"})


try:
    import jsonschema  # noqa: F401
    HAVE_JSONSCHEMA = True
except ImportError:
    HAVE_JSONSCHEMA = False


@unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema is not installed")
class SchemaDocuments(unittest.TestCase):
    def setUp(self):
        from jsonschema import Draft202012Validator
        Draft202012Validator.check_schema(schema())
        self.v = Draft202012Validator(schema())
        self.doc = {
            "profile": "ccam-0.2-m", "entry": "main", "globals": None, "init": None,
            "manifest": ["stdout"],
            "descriptors": [{"kind": "record", "name": "Pt", "module": "main", "exported": False, "attributes": [], "grant_of": "", "sink": "",
                             "fields": [{"type": "int", "mutable": True, "private_to": "", "module": "", "exported": False}]}],
            "literals": [[104, 105]], "diagnostics": [],
            "functions": [{
                "name": "main", "module": "main", "exported": True, "role": "", "policy": "", "borrowed": [], "register_types": ["cap stdout", "bytes trusted", "int"],
                "parameter_count": 1, "return_type": "int",
                "instructions": [
                    {"op": "bytes_lit", "dst": 1, "literal": 0},
                    {"op": "effect", "dst": None, "cap": 0, "operation": "write", "args": [1]},
                    {"op": "const_i", "dst": 2, "value": 0},
                    {"op": "ret", "src": 2}]}]}

    def errors(self, doc) -> int:
        return len(list(self.v.iter_errors(doc)))

    def test_sample_is_accepted(self):
        self.assertEqual(self.errors(self.doc), 0)

    def test_negative_controls(self):
        mutations = [
            lambda d: d["functions"][0]["instructions"][0].update(extra=1),
            lambda d: d["functions"][0]["instructions"][0].update(op="intrinsic"),
            lambda d: d["functions"][0].update(role="admin"),
            lambda d: d["functions"][0].pop("policy"),
            lambda d: d.update(profile="ccam-0.1"),
            lambda d: d["manifest"].append("stdout"),
            lambda d: d["literals"][0].append(256),
            lambda d: d["descriptors"][0].update(element="int"),
            lambda d: d["descriptors"][0].pop("module"),
            lambda d: d["descriptors"][0]["attributes"].append("public"),
            lambda d: d["descriptors"][0]["fields"][0].update(private_to="a/../b"),
            lambda d: d["descriptors"][0].update(module="/abs"),
            lambda d: d["descriptors"][0].update(sink="Html"),
            lambda d: d["descriptors"][0]["fields"][0].pop("module"),
            lambda d: d["descriptors"][0]["fields"][0].update(exported="no"),
            lambda d: d["functions"][0].pop("module"),
            lambda d: d["functions"][0].pop("exported"),
            lambda d: d["functions"][0].update(exported="yes"),
            lambda d: d["descriptors"][0].pop("exported"),
            lambda d: d["functions"][0]["register_types"].append("bytes untrusted"),
            lambda d: d["functions"][0]["instructions"][2].update(value=2**63),
            lambda d: d.pop("diagnostics"),
        ]
        for i, mutate in enumerate(mutations):
            doc = json.loads(json.dumps(self.doc))
            mutate(doc)
            self.assertGreater(self.errors(doc), 0, f"mutation {i}")


if __name__ == "__main__":
    unittest.main(verbosity=0)
