#!/usr/bin/env python3
"""Hardening rules for .github/workflows, checked on every run of the suite.

- Every third-party action is pinned by a full 40-hex commit id, with its version in a comment.
- No GitHub Actions cache (check_caches). A cache written by one run is read by later runs,
  including privileged ones (the merge train's train job), and the merge train's prepare job runs
  approved code that has not yet landed. So no actions/cache; no setup-* action with caching
  turned on; every action known to cache by default (CACHE_OPT_OUT) must set its opt-out
  inputs; and every other action must be one reviewed as not caching (NO_CACHE), so a new
  action is flagged until someone checks it.
- Every workflow sets top-level `permissions: contents: read` and nothing else.
- No `pull_request_target` or `workflow_run` triggers (they run with a privileged token on
  untrusted code).
- No `${{ ... }}` expansion of untrusted event data or secrets inside a `run:` script; values
  reach scripts through `env:` instead.
- Every actions/checkout sets `persist-credentials: false`.
- Write permissions are allowlisted per workflow and job; CodeQL result upload is restricted to its analysis job.

Line-based (no YAML library) so it runs with `python3 -I` anywhere.
Usage: python3 -I tests/supply/workflows.py [DIR]   (default .github/workflows)
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WF = os.path.join(ROOT, ".github", "workflows")
# The only write permissions allowed, as (workflow, job, permission).
ALLOWED_WRITES = {
    ("release.yml", "sign", "id-token"),
    ("release.yml", "sign", "attestations"),
    ("release.yml", "publish", "contents"),
    ("codeql.yml", "analyze", "security-events"),
    # Publishing the specification site: the deploy job runs no repository code (pages.yml).
    ("pages.yml", "deploy", "pages"),
    ("pages.yml", "deploy", "id-token"),
}
USES = re.compile(r"^\s*(?:-\s+)?uses:\s*(\S+)(.*)$")
PINNED = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$")
UNTRUSTED = re.compile(r"\$\{\{[^}]*\b(github\.event\.|github\.head_ref|secrets\.|inputs\.)")


def check(name, text, errors):
    lines = text.splitlines()
    def err(i, msg):
        errors.append(f"{name}:{i + 1}: {msg}")
    if any(re.search(r"\b(pull_request_target|workflow_run)\b", l.split("#")[0]) for l in lines):
        err(0, "pull_request_target/workflow_run triggers are not allowed")
    # Top-level permissions: exactly `contents: read`.
    top = [i for i, l in enumerate(lines) if l.rstrip() == "permissions:"]
    if not top:
        err(0, "no top-level 'permissions:' block")
    else:
        body = []
        for l in lines[top[0] + 1:]:
            if not l.startswith("  ") or not l.strip():
                break
            body.append(l.strip())
        if body != ["contents: read"]:
            err(top[0], f"top-level permissions must be exactly 'contents: read', not {body}")
    job, in_run, run_indent = None, False, 0
    for i, l in enumerate(lines):
        s = l.strip()
        indent = len(l) - len(l.lstrip())
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", l)
        if m and indent == 2 and "jobs:" in lines[:i]:
            job = m.group(1)
        if in_run and s and indent <= run_indent:
            in_run = False
        if in_run and UNTRUSTED.search(l):
            err(i, "untrusted data or a secret expanded inside a run script; pass it through env:")
        rm = re.match(r"^(\s*)(?:-\s+)?run:\s*(.*)$", l)
        if rm:
            run_indent = len(rm.group(1))
            in_run = rm.group(2).strip() in ("|", ">", "|-", ">-")
            if not in_run and UNTRUSTED.search(rm.group(2)):
                err(i, "untrusted data or a secret expanded inside a run script; pass it through env:")
        um = USES.match(l)
        if um:
            ref, rest = um.group(1), um.group(2)
            if ref.startswith("./"):
                pass
            elif not PINNED.match(ref):
                err(i, f"action '{ref}' is not pinned by a full commit id")
            elif not re.search(r"#\s*v\d+(\.\d+)*", rest):
                err(i, f"pinned action '{ref}' has no '# vX.Y.Z' version comment")
            if ref.startswith("actions/checkout@"):
                block = []
                for l2 in lines[i + 1:]:
                    if len(l2) - len(l2.lstrip()) < indent or (len(l2) - len(l2.lstrip()) == indent and l2.strip().startswith("- ")):
                        break
                    block.append(l2.strip())
                if "persist-credentials: false" not in block:
                    err(i, "actions/checkout without 'persist-credentials: false'")
        pm = re.match(r"^\s+([a-z-]+):\s*write\s*$", l)
        if pm and (name, job, pm.group(1)) not in ALLOWED_WRITES:
            err(i, f"'{pm.group(1)}: write' is not allowed in job '{job}'")


# Actions that use the Actions cache unless told not to, with the inputs that turn it off.
CACHE_OPT_OUT = {
    # action.yml: use-github-cache defaults to "true" and runs actions/cache restore/save on .lake.
    "leanprover/lean-action": {"use-github-cache": "false"},
    # TRAP caching has an automatic default, and dependency caching may be on by default.
    "github/codeql-action/init": {"trap-caching": "false", "dependency-caching": "false"},
    "actions/setup-go": {"cache": "false"},
    "actions/setup-node": {"package-manager-cache": "false"},
}
# Actions reviewed as never using the Actions cache by themselves (setup-* actions only when no
# caching input turns it on, which check_caches rejects).
NO_CACHE = frozenset({
    "actions/checkout", "actions/upload-artifact", "actions/download-artifact",
    "actions/setup-python", "actions/attest-build-provenance", "actions/configure-pages",
    "actions/deploy-pages", "actions/upload-pages-artifact", "github/codeql-action/autobuild",
    "github/codeql-action/analyze", "sigstore/cosign-installer",
})
CACHE_INPUT = re.compile(r"^(cache|cache-dependency-path|[a-z-]*-cache|[a-z-]*-caching):\s*(.*)$")


def _step_inputs(lines, i, indent):
    """{input: value} of the `with:` block of the step whose `uses:` is line i (at indent)."""
    out, in_with, with_indent = {}, False, None
    for l2 in lines[i + 1:]:
        if not l2.strip() or l2.lstrip().startswith("#"):
            continue
        ind = len(l2) - len(l2.lstrip())
        if ind < indent or (ind == indent and l2.strip().startswith("- ")):
            break
        s = l2.strip()
        if s == "with:":
            in_with, with_indent = True, ind
            continue
        if in_with and ind <= with_indent:
            in_with = False
        if in_with:
            m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", s)
            if m:
                out[m.group(1)] = m.group(2).split(" #")[0].strip().strip("'\"")
    return out


def check_caches(name, text, errors):
    lines = text.splitlines()
    for i, l in enumerate(lines):
        um = USES.match(l)
        if not um or um.group(1).startswith("./"):
            continue
        action = um.group(1).split("@")[0]
        indent = len(l) - len(l.lstrip())
        inputs = _step_inputs(lines, i, indent)
        where = f"{name}:{i + 1}"
        if re.fullmatch(r"actions/cache(/[A-Za-z0-9_-]+)?", action):
            errors.append(f"{where}: '{action}': the Actions cache is not allowed")
        elif action in CACHE_OPT_OUT:
            for key, off in CACHE_OPT_OUT[action].items():
                if inputs.get(key) != off:
                    errors.append(f"{where}: '{action}' uses the Actions cache by default; "
                                  f"set '{key}: \"{off}\"' (caching is not allowed)")
        elif action not in NO_CACHE:
            errors.append(f"{where}: '{action}' is not known not to use the Actions cache; review it "
                          f"and add it to NO_CACHE or CACHE_OPT_OUT in tests/supply/workflows.py")
        if re.search(r"/setup-[A-Za-z0-9_-]+$", action) or action in NO_CACHE:
            for key, value in inputs.items():
                if CACHE_INPUT.match(f"{key}: {value}") and value not in ("false", ""):
                    errors.append(f"{where}: '{action}': '{key}: {value}' turns on caching, "
                                  f"which is not allowed")


def main(argv):
    wf = argv[0] if argv else WF
    errors, n, pins = [], 0, set()
    for f in sorted(os.listdir(wf)):
        if not f.endswith((".yml", ".yaml")):
            continue
        with open(os.path.join(wf, f), encoding="utf-8") as fh:
            text = fh.read()
        check(f, text, errors)
        check_caches(f, text, errors)
        pins.update(m.group(1) for m in map(USES.match, text.splitlines()) if m)
        n += 1
    for e in errors:
        print(e)
    if errors:
        return 1
    print(f"{n} workflows hardened: {len(pins)} actions pinned by commit, read-only by default, no untrusted expansions")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
