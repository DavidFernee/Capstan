# How a page reaches a database and files

**Status:** design, 28 December 2026. Nothing here is built. The database part is agreed with the Bosun's Locker work (#1469). It continues [ROUTES-C1](../architecture/ROUTES-C1.md), "Running them", whose routes get only the request and the
program's constants.

## 1. The rule

**The route says which rows and files; Topsail fetches them; the policy judges them; the handler shows what was judged.** No
loader, policy or handler ever holds a database, a transaction or a directory. So a page can't read more than its route
declares, and can't show a row that its policy didn't see.

```
route GET "/post/{id}" policy CanRead
    from posts by post_id, people by writer
    handle show_post;

int? post_id(TopsailRequest r) { ... }              // which post: from the request alone
int? writer(TopsailRequest r, Post p) { return p.writer; }   // which person: from the rows before it
policy CanRead(Post p, Person writer) { return p.published && !writer.closed; }
protected(CanRead) Html<Document> show_post(Grant<CanRead> g, Post p, Person writer) { ... }
```

`posts` and `people` are fields of a struct of `LockerTable`s that the program passes with the database:
`run_routes(request, locker_view(l), tables)`. The syntax is a proposal.

## 2. Choices, the stricter first

| Question | Chosen | Turned down, and why | Cost of the choice |
|---|---|---|---|
| Who reads the database? | Topsail, from what the route declares. `by` functions only compute a key | The loader reads. It must then hold the database before anyone has decided anything, and the rule that a loader changes nothing would have to be loosened: reading a row changes fields inside Bosun's Locker, and the compiler refuses it today (section 6) | No lookups in a loop. A list of posts with each writer's name needs the name kept with the post, or joins in Bosun's Locker |
| What does the handler get? | Only what the policy judged. The language already demands this (CWE-639) | The handler may read more. That is how one customer's page shows another's row | A page that needs one more row must declare it, and its policy must judge it |
| Reading or writing? | A `GET` gets a `LockerView`, which has no way to write | A transaction for every route | None |
| One moment or several? | One view for the whole request, which stays as it was while others commit | A read for each step, so a row could change between the check and the page (CWE-367) | A page may be out of date by the time it arrives |
| Who names a file? | Never the visitor (section 4) | A checked path from the address. It is safe from `..`, but it still serves every file in the folder, the forgotten ones too (CWE-552) | Each of the site's own files is listed in the program |

## 3. The database

**One row.** `from T by f`: `f` gives the key, or `none`. Topsail reads the row under it. `none` and no such row give the same answer
as a refusal. A row that Bosun's Locker refuses (damage, or a table of another design) gives 500 with our one page, and the
reason goes to the log.

**Several rows.** `from T by f, U by g`: up to 8, each `by` function taking the request and the rows before it. The policy's
parameters are exactly those rows, in order. The compiler checks the names, the key's type and the row's type.

**A list.** `from T each f`: `f` gives a range and how many, at most 100. The policy judges **each row alone**, and the rows that it
refuses are left out. The page is not told that any were, since that would say they exist. The handler gets the rows that are left.

A list goes on after **the last key shown**, never by a count, with `table.rest(range, last)` of #1469. It never leaves the range, so the
visitor may send `last`. A page is filled by reading on past the rows that were refused, up to 1,000 rows. If no row may be shown by
then, the list ends there and the log says so. Going on from the last key read would tell the visitor of a row that they may not see.
**Cost:** what lies behind 1,000 refused rows is not reached, so such a list needs a table or range of its own.

**What a policy can decide on.** Numbers and flags from a row, which come back within the limits that their column declares. Stored
text comes back `Tainted`, since a stranger may have written it, and a decision on it should be refused (CWE-807). So whose a row is
must be kept as a number, not a name.

**Changing something** (after sign-in; no route may until then). The same line, in one transaction:

1. Topsail begins a `LockerTxn` and reads the declared rows through it.
2. The policy judges them.
3. The handler gives back new rows. **Topsail puts each under the key that was judged**, so a handler can't write to another row. A new
   row is declared as new, and is refused if there is one already.
4. Topsail ends the transaction with `locker_save()`, when the policy refused too, since it may have read what is not on the disk yet. The
   visitor is answered only once `Saved` covers its ticket.
5. `Conflict` means that a row changed after it was judged: Topsail begins again at 1, at most three times, then answers 503. When all
   of it happens in one behaviour of one actor it can't occur. `Busy` is answered with 503, and `Refused` with 500.
6. `Stopped(ticket, maybe, why)` means that the disk failed. Up to `ticket` is saved. From there up to `maybe` nobody can say: 500, and
   never tried again by itself. Later ones did not happen: 503. After that nothing is served from this database, reading included,
   until it has been opened again.

