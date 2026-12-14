"""The native workspace drivers verify Seachest pins before lexing."""
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
API = (ROOT / "lib/seachest/api.cap").read_text()


def run(cli, workspace, output, aggregate, *sources):
    command = [str(cli), "native", "--direct"]
    if aggregate:
        command.append("--direct-aggregate")
    command += ["--root", str(workspace), "-o", str(output), *sources]
    return subprocess.run(
        command, cwd=workspace, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, timeout=300,
    )


def expect_rejected(cli, workspace, output, aggregate, *sources, needle="CWE-494"):
    result = run(cli, workspace, output, aggregate, *sources)
    if result.returncode == 0 or needle not in result.stdout or output.exists():
        raise AssertionError(
            f"native loader did not reject an unpinned Seachest source (aggregate={aggregate}, {sources}):\n"
            f"{result.stdout[-3000:]}"
        )


def expect_no_pin_rejection(cli, workspace, output, aggregate, *sources):
    result = run(cli, workspace, output, aggregate, *sources)
    if "CWE-494" in result.stdout:
        raise AssertionError(
            f"native loader rejected a genuine pinned Seachest source (aggregate={aggregate}, {sources}):\n"
            f"{result.stdout[-3000:]}"
        )
    return result


def main():
    # --direct is offered only by the test toolchain (bin/capstan-test).
    cli = (ROOT / "bin/capstan-test").resolve()
    with tempfile.TemporaryDirectory(prefix="capstan-native-seachest-") as tmp:
        base = Path(tmp)
        for aggregate in (False, True):
            workspace = base / ("aggregate" if aggregate else "native")
            api = workspace / "lib/seachest/api.cap"
            added = workspace / "lib/seachest/extra.cap"
            substitute = workspace / "vendor/lib/seachest/api.cap"
            api.parent.mkdir(parents=True)
            added.write_text("this is not Seachest\n")
            substitute.parent.mkdir(parents=True)
            substitute.write_text("int main() { return 0; }\n")
            api.write_text(API)

            expect_no_pin_rejection(
                cli, workspace, base / f"direct-genuine-{aggregate}",
                aggregate, "lib/seachest/api.cap",
            )
            expect_rejected(
                cli, workspace, base / f"direct-substituted-added-{aggregate}",
                aggregate, "lib/seachest/api.cap", "vendor/lib/seachest/api.cap",
                "lib/seachest/extra.cap",
            )

            main_source = workspace / "main.cap"
            main_source.write_text(
                'import "lib/seachest/api.cap";\n'
                'import "lib/seachest/../seachest/api.cap";\n'
            )
            imported = expect_no_pin_rejection(
                cli, workspace, base / f"import-genuine-{aggregate}",
                aggregate, "main.cap",
            )
            if "dot-segment traversal" not in imported.stdout:
                raise AssertionError(f"native loader did not reject normalized import path:\n{imported.stdout}")

            api.write_text(API + "\n// modified\n")
            expect_rejected(
                cli, workspace, base / f"direct-modified-{aggregate}",
                aggregate, "lib/seachest/api.cap",
            )

            expect_rejected(
                cli, workspace, base / f"direct-normalized-{aggregate}",
                aggregate, "lib/seachest/../seachest/api.cap",
                needle="source path must be a relative .cap path",
            )

    print("native and aggregate workspace loaders pin genuine sources and reject modified, substituted and added sources")


if __name__ == "__main__":
    main()
