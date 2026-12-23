#!/usr/bin/env python3
"""Differential test for typed HTML literals (docs/HTML-TYPED-TREE.md), against a WHATWG parser.

Generates html"..." literals, half as random trees of the core vocabulary and half as random token
strings, with holes of text, int and typed fragments. For every literal the compiler accepts, the
program is built and run with hostile hole values, and its page is parsed by html5lib in strict
mode, which raises on any parse error. The page must parse without error, every element the
program wrote must appear in the tree exactly once (nothing implied, dropped or moved), and the
hostile text must appear only in text nodes and ordinary attribute values.

html5lib checks the parse, not the content models (a <p> inside <ul> parses without error). When
VNU_JAR names the Nu HTML Checker (vnu.jar, the engine behind validator.w3.org), every accepted page
is also validated by it, which checks the content models and attribute rules.

Usage: html_typed_oracle.py CAPSTANC RUNTIME_DIR [COUNT] [SEED]. Needs html5lib (pinned in CI).
"""
import os
import random
import re
import subprocess
import sys
import tempfile
import json

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

try:
    import html5lib
except ImportError:
    print("html5lib is not installed; this oracle needs it (pip install html5lib==1.1)")
    sys.exit(2)

HOSTILE = "\"'<b>x</b>&amp;<script>alert(1)</script>"
PHRASING = ["span", "em", "strong", "small", "code", "abbr", "mark", "sub", "sup", "b", "i", "u", "s", "q", "time"]
FLOW = ["div", "section", "article", "aside", "nav", "blockquote", "p", "h1", "h2", "pre"]
TOKENS = ["<p>", "</p>", "<div>", "</div>", "<ul>", "</ul>", "<li>", "</li>", "<em>", "</em>", "<a href=\\\"/x\\\">",
          "</a>", "<dl>", "</dl>", "<dt>", "</dt>", "<dd>", "</dd>", "<br>", "<img src=\\\"a.png\\\" alt=\\\"{t}\\\">",
          "text", " ", "{t}", "{n}", "{ph}", "{fl}", "&amp;", "<span title=\\\"{t}\\\">", "</span>", "<hr>",
          "<ol start=\\\"{n}\\\">", "</ol>", "<p dir=\\\"rtl\\\" hidden>", "<h1>", "</h1>", "<b>", "</b>", "<a href=\\\"{u}\\\">", "<img src=\\\"{u}\\\" alt=\\\"x\\\">"]


def phrasing(rng, depth):
    out = []
    for _ in range(rng.randint(0, 3)):
        r = rng.random()
        if r < 0.3:
            out.append(rng.choice(["text", "{t}", "{n}", "&amp; more", "{ph}"]))
        elif r < 0.4:
            out.append("<br>")
        elif r < 0.5 and depth < 3:
            out.append(rng.choice(["<a href=\\\"/p?q=1\\\">", "<a href=\\\"{u}\\\">"]) + "".join(x for x in phrasing(rng, depth + 1) if "{ph}" not in x and "<a " not in x) + "</a>")
        elif depth < 3:
            e = rng.choice(PHRASING)
            attr = rng.choice(["", " title=\\\"{t}\\\"", " class=\\\"c {t}\\\""])
            if e == "time":
                attr += rng.choice([" datetime=\\\"2026-12-07\\\"", " datetime=\\\"2024-02-29T23:59:59Z\\\"", " datetime=\\\"2026-02-29\\\"", ""])
            out.append("<" + e + attr + ">" + "".join(phrasing(rng, depth + 1)) + "</" + e + ">")
    return out


def flow(rng, depth):
    out = []
    for _ in range(rng.randint(1, 3)):
        r = rng.random()
        if r < 0.2:
            out.append(rng.choice(["{fl}", "{ph}", "text"]))
        elif r < 0.35:
            out.append("<ul>" + "".join("<li>" + "".join(flow(rng, depth + 1) if depth < 2 else ["x"]) + "</li>" for _ in range(rng.randint(0, 2))) + "</ul>")
        elif r < 0.45:
            out.append("<dl><dt>" + "".join(phrasing(rng, 2)) + "</dt><dd>" + "".join(phrasing(rng, 2)) + "</dd></dl>")
        elif r < 0.5:
            out.append("<hr>")
        else:
            e = rng.choice(FLOW)
            inner = phrasing(rng, depth + 1) if e in ("p", "h1", "h2", "pre") else (flow(rng, depth + 1) if depth < 2 else ["x"])
            out.append("<" + e + ">" + "".join(inner) + "</" + e + ">")
    return out


