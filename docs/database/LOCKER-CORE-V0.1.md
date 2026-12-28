# Bosun's Locker: the transactional core, v0.1

**Status:** built as a library, in memory or in a directory; draft for review
**Code:** `lib/bosun/locker.cap`, `lib/bosun/locker_keeper.cap` **Tests:** `tests/bosun/`
**Parents:** [architecture](BOSUNS-LOCKER-ARCHITECTURE.md), [transaction semantics](TRANSACTION-HISTORY-SEMANTICS.md), [construction safety](BOSUN-CONSTRUCTION-SAFETY.md)

This is the first working part of Bosun's Locker: typed tables, strictly serializable
transactions, and a sealed log from which a database is opened again, kept in memory or in a
directory on disk. It is a new module. It does not build on the BL1 storage prototype (`lib/bosun/storage.cap`), whose values can be forged.

It is **not yet a production database**: see the limits in section 8.

## 1. Using it

```java
struct Account { int id; Tainted owner; int balance; }

struct Bank {}          // this design's own type

LockerDesign<Bank> d = locker_design<Bank>("bank");
LockerTable<Bank, int, Account> accounts = locker_table<Bank, int, Account>(
    d, "accounts", 1,
    |Account a, LockerWriter w| -> void { w.number(a.id); w.text(a.owner); w.number(a.balance); },
    |LockerReader r| -> Account {
        return new Account{id: r.number(1, 9999), owner: r.text(40), balance: r.number(0, 1000000)};
    }
);

LockerTxn<Bank> t = locker_begin(l);
t.put(accounts.entry(7, new Account{id: 7, owner: name, balance: 100}));
match (locker_commit(t)) {
    case Applied(position) { ... }
    case Conflict { ... }          // another commit changed what this one read: try again
    case Refused(reason) { ... }   // a limit or a fault: trying again would not help
    case Unknown(reason) { ... }   // the disk failed: open the database again and look
}
```

`locker_create_in(m, key, design, home)` and `locker_open_in(m, key, design, home, at_least)` keep the
database in a directory of its own, given as a `Directory` with the rights read, write, create and
list. `locker_create()` and `locker_open()` keep it in memory. Everything else is the same.

`t.get(accounts.place(7))` and `t.scan(accounts.between(1, 100), 20)` read; `accounts.row()` and
`accounts.rows()` turn what they give into rows. `accounts.rest(range, last)` is the part of
a range after a key, to go on with a list; it never leaves the range, whatever `last` is.
`locker_view(l)` reads one committed state with no transaction.

## 2. What cannot be written

David's principle for Capstan is that vulnerabilities should be inexpressible. "Compiler" means a
program that tries does not compile, and `tests/bosun/reject/` holds one that tries.

| Misuse | Why it cannot happen | Enforced by |
|---|---|---|
| SQL injection | There is no query text. A row is reached by a typed key or range that a table makes | Compiler |
| A table's name from input | Names are constant parameters | Compiler |
| Using a transaction after its end, ending it twice, forgetting it | `LockerTxn` is linear | Compiler |
| Writing outside a transaction or through a view | No such operation exists | Compiler |
| Forging a transaction or a cell; reaching the state or the key | The types are opaque | Compiler |
| Ignoring whether a commit took effect, or that it may be unknown | An enum result cannot be dropped, and a match names every case | Compiler |
| A disk of the program's own making, which says a commit is kept when it is not | Only a `Directory` is accepted. With several actors, see section 6 | Compiler |
| Two threads using one open database | It is opaque, so no message can carry it | Compiler |
| An actor that waits for the disk, and with it every actor on its thread | `locker_commit()` may wait, so no behaviour can call it | Compiler |
| Writing the database's data to disk unsealed | Only sealed frames reach the disk | No such interface |
| Two programs writing one database at once | The second to open it ends the first | Check at commit |
| Trusting stored text | Text comes back as `Tainted` | Compiler |
| Storing a `Secret` | There is no column for one | Compiler |
| Weaker isolation, an unsealed log, a check turned off | There are no settings | No such interface |
| Half a transaction | A refused operation stops the whole transaction, and commit gives `Refused` | Check at commit |
| A row outside its columns' limits | Each row is read back before it is stored, and a row that fails or differs is refused | Check at `entry()` |
| Using one design's table, row or result with another design's database | Each design has its own type, and everything made from it carries that type | Compiler |
| The same, for two designs made with one type | Each handle belongs to one design | Check at each operation |
| Reading what one table found as a row of another table of the same design | Each result carries its table | Check at `row()` and `rows()` |
| Adding a table after the database is made | The late table belongs to no database | Check at each operation |