New rows go in with `add()`. Its `false` also means a refusal, so Topsail doesn't tell the visitor that the row was there already.

A handler that changes rows has no other effect, so doing it again is safe. A check that is out of date by the time of the change
(CWE-367), a change kept by half, and a lost update can't be written.

## 4. Files

Three kinds, kept apart.

**The site's own files** (styles, pictures, fonts) are part of the program's design, not of its data.

```
file "/style.css" from "style.css" policy SignedIn;
file "/logo.png" from "logo.png" policy SignedIn;
```

- Both names are fixed text. The request's path is compared with them byte for byte and never becomes a path on the disk, so leaving
  the folder (CWE-22) and finding a forgotten file (CWE-552) can't be written.
- They are read once, at the start, from a `Directory` that can only read. If one is missing the program doesn't start. After that no
  request touches the disk.
- The kind comes from the fixed name, and only kinds that carry no script are known: `.css`, `.png`, `.jpg`, `.woff2`. Not `.html`, `.js`
  or `.svg` (CWE-79, 434).
- At most 1 MiB each and 16 MiB together.
- **Cost:** a changed picture needs a restart, and each file a line.

**They need an access decision like everything else** (David, 28 December 2026: "No, keep the rule whole"). A `file` names a policy that can
refuse, such as "is signed in", and a refusal looks like a file that isn't there. A release has no exception for what is the same for
everyone. **Cost:** a released site has no front page, style sheet or picture for everyone. A page that is shown because of what its row
says, such as "published", can be public, but it arrives without styles or pictures until its visitor has signed in.

**The site has one classification** (David, 28 December 2026, by voice; the wording here is ours). Every file, page and row that a site might
serve has one too, and the site serves only what matches its own. What has none is refused when the program is compiled, and nothing is
public unless somebody marked it so. What doesn't match, higher or lower, isn't served to somebody who knows its name, and its name isn't
given away either: not on a page, in a list, in an error or in a log that the site serves. Asking for it gets the same 404 as a name that
doesn't exist. How a classification is written, and how one is kept with a row, is not designed yet.

**What goes to the general public is always unclassified, and can only ever be** (David, the same day). A site for the general public is an
unclassified site, so no policy, and no grant, can send it anything classified. A program that tries should not compile.

**Open, asked of David:** whether a public site may show what was deliberately marked public without a sign-in. Until there is an answer the
rule above stands: a policy that can refuse, for everything.

**A visitor's files** (a picture with a post) come after sign-in. Topsail chooses the name on the disk at random and keeps it in a row, as a
type that only Topsail can make. A file is reached only through a row that the policy has judged, so guessing a name leads nowhere
(CWE-639). It is stored under no name of the visitor's, sent as a download or as a picture that was read and written again by Halyard, and
never as a page (CWE-434). Quotas are for each person.

**Any other file** can't be reached from a route.

## 5. What has to be built, in order

1. `from ... by`, for one and several rows, in the function that the compiler writes. It waits for #1469, so that a site doesn't start
   on the fault that it mends.
2. `from ... each`.
3. Changes, with sign-in.
4. The site's own files, and visitors' files, with sign-in.

**Found on the way, needed for 1:** the compiler runs a policy's denial test, but not `taint()` inside one. So a policy over a row with a
text column can't be shown to refuse, and doesn't compile. `taint()` of fixed text has no effect, so the compiler can learn to run it.

## 6. What was tried

On 28 December, with Bosun's Locker from `main` (69d685c1) and this branch's compiler:

- **A loader that reads a row** from a `LockerView` is refused: "it reaches an assignment to a field or element".
- **The function that the compiler would write** for `from ... by`, written by hand, compiles and runs with no change to Bosun's Locker. A row
  that may be seen gave its page. One that may not, one that isn't there and a key that isn't a number gave the same 404.
- **A handler given a row that its policy didn't judge** is refused (CWE-639).
- **A policy over a row with text** couldn't be tested, as section 5 says. So that a decision on stored text inside a row is refused was
  **not** shown, and must be before step 1.

## 7. Limits

- All the rows of a database take at most 8 MiB, and all are in memory; a row takes at most 64 KiB (`LOCKER-CORE-V0.1.md`). That is a
  small site. Nothing larger is planned: it needs another way of storing.
- The time taken can still tell a refusal from a missing page (CWE-208), and a database read makes the difference larger.
- Nobody knows who is asking until sign-in. Until then a policy can decide only on what the row says, such as "published".
- Actor `Main` owns the database, and a view can't be sent, so its rows are read there, one request after another. Rows can be sent.
- A view doesn't notice that another program has opened the database. `Stopped` is what tells.
