# C1: no route without an access check (design draft)

**Status:** option A chosen by David (2 December 2026); the declaration and its checks are implemented, and the dispatch comes with Topsail. Native-path lead session. Rule C1 of
[AUTH-FORMS-RFC](AUTH-FORMS-RFC.md) §3b (#756): *a route can be registered only with a
`protected(P)` handler or an explicit `Public` policy; an unguarded handler does not compile*
(CWE-862). Topsail (the HTTP server, A5) belongs to the coordinating session (D11), so the shape
of a request below is a proposal to agree with it, not a decision.

## The constraint

Capstan has no function values, so a router cannot be handed a handler at run time. Routing
therefore has to be declared, and a declaration is something the checker can inspect. That is
the opportunity: an unguarded route is not a missing call that a review might miss, it is a
declaration that does not type-check.

## What a route needs

A typical guarded route does three things before the guarded work:

1. reads the caller (the session's user) and the request's parameters;
2. loads the resource the request names (`doc` from `{id}`); this is application code;
3. evaluates the policy on them (`authorize CanView(user, doc)`) and, if it holds, calls the
   `protected(CanView)` function with the grant.

Capstan already makes step 3 safe: a `Grant<P>` comes only from `authorize`, is bound to its
arguments and cannot be stored or returned, and calling a protected function without one does not
compile. The gap C1 closes is a route whose entry code never reaches step 3 at all.

## Options

**A. The route names its policy and a loader.**

```
route GET "/doc/{id}" policy CanView load load_view handle view;

ViewArgs? load_view(Request r) { ... }          // step 1 and 2: returns the policy's arguments
protected(CanView) Response view(Grant<CanView> g, User u, Doc d) { ... }
```

The router calls `load_view`, then `authorize CanView(...)` on its result, then `view` with the
grant; a `none` from the loader or a denied policy gives the library's 404 or 403. The checker
requires that `view` is `protected(CanView)` and that the loader's result supplies exactly the
policy's parameters. **Strength:** the check is structural; the application cannot write a path
that skips the policy, because it never writes the call. **Cost:** a tuple-like result type per
route (`ViewArgs`), and one more declaration.

**B. The route names an entry function, which must reach a protected call on every path.**

```
route GET "/doc/{id}" view_doc;
Response view_doc(Request r) {
    if (let d = load(r)) { if (let g = authorize CanView(r.user, d)) { return view(g, r.user, d); } }
    return deny();
}
```

The checker requires every path through `view_doc` to end in a call to a protected function or
in the library's `deny()`/`not_found()`. **Strength:** ordinary code, no new types. **Cost:** a
path analysis, and the guarantee is weaker: the entry function can do unguarded work before the
protected call (read data, write logs), which A cannot.

**Public routes** in both: `route GET "/" public policy Home load load_home handle home;` where `Home` is a `public policy`
(already required to be written as such, never `return true;` without `public`).

## Recommendation

**A.** It makes the unguarded route unwritable rather than detected, which is what D14 asks for,
and the rule is a type check, not a path analysis. B's path analysis is also the kind of
whole-program pass that has had blind spots this week (methods, aggregates).

## What the checker does for A

- `route METHOD "pattern" policy P load L handle H;` is a top-level declaration (`load` and `handle` are read as names, not keywords). `P` must be a policy, `L` a
  function `X? L(Request)`, and `H` a `protected(P)` function whose parameters after the grant are
  exactly `P`'s, in order; `X` is a struct whose fields are `P`'s parameter types in order.
- `route METHOD "pattern" public policy P load L handle H;` requires `P` to be `public`, and `H` to be unprotected and take `P`'s parameters.
- Not yet checked: that the pattern's `{name}` parameters are what `Request` exposes. That needs
  Topsail's `Request` type.
- Two routes of one method that could match the same request path are an error: identical
  patterns, patterns that differ only in parameter names (`/doc/{id}`, `/doc/{x}`) or in letter
  case (`/Doc`, `/doc`, since servers differ on case), and a static route under a parameter route
  (`/doc/new`, `/doc/{id}`). So there is no precedence rule to get
  wrong, and one route's policy cannot shadow another's.
- Patterns match the normalised request path: a parameter fills its whole segment and each name
  appears once; `.` and `..` segments, empty segments, a trailing `/`, `%`, and any escape or
  backslash (a control byte, or a `\` that some servers read as `/`) are refused, so no pattern
  depends on how Topsail normalises a path.
- The loader runs before the policy is evaluated, and the policy before the access decision, so
  neither may act on the world or change state that outlives the request. Through every function
  and method they reach, they may call only builtins on an allow-list of reads and pure
  computation (so a builtin added later is refused until it is classified), and may call only the
  reading methods of built-in collections and strings (`len`, `at`, `get`, `has`, `keys`,
  `slice`); they may not assign to a field or element, and `authorize Q(...)` is followed into
  `Q`'s body: a constant can hold a struct, list
  or map, and a change to it would survive a denial. Locals may be assigned. (Found by the
  coordinating session's review and by an independent reviewer: a loader with effects would act
  before a denial, and one that rewrote stored data could make the policy pass.)
- A state-changing method (`POST`, `PUT`, `PATCH`, `DELETE`) needs a form handler (C9) and a CSRF
  check by the library; `GET` cannot name a policy marked state-changing (C2's second half).
- The backends emit one dispatch function from the declarations; nothing else can register a
  route, so there is no API to bypass.

## Tests

Accept (`tests/accept/routes.cap`): a protected route and a public route, dispatched by hand in
the test, since there is no server yet. Reject (`tests/reject/route_*.cap`, 30 tests): the shape
of a route (an unprotected handler, a handler under another policy, a mismatched loader, a public
route naming a non-public policy, a public policy on a route not marked public, an unknown policy,
loader or handler, a bad method); duplicates and overlaps (the same pattern, other parameter
names, other letter case, a static route under a parameter route); patterns (no leading `/`, `.`
and `..`, empty segments, a trailing `/`, `%`, partial and repeated parameters, escapes and
backslashes); and effects (a loader that prints, writes through a helper, reaches an unlisted
builtin, changes a constant's collection (`set`, `remove_at`) or assigns a stored field, or
authorizes a policy that writes a file, and a policy that writes a file).

## Open, for the coordinating session (Topsail)

The `Request` type: how the caller's identity arrives (a `Session` from Gangway, never a string),
and how `{id}` parameters are exposed (`Tainted`, validated in the loader).
