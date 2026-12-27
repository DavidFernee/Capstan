#!/usr/bin/env python3
"""The approver at work: python3 -I tests/helm/approve.py ROOT CAPSTANC [QEMU]

This boots kernel/approve_image.cap on the ARM board. The approver is the real program (kernel/approver.cap), with the real exchange
between a machine and a phone. SIMULATED: the person, who presses when the test's kernel says so, and both phones, which live in
the approver's own memory. No picture is drawn. The desktop behaves as if somebody had taken it over.
  - Without a press of the person's, nothing is asked. A message that is no question gets no.
  - An administrator's phone opens the one site that it showed, for the next start of the window.
  - A guest's phone, and the way out, open nothing, and after two such answers no question is taken.
  - Something else than an answer on the radio changes nothing.
  - The desktop never gets the approver's screen, a start of the window or the network program's door.
"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PHONE = ["seachest/api", "schooner/phone"]
TEXT = ["std/text"]
PROGRAMS = {"approve_desktop": TEXT, "approver": TEXT + PHONE + ["schooner/approver"], "approve_network": TEXT + PHONE, "approve_visitor": []}


def shown(site, before):
    return ["approver: draws: %s, in place of [%s]" % (site, before)]


def phone(site):
    return ["approver: the phone shows: " + site]


# The first is drawn, but the screen that it is on never comes up.
SAID = (["approver: ready"] + shown("one.example", "") + ["desktop: without a press: no, no", "desktop: One.example: no", "desktop: 127.0.0.1: no"] +
        shown("noise.example", "") + phone("noise.example") + ["network: start 1 may reach noise.example", "desktop: noise.example: yes"] +
        shown("no.example", "noise.example") + ["desktop: no.example: no"] +
        shown("one.example", "noise.example") + phone("one.example") + ["network: start 2 may reach one.example", "desktop: one.example: yes"] +
        shown("guest.example", "one.example") + phone("guest.example") + ["desktop: guest.example: no"] +
        shown("no.example", "one.example") + ["desktop: no.example: no", "desktop: one.example: no", "desktop: closed: yes", "desktop: could: 0", "desktop: done"])


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    board = Board("arm", *sys.argv[3:])
    with tempfile.TemporaryDirectory() as tmp:
        def built(job):
            name, sources, kind = job
            image = os.path.join(tmp, name)
            status, out = run(capstanc, "native", kind, *board.flags, "-o", image, "--rt", os.path.join(root, "lib", "native", "rt.cap"), *sources)
            if status != 0:
                sys.exit("building %s: %s" % (name, out[-3000:]))
            return image

        def sources(name, libraries):
            own = [name] + (["approver_test_ways"] if name == "approver" else [])
            return [os.path.join(root, "kernel", n + ".cap") for n in own] + [os.path.join(root, "lib", n + ".cap") for n in libraries]
        with ThreadPoolExecutor(4) as pool:
            images = list(pool.map(built, [(n + ".cap", sources(n, l), "--program") for n, l in PROGRAMS.items()]))
        kernel = built(("kernel", [os.path.join(root, "kernel", "approve_image.cap")] + images, "--kernel"))
        status, said = board.start(kernel)
    lines = [line for line in said.splitlines() if line.split(":")[0] in ("approver", "desktop", "network", "window")]
    if status != 0 or lines != SAID or "approve image: done" not in said:
        first = next((i for i, (a, b) in enumerate(zip(lines + [""], SAID + [""])) if a != b), len(SAID))
        print("it ended with %s, and line %d should be %s; the kernel said:\n%s" % (status, first + 1, (SAID + ["nothing"])[first], said[-3000:]))
        return 1
    print("the approver opened 2 sites for an administrator's simulated phone, and none for a guest's, for the way out or for a desktop that had been taken over")
    return 0


if __name__ == "__main__":
    sys.exit(main())