Six of these are run-time checks. A row's values are only known when the program runs, and so is
whether an operation reached a limit, so the two about rows and halves stay, as does the one about another program. The other three are fixed by how the
program is written, and could be compile errors with language changes (section 7).

## 3. Isolation

The committed state is an immutable balanced tree. A transaction works on the state it began with,
so nothing others commit changes what it reads, and no version is ever reclaimed under a reader.

- **A transaction that writes** commits only if every key and range it read holds, in the committed
  state at that moment, the same rows from the same commits. Its reads are then exactly what they
  would have been had it run whole at that instant, so that instant is its place in the serial
  order, and it lies between the transaction's begin and its end. Ranges are checked as ranges, so a
  new row in one is a conflict (no phantoms).
- **A transaction that only reads** takes its place where it began, and never conflicts.

This is optimistic concurrency control with validation. It answers D-001 for this version; the
comparison of algorithms (BL-009) stays open, and only the module's inside would change.

**Evidence, not proof.** Every interleaving of every pair of two-operation transactions over three
keys (43,750 histories, ranges included) and of one cycle of three transactions (34,650) runs on
the engine and is accepted by the existing independent checker
(`verification/bosuns_locker_history.cap`). With validation removed from the engine, the same test
fails.

## 4. The log

A frame is `"BLK1"`, position, length, the previous frame's tag, then the commit sealed with
Seachest's AES-256-GCM. The seal covers the whole head and a label naming the format. Frame 0 holds
the design (its name, tables and versions), the database's random identity, and how many frames after
it hold the rows as they stood where the log starts. That position stands in its head, with the tag
that the first commit after those rows follows.

**Numbers in decimal (format 2).** What a program computes from its input may only be compared (`docs/SPEC.md`), and
putting a number together from its bytes is a computation. So numbers in rows, lengths and positions are kept as decimal
text with spaces in front, and are read by `validate_range()`. A program may then show the rows and positions it reads
back. What it computed itself and stored, such as `balance + 1`, is kept and compared like anything else but may not be
shown; a balance that is to be shown is worked out with a `Count` (`lib/std/count.cap`). A log of format 1 is refused.

**Shortening.** When a commit does not fit, the log is replaced by one that starts from the rows as
they stand. `locker_shorten()` does it on request. Positions go on, and transactions under way are
not affected. Rows take at most 8 MiB of the 16 MiB, so a shortened log always has room, and a
commit that removes rows is never refused for lack of it. What was removed or replaced is no longer
in the new log; copies of the old one still hold it. The new log is built whole before it takes
over, and a log whose starting rows are not all there is refused, never opened as an unfinished
write. The new log's first frame also names the tag that its next commit follows, which is the last commit's, so
a commit is the same whether or not the log was shortened before it.

`locker_open()` authenticates and checks every frame before any row can be reached. It gives:

- `Ready`: the whole log was read;
- `Torn(locker, lost_bytes)`: the last frame was not completely written; everything before it is
  there;
- `Refused(reason)`: anything else. A damaged log is never repaired by guessing.

**One case cannot be told apart from inside the log.** Damage to the last frame looks the same as an
unfinished write, and an old copy put back is a valid log. So `locker_open()` requires `at_least`,
the last position the caller knows was applied, and refuses a log that lacks it. Where that number
is kept safely (a TPM counter, another machine) is still to be designed.

The tests cut a log at every byte and flip two bits of every byte, and do the same with a shortened
log (one bit). The first version of the format
failed: damage to the seal of the last commit but one passed for an unfinished write and lost two
commits. Frames now carry the tag they follow, which closes it.

## 5. On disk

This needed no change to the compiler or the runtime. A frame is ciphertext, so it is written as
URL-safe base64 through `escape_log()` and the typed writer for `LogText` (SINK-TYPES-V0.1, S2), into
files ending in `.log`. The directory holds three others:

| File | Holds |
|---|---|
| `starts/P.log` | a log shortened at position P: its first frame and the rows as they stood |
| `commits/P.log` | the commit at position P |
| `openers/X.log` | the claim of the one opening that has the database; X is random |

