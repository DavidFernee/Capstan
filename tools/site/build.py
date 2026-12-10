#!/usr/bin/env python3
"""Build the static site of the Capstan language specification.

    python3 -I tools/site/build.py [--out DIR]        (default: _site)

Reads spec/document.json, the Markdown clauses it lists, spec/grammar.ebnf and spec/examples/,
and writes one HTML page per clause and annex, a contents page, the page "Not yet stable" and a
home page, with tools/site/style.css and the artwork the README uses (copied from
assets/branding/). Python standard library only; nothing is fetched; the output depends only on
the files read, so two runs give identical bytes.

The Markdown reader below handles the subset the specification uses and nothing else. It treats
its input as untrusted: every piece of text is escaped, there is no raw HTML, and a link is
emitted only for a relative page, a section reference or an https URL. A construct it does not
understand is an error, not a guess.

Additions to Markdown, each alone on a line:
    {{grammar: name ...}}    the named productions of the grammar
    {{grammar-all}}          the whole grammar (Annex A)
    {{example: file.cap}}    a program from spec/examples/, with what it prints or how it ends
In running text, "§5.3" links to that clause, and a code span that is the name of a grammar
production links to it.
"""
import html
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "spec"))
import ebnf  # noqa: E402
sys.path.insert(0, HERE)
import design  # noqa: E402
import artwork  # noqa: E402

CSP = "default-src 'none'; img-src 'self'; style-src 'self'"
ARTWORK = [("assets/branding/Capstan-Ecosystem-Blueprint-Poster.png", "img/capstan-ecosystem-blueprint.png")]
NUMBER = r"(?:[0-9]+|[A-E])(?:\.[0-9]+)*"
GRAMMAR_WIDTH = 78   # the longest line of a typeset production, in characters
GRAMMAR_NAME = 22    # productions are aligned after names up to this length


class BuildError(Exception):
    pass


def esc(s):
    return html.escape(s, quote=True)


def slug(stem):
    return re.sub(r"^[0-9]+-", "", stem)


