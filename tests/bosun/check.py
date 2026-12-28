#!/usr/bin/env python3
"""Bosun's Locker, the transactional core (lib/bosun/locker.cap).

    check.py [CAPSTAN]          CAPSTAN defaults to bin/capstan

1. Runs the three test programs: behaviour, every interleaving of small transactions against the
   independent strict-serializability checker, and the log cut and damaged at every byte.
2. Checks that each program in reject/ does not compile, for the reason its first line gives:
   these are the misuses the module promises cannot be written. The error must be on a line of
   that program, so a fault in the library is never taken for the refusal.
3. Runs the database in a directory on a disk that the test plays, which fails, crashes or lets
   another program in at every operation. The module lets no program supply a disk, so this links a
   copy of it whose only difference is that four declarations are exported (OPENED), and the
   fields of LkDevice are public (DEVICE).
4. Runs several programs on one real directory at once, kills some of them at random, and checks
   that every commit they reported is there and that no update was lost.
5. Runs one program whose actors share a database through a LockerKeeper, with several numbers of
   worker threads and orders of messages; kills it at random moments, and opens the database in
   another program meanwhile. What it told anybody must be there.
"""
import concurrent.futures, glob, os, random, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = [os.path.join(ROOT, p) for p in ("lib/seachest/api.cap", "lib/std/text.cap", "lib/std/encoding.cap", "lib/bosun/locker.cap", "tests/bosun/bank.cap")]
CHECKER = os.path.join(ROOT, "verification/bosuns_locker_history.cap")
PROGRAMS = [("locker_tests.cap", []), ("locker_history_tests.cap", [CHECKER]), ("locker_recovery_tests.cap", [])]
MIN_REJECTS = 26
KEEPER = os.path.join(ROOT, "lib/bosun/locker_keeper.cap")
SHAPES = [(1, 1, 30, 0), (2, 3, 30, 7), (4, 8, 25, 1), (4, 24, 8, 5), (3, 8, 25, 4)]    # threads, tellers, rounds, shorter
KEEPER_KILLS, KEEPER_TAKEN = 10, 4
LOCKER = os.path.join(ROOT, "lib/bosun/locker.cap")
OPENED = ("struct LkFolders {", "struct LkDevice {", "LockerCreated<D> lk_create_on<D>(", "LockerOpened<D> lk_open_on<D>(")
DEVICE = ("LkFolders? real;", "fn(string, string, Tainted) -> int make;", "fn(string, int) -> Tainted? read;", "fn(string) -> List<Tainted>? list;", "fn(string) -> int remove;")
WORKERS, ROUNDS, KILLS = 3, 12, 12


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
    return r.returncode, r.stdout


def test(capstan, name, extra):
    code, out = run([capstan, "test", "--strict", *BASE, *extra, os.path.join(HERE, name)])
    return "" if code == 0 and ", 0 failed" in out else f"{name}: status {code}\n{out}"


def disk(capstan, tmp):
    with open(LOCKER) as f:
        text = f.read()
    for line in OPENED:
        if text.count("\n" + line) != 1:
            return f"locker.cap: {line!r} is not there once"
        text = text.replace("\n" + line, "\nexport " + line)
    for field in DEVICE:
        if text.count("\n    " + field) != 1:
            return f"locker.cap: {field!r} is not there once"
        text = text.replace("\n    " + field, "\n    public " + field)
    copy = os.path.join(tmp, "locker.cap")
    with open(copy, "w") as f:
        f.write(text)
    base = [copy if p == LOCKER else p for p in BASE]
    code, out = run([capstan, "test", "--strict", *base, os.path.join(HERE, "locker_disk_tests.cap")])
    return "" if code == 0 and ", 0 failed" in out else f"locker_disk_tests.cap: status {code}\n{out}"


