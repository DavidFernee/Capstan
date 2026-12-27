# Topsail: the attacks a web server must rule out

**Status:** step TOPSAIL-0 of the [platform programme](../architecture/PLATFORM-PROGRAMME.md), section 6, in
draft. The reader of requests (`lib/topsail/request.cap`) and the answers (`lib/topsail/answer.cap`) are built, and
the compiler runs a program's `GET` routes between them (`run_routes()`).
**There is no server yet**: nothing here listens. The last table says what is still to be ruled out, and by what.

Topsail is Capstan's web application and service platform. Capstan's principle is that vulnerabilities should
be inexpressible, so each attack below is to be ruled out by there being no way to write it, not by a setting,
a filter or advice.

## Who attacks, and what is trusted

- **A visitor** can send any bytes, in any pieces, at any speed, on as many connections as they like, and can leave at
  any moment.
- **Another site** can make a visitor's browser send requests here, with an address and a body of its choosing.
- **A guard in front** (a proxy, a cache, a firewall) may read a request differently from us. It is not the attacker, but the
  difference is what an attacker uses.
- **Someone on the way** can read, change, delay or cut what is sent. TLS is what answers that, not this reader.
- **The application's author** is honest and makes mistakes.

Trusted: Capstan's compiler and runtime, the processor, and the machine the server runs on.

## Ruled out by the reader of requests

A request that two readers could take in two ways is refused. RFC 9112 lets a server be more generous in several
places; the last column says where this costs something.

