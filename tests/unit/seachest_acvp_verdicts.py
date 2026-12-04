"""Operational and malformed ACVP verdicts must not count as invalid test vectors."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "seachest_acvp", ROOT / "tools/seachest/acvp/acvp.py"
)
ACVP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ACVP)


class VerdictTests(unittest.TestCase):
    def test_only_single_explicit_verdicts_are_accepted(self):
        self.assertTrue(ACVP.verdict(["1"], "test"))
        self.assertFalse(ACVP.verdict(["0"], "test"))
        for response in ([], ["true"], ["0", "detail"], ["1", "extra"], ["FAIL", "self-test failed"]):
            with self.subTest(response=response), self.assertRaises(RuntimeError):
                ACVP.verdict(response, "test")

    def test_expected_invalid_mldsa_vector_does_not_pass_on_module_failure(self):
        prompt = {
            "vsId": 1,
            "algorithm": "ML-DSA",
            "mode": "sigVer",
            "revision": "1.0",
            "testGroups": [{
                "tgId": 1,
                "parameterSet": "ML-DSA-87",
                "tests": [{"tcId": 1, "message": "00", "signature": "00"}],
            }],
        }
        expected = {
            "testGroups": [{
                "tgId": 1,
                "tests": [{"tcId": 1, "testPassed": False}],
            }],
        }
        with tempfile.TemporaryDirectory(prefix="capstan-acvp-failure-") as tmp:
            directory = Path(tmp)
            (directory / "prompt.json").write_text(json.dumps(prompt))
            (directory / "expectedResults.json").write_text(json.dumps(expected))
            runner = directory / "runner"
            runner.write_text(
                "#!/usr/bin/env python3\n"
                "import sys\n"
                "for _ in sys.stdin:\n"
                "    print('FAIL module self-test failed', flush=True)\n"
            )
            runner.chmod(0o700)
            with self.assertRaisesRegex(RuntimeError, "module self-test failed"):
                ACVP.check_dir(str(runner), str(directory))

    def test_malformed_ml_dsa_verdict_does_not_become_invalid(self):
        group = {
            "parameterSet": "ML-DSA-87",
            "tests": [{"tcId": 1, "message": "00", "signature": "00"}],
        }

        class Runner:
            def ask(self, *_args):
                return ["0", "malformed detail"]

        with self.assertRaisesRegex(RuntimeError, "malformed runner verdict"):
            ACVP.mldsa_group("sigVer", group, Runner(), {})

    def test_operational_or_malformed_comparison_results_raise(self):
        for response in (["FAIL", "self-test failed"], ["not-hex"]):
            with self.subTest(response=response), self.assertRaises(RuntimeError):
                ACVP.hex_fields(response, 1, "test")


if __name__ == "__main__":
    unittest.main(verbosity=2)
