"""Both experimental workspace loaders validate Seachest pins before lexing."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(root, cli, output, aggregate, *files):
    args = [str(cli), "native", "--direct"]
    if aggregate:
        args.append("--direct-aggregate")
    args += ["--root", str(root), "-o", str(output), *files]
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)


def write_source(root, relative, contents):
    source = root / relative
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(contents)


def check_case(cli, root, aggregate, pinned_bytes, case):
    case_root = root / ("aggregate" if aggregate else "scalar") / case
    case_root.mkdir(parents=True)
    expected_path = None

    if case == "genuine":
        write_source(case_root, "lib/seachest/sha256.cap", pinned_bytes)
        files = ("./lib/seachest/sha256.cap",)
    elif case == "modified":
        write_source(case_root, "lib/seachest/sha256.cap", pinned_bytes + b"\n// changed\n")
        files = ("lib/seachest/sha256.cap",)
        expected_path = "lib/seachest/sha256.cap"
    elif case == "nested-substitute":
        write_source(case_root, "vendor/lib/seachest/sha256.cap", pinned_bytes + b"\n// changed\n")
        files = ("vendor/lib/seachest/sha256.cap",)
        expected_path = "vendor/lib/seachest/sha256.cap"
    elif case == "unknown":
        write_source(case_root, "lib/seachest/added.cap", b"int added_source() { return 1; }\n")
        files = ("lib/seachest/added.cap",)
        expected_path = "lib/seachest/added.cap"
    elif case == "normalized":
        write_source(case_root, "lib/seachest/added.cap", b"int added_source() { return 1; }\n")
        files = ("./lib/seachest/added.cap",)
        expected_path = "lib/seachest/added.cap"
    elif case == "imported":
        write_source(case_root, "lib/seachest/sha256.cap", pinned_bytes + b"\n// changed\n")
        (case_root / "app.cap").write_text(
            'import "lib/seachest/sha256.cap";\nvoid main() {}\n'
        )
        files = ("app.cap",)
        expected_path = "lib/seachest/sha256.cap"
    else:
        raise AssertionError(f"unknown test case: {case}")

    output = case_root / "program"
    result = run(case_root, cli, output, aggregate, *files)
    text = result.stdout.decode(errors="replace")
    assert result.returncode != 0, f"{case}: unexpected success\n{text}"
    assert not output.exists(), f"{case}: rejected source published an executable"

    if case == "genuine":
        assert "error[CWE-494]" not in text, text
        assert "program has no main() function" in text, text
        return

    basename = expected_path.rsplit("/", 1)[-1]
    expected = (
        f"{expected_path}:0: error[CWE-494]: lib/seachest/{basename} is not Seachest "
        "as this compiler pins it (its text differs from the compiler's copy or "
        "SHA-256, or it is no file of Seachest); a modified, substituted or added "
        "Seachest file is refused"
    )
    assert text.count("error[CWE-494]") == 1, text
    assert expected in text, text


def main():
    repo = Path(sys.argv[1]).resolve()
    # --direct and --direct-aggregate are offered only by the test toolchain (bin/capstan-test).
    cli = repo / "bin/capstan-test"
    pinned_bytes = (repo / "lib/seachest/sha256.cap").read_bytes()
    cases = ("genuine", "modified", "nested-substitute", "unknown", "normalized", "imported")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for aggregate in (False, True):
            for case in cases:
                check_case(cli, root, aggregate, pinned_bytes, case)

    print(
        "scalar and aggregate native workspace loaders accept genuine pinned bytes "
        "and reject altered, nested, unknown, normalized, and imported Seachest sources"
    )


if __name__ == "__main__":
    main()