| Attack | CWE | How it is ruled out | Cost |
|---|---|---|---|
| Hiding one request inside another (request smuggling) | 444 | A body has one way to say its length, `Content-Length`. `Transfer-Encoding` is refused, so two lengths can't disagree. A length is digits only, once. A line ends with CR LF only. One connection carries one request, and anything behind it is refused | Bodies sent in pieces get 411. Each request needs its own connection |
| Making the server speak another language half way | 444 | `Upgrade`, `Expect`, `Trailer`, `CONNECT` and `TRACE` are refused; `Connection` may only be `close` or `keep-alive`; HTTP/1.1 only | No WebSockets. Programs that send `Expect: 100-continue` get 417 and must ask again without it |
| Leaving the folder (`..`, `%2e%2e`, `%2f`, `\`) | 22, 41 | The path is given as a list of names, read once. No name is empty, `.` or `..`, or holds `/`, `\`, `%`, or a character that can't be seen | No path can end in `/`, and a name can't hold a `%` |
| Two spellings of one path, so a guard sees another | 172, 180, 436 | A path has one spelling: no `%` where the character could have been written, no `;`, no double `/`, no whole addresses. Upper and lower case hex digits are the one freedom, and they read the same | Some hand-made links are refused |
| Text that is not text (longer forms of `/`, half characters) | 176 | Everything said with `%` must be well-formed UTF-8 | None known |
| The same field or header twice, so a guard sees the other one | 235, 436 | A name that comes twice is refused. A field needs a name and a value | A list must be sent some other way than `a=1&a=2` |
| Two names taken for the same header (`x_user`, `x-user`) | 436 | Names are letters, digits and hyphens | Headers with `_` get 400 |
| Pretending the site has another name (in links, in caches) | 644, 350 | `Host` must be there once and be one of the names the server was opened with. The others get 421 | Every name must be listed |
| A body that unpacks to something huge | 409 | A packed body is refused | Bodies are sent unpacked |
| Filling memory | 400, 770, 789 | Fixed limits: a line 8 KiB, the head 32 KiB, 64 headers, 32 names in a path, 64 fields, a body no longer than the server chose and never over 16 MiB | Longer ones get 413, 414 or 431 |
| A request that stops the server, or reads or writes outside | 125, 190, 248, 617, 787, 835 | Proved: [SECURITY-PROOF.md](SECURITY-PROOF.md) | None |
| Acting on a request before all of it was checked | 696 | The request is given whole or not at all, and only the reader can make one | A body can't be handled while it arrives |

The reason given for a refusal is always our own words, never the visitor's, so it is safe in a log and on a page.

What a request holds is still a stranger's: every name, value and body is `Bytes`, which the language doesn't turn
into trusted text, a position or a path.

## Ruled out by the answers

There are four answers: a page, some data, "go to that page of ours", and a refusal. A program can't write a header, a
number or a kind of its own.

| Attack | CWE | How it is ruled out | Cost |
|---|---|---|---|
| Script in a page, or text sent as a page | 79, 436 | A page is made only from a whole `Html<Document>`, and data only from `JsonText`. Browsers are told to run no script at all | No page can use JavaScript, or a style written inside it |
| Lines of our own answer written by a visitor | 113 | No header takes text from the program. The one that changes, where to go, is written with `%` wherever it is not a letter, a digit or one of `-._~` | No headers of one's own |
| Sending a visitor on to another site | 601 | The place is a list of names on our own site. An empty name, `.` and `..` are refused, so `//evil.example` can't come out | Links to other sites are links on a page, which the visitor presses |
| Another site reading an answer, or showing our page inside its own | 942, 1021 | Fixed headers on every answer | Our pages can't be shown inside another site's |
| Something private kept by a cache or on a shared computer | 524, 525 | Every answer says not to keep it | Nothing is kept, pictures and styles included, so pages load slower |
| Telling a visitor how the server failed | 209 | Every refusal has one page. The reason stays with the server. No answer says what the server is | Visitors aren't told why |
| Coming back without TLS | 319 | Browsers are told to use only TLS here for two years | Browsers remember it for that long |

## Ruled out by how routes are run

[ROUTES-C1](../architecture/ROUTES-C1.md), "Running them", says how.

| Attack | CWE | How it is ruled out | Cost |
|---|---|---|---|
| Reaching a page without its access check | 862 | The compiler writes the one function that runs routes: loader, policy, handler. No program can write or change it | None |
| A guard in front that matches a path differently | 436, 178 | Names are compared byte for byte, and two routes that differ only in upper and lower case don't compile | `/Doc` is not `/doc` |
| Changing something with a `GET` | 650 | The handler of a `GET` may not act on the world, even with a grant | No counting of visits in a handler |
| Another site making a visitor act here | 352 | Routes that change something don't run at all yet | Only pages to look at, until sign-in is built |
| Finding out what there is by asking | 204 | A refusal, a missing thing and a missing page are the same bytes. **How long they take may still differ (CWE-208)** | A visitor without a right to a page isn't told so |

## Already ruled out by the language, on main

| Attack | CWE | How |
|---|---|---|
| Text that becomes markup | 79 | `Html` is a type; text can't become markup ([HTML-TYPED-TREE](../HTML-TYPED-TREE.md)) |
| A page with no access check | 862 | A `route` without a policy doesn't compile ([ROUTES-C1](../architecture/ROUTES-C1.md)). |
| Fields that a JSON reader and a checker read differently | 436 | `std/json` is strict and refuses a name that comes twice |

## Still to be ruled out

Nothing in this table is built.

| Attack | CWE | What must rule it out | Step |
|---|---|---|---|
| Holding connections open by sending slowly | 400 | A time by which the head, and then the body, must be here, measured from the start and never extended; `topsail_line_closed` is what is called then | TOPSAIL-1, 3 |
| Opening more connections than the server can hold | 770 | A fixed number in all and for each address; the rest are turned away, never queued without limit | TOPSAIL-3 |
| Reading or changing what is on the way | 319, 757 | TLS 1.3 only. `lib/net` has only the calling side today | with `lib/net` |
| Another site making a signed-in visitor act here | 352 | No cookies: every request is signed with a key on the visitor's device (MM-D1, [AUTH-FORMS-RFC](../architecture/AUTH-FORMS-RFC.md)). Until that is built, no route may change anything | TOPSAIL-2 |
| Telling a refusal from a missing page by the time it takes | 208 | Not designed yet | TOPSAIL-1 |
| Guessing passwords, stealing or keeping sessions | 307, 384, 613 | Gangway | TOPSAIL-2 |
| Seeing another person's things by changing a number in the path | 639 | The route's policy gets the loaded thing and the visitor, not the number | TOPSAIL-2 |
| An uploaded file that is run, or shown as a page | 434 | Uploads are kept apart, never under a name the visitor chose, and never served as what they say they are | TOPSAIL-4 |
| A database asked something else than was meant | 89 | Bosun's Locker has no language of questions to inject into | TOPSAIL-4 |
| Making the server fetch from inside the network | 918 | A program names the sites it may reach; `lib/net` refuses addresses that lead inside | TOPSAIL-4 |

## Open

- **One request for each connection** is stricter than browsers expect, and slower: each page, picture and style needs a
  new TLS connection. `lib/net` made the same choice for its client. HTTP/2 would bring its own framing, with a gate of
  its own.
- **How a route reaches stored things**, such as a file or a database. Today it gets only the request and the program's constants.
  [DATA-AND-FILES.md](DATA-AND-FILES.md) is the design.
- **The programme's TOPSAIL-2** still speaks of cookies; the decision of December (MM-D1) is that there are none.

## Standards

[HTTP, RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html); [HTTP/1.1, RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html);
[addresses, RFC 3986](https://www.rfc-editor.org/rfc/rfc3986.html); [UTF-8, RFC 3629](https://www.rfc-editor.org/rfc/rfc3629.html).