def processes(capstan, tmp):
    program, home = os.path.join(tmp, "program"), os.path.join(tmp, "home")
    os.mkdir(home)
    code, out = run([capstan, "build", "--strict", *BASE, os.path.join(HERE, "locker_disk_program.cap"), "-o", program])
    if code != 0:
        return f"locker_disk_program.cap: status {code}\n{out}"
    launch = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin/capstan-launch"), "--command-words", "1", program, home]
    code, out = run(launch + ["make"])
    if code != 0 or out != "made\n":
        return f"making a database: status {code}\n{out}"
    logs, live, started = [], {}, 0

    def start():
        nonlocal started
        started += 1
        log = open(os.path.join(tmp, f"log{started}"), "w+")
        logs.append(log)
        live[started] = subprocess.Popen(launch + ["work", str(started), str(ROUNDS)], stdout=log, stderr=log)

    # A kill at a random moment is not repeatable; the disk that the test plays covers each moment.
    for _ in range(WORKERS):
        start()
    for _ in range(KILLS):
        time.sleep(random.uniform(0.02, 0.25))
        victim = random.choice(list(live))
        live[victim].kill()
        live.pop(victim).wait()
        start()
    for p in live.values():
        p.wait(timeout=600)
    applied, finished = {}, 0
    for log in logs:
        log.seek(0)
        last = 0
        for line in log.read().splitlines():
            word = line.split()
            if word[0] == "applied" and len(word) == 4:
                applied[int(word[1])] = int(word[2])
                if int(word[3]) <= last:
                    return f"a program's positions went back: {line}"
                last = int(word[3])
            elif word[0] == "finished":
                finished += 1
            elif word[0] != "unknown" and not (word[0] == "refused" and "another program" in line):
                return f"a program said: {line}"
        log.close()
    if finished < WORKERS:
        return f"{finished} programs finished, at least {WORKERS} expected"
    code, out = run(launch + ["show"])
    lines = [x.split() for x in out.splitlines()]
    rows = {int(x[1]): int(x[2]) for x in lines if x[0] == "row"}
    total = rows.pop(0, 0)
    if code != 0 or not applied:
        return f"showing the database: status {code}, {len(applied)} commits applied\n{out[:2000]}"
    if any(rows.get(row) != count for row, count in applied.items()):
        return "a commit that was reported as applied is not in the database"
    if sorted(rows.values()) != list(range(1, total + 1)) or lines[0] != ["position", str(total)]:
        return "an update was lost, or took effect twice"
    left = [n for d, _, names in os.walk(home) for n in names if n.startswith(".")]
    if left:
        return f"unfinished files were left: {left}"
    return ""


def told(home):
    """What the actors were told: the commits by row, the highest count anybody read, and who finished."""
    applied, seen, finished = {}, 0, set()
    for name in os.listdir(os.path.join(home, "told")):
        if not name.endswith(".log") or name.startswith("."):
            continue                            # a file that a kill left unfinished tells nobody
        word = name[:-4].split("-")
        if word[0] == "applied":
            applied[int(word[1])] = int(word[2])
            seen = max(seen, int(word[3]))
        elif word[0] == "read":
            seen = max(seen, int(word[2]))
        else:
            finished.add(int(word[1]))
    return applied, seen, finished


