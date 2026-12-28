#!/usr/bin/env python3
"""The plan for tests/mac/threads_and_network.pl: the programs with actors or a network connection, how each is run, and
how it must end. bundle.py packs it for a Mac.

The runs are those of tests/native/actors.py and tests/net/ (tcp_client.py, udp_client.py, address.py, sealed.py and
actors.py). With one worker and a seed a program must say exactly what it says on x86-64 here.

Usage: threads_and_network.py ROOT CAPSTANC CAPSTANC-TEST [TIMES]    runs the plan here, with programs for this machine,
which shows that the peers and the plan are right. Prints one line; exits with 0 if all is well, 1 if not.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for folder in ("native", "net"):
    sys.path.insert(0, os.path.join(ROOT, "tests", folder))
RUNTIME = os.path.join(ROOT, "lib", "native", "rt.cap")
SEEDS = (1, 2, 3, 4)
WORKERS = (2, 4, 8, 16)


def named(name, path):
    """A module by its file, since tests/native/ and tests/net/ each have an actors.py."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make(folder, capstanc, tester, macos):
    """Writes the programs, plan.json and what must be said into a folder."""
    actors, net = named("native_actors", "tests/native/actors.py"), named("net_actors", "tests/net/actors.py")
    import address
    import sealed
    import tcp_client
    import udp_client
    running = actors.running
    os.makedirs(os.path.join(folder, "programs"))
    os.makedirs(os.path.join(folder, "said"))
    plan, builds = [], []

    def program(name, compiler, *args):
        """The name of a program that will be there when all are built."""
        builds.append((name, [compiler, "native", *(["--macos"] if macos else []), "-o", os.path.join(folder, "programs", name), "--rt", RUNTIME, *args]))
        return "programs/" + name

    def add(file, args=(), env=None, status=0, has="", leaves="", given=("",), again=False, limit=60, **more):
        plan.append(dict(file=file, args=list(args), env=env or {}, status=status, has=has, leaves=leaves, input=given, again=again, limit=limit, **more))

    # Actors, as tests/native/actors.py runs them.
    seeded = []
    for path in sorted(os.path.join(ROOT, "tests/actors", f) for f in os.listdir(os.path.join(ROOT, "tests/actors")) if f.startswith("run_") and f.endswith(".cap")):
        name = os.path.basename(path)[:-len(".cap")]
        file = program(name, capstanc, "--stdlib", running.STDLIB, path)
        text, (status, has) = running.standard_input(path), running.expected(path)
        given = "open" if text is running.OPEN else [text[:3], text[3:9], text[9:]]
        must = dict(status=status, has=has, leaves=" ".join(running.leaves(path)), given=given)
        for env in actors.ways(name, text):
            add(file, env={**actors.ONE, **env}, **must)
            if "CAPSTAN_SCHED_SEED" not in env:
                for workers in WORKERS:
                    add(file, env={**env, "CAPSTAN_WORKERS": str(workers)}, again=True, **must, **({"any": True} if name in running.ORDERED else {}))
        if text is not running.OPEN:
            seeded.append((name, path, text, dict(must, has="")))

    def reference(one):
        """What the program says on x86-64 with each seed."""
        name, path, text, must = one
        made, runs = os.path.join(folder, name + ".here"), []
        error = actors.build_native(capstanc, RUNTIME, path, made)
        if error:
            raise SystemExit(f"{name}: {error}")
        for seed in SEEDS:
            env = {**actors.ONE, **actors.TRACE, "CAPSTAN_SCHED_SEED": str(seed)}
            status, said, _ = running.run_with([made], env, text)
            with open(os.path.join(folder, "said", f"{name}.{seed}"), "w", encoding="utf-8", newline="") as f:
                f.write(said)
            runs.append((env, dict(must, status=status), f"said/{name}.{seed}"))
        os.remove(made)
        return name, runs

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for name, runs in pool.map(reference, seeded):
            for env, must, said in runs:
                add("programs/" + name, env=env, same=said, **must)

    # The network, over both families.
    with tempfile.TemporaryDirectory() as tmp:
        for six in (True, False):
            end, extra = ("", []) if six else ("_ipv4", ["--net-ipv4"])

            def source(path, six=six, end=end):
                """The test's source, or the same over IPv4."""
                if six:
                    return path
                changed = os.path.join(tmp, os.path.basename(path))
                with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                    text = f.read().replace("host_udp(", "host_udp4(").replace("host_tcp(", "host_tcp4(")
                with open(changed, "w", encoding="utf-8") as f:
                    f.write(text)
                return changed
            for kind, module in (("tcp", tcp_client), ("udp", udp_client)):
                file = program(f"{kind}_client{end}", tester, "--privileged-tests", *extra, *tcp_client.LIBS, f"tests/net/{kind}_client{end}.cap")
                for scenario in module.SCENARIOS:
                    add(file, [scenario], has="ok " + scenario, peer=[kind, scenario, six], six=six)
            file = program("issue" + end, capstanc, *extra, "tests/net/issue.cap" if six else address.issue_variant(tmp))
            add(file, [x for case in address.expected(not six) for x in case], has="issue: ")
            relayed = dict(has="ok", peer=["relay", "", six], six=six)
            add(program("sealed" + end, capstanc, *extra, *sealed.FILES, source("tests/net/sealed.cap")), **relayed)
            client = "tests/net/actor_client.cap" if six else tcp_client.ipv4_variant("actor_client", "host_tcp(given<NetAddress>(")
            client = program("actor_client" + end, tester, "--privileged-tests", *extra, *tcp_client.LIBS, client)
            ends = program("actor_sealed" + end, capstanc, "--strict", *extra, *sealed.FILES, "lib/net/sealed_actor.cap", source("tests/net/actor_sealed.cap"))
            busy = program("actor_busy" + end, capstanc, "--strict", *extra, source("tests/net/actor_busy.cap"))
            peers = {"order": "echo", "alone": "echo", "revoke": "silent", "stop": "silent"}
            ways = [{}, {"CAPSTAN_WORKERS": "1"}, net.CHECKED, dict(net.CHECKED, CAPSTAN_WORKERS="8")] + [dict(net.CHECKED, CAPSTAN_SCHED_SEED=str(s)) for s in net.SEEDS]
            for env in ways:
                several = "CAPSTAN_SCHED_SEED" not in env and env.get("CAPSTAN_WORKERS") != "1"
                add(ends, env=env, again=several, **dict(relayed, has=""))
                for scenario in net.SCENARIOS:
                    if scenario == "silent" and "CAPSTAN_SCHED_SEED" in env:        # a clock of its own, which does not wait for the peer
                        continue
                    own = {k: v for k, v in env.items() if scenario != "big" or k != "CAPSTAN_GC_STRESS"}
                    add(client, [scenario], env=own, again=several, peer=["tcp", peers.get(scenario, scenario), six], six=six)
            add(busy, env=net.BUSY, again=True, peer=["tcp", "silent", six], six=six)
        add(program("pick", capstanc, "lib/net/address.cap", "tests/net/pick.cap"), has="ok pick")

        def build(one):
            name, command = one
            done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            if done.returncode != 0:
                raise SystemExit(f"{name} is not built:\n{done.stdout}{done.stderr}")
            os.chmod(os.path.join(folder, "programs", name), 0o755)

        with ThreadPoolExecutor(os.cpu_count()) as pool:
            list(pool.map(build, builds))
    with open(os.path.join(folder, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=0, sort_keys=True)
    return len(plan)


def main():
    if not shutil.which("perl"):
        print("perl is not installed")
        return 3
    capstanc, tester = os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    with tempfile.TemporaryDirectory() as tmp:
        make(tmp, capstanc, tester, False)
        return subprocess.run(["perl", os.path.join(ROOT, "tests/mac/threads_and_network.pl"), *sys.argv[4:]], cwd=tmp, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
