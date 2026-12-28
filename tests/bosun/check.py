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
   copy of it whose only difference is that three declarations are exported (OPENED), and the four
   fields of the first are public (DEVICE).
4. Runs several programs on one real directory at once, kills some of them at random, and checks
   that every commit they reported is there and that no update was lost.
"""
import concurrent.futures, glob, os, random, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = [os.path.join(ROOT, p) for p in ("lib/seachest/api.cap", "lib/std/text.cap", "lib/std/encoding.cap", "lib/bosun/locker.cap", "tests/bosun/bank.cap")]
CHECKER = os.path.join(ROOT, "verification/bosuns_locker_history.cap")
PROGRAMS = [("locker_tests.cap", []), ("locker_history_tests.cap", [CHECKER]), ("locker_recovery_tests.cap", [])]
MIN_REJECTS = 24
LOCKER = os.path.join(ROOT, "lib/bosun/locker.cap")
OPENED = ("struct LkDevice {", "LockerCreated<D> lk_create_on<D>(", "LockerOpened<D> lk_open_on<D>(")
DEVICE = ("fn(string, string, Tainted) -> int make;", "fn(string, int) -> Tainted? read;", "fn(string) -> List<Tainted>? list;", "fn(string) -> int remove;")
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


def reject(capstan, path):
    with open(path) as f:
        first = f.readline().strip()
    if not first.startswith("// expect: "):
        return f"{path}: no expectation"
    want = first[len("// expect: "):]
    code, out = run([capstan, "check", "--strict", *BASE, path])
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
        jobs = [pool.submit(disk, capstan, tmp), pool.submit(processes, capstan, tmp)]
        jobs += [pool.submit(test, capstan, n, x) for n, x in PROGRAMS]
        jobs += [pool.submit(reject, capstan, p) for p in rejects]
        bad = [m for m in (j.result() for j in jobs) if m]
    if bad:
        sys.exit("\n".join(bad))
    print(f"Bosun's Locker: {len(PROGRAMS) + 2} test programs pass, {len(rejects)} misuses do not compile")


if __name__ == "__main__":
    main()
