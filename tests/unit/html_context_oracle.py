#!/usr/bin/env python3
"""Differential test for the checker's HTML context rules (CWE-79), against a WHATWG parser.

Generates Html joins from a vocabulary of markup fragments with escape_html(t) at one position,
asks the compiler whether each compiles, and, for every one it accepts, parses the rendered page
with html5lib and requires that the escaped text lands in a safe place: element text outside the
raw-text elements, or the value of an attribute that is neither an event handler nor a URL, style or
similar attribute. The checker may refuse more than it must (that is safe); it must never accept a
join whose text a browser would put anywhere else.

Usage: html_context_oracle.py CAPSTANC [COUNT] [SEED]. Needs html5lib (pinned in CI).
"""
import os
import random
import subprocess
import sys
import tempfile

try:
    import html5lib
except ImportError:
    print("html5lib is not installed; this oracle needs it (pip install html5lib==1.1)")
    sys.exit(2)

MARK = "qzmarkzq"
FRAGMENTS = [
    "<p>", "</p>", "<b>", "</b>", "<div class='", "<div class=\"", "'", "\"", ">", " ", "\\t", "\\n",
    "<a href=\"", "<a title=\"", "<a title='", "<img alt=", "<img alt=\"", "=", "x", "<script>", "</script>",
    "<SCRIPT>", "</SCRIPT >", "<style>", "</style>", "<!--", "-->", "--!>", "<!-->", "<textarea>",
    "</textarea>", "<title>", "</title>", "<svg>", "</svg>", "<p onclick=\"", "<a title=\">\" href=\"",
    "<?x>", "</ a>", "<a/title=\"", "<input value=", "<iframe>", "</iframe>", "<noscript>",
    "</noscript>", "<xmp>", "</xmp>", "<a href\\t='", "<set to=\"", "<meta content=\"", "<br>", "<!x>",
    "<p title=\"a <script> tag\">", "&amp;", "<a\\nhref=\"", "<td>", "</td>",
]
SAFE_RAW_CONTAINERS = {"textarea", "title"}
UNSAFE_CONTAINERS = {"script", "style", "xmp", "iframe", "noembed", "noframes", "noscript", "plaintext"}
URLISH = {"href", "src", "action", "formaction", "srcdoc", "style", "xlink:href", "data", "poster",
          "background", "cite", "codebase", "ping", "manifest", "lowsrc", "srcset", "dynsrc", "longdesc",
          "usemap", "xmlns", "archive", "classid", "profile", "http-equiv", "to", "from", "values", "by",
          "attributename", "content", "imagesrcset", "is"}


def literal_bytes(frag):
    return frag.replace("\\t", "\t").replace("\\n", "\n")


def capstan_literal(frag):
    return frag.replace("\\", "\\\\").replace("\\\\t", "\\t").replace("\\\\n", "\\n").replace("\"", "\\\"")


def safe_placement(page):
    """True if every occurrence of MARK is in safe element text or a safe attribute value."""
    tree = html5lib.parse(page, treebuilder="etree", namespaceHTMLElements=False)
    found = [0]
    ok = [True]

    def tag_name(el):
        t = el.tag if isinstance(el.tag, str) else "#comment"
        return t.split("}")[-1].lower()

    def visit(el, ancestors):
        name = tag_name(el)
        if not isinstance(el.tag, str):  # comment or processing instruction
            if el.text and MARK in el.text:
                found[0] += el.text.count(MARK)
                ok[0] = False
            if el.tail and MARK in el.tail:
                found[0] += el.tail.count(MARK)
                container = ancestors[-1] if ancestors else ""
                if container in UNSAFE_CONTAINERS:
                    ok[0] = False
            return
        if MARK in name:
            found[0] += 1
            ok[0] = False
        for k, v in el.attrib.items():
            if MARK in k.lower():
                found[0] += 1
                ok[0] = False
            if MARK in v:
                found[0] += v.count(MARK)
                attr = k.split("}")[-1].lower()
                if attr.startswith("on") or attr in URLISH:
                    ok[0] = False
        if el.text and MARK in el.text:
            found[0] += el.text.count(MARK)
            if name in UNSAFE_CONTAINERS:
                ok[0] = False
        for child in el:
            visit(child, ancestors + [name])
        if el.tail and MARK in el.tail:
            found[0] += el.tail.count(MARK)
            container = ancestors[-1] if ancestors else ""
            if container in UNSAFE_CONTAINERS:
                ok[0] = False

    visit(tree, [])
    return ok[0] and found[0] >= 1


def main():
    capstanc = sys.argv[1]
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    accepted = unsafe = 0
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "h.cap")
        for _ in range(count):
            before = [rng.choice(FRAGMENTS) for _ in range(rng.randint(0, 5))]
            after = [rng.choice(FRAGMENTS) for _ in range(rng.randint(0, 4))]
            parts = [f'"{capstan_literal(f)}"' for f in before] + ["escape_html(t)"] + [f'"{capstan_literal(f)}"' for f in after]
            expr = " + ".join(parts)
            prog = ("int main() {\n    Tainted t = taint(\"" + MARK + "\");\n    Html page = " + expr + ";\n"
                    "    bool ok = write_html_file(\"/tmp/capstan-oracle.html\", page);\n    return 0;\n}\n")
            with open(src, "w") as fh:
                fh.write(prog)
            r = subprocess.run([capstanc, "check", src], capture_output=True, text=True)
            if r.returncode != 0:
                continue
            accepted += 1
            page = "".join(literal_bytes(f) for f in before) + MARK + "".join(literal_bytes(f) for f in after)
            if not safe_placement(page):
                unsafe += 1
                print("UNSAFE ACCEPTED: " + expr)
    print("HTML context oracle: %d joins, %d accepted by the checker, %d placed unsafely by html5lib" % (count, accepted, unsafe))
    sys.exit(1 if unsafe else 0)


if __name__ == "__main__":
    main()