The database is the highest start and the commits after it.

**A crash.** Nothing is written over. The runtime makes a file complete, flushes it, gives it its
name only if the name is free, and flushes the directory. So a commit's file is whole or not there,
and `locker_open_in()` never gives `Torn`. `Applied` is said only after all of that.

**A program killed before the flush.** What the next program sees need not be on the disk: the name
of a commit or of a shortened log can be there while its directory was never flushed, because the
program that made it was killed in between. A power cut would then take back a commit that the next
program had already shown, or leave the removal of the old files but not the start that replaces
them. So an opening flushes `starts` and `commits` after it has read them, and before it removes
anything or answers, by making and removing `flush.log` there. Making a database does the same in
the directory that holds the three, with a directory named `flush`. A crash may leave either, and
the next flush removes it.

**A failure.** An error can come after the file has its name, so an error does not say that the
commit is not there. The answer is then `Unknown`, and that `Locker` takes no more commits. Opening
the database again shows which it was.

**Two programs.** One opening has the database. To open, a program makes a claim, removes every
other claim, and only then reads. To commit, it makes the commit's file, and only then looks whether
its own claim is still there. If it is, no other opening has begun to read, so each that does will
find the commit. If it is gone, the answer is `Unknown`. Two programs cannot make one position's
file, because the name is free only once. A transaction that only read is refused if the claim is
gone, so it never passes off old rows as current. A `LockerView` does not look.

**Shortening** makes the new start first, and removes what it replaces after that. An opening lists
the commits before the starts, so a start made in between cannot hide them. The log is also
shortened after 4,096 commits, to keep the number of files down.

**Evidence, not proof.** `tests/bosun/check.py` runs:

- the life of a small database on a disk that the test plays, with each operation in turn failing or
  being the last before a crash, with its effect and without; with another program opening the
  database there, committing and shortening; and with the last owner committing, shortening and being
  killed at each point of another's opening;
- three real programs on one real directory at once, twelve times one of them killed at a random
  moment and replaced. Every commit reported as applied must be there, with no update lost.

Nine faults put into the module on purpose (such as looking for the claim before the commit, removing
the old files first, or allowing files to be written over) are each caught by one or both.

`tests/bosun/power_cut.py` (Linux only) records every system call by which real programs change the
directory, and works out what a power cut after each could leave. It takes no more for granted than
POSIX does: what was written to a file, and each change of a name, is on the disk only once the file
or the directory was flushed, and before that may be there or not, in any combination. Programs are
also killed at each moment when something was not flushed, with another program after them, and the
opening of a database that a cut left is itself cut. Each of the some 3,300 different results (without section 6) must
open, with every commit that was reported or shown, and take another commit. It passes with the C
and the native back end. It found the fault that the flush at opening now closes: a commit or the
whole database could be lost when a program was killed between the name and the flush, another opened
the database, and then the power went. Six faults put in on purpose (each of the three flushes left
out, a file or a directory not flushed by the runtime, old files removed before the flush) are each
caught.

This plays the disk; no real machine was switched off. That a flushed file survives is what the file
system and the drive promise. After a flush that failed, Linux may report the next one as good
although the data is gone, and nothing here can tell.

## 6. Several threads

One actor owns the `Locker`, and the others ask it by message. The language decides most of this. An
open `Locker` cannot be sent, so it stays with one owner. No actor may wait (CWE-833), but opening a
database does, so the owner is actor Main, whose constructor may wait before it starts any other
actor. Saving must not wait either, so Main starts a `LockerKeeper`, an actor with a `Directory` of
its own for the same place, which writes the files.

| Main | |
|---|---|
| `locker_save(t)` in place of `locker_commit(t)` | decides at once, and gives `Waiting(ticket, position)`, `Conflict`, `Busy` or `Refused` |
| `locker_work(l)` | what to send to the keeper; none while it still has some |
| `locker_saved(l, answer)` | `Saved(ticket)`: every ticket up to this one is on the disk. `Stopped(ticket, maybe, reason)`: every ticket up to `ticket` is; nobody can tell of those up to `maybe`; the rest did not take effect, and this `Locker` takes no more |
| `locker_unsent(l)` | the message was refused: the next `locker_work()` gives the same again |
| `locker_save_shorter(l)` | `locker_shorten()` without waiting |

