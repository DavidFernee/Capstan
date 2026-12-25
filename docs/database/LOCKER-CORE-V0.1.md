# Bosun's Locker: the transactional core, v0.1

**Status:** built as a library, in memory; draft for review
**Code:** `lib/bosun/locker.cap` **Tests:** `tests/bosun/`
**Parents:** [architecture](BOSUNS-LOCKER-ARCHITECTURE.md), [transaction semantics](TRANSACTION-HISTORY-SEMANTICS.md), [construction safety](BOSUN-CONSTRUCTION-SAFETY.md)

This is the first working part of Bosun's Locker: typed tables, strictly serializable
transactions, and a sealed log from which a database is opened again. It is a new module. It does
not build on the BL1 storage prototype (`lib/bosun/storage.cap`), whose values can be forged.

It is **not yet a production database**. It keeps nothing on disk: a program's data is gone when the
program ends, unless something else keeps the log's bytes, and no Capstan library can write them to
a file today (section 5).

## 1. Using it

```java
struct Account { int id; Tainted owner; int balance; }

LockerDesign d = locker_design("bank");
LockerTable<int, Account> accounts = locker_table<int, Account>(
    d, "accounts", 1,
    |Account a, LockerWriter w| -> void { w.number(a.id); w.text(a.owner); w.number(a.balance); },
    |LockerReader r| -> Account {
        return new Account{id: r.number(1, 9999), owner: r.text(40), balance: r.number(0, 1000000)};
    }
);

LockerTxn t = locker_begin(l);
t.put(accounts.entry(7, new Account{id: 7, owner: name, balance: 100}));
match (locker_commit(t)) {
    case Applied(position) { ... }
    case Conflict { ... }          // another commit changed what this one read: try again
    case Refused(reason) { ... }   // a limit or a fault: trying again would not help
}
```

`t.get(accounts.place(7))` and `t.scan(accounts.between(1, 100), 20)` read; `accounts.row()` and
`accounts.rows()` turn what they give into rows. `locker_view(l)` reads one committed state with no
transaction.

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
| Ignoring whether a commit took effect | An enum result cannot be dropped | Compiler |
| Trusting stored text | Text comes back as `Tainted` | Compiler |
| Storing a `Secret` | There is no column for one | Compiler |
| Weaker isolation, an unsealed log, a check turned off | There are no settings | No such interface |
| Half a transaction | A refused operation stops the whole transaction, and commit gives `Refused` | Check at commit |
| A row outside its columns' limits | Each row is read back before it is stored, and a row that fails or differs is refused | Check at `entry()` |
| A row or table of another design | Each handle belongs to one design | Check at each operation |

The last three are run-time checks. Making the last one a compile error needs a language change
(section 5).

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
the design (its name, tables and versions) and a random identity.

`locker_open()` authenticates and checks every frame before any row can be reached. It gives:

- `Ready`: the whole log was read;
- `Torn(locker, lost_bytes)`: the last frame was not completely written; everything before it is
  there;
- `Refused(reason)`: anything else. A damaged log is never repaired by guessing.

**One case cannot be told apart from inside the log.** Damage to the last frame looks the same as an
unfinished write, and an old copy put back is a valid log. So `locker_open()` requires `at_least`,
the last position the caller knows was applied, and refuses a log that lacks it. Where that number
is kept safely (a TPM counter, another machine) is still to be designed.

The tests cut a log at every byte and flip two bits of every byte. The first version of the format
failed: damage to the seal of the last commit but one passed for an unfinished write and lost two
commits. Frames now carry the tag they follow, which closes it.

## 5. What has to wait

| Missing | Needs | Waits for |
|---|---|---|
| **Keeping data on disk** | A writer for this format: append, flush, and report failure. `Bytes` and computed text have no writer (SINK-TYPES-V0.1, S2). `lk_append()` is the one place it goes; the result is then `Durable` and not `Applied` | Compiler and runtime, after trains 4 and 5 |
| **Several threads** | One actor that owns the Locker. An open Locker is for one thread | Concurrency (v0.7) |
| **Mixing two designs refused by the compiler** | Methods with their own type parameters, or parameters that borrow a linear value | Language |
| **Authority per table and per row** | Grants on tables. Today whoever holds the `Locker` and a table's handle may read and write it, and a `sensitive struct` has not been tried as a row | Design with the authorisation rules; partly possible as a library |
| **Classification labels on rows** | The label rules (CLASSIFICATION-RFC) | Implicit-flow stack |

Possible now, as a library, in this order: shortening the log (a checkpoint), secondary indexes and
unique columns, changing a table's columns (migration), a way to ask whether a commit whose answer
was lost took effect, and typed joins.

## 6. Limits

- One transaction: 10,000 keys and rows, and 1 MiB of changes. One row: 64 KiB. One key: 255 bytes.
  The log: 16 MiB, after which commits are refused, because it is not shortened yet.
- The whole state is in memory. In one run on a cloud machine, 20,000 one-row commits took 1.3
  seconds, start-up included. That says nothing about a disk.
- Opening one log twice gives two databases that then differ. Only one can be the real one, and
  nothing here prevents it: the storage device will have to.
- Whoever holds the key can write any log. Lengths, positions and the number of commits are visible
  without it.
- The construction-safety contract's release rule still holds: this is no production or security
  boundary until storage, its fault model and an outside review are done.
