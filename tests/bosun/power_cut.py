#!/usr/bin/env python3
"""Bosun's Locker and the power: what a power cut can leave on the disk, and whether the database opens from it.

    power_cut.py [CAPSTAN] [--native] [--full]      Linux only

--native builds the program without a C compiler (Linux x86-64); --full cuts the opening of every database that a cut
left, not of a few.

disk_recorder.c writes down everything a real program (locker_disk_program.cap) does to its directory: the runtime's own
system calls, in order, with the bytes. From that this works out what could be on the disk had the power gone after each
call, taking no more for granted than POSIX does:

  - what was written to a file is there only once the file was flushed; before that the file may be empty, cut short,
    zeros or whole;
  - a name that was made, moved or removed is so only once its directory was flushed; before that each such change may
    have reached the disk or not, whatever became of those before it and after it.

Each different result is put in a directory of its own, and a new run of the program must open the database there, find
every commit that was reported as applied, and every row that anybody was shown; find no half of a commit; and then
commit, shorten the log and open it again. Where the power went before the database was reported as made, making it
must work.

The runs: one program that makes a database and one that uses it; a program killed at each moment when something was not
yet flushed, and another that then opens the database; and the opening of a database that a power cut left. The same for
a program whose actors share the database through a LockerKeeper (locker_keeper_program.cap); and that program with each
of its changes to the disk in turn reported to it as failed, although it was done.

This is a model of the disk. It says nothing about a drive that reports a flush it has not done.
"""
import hashlib
import itertools
import os
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LIBRARIES = ["lib/seachest/api.cap", "lib/std/text.cap", "lib/std/encoding.cap", "lib/std/count.cap", "lib/bosun/locker.cap"]
PROGRAM = [*LIBRARIES, "tests/bosun/bank.cap", "tests/bosun/locker_disk_program.cap"]
ACTORS = [*LIBRARIES, "lib/bosun/locker_keeper.cap", "tests/bosun/bank.cap", "tests/bosun/locker_keeper_program.cap"]
ACTORS_WORDS = ("1000", "3", "6", "4")  # the row before its first, tellers, rounds, and commits between two shortenings
COMMITS = 6
ACTORS_COMMITS = 12     # of 3 tellers with 6 rounds each, of which 2 only read
MOST_PENDING = 10       # changes of names not yet flushed at one moment: 2 to this power results
SECOND_CUTS = 12        # databases that a cut left, whose opening is itself cut


class Fail(Exception):
    pass