`lib/bosun/locker_keeper.cap` begins with an example, and `tests/bosun/locker_keeper_program.cap` is
a whole program. Main cannot be sent messages, since nobody has a link to it: it asks each actor for
its next request, and the request is the answer.

**What is seen when.** A transaction sees what was saved and what still waits, so transactions go on
while the disk works, and those of one behaviour never conflict. But nobody else is to be told of
what waits: `locker_view()` and `locker_position()` leave it out, and a transaction that only read
gets a ticket too, because what it read may still be waiting. Files are saved in order, and if one
fails, none after it is saved. So a ticket that is saved never rests on one that is not.

**The keeper** takes the steps of section 5: the commit's file, then a look at the claim. Before a
shortened log it looks at the claim again, and only then writes the start and removes what it
replaces. Given a directory that is not the database's, it saves nothing, as the claim is not there.

**What a program could still do.** The work and the keeper's answer pass through Main, so they are
types that a program can make. A program written to do so could answer itself, and be told that a
commit is saved when it is not. It cannot happen by mistake, since each answer must carry the random
number of its work, and no input can cause it. Forgetting to send the work or to look at the answer
means that nothing is ever said to be saved. To close this, the language would need a value that only
one module can make and that can be sent.

**What it does not do.** The transactions themselves run one after another in Main. What runs at the
same time is everything the other actors do, and the disk. Only actor Main can own a database, also
one in memory, because making the key's module waits for randomness.

**Evidence, not proof.** `check.py` runs up to 24 actors on one database, with one to four threads and
different orders of messages. Ten times such a program is killed while it works, and four times
another program opens the database meanwhile. Everything that an actor was told must be there, no
update may be lost, and nothing may be told that the other program did not find. `power_cut.py` cuts
the power at each point of such a program, kills it, and reports each of its changes to the disk in
turn as failed. Together with section 5's that makes some 8,200 different disks, which all open with
every commit that was told. Faults put in on purpose are each caught: answering before the files are
written, ignoring a failed write or a lost claim, removing the old files first, showing what is not
saved, and taking an old answer for a new one.

## 7. What has to wait

| Missing | Needs | Waits for |
|---|---|---|
| **Reading one table's result as another's, refused by the compiler** | Methods with their own type parameters, or parameters that borrow a linear value, so that `get` can say which row type it gives | Language |
| **Two designs of one type, or a late table, refused by the compiler** | A way to say that a type is used for one value only, or to return a linear value together with another without a type written for each case | Language |
| **Authority per table and per row** | Grants on tables. Today whoever holds the `Locker` and a table's handle may read and write it, and a `sensitive struct` has not been tried as a row | Design with the authorisation rules; partly possible as a library |
| **Classification labels on rows** | The label rules (CLASSIFICATION-RFC) | Implicit-flow stack |

Possible now, as a library, in this order: secondary indexes and
unique columns, changing a table's columns (migration), a way to ask whether a commit whose answer
was lost took effect, and typed joins.

## 8. Limits

- One transaction: 10,000 keys and rows, and 1 MiB of changes. One row: 64 KiB. One key: 255 bytes.
  All rows: 8 MiB, after which only commits that do not add to them are accepted. The log: 16 MiB.
- Shortening writes every row again, inside the commit that needed the room, so that commit is slow.
- The whole state is in memory. In one run on a cloud machine, 20,000 one-row commits took 1.3
  seconds, start-up included. That says nothing about a disk.
- On disk, each commit is a file of its own and waits for two flushes. On Linux and macOS only, and
  not on a file system that can neither refuse to replace a file nor make a hard link. On macOS,
  `fsync()` does not make the drive empty its own cache, so a power cut there may lose what was
  reported as applied.
- A program that may write to the directory can destroy the database, or put an older copy back.
  Damage is refused and an older copy is found only through `at_least`.
- Opening one image twice in memory (`locker_open()`) gives two databases that then differ. In a
  directory, the second opening ends the first.
- One key is for one database, and seals at most 2^32 times. Seachest counts that only from when a
  key is loaded, so a database takes at most 134,217,728 commits in its life.
- Whoever holds the key can write any log. Lengths, positions and the number of commits are visible
  without it.
- The construction-safety contract's release rule still holds: this is no production or security
  boundary until the storage above and its fault model have had an outside review.
