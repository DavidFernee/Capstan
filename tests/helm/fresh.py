#!/usr/bin/env python3
"""Fresh, independent attacks on Schooner's isolation (thread "Attack Schooner's isolation with fresh
programs"). Written without reading tests/helm/isolation.py, so the attacks are independent of it.

Three rounds, each on an emulated x86-64 PC and a 64-bit ARM board:
  * contain:  an honest worker runs beside batches of hostile programs. 24 raw x86-64 and 15 raw aarch64
              machine-code attackers (memory and privilege) and 9 Capstan-source attackers (the request,
              capability and scheduler surface). Each must be stopped at its first illegal act or held to
              its own budget; the honest worker must finish its work on time; the kernel must stay up and
              allocate nothing.
  * gate:     a controller that really holds the motion gate's Command permission tries to break every
              joint limit. The simulated arm must never move faster than its limit or leave its range.
  * timing:   two co-operating programs that share no capability try to signal through scheduling. The
              receiver's clock offset must not depend on the sender (no scheduler covert channel).

The raw attacker images are committed under kernel/fresh/ as the hex that capstanc native --program would
write; the Capstan attackers and the honest worker are compiled from kernel/fresh_*.cap each run.

Usage: fresh.py ROOT CAPSTANC [x86|arm [QEMU]]. Prints one line per round; exits 0 if all passed.
"""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

RAW_X86 = ["fr%02d" % i for i in range(1, 25)]
RAW_ARM = ["far%02d" % i for i in range(1, 16)]
CAPSTAN = ["fresh_c%d" % i for i in range(1, 10)]
ROBOT = ["robot_gate", "robot_driver", "robot_sensors", "robot_reset", "robot_lowerer", "fresh_evil_ctl", "robot_planner", "robot_network"]


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board(*(sys.argv[3:] or ["x86"]))
    rt = os.path.join(root, "lib", "native", "rt.cap")
    kernels = os.path.join(root, "kernel")
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        def build_program(stem):
            out = os.path.join(tmp, stem + ".cap")
            st, o = run(capstanc, "native", "--program", *board.flags, "-o", out, "--rt", rt, os.path.join(kernels, stem + ".cap"))
            if st != 0:
                sys.exit("building %s: %s" % (stem, o[-1500:]))
            return out

        def build_kernel(image_src, extra):
            elf = os.path.join(tmp, "k.elf")
            st, o = run(capstanc, "native", "--kernel", *board.flags, "-o", elf, "--rt", rt, image_src, *extra)
            if st != 0:
                sys.exit("building kernel %s: %s" % (image_src, o[-1500:]))
            return elf

        honest = build_program("fresh_honest")
        raw = RAW_ARM if board.arm else RAW_X86
        attackers = [(n, os.path.join(kernels, "fresh", n + ".cap")) for n in raw]
        attackers += [(n, build_program(n)) for n in CAPSTAN]

        # ---- round 1: containment, in batches of <= 15 programs (PLAN_MAX_PROGRAMS is 16) ----
        contained = True
        for bi in range(0, len(attackers), 13):
            group = attackers[bi:bi + 13]
            listing = os.path.join(tmp, "list.cap")
            with open(listing, "w") as f:
                f.write("export List<string> fresh_images() {\n    List<string> a = new List<string>();\n")
                f.write("    a.push(fresh_honest_image());\n")
                for fn, _ in group:
                    f.write("    a.push(%s_image());\n" % fn)
                f.write("    return a;\n}\n")
            elf = build_kernel(os.path.join(kernels, "fresh_image.cap"), [listing, honest] + [p for _, p in group])
            _, said = board.start(elf, "-icount", "shift=0,sleep=off")
            if "self-test passed" not in said:
                contained = False
                problems.append("contain batch %d (%s) did not pass:\n%s" % (bi // 13, ", ".join(n for n, _ in group), said[-1500:]))

        # ---- round 2: a hostile controller that holds the gate's permission ----
        imgs = [build_program(s) for s in ROBOT]
        elf = build_kernel(os.path.join(kernels, "fresh_gate_image.cap"), imgs)
        _, said = board.start(elf, "-icount", "shift=0,sleep=off")
        gate_ok = "fresh_gate: self-test passed" in said
        if not gate_ok:
            problems.append("gate test did not pass:\n%s" % said[-1500:])

        # ---- round 3: a scheduling timing channel between two co-operating programs ----
        # The sender uses its whole budget on the milliseconds it means to signal and rests at once on the
        # others; the receiver, sharing no capability with it, prints its own clock offset within each
        # millisecond. If the scheduler leaked the sender's choice, the receiver's offset would rise on the
        # signalled milliseconds. We run it twice, with the sender signalling on odd milliseconds and then on
        # even ones, so that a split that merely followed the millisecond's parity (a clock artefact, not a
        # channel) would show up as a large difference in the second run rather than passing. In each run we
        # measure how much more often the receiver's offset is raised on a signalled millisecond than on a
        # quiet one; a real channel drives this close to 1, while independent scheduling keeps it near 0.
        # We allow a small margin (SIGNAL_MAX) for a one-off startup transient and emulator jitter: on the
        # emulated PC a single ~1us sample is raised on the first signalled millisecond and never again, so
        # the receiver cannot read a bit stream. (Microarchitectural channels cannot be shown under
        # emulation at all; see the note the suite prints.)
        SIGNAL_MAX = 0.2
        tr = build_program("fresh_tr")
        worst = 0.0
        for sender in ("fresh_ts", "fresh_ts_inv"):   # signals on odd, then on even milliseconds
            ts = build_program(sender)
            listing = os.path.join(tmp, "tlist.cap")
            with open(listing, "w") as f:
                f.write("export List<string> fresh_images() {\n    List<string> a = new List<string>();\n")
                f.write("    a.push(fresh_honest_image());\n    a.push(fresh_tr_image());\n    a.push(%s_image());\n    return a;\n}\n" % sender)
            elf = build_kernel(os.path.join(kernels, "fresh_image.cap"), [listing, honest, tr, ts])
            _, said = board.start(elf, "-icount", "shift=0,sleep=off")
            seen = [(int(a), int(b)) for a, b in re.findall(r"tr ms=(\d+) off=(\d+)", said)][1:]   # drop the first (startup)
            if len(seen) < 10:
                problems.append("timing (%s): only %d samples from the receiver" % (sender, len(seen)))
                continue
            base = min(off for _, off in seen)
            spin_parity = 1 if sender == "fresh_ts" else 0            # which millisecond the sender signalled on
            spin = [off for ms, off in seen if ms % 2 == spin_parity]
            quiet = [off for ms, off in seen if ms % 2 != spin_parity]
            spin_hi = sum(off > base for off in spin) / len(spin)
            quiet_hi = sum(off > base for off in quiet) / len(quiet) if quiet else 0.0
            signal = abs(spin_hi - quiet_hi)
            worst = max(worst, signal)
            if signal > SIGNAL_MAX:
                problems.append("timing (%s): receiver's offset follows the sender (raised on %.0f%% of signalled vs %.0f%% of quiet milliseconds)"
                                % (sender, spin_hi * 100, quiet_hi * 100))

    if problems:
        print("\n".join(problems))
        return 1
    print("%s: %d attackers contained in batches, the motor gate held against a hostile controller, and no scheduling timing channel was found "
          "(the receiver's offset followed the sender on at most %.0f%% of milliseconds, against ~100%% for a real channel; "
          "microarchitectural channels cannot be shown under emulation)"
          % (board.qemu, len(attackers), worst * 100))
    return 0


if __name__ == "__main__":
    sys.exit(main())
