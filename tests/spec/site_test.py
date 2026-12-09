#!/usr/bin/env python3
"""The specification's site (tools/site/build.py) builds, links to itself and loads nothing else.

Builds the site twice from the repository into temporary directories and checks that:
  - the two builds are byte for byte the same (the build is reproducible);
  - every page parses, has the Content-Security-Policy the site promises, one <h1>, a language,
    no script, no inline style and no event-handler attribute, and no id is used twice;
  - every link within the site names a file that was written and, if it has a fragment, an id
    on that page; every clause and every grammar production has its anchor;
  - nothing that loads a resource (img, link, script, iframe, source, ...) names another host,
    and the style sheet imports nothing and has no url();
  - every pair of text and background colours of the style sheet, in the light and the dark
    variant, has a contrast ratio of at least 4.5 (7 for running text);
  - the Markdown reader escapes what it is given: text with markup in it comes out as text.

Usage: site_test.py
"""
import filecmp
import os
import re
import sys
import tempfile
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "site"))
import build  # noqa: E402

LOADS = {"img": ["src", "srcset"], "script": ["src"], "link": ["href"], "iframe": ["src"], "source": ["src", "srcset"],
         "video": ["src", "poster"], "audio": ["src"], "embed": ["src"], "object": ["data"], "track": ["src"],
         "input": ["src"], "use": ["href"], "image": ["href"]}
