#!/usr/bin/env python3
"""Where the SP 800-90B restart sanity check's X_max is, in a restart data set.

    restart_xmax.py RESTART_BIN [ROWS COLUMNS]

RESTART_BIN is the restart matrix NIST's ea_restart reads (default 1,000 x 1,000, row by
row): each row is one restart (a new process), each column the same position after start.
The sanity check (SP 800-90B §3.1.4.3) takes, for every row and every column, the count of
its most common value, and fails when the largest, X_max, exceeds a cutoff derived from
H_I. ea_restart prints X_max but not where it is, which is what tells a cause apart: a high
row count is one restart that ran unusually steadily, and a high column count is one position
after start-up (often the first few) that is predictable across restarts.

Prints X_max for rows and for columns, with the row or column, the value and its count, and
the five highest columns. Used by .github/workflows/seachest-entropy.yml.
"""
import collections, sys


def main(argv):
    if len(argv) not in (2, 4):
        print(__doc__)
        return 2
    rows, cols = (int(argv[2]), int(argv[3])) if len(argv) == 4 else (1000, 1000)
    with open(argv[1], "rb") as f:
        data = f.read()
    if len(data) != rows * cols:
        print("restart data holds %d samples, not %d x %d" % (len(data), rows, cols))
        return 1

    def most(seq):
        value, count = collections.Counter(seq).most_common(1)[0]
        return count, value

    row_max = max((most(data[i * cols:(i + 1) * cols]) + (i,) for i in range(rows)), key=lambda t: (t[0], -t[2]))
    col_counts = [most(data[j::cols]) + (j,) for j in range(cols)]
    col_max = max(col_counts, key=lambda t: (t[0], -t[2]))
    print("X_r = %d: row (restart) %d, value %d" % (row_max[0], row_max[2], row_max[1]))
    print("X_c = %d: column (position after start) %d, value %d" % (col_max[0], col_max[2], col_max[1]))
    print("X_max = %d, in %s" % (max(row_max[0], col_max[0]), "a row" if row_max[0] >= col_max[0] else "a column"))
    top = sorted(col_counts, key=lambda t: (-t[0], t[2]))[:5]
    print("highest columns: " + ", ".join("position %d: value %d x %d" % (j, v, c) for c, v, j in top))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
