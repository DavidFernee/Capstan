"""The eye of each mooring line is rope: it changes shape in the air, keeps its length, goes over its bollard and stays round it."""
import subprocess, sys
from pathlib import Path
K = Path(__file__).resolve().parents[1]; R = K.parents[1]; B = K / "build"; B.mkdir(exist_ok=True)
S = subprocess.check_output([sys.executable, K / "sources.py", "throwing"], text=True).split()
subprocess.run([R / "build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B / "throwing-native", *S], cwd=R, check=True); (B / "throwing-native").chmod(0o755)
subprocess.run([R / "build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", B / "throwing.c", *S], cwd=R, check=True); subprocess.run(["cc", "-O2", "-std=gnu11", "-w", f"-I{R}/runtime", B / "throwing.c", "-o", B / "throwing-c"], check=True)
a = subprocess.check_output([B / "throwing-native"], text=True); assert a == subprocess.check_output([B / "throwing-c"], text=True), "builds differ"
def ok(c, m):
    assert c, "FAIL: " + m; print("PASS:", m)
L = [l.split() for l in a.splitlines()]; rope = [int(l[1]) for l in L if l[0] == "rope"][0]; E = {(int(l[1]), int(l[2])): [int(x) for x in l[3:]] for l in L if l[0] == "eye"}
ok(len(E) == 16 and all(v[0] > 40 for v in E.values()), "four lines at each of four berthings and lettings go, every one with its eye on a bollard")
ok(all(v[1] == 0 for v in E.values()), f"and round it at every one of {sum(v[0] for v in E.values())} moments, from being put on to being taken off")
ok(all(v[5] < rope * 1.08 for v in E.values()), f"rope does not stretch: {rope} mm round, and never more than {max(v[5] for v in E.values())}")
T = [v for (e, i), v in E.items() if e in (1, 3) and i != 1]
ok(all(v[2] > 5 and v[3] < 550 and v[4] - v[3] > 200 for v in T), f"in the air it opens and shuts, from {min(v[3] for v in T) / 1000:.2f} to {max(v[4] for v in T) / 1000:.2f} as wide as it is long")
print("ALL PASS")
