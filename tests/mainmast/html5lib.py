"""Scores Mainmast's tree builder on html5lib's tree-construction tests.

    python3 -I tests/mainmast/html5lib.py TREE_DUMP DIRECTORY [-v]

DIRECTORY is html5lib's tests/testdata/tree-construction (MIT licence; in html5lib 1.1's source
archive). Tests that need scripts to run (#script-on, and the scripted directory) are left out."""
import pathlib, re, subprocess, sys

def cases(path):
    for block in ("\n" + path.read_bytes().decode("utf-8", "surrogatepass")).split("\n#data\n")[1:]:
        parts, name = {"data": []}, "data"
        for line in block.split("\n"):
            if line in ("#errors", "#new-errors", "#document-fragment", "#script-on", "#script-off", "#document") and (name != "document"):
                name = line[1:]; parts[name] = []
            else: parts[name].append(line)
        yield "\n".join(parts["data"]), parts

def tidy(text):         # attributes sorted, as the tests have them
    lines, run = [], []
    for line in text:
        if re.match(r"\| +[^\s\"<][^=]*=\"", line): run.append(line); continue
        lines += sorted(run); run = []
        lines.append(line)
    return lines + sorted(run)

def unescape(text):     # what escape_log wrote
    raw = re.sub(rb"\\(\\|x[0-9a-f]{2})", lambda m: b"\\" if m[1] == b"\\" else bytes([int(m[1][1:], 16)]), text.encode())
    return raw.decode("utf-8", "replace")

tool, where = sys.argv[1], pathlib.Path(sys.argv[2])
todo, feed = [], b""
for f in sorted(where.glob("*.dat")):
    for data, parts in cases(f):
        if "script-on" in parts: continue
        inside = (parts.get("document-fragment") or ["-"])[0]
        space = 0
        for k, prefix in ((1, "svg "), (2, "math ")):
            if inside.startswith(prefix): space, inside = k, inside[len(prefix):]
        page = data.encode("utf-8", "replace")
        want = [l for l in "\n".join(parts["document"]).rstrip("\n").split("\n")]
        joined = []
        for l in want:
            if l.startswith("| ") : joined.append(l)
            elif joined: joined[-1] += "\n" + l
        todo.append((f.name, data, inside, tidy(joined)))
        feed += b"%d %d %s\n" % (len(page), space, inside.encode()) + page
run = subprocess.run([tool], input=feed, stdout=subprocess.PIPE)
got = run.stdout.decode("utf-8", "replace").split("=====\n")
# html5lib 1.1 is from 2020. Since then the standard changed what these do inside a drawing or a
# formula: an HTML tag there leaves it even when only a fragment is being read.
OLDER = {("<nobr>X", "path"), ("<font color></font>X", "path"), ("<div></div>", "annotation-xml"), ("<div></div>", "math"),
         ("<div><h1>X</h1></div>", "svg"), ("<div></div>", "svg")}
good, files, older = 0, {}, 0
for i, (name, data, inside, want) in enumerate(todo):
    have = tidy([unescape(l) for l in got[i].split("\n") if l]) if i < len(got) - 1 else ["(stopped)"]
    if (data, inside) in OLDER and name == "foreign-fragment.dat": older += 1; continue
    ok = have == want
    good += ok; a, b = files.get(name, (0, 0)); files[name] = (a + ok, b + 1)
    if not ok and "-v" in sys.argv: print("----", name, repr(data), inside, "\nwant", *want, "\nhave", *have, sep="\n")
for name, (a, b) in files.items():
    if a < b: print(f"{name}: {a} of {b}")
count = len(todo) - older
print(f"{good} of {count} trees as the standard has them, {older} older than the standard left out; exit {run.returncode}")
sys.exit(good != count or run.returncode != 0)
