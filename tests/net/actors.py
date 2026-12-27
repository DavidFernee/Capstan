#!/usr/bin/env python3
"""Network operations of actors (concurrency plan, step P5), end to end.

tests/net/actor_client.cap connects, sends and receives over TCP without ever waiting, against the
peers of tests/net/tcp_client.py, and tests/net/actor_sealed.cap exchanges authenticated datagrams
through the attacking relay of tests/net/sealed.py. Each runs on its own, and with the runtime's law
checks, a collection at every allocation, several scheduler seeds, and one and several workers. Then each of a few faults put
into the runtime must be noticed (MUTANTS).

With --native both are built without a C compiler, on the runtime in lib/native/rt.cap. With --once each
scenario runs once, with one worker, and that is all: for tests/coverage.py, whose programs are slow.

Usage: actors.py [--once] capstanc capstanc-test cc [cflags...]
       actors.py --native capstanc capstanc-test
"""
import concurrent.futures, os, platform, socket, subprocess, sys, tempfile, time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sealed
import tcp_client

ROOT = tcp_client.ROOT
SCENARIOS = ["echo", "refused", "silent", "noread", "oversized", "close", "order", "revoke", "stop", "alone", "big"]
CHECKED = {"CAPSTAN_SCHED_VERIFY": "1", "CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_GEN_VERIFY": "1", "CAPSTAN_GC_VERIFY": "1"}
SEEDS = (1, 2, 3)
BUSY = {"CAPSTAN_WORKERS": "4"}      # actor_busy.cap is about what several workers do at once
# A fault, and a run that must fail with it.
MUTANTS = (
    ("poll() says that a stream is ready and nobody listens", "j->polled->revents) j->ready = 1;", "j->polled->revents) j->ready = 0;", "echo"),
    ("a send starts again after a part of it", "cap_tcp_send_step(s, j->data, &j->off)", "cap_tcp_send_step(s, j->data, &(int64_t){0})", "big"),
    ("the last to send goes first", "    if (n->last) n->last->next = j; else", "    if (n->last && j->kind == CAP_NET_JOB_SEND) { j->next = n->first->next; n->first->next = j; cap_nnets++; return 0; } else", "order"),
    ("a deadline passes unnoticed", "        *n = 0;\n        return late;", "        *n = 0;\n        return false;", "silent"),
    ("a stream closed meanwhile is not noticed", "    int64_t st = cap_net_check(s, s->kind);\n    bool late", "    int64_t st = 0;\n    bool late", "revoke"),
    ("an actor stops and its operations stay", "    cap_net_cancel(a);\n    if (a->pending)", "    if (a->pending)", "stop"),
    ("a stream in use is not kept", "        cap_heap_root(a->heap, (void **)&k->host);\n", "", "alone"),
)
# The same for the native runtime.
NATIVE_MUTANTS = (
    ("poll() says that a stream is ready and nobody listens", ">>> 48) != 0) { j.ready = true; }", ">>> 48) != 0) { j.ready = false; }", "echo"),
    ("a send starts again after a part of it", "        j.off += r;\n", "        if (r == data.len()) { j.off += r; }\n", "big"),
    ("the last to send goes first", "    if (let last = n.last) { last.next = j; } else { n.first = j; }\n    n.last = j;\n",
     "    if (let last = n.last) { if (kind == RT_ACT_N_SEND) { j.next = last.next; if (let f = n.first) { j.next = f.next; f.next = j; } return rt_actor_started(RT_ACT_STARTED); } last.next = j; } else { n.first = j; }\n    n.last = j;\n", "order"),
    ("a deadline passes unnoticed", "    bool late = now >= j.due;\n", "    bool late = now < 0;\n", "noread"),
    ("a deadline to receive passes unnoticed", "    if (size == 0 && now < j.due) { return false; }\n", "    if (size == 0) { return false; }\n", "silent"),
    ("a stream closed meanwhile is not noticed", "    if (rt_net_check(s, s.kind) != 0) { size = -1; }\n", "", "revoke"),
    ("an actor stops and its operations stay", "    rt_actor_net_cancel(w, a);\n", "", "stop"),
    ("a stream in use is not kept", "    rt_mark_word(rt_word(RT_D_HELD), stack);\n", "", "alone"),
    ("what poll() left behind is kept for the streams passed over", "        rt_actor_stream_polled(polls, n, false); ", "        if (w.asleep) { rt_actor_stream_polled(polls, n, false); } ", "busy"),
)


class Peer(tcp_client.Peer):
    """The peers of tcp_client.py, and one that reads slowly and answers only what is right."""

    def serve(self, c):
        if self.scenario != "big":
            return super().serve(c)
        want, got = ",".join(map(str, range(150000))).encode() * 7, bytearray()
        c.settimeout(5)
        try:
            time.sleep(0.2)
            while len(got) < len(want):
                part = c.recv(1 << 18)
                if not part:
                    return
                got += part
                time.sleep(0.002)
            c.sendall(b"pong" if got == want else b"ping")
            self.stop.wait(10)
        except OSError:
            pass


