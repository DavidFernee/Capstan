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
    # end tags whose names run on, foreign content and other insertion modes
    "</scriptx>", "</titlex>", "</textareax>", "</styl", "</titl", "</textarea", "<math>", "</math>",
    "<select>", "</select>", "<template>", "</template>", "<![CDATA[", "]]>", "<!-", "<plaintext>",
]
# Parts that are not literals: (Capstan expression, the text it renders).
EXPRS = [("to_text(n)", "-12"), ("to_text(m)", "7"), ("int_to_str(n)", "-12"), ("to_text(b)", "true"),
         ("escape_html(u)", "&lt;u&gt;")]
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
    # a marker the parser dropped, or one in a duplicate attribute it discarded, reaches no context
    return ok[0]


def main():
    capstanc = sys.argv[1]
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    accepted = unsafe = 0
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "h.cap")
        for _ in range(count):
            def piece():
                if rng.random() < 0.15:
                    return rng.choice(EXPRS)
                f = rng.choice(FRAGMENTS)
                return (f'"{capstan_literal(f)}"', literal_bytes(f))
            before = [piece() for _ in range(rng.randint(0, 5))]
            after = [piece() for _ in range(rng.randint(0, 4))]
            parts = [e for e, _ in before] + ["escape_html(t)"] + [e for e, _ in after]
            expr = " + ".join(parts)
            prog = ("int main() {\n    Tainted t = taint(\"" + MARK + "\");\n    Tainted u = taint(\"<u>\");\n"
                    "    int n = 0 - 12;\n    int m = 7;\n    bool b = true;\n    Html page = " + expr + ";\n"
                    "    if (let d = host_temp_directory()) { int w = dir_write_html(d, \"oracle.html\", page) + dir_remove(d, \"oracle.html\"); host_close(d); if (w != 0) { return 1; } }\n    return 0;\n}\n")
            with open(src, "w") as fh:
                fh.write(prog)
            r = subprocess.run([capstanc, "check", src], capture_output=True, text=True)
            if r.returncode != 0:
                continue
            accepted += 1
            page = "".join(r for _, r in before) + MARK + "".join(r for _, r in after)
            if not safe_placement(page):
                unsafe += 1
                print("UNSAFE ACCEPTED: " + expr)
    print("HTML context oracle: %d joins, %d accepted by the checker, %d placed unsafely by html5lib" % (count, accepted, unsafe))
    sys.exit(1 if unsafe else 0)


if __name__ == "__main__":
    main()