FORBIDDEN = {"script", "style", "iframe", "object", "embed", "form", "base"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.loads, self.errors = [], [], [], []
        self.h1, self.csp, self.lang = 0, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in FORBIDDEN:
            self.errors.append("has a <%s> element" % tag)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "h1":
            self.h1 += 1
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "content-security-policy":
            self.csp = a.get("content")
        if "id" in a:
            self.ids.append(a["id"])
        for name, value in attrs:
            if name.startswith("on") or name == "style":
                self.errors.append("has the attribute %s" % name)
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag == "pre" or (tag == "div" and a.get("class") == "table"):
            if a.get("tabindex") != "0":
                self.errors.append("has a scrolling block without keyboard access")
            if a.get("role") != "region" or not a.get("aria-label"):
                self.errors.append("has a focusable scrolling block without an accessible name")
        if tag == "img" and not a.get("alt"):
            self.errors.append("has an image without a text alternative")
        for name in LOADS.get(tag, []):
            if a.get(name):
                self.loads.append((tag, a[name]))


def html_text(fragment):
    import html
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def luminance(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_colours(css, errors):
    light = dict(re.findall(r"--([a-z-]+): (#[0-9a-f]{6});", css.split("@media (prefers-color-scheme: dark)")[0]))
    dark = dict(light)
    dark.update(re.findall(r"--([a-z-]+): (#[0-9a-f]{6});", css.split("@media (prefers-color-scheme: dark)")[1].split("}\n}")[0]))
    worst = 99.0
    for name, palette in (("light", light), ("dark", dark)):
        pairs = [("text", "bg", 7), ("text", "surface", 7), ("muted", "bg", 4.5), ("muted", "surface", 4.5),
                 ("link", "bg", 4.5), ("link", "surface", 4.5), ("accent", "bg", 4.5), ("accent", "surface", 4.5),
                 ("note", "bg", 4.5), ("note", "surface", 4.5), ("unstable", "bg", 4.5), ("stop", "bg", 4.5),
                 ("stop", "surface", 4.5), ("bg", "link", 4.5),
                 ("mast-text", "mast-bg", 7), ("mast-accent", "mast-bg", 4.5)]
        for fg, bg, need in pairs:
            if fg not in palette or bg not in palette:
                errors.append("style.css does not define --%s or --%s" % (fg, bg))
                continue
            ratio = contrast(palette[fg], palette[bg])
            worst = min(worst, ratio)
            if ratio < need:
                errors.append("%s variant: --%s on --%s has contrast %.2f, below %.1f" % (name, fg, bg, ratio, need))
    for extra in ("#a9b8cc",):   # the masthead's secondary text, on the masthead
        if contrast(extra, light["mast-bg"]) < 4.5:
            errors.append("masthead text %s has too little contrast" % extra)
    return worst


def check_escaping(errors):
    site = build.Site(ROOT)
    hostile = 'a <script>alert(1)</script> & "q" [x](javascript:alert(1))'
    try:
        out = site.inline(hostile, "test")
        errors.append("a javascript: link was accepted: %s" % out)
    except build.BuildError:
        pass
    out = site.inline('<img src=x onerror=1> `<b>` **<i>** *<u>* & "', "test")
    if "<img" in out or "<b>" in out or "<i>" in out or "<u>" in out or '"' in out.replace('class="', "").replace('">', ""):
        errors.append("markup in running text is not escaped: %s" % out)
    page = {"file": "t.md", "text": "# T\n\n```\n</code></pre><script>x</script>\n```\n\n| a |\n|---|\n| <td onclick=x> |\n\n- <li>\n"}
    body = site.body(page)
    if "<script" in body or "<td onclick" in body or "<li>&lt;li&gt;</li>" not in body:
        errors.append("markup in a block is not escaped: %s" % body)
    for bad in ("{{example: ../../README.md}}", "{{unknown}}", "<div>raw</div>\n\n# again"):
        try:
            site.body({"file": "t.md", "text": "# T\n\n" + bad + "\n"})
            if bad.startswith("{{"):
                errors.append("the directive %s was accepted" % bad)
        except build.BuildError:
            pass
    if "<div>" in site.body({"file": "t.md", "text": "# T\n\n<div>raw</div>\n"}):
        errors.append("raw HTML passes through")


def main():
    errors = []
    with tempfile.TemporaryDirectory() as tmp:
        one, two = os.path.join(tmp, "one"), os.path.join(tmp, "two")
        site = build.Site(ROOT)
        names = site.build(one)
        build.Site(ROOT).build(two)
        written = sorted(os.path.relpath(os.path.join(d, f), one) for d, _, fs in os.walk(one) for f in fs)
        again = sorted(os.path.relpath(os.path.join(d, f), two) for d, _, fs in os.walk(two) for f in fs)
        if written != again:
            errors.append("two builds write different files")
        else:
            _, mismatch, wrong = filecmp.cmpfiles(one, two, written, shallow=False)
            for name in mismatch + wrong:
                errors.append("%s differs between two builds" % name)
        pages = {}
        for name in names:
            p = Page()
            with open(os.path.join(one, name), encoding="utf-8") as f:
                text = f.read()
            p.feed(text)
            p.close()
            pages[name] = p
            for e in p.errors:
                errors.append("%s %s" % (name, e))
            if p.csp != build.CSP:
                errors.append("%s does not carry the Content-Security-Policy" % name)
            if p.h1 != 1 or p.lang != "en":
                errors.append("%s needs exactly one <h1> and lang=en" % name)
            for ident in sorted(set(i for i in p.ids if p.ids.count(i) > 1)):
                errors.append("%s uses the id %s more than once" % (name, ident))
            if "\t" in text.split("<pre")[0]:
                errors.append("%s has a tab outside preformatted text" % name)
        links = 0
        for name, p in pages.items():
            for tag, target in p.loads:
                if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//", target):
                    errors.append("%s loads %s from outside the site" % (name, target))
                elif not os.path.isfile(os.path.join(one, target.split("#")[0].split("?")[0])):
                    errors.append("%s loads %s, which was not written" % (name, target))
            for href in p.links:
                if href.startswith("https://"):
                    continue
                if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//", href):
                    errors.append("%s links to %s" % (name, href))
                    continue
                links += 1
                target, _, frag = href.partition("#")
                target = target or name
                if target == "img/capstan-ecosystem-blueprint.png" and not frag:
                    if not os.path.isfile(os.path.join(one, target)):
                        errors.append("original brand board was not written")
                    continue
                if target not in pages:
                    errors.append("%s links to %s, which is not a page" % (name, href))
                elif frag and frag not in pages[target].ids:
                    errors.append("%s links to %s, which has no such anchor" % (name, href))
        for number, (out, anchor) in site.anchors.items():
            if anchor and anchor not in pages[out].ids:
                errors.append("section %s has no anchor on %s" % (number, out))
        for prod in site.grammar.productions:
            if "g-" + prod not in pages[site.grammar_page].ids:
                errors.append("production %s has no anchor" % prod)
        # The grammar is laid out by the builder; no line of it may be longer than the measure.
        longest = 0
        for name in names:
            with open(os.path.join(one, name), encoding="utf-8") as f:
                text = f.read()
            if "Working draft" not in text.split("</header>")[0]:
                errors.append("%s does not say in its header that it is a working draft" % name)
            for block in re.findall(r'<pre class="grammar[^"]*" tabindex="0"[^>]*><code>(.*?)</code></pre>', text, re.S):
                for line in html_text(block).split("\n"):
                    longest = max(longest, len(line))
                    if len(line) > build.GRAMMAR_WIDTH:
                        errors.append("%s: a grammar line is %d characters long (limit %d): %s" % (name, len(line), build.GRAMMAR_WIDTH, line[:60]))
        if longest < 40:
            errors.append("no grammar blocks were found to measure")
        home = open(os.path.join(one, "index.html"), encoding="utf-8").read()
        for page in site.pages:
            if 'href="%s"' % page["out"] not in home:
                errors.append("the home page does not list %s" % page["out"])
        with open(os.path.join(one, "style.css"), encoding="utf-8") as f:
            css = f.read()
        if re.search(r"url\(|@import|@font-face|expression\(", css):
            errors.append("style.css refers to another resource")
        worst = check_colours(css, errors)
        # Additional fixed colour pairs used in the dark chart spread and its controls.
        for fg, bg in (("#f5eedf", "#000b1d"), ("#e5bd76", "#000b1d"),
                       ("#b8c9dc", "#000b1d"), ("#60ddf7", "#000b1d"),
                       ("#000b1d", "#e5bd76"), ("#b8c9dc", "#031126"),
                       ("#e5bd76", "#031126"), ("#60ddf7", "#031126")):
            ratio = contrast(fg, bg)
            worst = min(worst, ratio)
            if ratio < 4.5:
                errors.append("chart spread contrast %.2f for %s on %s" % (ratio, fg, bg))
        if "assurance.html" not in pages:
            errors.append("missing informative assurance register")
        else:
            register = open(os.path.join(one, "assurance.html"), encoding="utf-8").read()
            if site.doc["verified_commit"] in ("042a197b", "042a197b70db0753b94041049351f499f6bd4944"):
                if "042a197b70db0753b94041049351f499f6bd4944" not in register or "implementation open" not in register:
                    errors.append("assurance snapshot lacks its pin or implementation limitation")
            elif "Evidence refresh required" not in register:
                errors.append("assurance snapshot must not claim an unreviewed edition")
        check_escaping(errors)
        total = sum(os.path.getsize(os.path.join(one, w)) for w in written)
    for e in errors[:60]:
        print("  " + e)
    if errors:
        return 1
    print("spec site: %d pages, %d internal links and %d anchors resolve; no outside resource; reproducible "
          "(%d files, %d bytes); longest grammar line %d; lowest text contrast %.1f"
          % (len(names), links, len(site.anchors) + len(site.grammar.productions), len(written), total, longest, worst))
    return 0


if __name__ == "__main__":
    sys.exit(main())