class File:
    def __init__(self):
        self.now, self.safe = b"", None         # as a program reads it; as it was last flushed

    def after_cut(self):
        """What a power cut can make of it."""
        if self.now == self.safe:
            return [self.now]
        kept = self.safe or b""
        return list(dict.fromkeys([kept, self.now, self.now[:len(self.now) // 2], bytes(len(self.now))]))


class Folder:
    def __init__(self):
        self.now, self.safe, self.pending = {}, {}, []      # names; names once flushed; changes since then


def change(names, step):
    kind, name, thing = step
    if kind == "add":
        names[name] = thing
    elif kind == "remove":
        names.pop(name, None)
    else:                                                   # move: one step, both names in one directory
        names.pop(name, None)
        names[thing[0]] = thing[1]


class Disk:
    """The directory that the recorded program works in. Everything in it at first is flushed."""

    def __init__(self, tree):
        self.root = self.build(tree)

    def build(self, tree):
        d = Folder()
        for name, thing in tree.items():
            if isinstance(thing, dict):
                d.now[name] = self.build(thing)
            else:
                d.now[name] = File()
                d.now[name].now = d.now[name].safe = thing
        d.safe = dict(d.now)
        return d

    def find(self, path):
        at = self.root
        for part in [] if path == "." else path.split("/"):
            at = at.now[part]
        return at

    def step(self, line):
        what, path, *more = line.split("\t")
        if what == "sync":
            thing = self.find(path)
            if isinstance(thing, File):
                thing.safe = thing.now
            else:
                thing.safe, thing.pending = dict(thing.now), []
            return
        if what == "write":
            f, at, data = self.find(path), int(more[0]), bytes.fromhex(more[1])
            f.now = f.now[:at].ljust(at, b"\0") + data + f.now[at + len(data):]
            return
        where, _, name = path.rpartition("/")
        d = self.find(where or ".")
        if what in ("create", "mkdir"):
            step = ("add", name, File() if what == "create" else Folder())
        elif what in ("remove", "rmdir"):
            step = ("remove", name, None)
        elif what in ("move", "link"):
            to, _, new = more[0].rpartition("/")
            if to != where:
                raise Fail(f"the program moved a file between directories, which this does not model: {line}")
            step = ("move", name, (new, d.now[name])) if what == "move" else ("add", new, d.now[name])
        else:
            raise Fail(f"the program did something to the disk that this does not model: {line}")
        change(d.now, step)
        d.pending.append(step)

    def pending(self):
        def count(d):
            return len(d.pending) + sum(count(x) for x in d.now.values() if isinstance(x, Folder))
        return count(self.root)

    def after_cut(self):
        """Every tree that a power cut now can leave."""
        if self.pending() > MOST_PENDING:
            raise Fail(f"{self.pending()} changes were not flushed at one moment")
        return self.trees(self.root)

    def trees(self, d):
        seen = []
        for kept in itertools.product((False, True), repeat=len(d.pending)):
            names = dict(d.safe)
            for step, there in zip(d.pending, kept):
                if there:
                    change(names, step)
            if names in seen:
                continue
            seen.append(names)
            choices = [self.trees(x) if isinstance(x, Folder) else x.after_cut() for x in names.values()]
            for contents in itertools.product(*[list(c) for c in choices]):
                yield dict(zip(names, contents))


def write_tree(tree, path):
    os.mkdir(path)
    for name, thing in tree.items():
        inner = os.path.join(path, name)
        if isinstance(thing, dict):
            write_tree(thing, inner)
        else:
            with open(inner, "wb") as f:
                f.write(thing)


def read_tree(path):
    out = {}
    for e in os.scandir(path):
        if e.is_dir():
            out[e.name] = read_tree(e.path)
        else:
            with open(e.path, "rb") as f:
                out[e.name] = f.read()
    return out


def mark(tree):
    """The same for trees that are the same."""
    h = hashlib.sha256()
    for name in sorted(tree):
        thing = tree[name]
        h.update(name.encode() + (b"/" + mark(thing) if isinstance(thing, dict) else b":" + hashlib.sha256(thing).digest()))
    return h.digest()


def in_told(line):
    return (line.split("\t") + ["", ""])[1].split("/")[0] == "told"


class Promise:
    """What the programs have said so far."""

    def __init__(self):
        self.made, self.rows, self.position = False, {}, 0

    def hear(self, line):
        word = line.split()
        if line == "made":
            self.made = True
        elif word[0] == "applied":
            self.rows[int(word[1])] = int(word[2])
            self.position = max(self.position, int(word[3]))
        elif word[0] == "position":     # a program was given the database, so from now on it is there
            self.made = True
            self.position = max(self.position, int(word[1]))
        elif word[0] == "row":
            if word[1] != "0":
                self.rows[int(word[1])] = int(word[2])
        else:
            raise Fail(f"a program said: {line}")

    def told(self, line):
        """Actors tell each other with a file in told/, which is said when it gets its name."""
        what, _, *more = line.split("\t")
        if what not in ("move", "link"):
            return
        word = os.path.basename(more[0])[:-4].split("-")
        if word[0] == "applied":
            self.hear(" ".join(word))
        elif word[0] == "read":         # as many commits as the count that was read are there
            self.hear(f"position {word[2]}")

    def copy(self):
        p = Promise()
        p.made, p.rows, p.position = self.made, dict(self.rows), self.position
        return p


class Test:
    def __init__(self, tmp, program, actors):
        self.actors = actors
        self.tmp, self.program, self.images, self.runs, self.moments = tmp, program, {}, 0, 0
        self.recorder = os.path.join(tmp, "recorder")
        subprocess.run([os.environ.get("CC", "cc"), "-O1", "-o", self.recorder, os.path.join(HERE, "disk_recorder.c")], check=True)

    def launch(self, *words, program=None):
        return [sys.executable, "-I", "-S", os.path.join(ROOT, "bin/capstan-launch"), "--command-words", "1", program or self.program, *words]

    def record(self, home, last, *words):
        """Run the program on home and give what it did; killed after `last` changes, if that is not 0; if it is below
        0, that change is reported as failed. Words that begin with a number are for the program of actors."""
        want, program = [137 if last > 0 else 0], self.program
        if words[0].isdigit():
            program = self.actors
            os.makedirs(os.path.join(home, "told"), exist_ok=True)
            if last < 0:
                want = [0, 3, 4]        # it went on, stopped, or could not open the database
        self.runs += 1
        log = os.path.join(self.tmp, f"log{self.runs}")
        r = subprocess.run([self.recorder, log, home, str(last), *self.launch(home, *words, program=program)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
        shutil.rmtree(os.path.join(home, "told"), ignore_errors=True)
        if r.returncode not in want:
            raise Fail(f"{words}: status {r.returncode}\n{r.stdout}")
        with open(log) as f:
            lines = f.read().splitlines()
        os.unlink(log)
        return lines

    def record_on(self, tree, last, *words, keep=False):
        """The same on a new directory that holds tree; with keep, leave it as self.home."""
        self.home = os.path.join(self.tmp, "again")
        write_tree(tree, self.home)
        lines = self.record(self.home, last, *words)
        if not keep:
            shutil.rmtree(self.home)
        return lines

    def unflushed(self, tree, *words):
        """After how many changes that run leaves a change of names that is not flushed."""
        disk, moments = Disk(tree), []
        for n, line in enumerate((x for x in self.record_on(tree, 0, *words) if not x.startswith("say\t") and not in_told(x)), 1):
            disk.step(line)
            if disk.pending():
                moments.append(n)
        return moments

    def play(self, disk, promise, lines, story, look=True):
        """Take the recorded lines one by one; with look, keep all that a power cut after each could leave ("end": after
        the last)."""
        said = ""
        for n, line in enumerate([""] + lines):
            if line.startswith("say\t"):
                said += bytes.fromhex(line[4:]).decode()
                *whole, said = said.split("\n")
                for one in whole:
                    if not one.startswith("refused "):
                        promise.hear(one)
            elif in_told(line):
                promise.told(line)
            elif line:
                disk.step(line)
            if look is True or look and n == len(lines):
                self.moments += 1
                for tree in disk.after_cut():
                    # The same tree again, later: by then more may have been promised of it.
                    self.images[mark(tree)] = (tree, promise.copy(), f"{story}, power cut after line {n}: {line[:90]}")

    def check(self):
        """Open every database that was kept, and look for what was promised of it."""
        images = list(self.images.values())
        parts = [images[i::4] for i in range(4)]
        with ThreadPoolExecutor(4) as pool:
            bad = [x for part in pool.map(self.check_some, range(4), parts) for x in part]
        if bad:
            raise Fail(f"{len(bad)} of {len(images)} databases that a power cut could leave are not whole. The first:\n" + "\n".join(bad[:3]))
        return len(images)

    def check_some(self, part, images):
        if not images:
            return []
        home = os.path.join(self.tmp, f"part{part}")
        os.makedirs(os.path.join(home, "images"))
        names = {}
        for i, (tree, promise, story) in enumerate(images):
            name = f"{i:06d}-{promise.position}" if promise.made else f"{i:06d}-new"
            names[name] = (promise, story)
            write_tree(tree, os.path.join(home, "images", name))
        r = subprocess.run(self.launch(home, "recover"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
        shutil.rmtree(home)
        *found, end = ("\n" + r.stdout).split("\nimage ")
        found.append(end)
        bad = []
        for text in found[1:]:
            name, *lines = text.splitlines()
            promise, story = names.pop(name)
            why = self.wrong(promise, [x for x in lines if x not in ("end", "made")])
            if why:
                bad.append(f"{story}\n  {why}\n  " + "\n  ".join(lines[:12]))
        if r.returncode != 0 or names or not r.stdout.endswith("\nend\n"):
            bad.append(f"the program stopped with status {r.returncode}, {len(names)} databases not looked at\n{r.stdout[-500:]}")
        return bad

    def wrong(self, promise, lines):
        shows, applied = [], 0
        for line in lines:
            word = line.split()
            if word[0] == "position":
                shows.append((int(word[1]), {}))
            elif word[0] == "row" and shows:
                shows[-1][1][int(word[1])] = int(word[2])
            elif word[0] == "applied":
                applied += 1
            else:
                return line
        if len(shows) != 2 or applied != 1:
            return "the database could not be used"
        for position, rows in shows:
            total = rows.pop(0, 0)
            if position != total or sorted(rows.values()) != list(range(1, total + 1)):
                return "half of a commit is there"
            if any(rows.get(row) != count for row, count in promise.rows.items()):
                return "a commit that somebody was told of is not there"
        return "" if shows[1][0] == shows[0][0] + 1 else "the commit after the power cut is not there"


def run(t, full):
    # A program that makes a database, and one that uses it.
    home = os.path.join(t.tmp, "home")
    os.mkdir(home)
    disk, promise = Disk({}), Promise()
    t.play(disk, promise, t.record(home, 0, "make"), "made")
    fresh = read_tree(home)
    t.play(disk, promise, t.record(home, 0, "short", "100000", str(COMMITS)), "used")

    # The user killed at each moment when something was not flushed, and another program after it.
    for n in t.unflushed(fresh, "short", "100000", str(COMMITS)):
        disk, promise = Disk(fresh), Promise()
        promise.made = True
        first = t.record_on(fresh, n, "short", "100000", str(COMMITS), keep=True)
        t.play(disk, promise, first, "", look=False)
        t.play(disk, promise, t.record(t.home, 0, "short", "200000", "1"), f"killed after change {n}, then used by another program")
        shutil.rmtree(t.home)
    # The program that makes the database killed so, and another program that makes it then.
    for n in t.unflushed({}, "make"):
        disk, promise = Disk({}), Promise()
        t.play(disk, promise, t.record_on({}, n, "make", keep=True), "", look=False)
        if not os.path.exists(os.path.join(t.home, "starts", "0" * 10 + ".log")):
            t.play(disk, promise, t.record(t.home, 0, "make"), f"making it killed after change {n}, then made by another program")
        t.play(disk, promise, t.record(t.home, 0, "short", "200000", "1"), f"making it killed after change {n}, then used by another program")
        shutil.rmtree(t.home)
    # Actors that share the database: used, killed at each such moment, and with each change reported as failed.
    disk, promise = Disk(fresh), Promise()
    promise.made = True
    lines = t.record_on(fresh, 0, *ACTORS_WORDS)
    t.play(disk, promise, lines, "used by actors")
    if len(promise.rows) != ACTORS_COMMITS:
        raise Fail(f"actors: {len(promise.rows)} commits were told, {ACTORS_COMMITS} expected")
    for n in t.unflushed(fresh, *ACTORS_WORDS):
        disk, promise = Disk(fresh), Promise()
        promise.made = True
        t.play(disk, promise, t.record_on(fresh, n, *ACTORS_WORDS, keep=True), "", look=False)
        t.play(disk, promise, t.record(t.home, 0, "short", "200000", "1"), f"actors killed after change {n}, then used by another program")
        shutil.rmtree(t.home)
    for n in range(1, 1 + sum(not x.startswith("say\t") and not in_told(x) for x in lines)):
        disk, promise = Disk(fresh), Promise()
        promise.made = True
        t.play(disk, promise, t.record_on(fresh, -n, *ACTORS_WORDS), f"actors, change {n} reported as failed", look="end")
    count = t.check()

    # A power cut while a database that a power cut left is opened.
    left = sorted(t.images.items())
    t.images = {}
    random.Random(1).shuffle(left)
    left = [x for _, x in left if x[1].made]
    for tree, promise, story in left if full else left[:SECOND_CUTS]:
        disk, promise = Disk(tree), promise.copy()
        t.play(disk, promise, t.record_on(tree, 0, "short", "300000", "1"), f"{story}; opened again")
    return count + t.check()


def main():
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    capstan = words[0] if words else os.path.join(ROOT, "bin/capstan")
    if not sys.platform.startswith("linux"):
        print("Bosun's Locker, power cuts: not run, the recorder needs Linux")
        return
    with tempfile.TemporaryDirectory() as tmp:
        how = ["native", "--x64"] if "--native" in sys.argv else ["build"]
        programs = [(PROGRAM, os.path.join(tmp, "program")), (ACTORS, os.path.join(tmp, "actors"))]
        for files, program in programs:
            r = subprocess.run([capstan, *how, "--strict", *[os.path.join(ROOT, p) for p in files], "-o", program], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if r.returncode != 0:
                sys.exit(r.stdout)
        try:
            t = Test(tmp, *[program for _, program in programs])
            images = run(t, "--full" in sys.argv)
        except Fail as e:
            sys.exit(f"power cuts: {e}")
    print(f"Bosun's Locker: {images} different disks that a power cut can leave, at {t.moments} moments, all open with every commit")


if __name__ == "__main__":
    main()