def keepers(capstan, tmp):
    program, other = os.path.join(tmp, "actors"), os.path.join(tmp, "other")
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        builds = [([*BASE[:-1], KEEPER, BASE[-1], os.path.join(HERE, "locker_keeper_program.cap")], program),
                  ([*BASE, os.path.join(HERE, "locker_disk_program.cap")], other)]
        for code, out in pool.map(lambda b: run([capstan, "build", "--strict", *b[0], "-o", b[1]]), builds):
            if code != 0:
                return f"locker_keeper_program.cap: status {code}\n{out}"
    launch = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin/capstan-launch"), "--command-words", "1"]
    runs = [(shape, "") for shape in SHAPES] + [(SHAPES[2], "kill")] * KEEPER_KILLS + [(SHAPES[4], "take")] * KEEPER_TAKEN
    used, home = 0, ""
    for i, ((threads, tellers, rounds, shorter), end) in enumerate(runs):
        # The kills go on with one database, so that each opens what the one before it left.
        if end != "kill" or runs[i - 1][1] != "kill":
            home = os.path.join(tmp, f"shared{i}")
            os.makedirs(os.path.join(home, "told"))
            code, out = run([*launch, other, home, "make"])
            if code != 0 or out != "made\n":
                return f"making a database: status {code}\n{out}"
        env = dict(os.environ, CAPSTAN_WORKERS=str(threads), CAPSTAN_SCHED_SEED=str(i + 1))
        p = subprocess.Popen([*launch, program, home, str(i + 1), str(tellers), str(rounds), str(shorter)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        want = [0]
        if end:
            # Not at a fixed time, but once it is under way.
            soon = time.time() + 60
            while p.poll() is None and time.time() < soon and not any(n.startswith(f"applied-{i + 1}0") for n in os.listdir(os.path.join(home, "told"))):
                time.sleep(0.001)
            time.sleep(random.uniform(0, 0.05))
        if end == "kill":
            p.kill()
            want = [0, -9]
        elif end == "take":
            code, out = run([*launch, other, home, "short", "9", "2"])
            want = [0, 3]
            if code != 0 or not out.startswith("position "):
                p.kill()
                p.wait()
                return f"opening a database that actors use: status {code}\n{out[:2000]}"
            found = int(out.split()[1])
        out = p.communicate(timeout=300)[0]
        what = f"actors, run {i + 1} ({threads} threads, {tellers} tellers, {end or 'to the end'})"
        if p.returncode not in want or out:
            return f"{what}: status {p.returncode}\n{out[:2000]}"
        used += p.returncode != 0
        applied, seen, finished = told(home)
        if end == "take" and seen > found:
            return f"{what}: somebody was told of position {seen}, after another program opened the database at {found}"
        if p.returncode == 0 and i + 1 not in finished:
            return f"{what}: ended before all was done"
        code, out = run([*launch, other, home, "show"])
        lines = [x.split() for x in out.splitlines()]
        rows = {int(x[1]): int(x[2]) for x in lines if x[0] == "row"}
        total = rows.pop(0, 0)
        if code != 0 or lines[0] != ["position", str(total)] or sorted(rows.values()) != list(range(1, total + 1)):
            return f"{what}: an update was lost, or took effect twice: status {code}\n{out[:2000]}"
        if seen > total or any(rows.get(row) != count for row, count in applied.items()):
            return f"{what}: somebody was told of a commit that is not in the database"
        if not end and (total != tellers * sum(n % 3 != 1 for n in range(rounds)) or len(applied) != total):
            return f"{what}: {total} commits, {len(applied)} told"
    return "" if used else "no program of actors was interrupted while it worked"


def reject(capstan, path):
    with open(path) as f:
        text = f.read()
    first = text.split("\n")[0].strip()
    more = [KEEPER] if "\nactor struct " in text else []
    if not first.startswith("// expect: "):
        return f"{path}: no expectation"
    want = first[len("// expect: "):]
    code, out = run([capstan, "check", "--strict", *BASE, *more, path])
    name = os.path.basename(path)
    if code == 0:
        return f"{name}: compiled, but {want} was expected"
    if any(name + ":" in line and "error" in line and want in line for line in out.splitlines()):
        return ""
    return f"{name}: {want} was expected\n{out}"


def main():
    capstan = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "bin/capstan")
    rejects = sorted(glob.glob(os.path.join(HERE, "reject", "*.cap")))
    if len(rejects) < MIN_REJECTS:
        sys.exit(f"only {len(rejects)} programs in reject/, at least {MIN_REJECTS} expected")
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(disk, capstan, tmp), pool.submit(processes, capstan, tmp), pool.submit(keepers, capstan, tmp)]
        jobs += [pool.submit(test, capstan, n, x) for n, x in PROGRAMS]
        jobs += [pool.submit(reject, capstan, p) for p in rejects]
        bad = [m for m in (j.result() for j in jobs) if m]
    if bad:
        sys.exit("\n".join(bad))
    print(f"Bosun's Locker: {len(PROGRAMS) + 3} test programs pass, {len(rejects)} misuses do not compile")


if __name__ == "__main__":
    main()
