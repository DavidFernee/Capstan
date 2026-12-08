# Typed HTML: invalid HTML cannot be written in Capstan

> Status: design for #911, step 2 (the typed `Html` tree and compile-time literal parsing, core
> vocabulary). Decided by David on 7 December 2026 (H1 to H7 on #911). This document fixes the
> details; the implementation follows in stacked pull requests (section 9). Until it lands, #910's
> context scan is the interim CWE-79 rule.

## 1. What changes

Today `Html` is a string with a promise: it was escaped, or joined from literals, and #910's scan
checks the context of every join. Under this design, an `Html` value is a **conforming fragment of
a known content category**, and the compiler proves that when it type-checks the program:

- markup is written in **HTML literals**, which the compiler parses at compile time and refuses
  unless they are valid HTML (H2);
- every value a literal takes from the program goes into a **hole**, and a hole is typed by where
  it stands: a text hole is always a text node, escaped by the serialiser (H3); an attribute hole
  takes only values that are safe for that attribute; a child hole takes only fragments the parent
  element allows (H1);
- fragments are joined only where the HTML content model allows the result;
- the only way to put `Html` on disk or on the wire is as a **whole document**.

Nothing about contexts is left to scan: text cannot become markup, because the program never
writes markup as text.

## 2. Types

`Html` takes a content category: `Html<C>`. The categories of the core vocabulary are:

| Category | Holds | Example literal |
|---|---|---|
| `Document` | a whole document: doctype, `html`, `head`, `body` | `html"<!DOCTYPE html><html lang=\"en\">…</html>"` |
| `Flow` | flow content (HTML §3.2.5.2.2) | `html"<p>Hello</p><ul>…</ul>"` |
| `Phrasing` | phrasing content (§3.2.5.2.5) | `html"<em>{name}</em>"` |
| `ListItem` | `li` elements | `html"<li>{item}</li>"` |
| `Row` | `tr` elements | `html"<tr><td>{n}</td></tr>"` |
| `Cell` | `td` and `th` elements | `html"<td>{n}</td>"` |
| `Option` | `option` elements | `html"<option value=\"{v}\">{label}</option>"` |
| `Head` | metadata content allowed in `head` | `html"<meta charset=\"utf-8\"><title>{t}</title>"` |

`Phrasing` is a subtype of `Flow`: a phrasing fragment may stand wherever flow content may. No
other category converts to another. Further categories (`DescriptionItem` for `dt`/`dd`,
`Section` for table sections, `FigureCaption` and so on) are added with the elements that need
them (H5).

Bare `Html` is no longer a type. A program that names it gets an error that says which category to
use; `escape_html()` and string joins into `Html` are retired in the last stage (section 9), when
nothing in the repository uses them.

At run time an `Html<C>` value is its serialisation, a string, as `Html` is today. The category is
a compile-time property only.

## 3. HTML literals

An HTML literal is written `html"…"`. It is a new literal form, so that the compiler knows to parse
it and so that a plain string can never be mistaken for markup.

- **No C escapes.** Inside `html"…"`, a backslash is an ordinary character, except that `\"`
  writes a double quote and `\\` a backslash. Markup uses character references (`&amp;`), not
  C escapes, so there is one escaping scheme and the literal means what it shows. (This also
  removes the class of #910 bypasses where a C escape changed the decoded markup.)
- **Holes** are `{expression}`, as in interpolated strings; `{{` and `}}` write braces.
- The literal's category is inferred from its content (`html"<li>a</li>"` is `ListItem`); a
  declared type may widen it (`Html<Flow> x = html"<em>a</em>";`).

### 3.1 The strict subset

A literal must be in a **strict subset** of HTML in which the parsing algorithm never has to
repair anything. Then what the literal shows is exactly the tree a browser builds, and the
serialiser's round-trip proof (H4, section 7) applies to it.

1. Element and attribute names are lowercase ASCII, from the vocabulary (section 5).
2. Every non-void element has an explicit end tag; void elements (`br`, `img`, `input`, `meta`,
   `hr`, `wbr`, `col`, `link`, `source`) have none, and no self-closing `/>` is written.
3. Attribute values are always double-quoted. No attribute appears twice on one element.
4. Text may contain character references only from a fixed set (`&amp; &lt; &gt; &quot; &#39;
   &nbsp;` and numeric references to non-control code points). A bare `&` or `<` in text is
   refused (`>` is harmless and allowed); so is any control character other than tab.
5. No comments, no CDATA, no processing instructions, no markup declarations other than the
   doctype at the start of a `Document`.
6. Every element appears where its parent's content model allows it (section 5), so no end tag is
   implied, no element is foster-parented out of a table, and no insertion-mode switch is needed.
7. `script`, `style`, `template`, `iframe`, `object`, `embed`, `noscript`, `svg`, `math`, `base`
   and event-handler attributes (`on…`) are not in the core vocabulary. They are refused, with a
   message saying so. Script and style belong in separate files (and a Content Security Policy
   that forbids inline script is then free to set).

8. Some things are written only in a `Document` literal, never in a fragment: `id` attributes
   (so the compiler can check them unique), `<title>` and `<meta charset>` (so a document has
   exactly one of each), and `header`, `footer` and `main` (so no fragment can carry one into a
   place the content model forbids).

A literal that breaks a rule is a compile-time error naming the rule and the position in the
literal.

## 4. Holes

A hole's type depends on where it stands. The compiler knows this because it parses the literal
before it checks the holes.

| Position | Accepts | Serialised as |
|---|---|---|
| Child of an element whose content model allows text | `string`, `Tainted`, `int`, `bool` | a text node, escaped (`& < >` and, for safety in any context, `" '`) |
| Child of an element | `Html<C>` where the element's content model allows `C`; or `List<Html<C>>` | the fragment, unchanged |
| Value of an ordinary attribute (`title`, `alt`, `class`, `lang`, `content` …) | `string`, `Tainted`, `int` | the value, attribute-escaped, inside the literal's double quotes |
| Value of an integer attribute (`width`, `height`, `start`, `tabindex`) | one `int` hole as the whole value | its digits |
| Value of a URL attribute (`href`, `src`, `action`, `formaction`, `cite`, `poster`) | `Url` only (section 4.1) | the URL's serialisation, attribute-escaped |
| Value of an enumerated attribute (`type`, `method`, `dir`, `target` …) | an `enum` the standard defines for it, or a literal | its keyword |
| A boolean attribute written `disabled={b}` | `bool` | the attribute present or absent |
| Anywhere else: an attribute name, a tag name, inside `style` or an `on…` attribute, before the doctype | nothing | refused |

Inside `<a>`, a child hole takes text only: a phrasing fragment could carry another `<a>`, which
may not nest. `id` and `datetime` take no hole at all (`datetime` waits for a date type).

Holes take no `Html<C>` in attribute values and no `string` in tag or attribute names, so there is
no place where escaping has to be chosen for a context: each position has one serialisation.

### 4.1 URLs

`Url` is a new type. Its values come from `url(s)`, which parses `s` with the WHATWG URL parser
and returns `Optional<Url>`: empty unless the scheme is `http`, `https` or `mailto`, or the URL is
relative (no scheme). `javascript:`, `data:`, `vbscript:` and every other scheme are refused at
that point, before any `Url` exists. A `Url` written as a literal (`href="/about"`) is checked at
compile time with the same rules.

## 5. Vocabulary and content models

The compiler holds one table of element definitions. Each entry gives the element's name, the
categories it belongs to, its content model (which categories or elements it accepts as children,
and whether text), its permitted attributes (beyond the global ones), the attributes it requires
and the value grammar of each attribute. The same table is shared with the native conformance
checker (H6), so the two cannot disagree.

Core vocabulary (H5):

- **Document structure:** `html` (requires `lang`), `head`, `body`, `title`, `meta` (`charset`
  or `name`+`content`), `link` (`rel` from a fixed set, `href` a `Url`), `header`, `footer`,
  `main`, `nav`, `section`, `article`, `aside`, `h1`–`h6`, `p`, `div`, `span`, `hr`, `br`.
- **Text:** `em`, `strong`, `small`, `code`, `pre`, `blockquote`, `q`, `abbr`, `time`
  (requires `datetime`, checked as a valid date or date and time), `mark`, `sub`, `sup`, `b`, `i`,
  `u`, `s`, `wbr`.
- **Lists:** `ul`, `ol`, `li`, `dl`, `dt`, `dd`.
- **Links and images:** `a` (`href` a `Url`; no interactive content inside), `img` (requires `src`
  and `alt`; `width`/`height` integers). `figure` and `figcaption` follow with their ordering rule.
- **Tables:** `table`, `caption`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td` (`colspan`,
  `rowspan` positive integers).
- **Forms:** `form` (`action` a `Url`, `method` `get` or `post`), `label`, `input` (`type` from
  the standard's list; `name`, `value`, `required`, `disabled`, `checked`), `button` (`type`),
  `select`, `option`, `textarea`, `fieldset`, `legend`.

The content-model rules come from the HTML standard's "Content model" line for each element,
including its exceptions (no `a` inside `a`, no `form` inside `form`, `p` takes phrasing content
only, a `table` takes `caption`, then sections or rows, in order).

## 6. Composition

- `a + b` joins two fragments of the same category, giving that category (`Phrasing + Phrasing`
  is `Phrasing`; `Phrasing + Flow` is `Flow`; `ListItem + Flow` is refused).
- `+=` on an `Html<C>` variable is `a = a + b` with the same rule.
- `html_join(List<Html<C>>)` gives `Html<C>`; a `List<Html<C>>` may also stand in a child hole.
- An empty fragment `html""` has every category except `Document`.
- A function may take and return `Html<C>`; the category is part of its type.

Because each fragment is valid in its category and the content model is checked at every hole and
every join, any `Html<Document>` built this way is a conforming document.

## 7. One serialiser, proved (H4)

Holes are filled at run time by a small set of serialisation functions in the standard library
(text, attribute value, `Url`, boolean attribute, enumerated keyword); literal markup is emitted
already serialised by the compiler. The proof obligations, in HOL4 alongside the existing
cryptography proofs, are:

1. **Escaping:** the text and attribute serialisers' output contains none of the characters that
   could end the context (`<`, `&` not starting a reference, the closing quote).
2. **Round trip:** for every tree in the strict subset, tokenizing its serialisation with a formal
   model of the WHATWG tokenizer, restricted to the states the subset reaches, gives back the tree.
3. **Conformance:** every tree the typing rules admit satisfies the content models of section 5,
   stated as a formal grammar of the supported subset.

The HOL model of the tokenizer is tested against html5lib-tests, so the proof is about the
tokenizer browsers implement, not a convenient simplification of it.

## 8. Sinks

- `write_html_file(path, doc)` takes `Html<Document>` only.
- A route that serves HTML returns `Html<Document>`; the web server sets
  `Content-Type: text/html; charset=utf-8`, which matches the `meta charset` the `Document`
  literal must contain.
- `print`, `write_file` and the other sinks refuse every `Html<C>`, as they refuse `Html` today.

## 9. Stages

Each stage is its own pull request, stacked, with reject and accept tests and atlas updates.

1. **Literals and categories** (#913). The `html"…"` lexer form; `Html<C>` in the parser and type
   checker; the strict-subset parser and the element table for document structure, text, lists,
   links and images; holes for text, ordinary attributes and children; `write_html_file` on
   `Document`. Its differential oracle runs every accepted literal and checks the page with
   html5lib in strict mode and, where available, with `vnu.jar`.
2. **`Url`** and URL attributes; `url()` in the standard library, with WHATWG URL parser tests.
3. **Tables and forms**, with enumerated attributes and boolean attributes.
4. **Retire the string path:** bare `Html`, `escape_html()` and string joins into `Html` are
   removed, along with #910's scan; every test and example moves to literals. The CWE-79 atlas
   entry then names the type system as the enforcement point.
5. **The native parser and conformance checker** (H6), sharing the element table, tested against
   html5lib-tests and against `vnu.jar` as a differential oracle.
6. **The HOL proofs** of section 7.
7. **The Mainmast warning** (H7).

## 10. What this removes, and what it doesn't

Removed by the language: CWE-79 in all its forms that come from markup composition (reflected,
stored, DOM-free), CWE-80, CWE-83, CWE-87 and CWE-116 for HTML output, and non-conforming HTML
generally. Not removed by this design: script the page loads from elsewhere (a separate,
reviewed file, governed by the Content Security Policy the web server sends) and the content of
`Url`s that are well-formed but point somewhere harmful (an `https` phishing link is still a link).
