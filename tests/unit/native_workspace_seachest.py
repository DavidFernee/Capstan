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


def expect_no_pin_rejection(result, aggregate, source):
    if "CWE-494" in result.stdout.decode(errors="replace"):
        raise AssertionError(
            f"native loader rejected a genuine pinned source "
            f"(aggregate={aggregate}, {source}):\n{result.stdout[-3000:]!r}"
        )


def expect_pin_rejected(root, cli, output, aggregate, source):
    result = run(root, cli, output, aggregate, source)
    text = result.stdout.decode(errors="replace")
    diagnostic = "is not Seachest as this compiler pins it"
    if result.returncode == 0 or text.count(diagnostic) != 1 or output.exists():
        raise AssertionError(
            f"native loader did not reject exactly the unpinned Seachest source "
            f"(aggregate={aggregate}, {source}):\n{text[-3000:]}"
        )


def main():
    repo = Path(sys.argv[1]).resolve()
    cli = repo / "bin/capstan"
    api_dir = repo / "lib/seachest"
    sha256 = (api_dir / "sha256.cap").read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for aggregate in (False, True):
            entry = "aggregate" if aggregate else "scalar"
            genuine_root = root / f"genuine-{entry}"
            genuine_sha256 = genuine_root / "lib/seachest/sha256.cap"
            genuine_sha256.parent.mkdir(parents=True)
            genuine_sha256.write_bytes(sha256)
            genuine = run(
                genuine_root, cli, root / f"genuine-{entry}-out",
                aggregate, "lib/seachest/sha256.cap",
            )
            expect_no_pin_rejection(genuine, aggregate, "lib/seachest/sha256.cap")

            altered_root = root / f"altered-{entry}"
            altered_sha256 = altered_root / "lib/seachest/sha256.cap"
            altered_sha256.parent.mkdir(parents=True)
            altered_sha256.write_bytes(sha256 + b"\n// changed\n")
            expect_pin_rejected(
                altered_root, cli, root / f"altered-{entry}-out",
                aggregate, "lib/seachest/sha256.cap",
            )

            nested_root = root / f"nested-{entry}"
            nested_sha256 = nested_root / "vendor/lib/seachest/sha256.cap"
            nested_sha256.parent.mkdir(parents=True)
            nested_sha256.write_bytes(sha256 + b"\n// substituted\n")
            expect_pin_rejected(
                nested_root, cli, root / f"nested-{entry}-out",
                aggregate, "vendor/lib/seachest/sha256.cap",
            )

        seachest = root / "lib/seachest"
        seachest.mkdir(parents=True)
        (seachest / "api.cap").write_bytes((api_dir / "api.cap").read_bytes())
        (seachest / "modified.cap").write_bytes((api_dir / "sha256.cap").read_bytes() + b"\n// changed\n")
        (seachest / "added.cap").write_text("int added_source() { return 1; }\n")
        replacement = root / "vendor/lib/seachest/replacement.cap"
        replacement.parent.mkdir(parents=True)
        replacement.write_text("int substituted_source() { return 1; }\n")
        (seachest / "imported.cap").write_text("int imported_source() { return 1; }\n")
        (root / "app.cap").write_text('import "lib/seachest/imported.cap";\nvoid main() {}\n')

        # The wrapper normalizes the leading ./; the other Seachest paths exercise direct
        # entry points, while app.cap adds a Seachest source only through an import.
        files = (
            "app.cap",
            "./lib/seachest/api.cap",
            "lib/seachest/modified.cap",
            "vendor/lib/seachest/replacement.cap",
            "lib/seachest/added.cap",
        )
        for aggregate in (False, True):
            output = root / ("aggregate" if aggregate else "scalar")
            result = run(root, cli, output, aggregate, *files)
            text = result.stdout.decode(errors="replace")
            assert result.returncode != 0, text
            assert not output.exists(), "rejected Seachest sources must not publish an executable"
            assert text.count("is not Seachest as this compiler pins it") == 4, text
            assert "modified.cap" in text, text
    print("scalar and aggregate native workspace loaders reject genuine, modified, substituted, added, normalized, and imported Seachest sources")


if __name__ == "__main__":
    main()
