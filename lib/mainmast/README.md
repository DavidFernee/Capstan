# Mainmast: a web page engine in Capstan

The reading and drawing half of Schooner's browser, from
[`MAINMAST-BROWSER-RFC.md`](../../docs/architecture/MAINMAST-BROWSER-RFC.md). It turns the bytes of
an untrusted page into a picture. It has no third-party engine in it and no network: whoever calls
it hands it bytes. To see it at work, build the pilot (`examples/shroud/schooner/pilot/build.sh`)
and open Mainmast.

## What it can show

- Pages of words: articles, reference pages, documentation, notices. HTML is read by the standard's
  own rules, broken pages included.
- Their looks: CSS selectors, the cascade, custom properties, `calc`, media queries, blocks, floats,
  tables, flex, grid, columns, absolute and relative placing, borders, rounded corners.
- Links, and parts of a page (`#part`). `<details>` is shown as the page left it.
- PNG, JPEG and GIF pictures from the page's own site (a GIF's first frame only), opened by Halyard
  (`lib/halyard`). At most 100 on a page, 8,192 dots on a side, 6 million dots each and 24 million in all.
- Latin, Greek and Cyrillic letters, in our own cut of three open typefaces (`fonts/`).

## What it cannot show yet

| Missing | What a page does without it |
|---|---|
| A network, outside Schooner | Nothing can be fetched. The pilot opens pages kept inside it, and files the person picks. For Schooner see below |
| Other sites' pictures, WebP, AVIF, SVG, `srcset`, `<picture>`, background pictures | A grey box with the picture's description, or nothing for a background. The same box stands for one that is damaged or too big. Many sites keep their pictures on another site's address, so many will show boxes |
| Forms | Boxes and buttons are drawn; none can be filled in |
| Chinese, Japanese, Korean, Arabic, Hebrew, Indian scripts | Empty boxes. No right-to-left order |
| Separate accents (U+0300 to U+036F) | Left out; ready-made letters such as é are drawn |
| `::before` and `::after`, shadows, gradients, transforms, `z-index`, hover, sticky | Ignored |
| Boxes that scroll by themselves | Shown whole |
| Encodings other than UTF-8 | Wrong letters outside plain ASCII |

Sites that are programs rather than pages (mail, maps, documents, most video) show little or nothing.

## On Schooner

Each of the browser's two windows is a program of its own there, with no network of its own. It asks Schooner's network program for one
thing of one site at a time (`kernel/helm/pages.cap`), and there are two judges of every address:

- The window. A site that says "go there instead" isn't obeyed: the new address is read like any other, and has to be one the window
  may open. An answer is used only as what the site says it is, so a file isn't taken for a page.
- The start plan, which the window can't change. The ordinary window's part is made from the same trusted list
  (`kernel/helm/trusted_sites.cap`); the untrusted window has no sites until a person approves one, and is wiped before the next.

What a page needs for its looks comes from its own site or not at all. Only GET is sent, with nothing about who asks.

Still missing: the windows have no place on Schooner's screen, so this is a test that prints what a page came to, not a browser to use.
The sites `gov` and `int` can't be written in a start plan yet, so they don't open (170 of the 172 entries do). Everything a page brings
along is a connection of its own. A page of more than 1 MiB isn't opened, and one that needs more memory than its window has
ends the window, and nothing else. No real site has been opened this way.

## What it has no way to do

There is nothing to switch off, because there is nothing there: no way to run a script or an event
handler, no cookie or storage, no page inside a page, no fetching at all. `page.cap` only counts what
a page asked for, so that the person can be told. Another site's style sheet or picture is never asked
for; the caller may supply the page's own site's.

A picture's dots stay `Bytes` from Halyard to the screen (`pictures.cap`). The language turns none of
them into a size, a position, an address or text, and all that is learned besides is how wide and
high the picture is. That rests on Halyard's proof and the language's rule, not on a proof of this file.

An address (`address.cap`) is https on the usual port with a plain host, or it is refused with a
reason. A name before an `@`, a bare number, another alphabet, an odd port and every other scheme
cannot be written as an `Address` that opens. Refusing every other alphabet is a blunt rule: it
also shuts out honest sites with names in them.

## Trusted sites

`trusted.cap` is the list of sites that a browser's ordinary window may open. It is part of the program: nothing a page says can add to it. Each of its nine
groups gives the rule a site must meet. Whether an address is on it is asked of the host that
`address.cap` read, from its end and on a dot, so `gov.au.evil.example` and `evilgov.au` are not in
`gov.au`.

- The caller must ask each time a page is shown, not only when it is opened. The pilot does (`web_sees`
  in `web_rules.cap`), and has no switch: another site needs an administrator and opens in a window apart.
- That changes nothing else: an address is still https or nothing.
- Being on the list says whose site it is, not that it is safe. Names under a government's have been
  taken over by strangers, and schools let students publish.
- Never add a place that carries strangers' pages under its own name (`github.io`, `sites.google.com`).
- Who owns each address was checked on 27 December 2026 against DuckDuckGo's Tracker Radar data, or
  the site's own pages. Some that meet a rule are left out because theirs couldn't be.

Every size, count and depth that a page chooses has a limit, in `html.cap`, `style.cap`, `flow.cap`
and `page.cap`. A page over one is cut short and says so. That
includes how many times over it may paint what is in sight.

## Files

`names` and `entities` (made by `tools/mainmast/entities.py`), `html` (letters to tags), `tree` and
`foreign` (tags to a tree), `css`, `values` and `style` (which rule wins), `ours` (the browser's own
rules), `flow` (where everything goes), `page` (the whole of it, and drawing), `address`, `trusted`,
`pictures`. It needs Halyard's `picture`, `inflate`, `png_read`, `jpeg_read`, `gif_read` and `still`.

## Tests, and what they show

None is in the repository's test suite yet. `html5lib`, `hostile` and `trusted` need files from elsewhere.

| Test | Result, 27 December 2026 |
|---|---|
| `tests/mainmast/html5lib.py` | 1,686 of 1,686 trees as the standard has them; 6 tests older than today's standard are left out in the script, and those that need scripts are not run |
| `tests/mainmast/hostile.py` | 63 pages made to hurt, 21 more with pictures made to, and 100 damaged pictures: none stopped it, slowest 2.8 seconds. 600 damaged real pages held before pictures were added, and have not been run since |
| `tests/mainmast/schooner.py` | On Schooner in an emulator, over its own network program and TLS: 29 addresses in the ordinary window, 8 in the untrusted one. Pages come out dot for dot as they do outside Schooner; the rest are turned away with the reason; no other site is asked for anything |
| `tests/mainmast/address.py` | 40,000 made addresses against Node's reading of the URL standard: never a different host |
| `tests/mainmast/trusted.py` | 172 sites on the list, none a name the public can register under; 25,504 addresses made to look like them or be mistaken for them: none let in, none opened without encryption |
| 130 saved pages from Mozilla's Readability tests | All open, none cut short, slowest 0.3 seconds. They are not kept here |

Layout has only been compared by eye with Chromium. Passing says these pages did no harm, not that
none can: a page can still hold its own program for seconds, which is why each site must have one of its own.