class Site:
    def __init__(self, root):
        self.root = root
        self.spec = os.path.join(root, "spec")
        with open(os.path.join(self.spec, "document.json"), encoding="utf-8") as f:
            self.doc = json.load(f)
        self.grammar = ebnf.load(os.path.join(self.spec, "grammar.ebnf"))
        self.pages = []          # dicts: file, kind, out, number, title, text
        self.anchors = {}        # section number -> (page file name, anchor id)
        self.headings = {}       # page out -> [(level, number, title, id)]
        self.grammar_page = None
        for entry in self.doc["pages"]:
            name = entry["file"]
            if not re.fullmatch(r"[a-z0-9-]+\.md", name):
                raise BuildError("bad page name %r" % name)
            with open(os.path.join(self.spec, name), encoding="utf-8") as f:
                text = f.read()
            out = slug(name[:-3]) + ".html"
            m = re.match(r"# (?:(?:Annex ([A-E]) \((normative|informative)\) )|([0-9]+) )?(.+)\n", text)
            if not m:
                raise BuildError("%s does not begin with a level-1 heading" % name)
            number = m.group(1) or m.group(3) or ""
            page = {"file": name, "kind": entry["kind"], "out": out, "number": number, "status": m.group(2) or "",
                    "title": m.group(4).strip(), "text": text}
            self.pages.append(page)
            if "{{grammar-all}}" in text:
                self.grammar_page = out
        if self.grammar_page is None:
            raise BuildError("no page contains {{grammar-all}}")
        # First pass: collect anchors, so that references can point forward.
        for page in self.pages:
            self.headings[page["out"]] = []
            if page["number"]:
                self.anchors[page["number"]] = (page["out"], "")
            for line in page["text"].split("\n"):
                m = re.match(r"(##+) (%s) (.+)$" % NUMBER, line)
                if m:
                    self._anchor(page, m.group(2))
                    self.headings[page["out"]].append((len(m.group(1)), m.group(2), m.group(3)))
                m = re.match(r"\*\*(%s)(?:\*\*| |\.(?![0-9]))" % NUMBER, line)
                if m and "." in m.group(1):
                    self._anchor(page, m.group(1))
            if page["out"] == self.grammar_page:
                for kind, item in self.grammar.items:
                    if kind == "comment":
                        m = re.match(r"-+ (A\.[0-9]+) (.+?) -+$", " ".join(item.split()))
                        if m:
                            self._anchor(page, m.group(1))
                            self.headings[page["out"]].append((2, m.group(1), m.group(2)))
                self.headings[page["out"]].sort(key=lambda h: [int(x) if x.isdigit() else 0 for x in h[1].split(".")[1:]])

    def _anchor(self, page, number):
        if number in self.anchors:
            raise BuildError("section %s is defined twice" % number)
        self.anchors[number] = (page["out"], "s" + number)

    # ---- inline text -------------------------------------------------------------------------

    def ref(self, number, where):
        if number not in self.anchors:
            raise BuildError("%s refers to §%s, which does not exist" % (where, number))
        out, anchor = self.anchors[number]
        return '<a class="ref" href="%s%s">§%s</a>' % (out, "#" + anchor if anchor else "", esc(number))

    def inline(self, text, where):
        out = []
        pos = 0
        pattern = re.compile(
            r"(?P<code>`[^`]+`)"
            r"|(?P<link>\[(?P<ltext>[^\]]+)\]\((?P<ltarget>[^)\s]+)\))"
            r"|(?P<bold>\*\*(?P<btext>[^*]+)\*\*)"
            r"|(?P<sup>\^(?:(?P<supn>[0-9]+)|\*(?P<supv>[a-z])\*))"
            r"|(?P<ital>\*(?P<itext>[^*\s][^*]*)\*)"
            r"|(?P<ref>§(?P<rnum>%s))" % NUMBER)
        for m in pattern.finditer(text):
            out.append(esc(text[pos:m.start()]))
            pos = m.end()
            if m.group("code"):
                body = m.group("code")[1:-1]
                if body in self.grammar.productions:
                    out.append('<a class="nt" href="%s#g-%s"><code>%s</code></a>' % (self.grammar_page, esc(body), esc(body)))
                else:
                    out.append("<code>%s</code>" % esc(body))
            elif m.group("link"):
                out.append('<a href="%s">%s</a>' % (esc(self.link_target(m.group("ltarget"), where)), self.inline(m.group("ltext"), where)))
            elif m.group("bold"):
                out.append("<strong>%s</strong>" % self.inline(m.group("btext"), where))
            elif m.group("sup"):
                if m.group("supn"):
                    out.append("<sup>%s</sup>" % esc(m.group("supn")))
                else:
                    out.append("<sup><var>%s</var></sup>" % esc(m.group("supv")))
            elif m.group("ital"):
                body = m.group("itext")
                tag = "var" if re.fullmatch(r"[A-Za-z_]+", body) else "em"
                out.append("<%s>%s</%s>" % (tag, esc(body), tag))
            else:
                out.append(self.ref(m.group("rnum"), where))
        out.append(esc(text[pos:]))
        return "".join(out)

    def link_target(self, target, where):
        m = re.fullmatch(r"([a-z0-9-]+)\.md", target)
        if m:
            for page in self.pages:
                if page["file"] == target:
                    return page["out"]
            raise BuildError("%s links to %s, which is not a page" % (where, target))
        if re.fullmatch(r"https://[A-Za-z0-9.-]+(/[A-Za-z0-9._~/#?=&%+-]*)?", target):
            return target
        raise BuildError("%s has a link the site does not allow: %s" % (where, target))

    # ---- grammar -----------------------------------------------------------------------------

    def production_html(self, p, define):
        """One production, laid out here so that no line is longer than GRAMMAR_WIDTH: lines are
        broken at the bars between alternatives, and within an alternative between tokens, with
        the continuation indented. Nothing depends on the browser wrapping the text."""
        toks, pos, text = [], 0, p.text
        while pos < len(text):
            m = ebnf.TOKEN.match(text, pos)
            if not m:
                raise BuildError("cannot typeset production %s" % p.name)
            s = m.group(0)
            pos = m.end()
            if m.group("ws") or m.group("comment"):
                continue
            if m.group("name"):
                toks.append((s, '<a href="%s#g-%s">%s</a>' % (self.grammar_page, esc(s), esc(s))))
            elif m.group("sq") or m.group("dq") or m.group("byte"):
                toks.append((s, '<span class="t">%s</span>' % esc(s)))
            elif m.group("special"):
                words = s.split()
                for w in words:
                    toks.append((w, '<span class="w">%s</span>' % esc(w)))
            else:
                toks.append((s, esc(s)))
        if len(toks) < 3 or toks[1][0] != "=" or toks[-1][0] != ";":
            raise BuildError("cannot typeset production %s" % p.name)
        ident = ' id="g-%s"' % esc(p.name) if define else ""
        head = '<a class="def"%s href="%s#g-%s">%s</a>' % (ident, self.grammar_page, esc(p.name), esc(p.name))
        # the alternatives at the top level, each a list of tokens
        alts, depth = [[]], 0
        for t in toks[2:-1]:
            if t[0] in "[{(":
                depth += 1
            elif t[0] in "]})":
                depth -= 1
            if t[0] == "|" and depth == 0:
                alts.append([])
            else:
                alts[-1].append(t)
        alts[-1].append(toks[-1])
        if len(p.name) <= GRAMMAR_NAME:
            lines, width = [head + " " * (GRAMMAR_NAME - len(p.name)) + " = "], GRAMMAR_NAME + 3
        else:
            lines, width = [head, " " * GRAMMAR_NAME + " = "], GRAMMAR_NAME + 3
        indent = GRAMMAR_NAME + 1
        for n, alt in enumerate(alts):
            plain = " ".join(t[0] for t in alt)
            if n > 0:
                if width + 3 + len(plain) <= GRAMMAR_WIDTH - 2:
                    lines[-1] += " | "
                    width += 3
                else:
                    lines.append(" " * indent + "| ")
                    width = indent + 2
            first = True
            for t in alt:
                if not first:
                    # two columns are kept free so that the closing ';' never stands alone
                    if width + 1 + len(t[0]) > GRAMMAR_WIDTH - (0 if t[0] == ";" else 2):
                        lines.append(" " * (indent + 4))
                        width = indent + 4
                    else:
                        lines[-1] += " "
                        width += 1
                if width + len(t[0]) > GRAMMAR_WIDTH:
                    raise BuildError("production %s has a token too long to typeset" % p.name)
                lines[-1] += t[1]
                width += len(t[0])
                first = False
        return "\n".join(lines)

    def grammar_block(self, names, where):
        parts = []
        for name in names:
            if name not in self.grammar.productions:
                raise BuildError("%s shows the production %s, which the grammar does not have" % (where, name))
            parts.append(self.production_html(self.grammar.productions[name], False))
        return '<pre class="grammar" tabindex="0" role="region" aria-label="Grammar productions"><code>%s</code></pre>' % "\n".join(parts)

    def grammar_all(self):
        out, run, stable = [], [], True

        def flush():
            if run:
                cls = "grammar" if run[0][1] else "grammar unstable"
                label = "" if run[0][1] else '<p class="badge">Not yet stable</p>'
                out.append('%s<pre class="%s" tabindex="0" role="region" aria-label="Grammar productions"><code>%s</code></pre>' % (label, cls, "\n".join(r[0] for r in run)))
                del run[:]

        first_comment = True
        for kind, item in self.grammar.items:
            if kind == "pragma":
                if item in ("stable", "not-yet-stable"):
                    flush()
                    stable = item == "stable"
                continue
            if kind == "comment":
                if first_comment:
                    first_comment = False
                    continue
                flat = " ".join(item.split())
                m = re.match(r"-+ (A\.[0-9]+) (.+?) -+$", flat)
                flush()
                if m:
                    out.append('<h2 id="s%s"><a class="num" href="#s%s">%s</a> %s</h2>'
                               % (esc(m.group(1)), esc(m.group(1)), esc(m.group(1)), self.inline(m.group(2), "the grammar")))
                else:
                    out.append('<p class="gnote">%s</p>' % self.inline(flat, "the grammar"))
                continue
            if run and run[0][1] != (stable and item.stable):
                flush()
            run.append((self.production_html(item, True), stable and item.stable))
        flush()
        return "\n".join(out)

    # ---- examples ----------------------------------------------------------------------------

    def example(self, name, where):
        if not re.fullmatch(r"(?:reject/|deviations/)?[a-z0-9_]+\.cap", name):
            raise BuildError("%s shows an example with a bad name: %s" % (where, name))
        path = os.path.join(self.spec, "examples", name)
        try:
            with open(path, encoding="utf-8") as f:
                source = f.read()
        except OSError:
            raise BuildError("%s shows the example %s, which does not exist" % (where, name))
        heads = dict(re.findall(r"^// (expect|stops|env|deviation|stage0): (.+)$", source, re.M))
        body = re.sub(r"^// (?:expect|stops|env|deviation|stage0): .+\n", "", source, flags=re.M)
        parts = ['<figure class="example"><figcaption>EXAMPLE <span class="file">%s</span></figcaption>' % esc(name),
                 '<pre class="code" tabindex="0" role="region" aria-label="Example program"><code>%s</code></pre>' % esc(body.rstrip("\n"))]
        if name.startswith("reject/"):
            parts.append('<p class="outcome rejected">Rejected. The diagnostic contains: <code>%s</code></p>' % esc(heads.get("expect", "")))
        elif name.startswith("deviations/"):
            parts.append('<p class="outcome deviation">Accepted by the compiler at the verified commit; see the text.</p>')
        else:
            out_path = path[:-4] + ".out"
            try:
                with open(out_path, encoding="utf-8") as f:
                    output = f.read()
            except OSError:
                raise BuildError("the example %s has no .out file" % name)
            if output:
                parts.append('<p class="outcome">Output:</p><pre class="output" tabindex="0" role="region" aria-label="Program output"><code>%s</code></pre>' % esc(output.rstrip("\n")))
            if "stops" in heads:
                env = " (run with <code>%s</code>)" % esc(heads["env"]) if "env" in heads else ""
                parts.append('<p class="outcome stops">Stops with <code>%s</code>%s.</p>' % (esc(heads["stops"]), env))
        parts.append("</figure>")
        return "\n".join(parts)

    # ---- blocks ------------------------------------------------------------------------------

    def cells(self, line):
        inner = line.strip()[1:-1]
        return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", inner)]

    def body(self, page):
        where = page["file"]
        lines = page["text"].split("\n")
        out = []
        i = 1  # the level-1 heading is typeset by the page template
        n = len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            m = re.fullmatch(r"\{\{grammar: ([a-z0-9 -]+)\}\}", line)
            if m:
                out.append(self.grammar_block(m.group(1).split(), where))
                i += 1
                continue
            if line == "{{grammar-all}}":
                out.append(self.grammar_all())
                i += 1
                continue
            m = re.fullmatch(r"\{\{example: ([^}]+)\}\}", line)
            if m:
                out.append(self.example(m.group(1).strip(), where))
                i += 1
                continue
            if line.startswith("{{"):
                raise BuildError("%s: unknown directive %s" % (where, line))
            m = re.match(r"(#{2,4}) (.+)$", line)
            if m:
                level, text = len(m.group(1)), m.group(2)
                hm = re.match(r"(%s) (.+)$" % NUMBER, text)
                if hm and level == 2 or (hm and "." in hm.group(1)):
                    num = hm.group(1)
                    out.append('<h%d id="s%s"><a class="num" href="#s%s">%s</a> %s</h%d>'
                               % (level, esc(num), esc(num), esc(num), self.inline(hm.group(2), where), level))
                else:
                    cls = ' class="part"' if text in ("Syntax", "Constraints", "Semantics", "Examples") else ""
                    out.append("<h%d%s>%s</h%d>" % (level, cls, self.inline(text, where), level))
                i += 1
                continue
            if line.startswith("#"):
                raise BuildError("%s: unexpected heading %r" % (where, line))
            if line.startswith("```"):
                j = i + 1
                while j < n and not lines[j].startswith("```"):
                    j += 1
                if j >= n:
                    raise BuildError("%s: unclosed code block" % where)
                out.append('<pre class="code" tabindex="0" role="region" aria-label="Code"><code>%s</code></pre>' % esc("\n".join(lines[i + 1:j])))
                i = j + 1
                continue
            if line.startswith("|"):
                j = i
                rows = []
                while j < n and lines[j].startswith("|"):
                    rows.append(self.cells(lines[j]))
                    j += 1
                if len(rows) < 2 or not all(re.fullmatch(r":?-+:?", c) for c in rows[1]):
                    raise BuildError("%s: a table needs a header and a rule" % where)
                head = "".join('<th scope="col">%s</th>' % self.inline(c, where) for c in rows[0])
                body = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % self.inline(c, where) for c in r) for r in rows[2:])
                out.append('<div class="table" tabindex="0" role="region" aria-label="Scrollable reference table"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (head, body))
                i = j
                continue
            m = re.match(r"(- |[0-9]+\. )", line)
            if m:
                ordered = m.group(1) != "- "
                items = []
                while i < n and re.match(r"(- |[0-9]+\. )", lines[i]):
                    width = len(re.match(r"(- |[0-9]+\. )", lines[i]).group(1))
                    item = [lines[i][width:]]
                    i += 1
                    while i < n and lines[i].startswith("  ") and lines[i].strip():
                        item.append(lines[i].strip())
                        i += 1
                    items.append(" ".join(item))
                tag = "ol" if ordered else "ul"
                out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % self.inline(t, where) for t in items), tag))
                continue
            # a paragraph: up to the next blank line or block
            para = []
            while i < n and lines[i].strip() and not re.match(r"(#|```|\||\{\{|- |[0-9]+\. )", lines[i]):
                para.append(lines[i])
                i += 1
            if len(para) >= 2 and para[1].startswith(": ") and re.fullmatch(r"\*\*[^*]+\*\*", para[0]):
                term = para[0][2:-2]
                tm = re.match(r"(%s) (.+)$" % NUMBER, term)
                ident = ' id="s%s"' % esc(tm.group(1)) if tm else ""
                shown = '<span class="num">%s</span> %s' % (esc(tm.group(1)), esc(tm.group(2))) if tm else esc(term)
                out.append("<dl><dt%s>%s</dt><dd>%s</dd></dl>" % (ident, shown, self.inline(" ".join([para[1][2:]] + para[2:]), where)))
                continue
            text = " ".join(para)
            cls, ident = "", ""
            if re.match(r"(NOTE|EXAMPLE)( [0-9]+)? ", text):
                cls = ' class="note"'
                text = re.sub(r"^((?:NOTE|EXAMPLE)(?: [0-9]+)?) ", r"**\1** ", text)
            elif text.startswith("**Open issue.**"):
                cls = ' class="issue"'
            m = re.match(r"\*\*(%s)(?:\*\*| |\.(?![0-9]))" % NUMBER, text)
            if m and "." in m.group(1):
                ident = ' id="s%s"' % esc(m.group(1))
            out.append("<p%s%s>%s</p>" % (cls, ident, self.inline(text, where)))
        return "\n".join(out)

    # ---- pages -------------------------------------------------------------------------------

    def label(self, page):
        if page["kind"] == "annex":
            return "Annex %s" % page["number"]
        if page["number"]:
            return "Clause %s" % page["number"]
        return ""

    def shell(self, title, main, current, prev=None, nxt=None):
        doc = self.doc
        nav = [("index.html", "Home"), ("contents.html", "Contents"), (self.grammar_page, "Grammar"),
               (self.anchors["B"][0], "Stops"), ("assurance.html", "Assurance")]
        links = "".join('<li><a href="%s"%s>%s</a></li>' % (h, ' aria-current="page"' if h == current else "", esc(t)) for h, t in nav)
        pager = ""
        if prev or nxt:
            a = '<a rel="prev" href="%s"><span>Previous</span> %s</a>' % (prev["out"], esc(self.page_name(prev))) if prev else "<span></span>"
            b = '<a rel="next" href="%s"><span>Next</span> %s</a>' % (nxt["out"], esc(self.page_name(nxt))) if nxt else "<span></span>"
            pager = '<nav class="pager" aria-label="Previous and next page">%s%s</nav>' % (a, b)
        main_class = "wrap"
        if current == "index.html":
            main_class += " landing"
        elif current == "assurance.html":
            main_class += " assurance-main"
        elif '<nav class="local"' in main:
            main_class += " reader-with-nav"
        return ("<!DOCTYPE html>\n"
                '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                '<meta http-equiv="Content-Security-Policy" content="%s">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<meta name="referrer" content="no-referrer">\n'
                "<title>%s</title>\n"
                '<link rel="stylesheet" href="style.css">\n'
                "</head>\n<body>\n"
                '<a class="skip" href="#main">Skip to the text</a>\n'
                '<header class="masthead"><div class="wrap">'
                '<a class="brand" href="index.html"><span class="mark" aria-hidden="true"></span>'
                '<span class="name">Capstan</span> <span class="what">Language Specification</span></a>'
                '<p class="draft"><strong>Working draft</strong> not a standard</p>'
                '<nav aria-label="Document"><ul>%s</ul></nav></div></header>\n'
                '<main id="main" class="%s">\n%s\n%s</main>\n'
                '<footer class="colophon"><div class="wrap"><p>%s: %s. Working draft of %s, verified against commit <code>%s</code>.</p>'
                "<p>This document is not a standard and makes no claim to be one.</p></div>"
                '<nav class="wrap" aria-label="Additional reference"><a href="not-yet-stable.html">Not yet stable</a>'
                '<a href="annex-e-deviations.html">Known deviations</a><a href="assurance.html">Assurance register</a>'
                '<a href="img/capstan-ecosystem-blueprint.png">Original brand board</a></nav></footer>\n'
                "</body>\n</html>\n"
                % (esc(CSP), esc(title + " - " + doc["title"]) if title != doc["title"] else esc(title), links, main_class, main, pager,
                   esc(doc["title"]), esc(doc["subtitle"].lower()), esc(doc["date"]), esc(doc["verified_commit"])))

    def page_name(self, page):
        lab = self.label(page)
        return (lab + " " if lab else "") + re.sub(r"`", "", page["title"])

    def render_page(self, idx):
        page = self.pages[idx]
        lab = self.label(page)
        status = ' <span class="status">(%s)</span>' % esc(page["status"]) if page["status"] else ""
        heads = [h for h in self.headings[page["out"]] if h[0] == 2]
        toc = ""
        if len(heads) > 1:
            toc = '<nav class="local" aria-label="On this page"><ol>%s</ol></nav>' % "".join(
                '<li><a href="#s%s"><span class="num">%s</span> %s</a></li>' % (esc(n), esc(n), self.inline(t, page["file"])) for _, n, t in heads)
        kicker = '<p class="kicker">%s%s</p>' % (esc(lab), status) if lab else ""
        main = '<article class="%s">%s<h1>%s</h1>\n%s\n%s</article>' % (
            page["kind"], kicker, self.inline(page["title"], page["file"]), toc, self.body(page))
        prev = self.pages[idx - 1] if idx > 0 else None
        nxt = self.pages[idx + 1] if idx + 1 < len(self.pages) else None
        return self.shell(self.page_name(page), main, page["out"], prev, nxt)

    def render_contents(self):
        rows = []
        for page in self.pages:
            lab = self.label(page)
            subs = "".join('<li><a href="%s#s%s"><span class="num">%s</span> %s</a></li>' % (page["out"], esc(n), esc(n), self.inline(t, "contents"))
                           for level, n, t in self.headings[page["out"]] if level == 2)
            status = ' <span class="status">(%s)</span>' % esc(page["status"]) if page["status"] else ""
            rows.append('<li class="%s"><a class="top" href="%s"><span class="num">%s</span> %s</a>%s%s</li>'
                        % (page["kind"], page["out"], esc(lab), self.inline(page["title"], "contents"), status,
                           "<ol>%s</ol>" % subs if subs else ""))
        main = '<article class="contents"><h1>Contents</h1><ol class="toc">%s</ol></article>' % "".join(rows)
        return self.shell("Contents", main, "contents.html")

    def render_home(self):
        doc = self.doc
        with open(os.path.join(self.spec, "index.md"), encoding="utf-8") as f:
            text = f.read()
        page = {"file": "index.md", "text": text}
        meta = ('<dl class="meta"><div><dt>Document</dt><dd>The specification of the Capstan programming language</dd></div>'
                '<div><dt>Status</dt><dd>%s; not a standard</dd></div><div><dt>Date</dt><dd>%s</dd></div>'
                '<div><dt>Verified against</dt><dd>commit <code>%s</code></dd></div></dl>'
                % (esc(doc["subtitle"]), esc(doc["date"]), esc(doc["verified_commit"])))
        items = []
        for p in self.pages:
            lab = self.label(p)
            status = ' <span class="status">(%s)</span>' % esc(p["status"]) if p["status"] else ""
            items.append('<li><a href="%s"><span class="num">%s</span> %s</a>%s</li>'
                         % (p["out"], esc(lab), self.inline(p["title"], "the home page"), status))
        inside = '<section class="inside"><h2>What is in this document</h2><ol>%s</ol></section>' % "".join(items)
        main = design.home(esc(doc["title"]), meta, self.body(page), inside)
        return self.shell(doc["title"], main, "index.html")

    def build(self, out):
        files = {"index.html": self.render_home(), "contents.html": self.render_contents(),
                 "assurance.html": self.shell("Assurance register", design.assurance(self.doc), "assurance.html")}
        for i, page in enumerate(self.pages):
            if page["out"] in files:
                raise BuildError("two pages would be written to %s" % page["out"])
            files[page["out"]] = self.render_page(i)
        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(os.path.join(out, "img"))
        for name in sorted(files):
            with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(files[name])
        shutil.copyfile(os.path.join(HERE, "style.css"), os.path.join(out, "style.css"))
        for src, dst in ARTWORK:
            shutil.copyfile(os.path.join(self.root, src), os.path.join(out, dst))
        artwork.write_crops(os.path.join(out, ARTWORK[0][1]), os.path.join(out, "img"))
        # GitHub Pages: serve the files as they are, without running Jekyll over them.
        with open(os.path.join(out, ".nojekyll"), "w", encoding="utf-8") as f:
            f.write("")
        return sorted(files)


def main(argv):
    out = os.path.join(ROOT, "_site")
    if len(argv) == 2 and argv[0] == "--out":
        out = os.path.abspath(argv[1])
    elif argv:
        print(__doc__.strip().split("\n")[2].strip(), file=sys.stderr)
        return 2
    try:
        names = Site(ROOT).build(out)
    except (BuildError, ebnf.GrammarError) as e:
        print("site: %s" % e, file=sys.stderr)
        return 1
    print("site: %d pages written to %s" % (len(names), out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
