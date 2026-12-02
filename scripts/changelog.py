#!/usr/bin/env python3
"""Changelog fragments: one file per pull request, assembled into CHANGELOG.md at release time.

Unreleased entries live in changelog.d/<name>.md, one file per pull request, named after its
branch (slashes become dashes). Pull requests that touch different fragments never conflict, so
merging main into a branch stays a clean merge.

    python3 -I scripts/changelog.py check                  # CI: fragments well formed, CHANGELOG.md
                                                           #     has no unreleased section
    python3 -I scripts/changelog.py assemble 0.4.0         # release: move every fragment into a
                                                           #     '## 0.4.0' section, delete them
    python3 -I scripts/changelog.py name <branch>          # the fragment path for a branch

A fragment is Markdown: one or more entries, each a line starting with '- ', optionally followed
by continuation lines indented by two spaces. Nothing else (no headings, no blank-line-only file).
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = "changelog.d"
NAME = re.compile(r"^[a-z0-9][a-z0-9._-]*\.md$")
HEADER_END = re.compile(r"^## ", re.MULTILINE)


def fragment_name(branch):
    name = re.sub(r"[^a-z0-9._-]+", "-", branch.lower()).strip("-.")
    return "%s/%s.md" % (DIR, name or "change")


def fragment_errors(name, text):
    errors = []
    if not NAME.match(name):
        errors.append("%s: name must be lower-case letters, digits, '.', '_' or '-', ending .md" % name)
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    else:
        errors.append("%s: must end with a newline" % name)
    if not lines or not lines[0].startswith("- "):
        errors.append("%s: must start with an entry ('- ...')" % name)
    for i, line in enumerate(lines, 1):
        if not (line.startswith("- ") or line.startswith("  ")) or not line.strip():
            errors.append("%s:%d: each line is an entry ('- ...') or its continuation "
                          "(indented two spaces); no blank lines or headings" % (name, i))
        if line != line.rstrip():
            errors.append("%s:%d: trailing whitespace" % (name, i))
    return errors


def fragments(root=ROOT):
    d = os.path.join(root, DIR)
    if not os.path.isdir(d):
        return []
    return sorted(f for f in os.listdir(d) if f != "README.md" and not f.startswith("."))


def check(root=ROOT):
    errors = []
    for f in fragments(root):
        with open(os.path.join(root, DIR, f), encoding="utf-8") as fh:
            errors += fragment_errors(f, fh.read())
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as fh:
        log = fh.read()
    for m in re.finditer(r"^## .*\(unreleased\).*$", log, re.MULTILINE):
        errors.append("CHANGELOG.md: '%s': unreleased entries go in changelog.d/ fragments, "
                      "assembled at release (scripts/changelog.py assemble)" % m.group(0))
    return errors


def assemble(version, root=ROOT):
    """Move every fragment into a new '## <version>' section at the top of CHANGELOG.md."""
    names = fragments(root)
    errors = check(root)
    if errors:
        raise ValueError("\n".join(errors))
    if not names:
        raise ValueError("no fragments in %s/" % DIR)
    path = os.path.join(root, "CHANGELOG.md")
    with open(path, encoding="utf-8") as fh:
        log = fh.read()
    if re.search(r"^## %s$" % re.escape(version), log, re.MULTILINE):
        raise ValueError("CHANGELOG.md already has a '## %s' section" % version)
    body = "".join(open(os.path.join(root, DIR, f), encoding="utf-8").read() for f in names)
    m = HEADER_END.search(log)
    at = m.start() if m else len(log)
    log = log[:at] + "## %s\n%s\n" % (version, body) + log[at:]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(log)
    for f in names:
        os.remove(os.path.join(root, DIR, f))
    return names


def main(argv):
    if argv[:1] == ["check"] and len(argv) == 1:
        errors = check()
        if errors:
            print("\n".join(errors))
            return 1
        print("changelog: %d fragment(s) in %s/, well formed; no unreleased section in CHANGELOG.md"
              % (len(fragments()), DIR))
        return 0
    if argv[:1] == ["assemble"] and len(argv) == 2:
        try:
            names = assemble(argv[1])
        except ValueError as e:
            print(e)
            return 1
        print("changelog: assembled %d fragment(s) into '## %s'" % (len(names), argv[1]))
        return 0
    if argv[:1] == ["name"] and len(argv) == 2:
        print(fragment_name(argv[1]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
