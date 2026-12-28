# RFC: What a sign-in sees of Schooner's files

**Status:** draft, 28 December 2026. The rule is David's. The rules' code is written and tested (`lib/schooner/files.cap`), not
proved. Nothing uses it yet: it keeps files in memory and has no disk, screen or sign-in behind it.
**Builds on:** [files](RFC-schooner-files.md) (FS-D1 to FS-D4), first storage (`RFC-schooner-storage.md`, on #1359),
[session](RFC-schooner-session.md), [classification](../architecture/CLASSIFICATION-RFC.md)

## 1. The rule

David, 28 December 2026, by voice:

> Only files up to the level of the clearance of the context can access. So if you're only logged in under official sensitive,
> that's the only files you can see. You have to elevate your access to see the other files that are classified at a high
> classification.

> So you won't even see them in the file system. You won't know they're there.

> In terms of file space allocated in the file system, they'll know that.

| ID | Decision (David) |
|---|---|
| FV-D1 | A context sees files up to the level it is signed in at, and no others. |
| FV-D2 | To see more, a person signs in at a higher level. |
| FV-D3 | What is hidden is not mentioned: no name, no count, no refusal that says so. |
| FV-D4 | The disk space allocated is known at every level. |

## 2. How it is kept

A check that hides files must be remembered in every list, search and error message, and one that is forgotten shows them. So files lie
apart instead:

- **One shelf for each level,** each with its own tree of folders. A file's level is the shelf that it lies on.
- **A context looks only at the shelves up to its own level.** It never asks the others, so it has no answer about them to give away.
- **Each shelf has a share of the disk that is fixed** when the machine is set up. A level is full when its own share is, whatever the
  others hold, and it sees its own use, the shares and the size of the disk.
- **A screen joins the shelves.** Folders with the same name appear as one, and every file shows its level.

The fixed shares are our choice. With one shared pool, a file saved higher would change the free space below. The cost: one level can be
full while another has room, and changing the shares is not designed yet.

What follows from that:

| Case | What happens |
|---|---|
| Opening a hidden file by its name | The same answer as for a name that was never used |
| Making a file whose name a hidden one has | It works. Someone signed in higher sees both, each with its level |
| Removing a folder that holds hidden files | It works, if the folder is empty at one's own level. The hidden files stay, in the folder of that name on their own shelf |
| Search, recent files, counts | Made from the shelves that the context sees |

## 3. Changing files

A context changes files at its own level only. It reads lower ones. No request takes a level to write at.

- **Why:** otherwise a program that has read a PROTECTED file could write it into an OFFICIAL: Sensitive one. The files RFC already
  forbids that (D2). Removing or renaming a lower file from above would also be seen below.
- **The cost:** somebody signed in at PROTECTED can't correct an OFFICIAL: Sensitive letter there. They go back to that level, or make a
  copy, which is then PROTECTED.

## 4. Signing in higher

- It is a new context, made after the person is checked again on the trusted path. A context that exists never gains a level, so programs
  that are already open go on seeing what they saw.
- A program can be given less than the sign-in, never more. An assistant's task has a ceiling of its own
  ([agents](RFC-schooner-agents.md) §4).
- Leaving the higher level ends its context, with every program, folder and file that was opened in it.
- A person who isn't cleared, and a level above the machine's own, get the same refusal. The menu lists the same levels for everybody.

## 5. What the screens and other programs must do

The rule covers whatever asks the file service. These keep copies of names, so each must keep them for one level only: recent
files, notifications, previews, the clipboard, undo, the bin, language and search indexes, the assistant's memory and window titles. The
audit log is classified already (AU-D4). A screen never says "some files are hidden". It shows the level that one is signed in at, always.

## 6. On the disk

Proposed, not built. Each shelf is an area of the first storage, or several, sealed with its own key (FS-D3), names and folders included.
The storage service gets a key only when somebody signs in at that level. That needs three things that the storage lacks:

- **A key for each level.** It has one for the whole machine. A service that has held a higher key should not go on serving a lower
  level with it in memory, so it takes a storage program for each level, or a fresh start when the level is left.
- **Saves inside an area.** An area is one saved thing, replaced whole, which is too slow for a shelf of files. The proof about power cuts is
  needed again for that.
- **Sealed lengths.** Whoever holds the disk can see how long each save is.

## 7. What can still be found out

| What | Why, and what helps |
|---|---|
| How much of the disk is set aside for each level | FV-D4. It says nothing of what is there: the shares are the same on an empty machine |
| How busy the disk and processor are | The answer never depends on a hidden file, but a disk that is in use answers later. Nothing planned |
| That higher levels exist | They are the ISM's, and public |
| Whoever holds the disk sees how long each save is | §6; the contents and names are sealed |

## 8. Web sites are stricter

A Topsail site serves the files of one level only, its own (David, 28 December 2026), where a person sees everything up to theirs. Both
fit the shelves: a site gets one shelf, a sign-in gets those up to its level. `files.cap` has no such one-shelf context yet; Topsail needs one that
can't be widened.

## 9. Evidence, and what is left

`tests/schooner/files_check.py` runs 10 tests. One compares 60 pairs of machines that differ only above a sign-in's level: 4,800 requests
were answered alike, word for word, some of them refused because the share was full. Five misuses, such as making one's own context, don't compile. Thirteen planted faults were all noticed.

Left, in order:

1. A proof of the same statement for every request, from the source, as the storage proofs are made.
2. The shelves on the disk, with their keys (§6), with the three things that §6 lists.
3. The files window, and signing in higher on the trusted path.
4. Format and provenance labels (FS-D1), and keeping two people's files apart. `files.cap` has neither.
