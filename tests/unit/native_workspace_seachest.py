"""Both experimental workspace loaders fail closed on every Seachest source path."""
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


def main():
    repo = Path(sys.argv[1]).resolve()
    cli = repo / "bin/capstan"
    api_dir = repo / "lib/seachest"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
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
            assert text.count("Seachest sources are rejected by the native workspace loader") == 5, text
            assert "modified.cap" in text, text
    print("scalar and aggregate native workspace loaders reject genuine, modified, substituted, added, normalized, and imported Seachest sources")


if __name__ == "__main__":
    main()
