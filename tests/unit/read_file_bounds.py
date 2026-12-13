#!/usr/bin/env python3
"""Byte-boundary behaviour of dir_read(d, path, max) (read_file() before SINK-TYPES-PATHS-V0.1), natively
and under stage 0.

    read_file_bounds.py CAPSTANC CC [CFLAGS...]

Covers FIFOs with no writer and with an idle live writer, /dev/zero,
exact/over-limit regular files, directories and invalid limits. Non-regular
sources must be rejected before reading: a byte ceiling is not a deadline.
"""
import os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Decision 18: a program reaches the files its command line names only through the directories
# bin/capstan-launch opens and passes. launched(cmd) runs cmd (its program is all of cmd) so.
def launched(cmd):
    return [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch"), "--command-words", str(len(cmd))] + cmd
PROGRAM = """void show(string label, Tainted? t) {
    if (let s = t) { println(label + ": " + int_to_str(s.len()) + " bytes"); } else { println(label + ": none"); }
}
int main() {
    if (let d = host_arg_directory(0, "read")) {
        show("fifo", dir_read(d, "fifo", 1048576));
        show("exact", dir_read(d, "ten", 10));
        show("over", dir_read(d, "ten", 9));
        show("empty limit", dir_read(d, "empty", 0));
        show("explicit limit", dir_read(d, "ten", 1048576));
        show("directory", dir_read(d, "sub", 1048576));
        show("bad limit", dir_read(d, "ten", -1));
    }
    return 0;
}
"""
WANT = """fifo: none
exact: 10 bytes
over: none
empty limit: 0 bytes
explicit limit: 10 bytes
directory: none
"""


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    with tempfile.TemporaryDirectory() as d:
        fifo = os.path.join(d, "fifo")
        os.mkfifo(fifo)
        with open(os.path.join(d, "ten"), "wb") as f:
            f.write(b"0123456789")
        open(os.path.join(d, "empty"), "wb").close()
        os.mkdir(os.path.join(d, "sub"))
        cap = os.path.join(d, "rf.cap")
        with open(cap, "w") as f:
            f.write(PROGRAM)
        subprocess.run([capstanc, "build", "-o", cap[:-4] + ".c", cap], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([cc] + flags + [cap[:-4] + ".c", "-o", cap[:-4]], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "bootstrap/capstan0.py"), cap[:-4] + ".py", cap], check=True)
        for label, cmd in (("native", launched([cap[:-4]]) + [d]), ("stage 0", launched([sys.executable, "-I", cap[:-4] + ".py"]) + [d])):
            for idle_writer in (False, True):
                # O_RDWR keeps a FIFO writer present but idle. This used to hang
                # when the native runtime cleared O_NONBLOCK before calling fread().
                keeper = os.open(fifo, os.O_RDWR | os.O_NONBLOCK) if idle_writer else None
                try:
                    try:
                        p = subprocess.run(cmd, capture_output=True, timeout=5)
                    except subprocess.TimeoutExpired:
                        print(f"FAIL {label}: dir_read blocked on a FIFO (idle_writer={idle_writer})")
                        return 1
                finally:
                    if keeper is not None:
                        os.close(keeper)
                if p.stdout.decode() != WANT or p.returncode != 101 or b"CWE-789" not in p.stderr:
                    print(f"FAIL {label}: exit {p.returncode}\n{p.stdout.decode()}{p.stderr.decode()}")
                    return 1
        try:
            p = subprocess.run([capstanc, "check", "/dev/zero"], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            print("FAIL compiler hung reading /dev/zero")
            return 1
        if p.returncode != 1:
            print(f"FAIL compiler on /dev/zero: exit {p.returncode}")
            return 1
    print("dir_read rejects non-regular sources before reading; idle FIFO, byte limits and directories tested natively and under stage 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