def main():
    native, once, mac = sys.argv[1:2] == ["--native"], sys.argv[1:2] == ["--once"], sys.argv[1:2] == ["--mac"]
    native = native or mac
    args = sys.argv[2:] + ["cc"] if native else sys.argv[1 + once:]
    if len(args) < 3:
        sys.exit(__doc__)
    capstanc, tester, cc, cflags = args[0], args[1], args[2], args[3:]
    if platform.system() != "Linux":
        print("net actors: Linux only; skipped")
        return
    # Over IPv6, or in a --net-ipv4 build where the kernel has no IPv6.
    six = tcp_client.ipv6_loopback()
    family, extra = (socket.AF_INET6, []) if six else (socket.AF_INET, ["--net-ipv4"])
    cflags += [] if six else ["-DCAPSTAN_NET_IPV4=1"]
    four = tcp_client.ipv4_variant("actor_client", "host_tcp(given<NetAddress>(")
    with tempfile.TemporaryDirectory() as tmp:
        sources = tcp_client.LIBS + ["tests/net/actor_client.cap" if six else four]
        if native:
            client, source = tcp_client.build_native(tester, tmp, sources, "actor_client", extra)
        else:
            client, source = tcp_client.build_c(tester, cc, cflags, tmp, sources, "actor_client", extra)
        end, ends = os.path.join(tmp, "actor_sealed"), "tests/net/actor_sealed.cap"
        if not six:
            text = open(os.path.join(ROOT, ends)).read()
            ends = end + ".cap"
            open(ends, "w").write(text.replace("host_udp(", "host_udp4("))
        busy, busies = os.path.join(tmp, "actor_busy"), "tests/net/actor_busy.cap"
        if not six:
            text = open(os.path.join(ROOT, busies)).read()
            busies = busy + ".cap"
            open(busies, "w").write(text.replace("host_tcp(", "host_tcp4("))

        def build(files, out, rt="lib/native/rt.cap"):
            if native:
                return [[capstanc, "native", "--strict", *extra, "-o", out, "--rt", rt] + files, ["chmod", "700", out]]
            return [[capstanc, "build", "--strict", *extra, "-o", out + ".c"] + files, [cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), out + ".c", "-o", out]]
        cmds = build(sealed.FILES + ["lib/net/sealed_actor.cap", ends], end) + build([busies], busy)
        for cmd in cmds:
            r = tcp_client.run(cmd)
            if r.returncode != 0:
                sys.exit(f"actor_sealed or actor_busy does not compile:\n{r.stdout}{r.stderr}")
        runs = [(name, env) for name in SCENARIOS + ["sealed"] for env in [{}, {"CAPSTAN_WORKERS": "1"}, CHECKED, dict(CHECKED, CAPSTAN_WORKERS="8")] + [dict(CHECKED, CAPSTAN_SCHED_SEED=str(s)) for s in SEEDS]
                # In a seeded run timers go by a clock of their own, which does not wait for the peer.
                if not (name == "silent" and "CAPSTAN_SCHED_SEED" in env)] + [("busy", BUSY)] * 3
        if once:
            runs = [(name, {"CAPSTAN_WORKERS": "1", "CAPSTAN_SCHED_VERIFY": "1"}) for name in SCENARIOS + ["sealed"]]

        def go(name, env, exe=client):
            env = dict(os.environ, **env)
            if name == "big":
                env.pop("CAPSTAN_GC_STRESS", None)       # it makes 150,000 strings, each a collection
            if name == "sealed":
                relay = sealed.Relay(family)
                try:
                    return subprocess.run([end] + [tcp_client.peer_text(family, port) for port in relay.ports], capture_output=True, text=True, timeout=60, env=env)
                finally:
                    relay.close()
            if name == "busy" and exe == client:
                exe = busy
            peer = Peer({"order": "echo", "alone": "echo", "revoke": "silent", "stop": "silent", "busy": "silent"}.get(name, name), family)
            try:
                named = [] if name == "busy" else [name]
                return subprocess.run([exe, *named, tcp_client.peer_text(family, peer.port)], capture_output=True, text=True, timeout=20, env=env)
            finally:
                peer.close()

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for (name, env), r in zip(runs, pool.map(lambda one: go(*one), runs)):
                if r.returncode != 0:
                    trace = go(name, dict(env, CAPSTAN_SCHED_TRACE="1"))
                    sys.exit(f"{name} {env}: exit {r.returncode}\n{r.stdout}{r.stderr}\n{trace.stderr[-3000:]}")

        if once:
            print(f"net actors: {len(runs)} scenarios, once each")
            return
        if mac:
            print(f"net actors in programs for a Mac: {len(runs)} runs with law checks, collections and seeds")
            return
        mutants = NATIVE_MUTANTS if native else MUTANTS
        whole = ("lib", "native", "rt.cap") if native else ("runtime", "capstan_actors.h")

        def broken(k):
            what, old, new, name = mutants[k]
            runtime = open(os.path.join(ROOT, *whole)).read()
            if runtime.count(old) != 1:
                sys.exit(f"the fault '{what}' no longer fits the runtime")
            d = os.path.join(tmp, f"m{k}")
            os.mkdir(d)
            changed = os.path.join(d, whole[-1])
            open(changed, "w").write(runtime.replace(old, new))
            exe = os.path.join(d, "client")
            cmd = [cc, "-I", d] + cflags + ["-I", os.path.join(ROOT, "runtime"), source, "-o", exe]
            if native:
                cmd = [tester, "native", "--privileged-tests", *extra, "-o", exe, "--rt", changed] + (sources if name != "busy" else [busies])
            r = tcp_client.run(cmd)
            if r.returncode != 0:
                sys.exit(f"the fault '{what}' does not compile:\n{r.stdout}{r.stderr}")
            os.chmod(exe, 0o700)
            try:
                return go(name, BUSY if name == "busy" else CHECKED, exe).returncode != 0
            except subprocess.TimeoutExpired:
                return True

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for k, noticed in enumerate(pool.map(broken, range(len(mutants)))):
                if not noticed:
                    sys.exit(f"nothing noticed that {mutants[k][0]}")
    print(f"net actors{' in native programs' if native else ''}: {len(SCENARIOS)} TCP scenarios over {'IPv6' if six else 'IPv4'} and authenticated datagrams through an attacking relay, {len(runs)} runs "
          f"with law checks, collections and seeds; {len(mutants)} faults in the runtime noticed")


if __name__ == "__main__":
    main()