def literal(rng):
    if rng.random() < 0.5:
        return "".join(flow(rng, 0))
    return "".join(rng.choice(TOKENS) for _ in range(rng.randint(1, 8)))


def program(lit):
    return ("int main() {\n"
            "    Tainted t = taint(\"" + HOSTILE.replace("\\", "\\\\").replace("\"", "\\\"") + "\");\n"
            "    int n = 7;\n"
            "    Url? uo = url(taint(\"/x?a=1&b=2#top\"));\n"
            "    if (let u = uo) {\n"
            "    Html<Phrasing> ph = html\"<em>{t}</em>\";\n"
            "    Html<Flow> fl = html\"<p>{t}</p>\";\n"
            "    Html<Flow> body = html\"" + lit + "\";\n"
            "    Html<Document> page = html\"<!DOCTYPE html><html lang=\\\"en\\\"><head><meta charset=\\\"utf-8\\\"><title>t</title></head><body>{body}</body></html>\";\n"
            "    if (let d = host_start_directory(\"write,create\")) {\n"
            "    if (dir_write_html(d, \"page.html\", page) != 0) { return 1; }\n"
            "    }\n    }\n    return 0;\n}\n")


def check_page(page):
    """'' if the page is conforming as far as html5lib's strict parser and the element count go."""
    try:
        tree = html5lib.HTMLParser(strict=True, namespaceHTMLElements=False).parse(page)
    except Exception as ex:  # html5lib raises ParseError on the first parse error
        return "parse error: %s" % ex
    written = len(re.findall(r"<[a-z][a-z0-9]*", page))
    built = sum(1 for _ in tree.iter() if isinstance(_.tag, str))
    if written != built:
        return "wrote %d elements, the parser built %d" % (written, built)
    for el in tree.iter():
        for k, v in el.attrib.items():
            if "<script>" in v and (k.startswith("on") or k in ("href", "src", "style")):
                return "hostile text in attribute " + k
        if el.tag == "script":
            return "a script element was built"
    return ""


def main():
    capstanc, rt = sys.argv[1], sys.argv[2]
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
    accepted = bad = 0
    vnu = os.environ.get("VNU_JAR", "")
    pages = {}
    with tempfile.TemporaryDirectory() as d:
        src, c_out, exe = os.path.join(d, "h.cap"), os.path.join(d, "h.c"), os.path.join(d, "h")
        for _ in range(count):
            lit = literal(rng)
            with open(src, "w") as fh:
                fh.write(program(lit))
            if subprocess.run([capstanc, "build", "-o", c_out, src], capture_output=True).returncode != 0:
                continue
            accepted += 1
            subprocess.run([CAPSTAN_LINK, "-w", "-I", rt, c_out, "-o", exe], check=True)
            subprocess.run([exe], cwd=d, check=True)
            with open(os.path.join(d, "page.html"), encoding="utf-8") as fh:
                page = fh.read()
            why = check_page(page)
            if vnu:
                name = os.path.join(d, "p%d.html" % accepted)
                with open(name, "w", encoding="utf-8") as fh:
                    fh.write(page)
                pages[name] = lit
            if why:
                bad += 1
                print("NON-CONFORMING PAGE ACCEPTED (%s): html\"%s\"" % (why, lit))
        if vnu and pages:
            r = subprocess.run(["java", "-jar", vnu, "--errors-only", "--format", "json"] + sorted(pages), capture_output=True, text=True)
            msgs = json.loads(r.stderr[r.stderr.index("{"):]).get("messages", []) if "{" in r.stderr else []
            failed = {}
            for m in msgs:
                if m.get("type") == "error":
                    failed.setdefault(m.get("url", "").replace("file:", ""), m.get("message", ""))
            for name, msg in sorted(failed.items()):
                bad += 1
                print("VNU REJECTS AN ACCEPTED PAGE (%s): html\"%s\"" % (msg, pages.get(name, name)))
            print("vnu.jar: %d pages validated, %d with errors" % (len(pages), len(failed)))
    print("typed HTML oracle: %d literals, %d accepted, %d produced a page html5lib finds wrong" % (count, accepted, bad))
    sys.exit(1 if bad or accepted == 0 else 0)


if __name__ == "__main__":
    main()
