"""Writes lib/mainmast/entities.cap: HTML's 2,231 named character references, from Python's copy
of the standard's table (html.entities.html5)."""
import html.entities, pathlib

rows, line = [], ""
for name, value in sorted(html.entities.html5.items()):
    entry = name + " " + "+".join("%x" % ord(c) for c in value) + " "
    if len(line) + len(entry) > 150:
        rows.append(line); line = ""
    line += entry
rows.append(line)
out = ["// Written by tools/mainmast/entities.py: do not edit. HTML's named character references, sorted:",
       "// a name, a space, its one or two code points in hexadecimal, a space.", "",
       "export List<string> entity_rows() {", "    List<string> l = new List<string>();"]
out += ['    l.push("%s");' % r for r in rows] + ["    return l;", "}", ""]
(pathlib.Path(__file__).resolve().parents[2] / "lib/mainmast/entities.cap").write_text("\n".join(out))
