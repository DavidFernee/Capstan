#!/usr/bin/env python3
"""Generate lib/hol/storage_ops.cap: where kernel/storage/areas.cap puts things on the chip, as HOL terms
read from its source. lib/hol/storage.cap proves about these terms that no two areas ever meet, and
lib/hol/power_cut.cap that a power cut never spoils a save.

The terms are about area i, which begins at sector `first i` and has `len i` sectors of `sec` words:
  place    the word of the chip that offset o of the area is; o < len i * sec was checked
  sector   the sector of the chip that sector e of the area is; e < len i was checked
  next     where the area after it begins
  begin    where the first area begins
  root     the word of the area where root s begins, with sectors of w words
  cells    the word of the area where half h begins, with k sectors in each half

They only say something about the running code because of what this tool refuses:
  - a source in which the chip is touched anywhere but in the functions named in TOUCHES. For an area that is
    done in three, each of which asks `area_place` or `area_sector` first and does nothing if the
    answer is -1. The rest touch only the heads, in the first two sectors, and are held to their text;
  - one in which an area could be made anywhere but in `lay_out`, or changed afterwards;
  - one in which a request could use another area than that of the client who asks;
  - one in which a save is written, or a root read, in any other way than lib/hol/power_cut.cap is about: the other root
    loses its mark first and is erased; then the other half is erased and written; then the new root, all but its mark;
    and its mark last. Between these the chip is told to settle.
Each function that these rest on is compared word for word with the text here (comments and spacing aside), except for
the four expressions that become the terms. So a change to one of them has to be read by a person, who changes this too.

usage: hol_storage_check.py ROOT            write the file
       hol_storage_check.py ROOT --check    exit 1 if the file is not what this would write
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_gate_ops import without_strings  # noqa: E402

SOURCE = "kernel/storage/areas.cap"
OUTPUT = "lib/hol/storage_ops.cap"


class Refused(Exception):
    pass


# What each function must be, with <name> where an expression is read into a term, and TEXT for any string.
TEXT = {
    "area_sectors": "{ return ROOT_SECTORS + 2 * a.half; }",
    "area_place": """{
        if (offset < 0 || offset >= area_sectors(a) * shape.sector_words) { return -1; }
        return <place>; }""",
    "area_sector": """{
        if (sector < 0 || sector >= area_sectors(a)) { return -1; }
        return <sector>; }""",
    "area_word": """{
        int at = area_place(s.shape, a, offset);
        if (at < 0) { return BLANK; }
        return s.chip.chip_read(at); }""",
    "area_set": """{
        int at = area_place(s.shape, a, offset);
        if (at >= 0) { s.chip.chip_write(at, value); } }""",
    "area_erase": """{
        int at = area_sector(a, sector);
        if (at >= 0) { s.chip.chip_erase(at); } }""",
    "blank_words": """{
        for (int i = 0; i < words; i += 1) { if (chip.chip_read(at + i) != BLANK) { return false; } }
        return true; }""",
    "never_used": """{
        int mark = chip.chip_read(0);
        return mark != HEAD_MARK && (mark & HEAD_MARK) == HEAD_MARK && blank_words(chip, HEAD_WORDS, shape.sector_words - HEAD_WORDS) &&
            blank_words(chip, shape.sector_words, shape.sector_words); }""",
    "shape_valid": """{
        return shape.sectors > HEAD_SECTORS && shape.sectors <= STORE_MAX_SECTORS && shape.sector_words >= HEAD_WORDS &&
            shape.sector_words <= STORE_MAX_SECTOR; }""",
    "lay_out": """{
        List<StoreArea> areas = new List<StoreArea>();
        int next = <begin>;
        if (owners.len() > STORE_MAX_AREAS) { return none; }
        for (int i = 0; i < owners.len(); i += 1) {
            AreaWish w = owners[i];
            if (w.owner < 1 || w.blocks < 1 || w.blocks > STORE_MAX_BLOCKS) { return none; }
            for (int j = 0; j < i; j += 1) { if (owners[j].owner == w.owner) { return none; } }
            StoreArea a = new StoreArea{owner: w.owner, blocks: w.blocks, first: next, half: half_sectors(shape, w.blocks)};
            next += <next>;
            if (next > shape.sectors) { return none; }
            areas.push(a);
        }
        return areas; }""",
    "owned_at": """{
        for (int i = 0; i < owners.len(); i += 1) { if (owners[i].owner == owner) { return i; } }
        return -1; }""",
    "half_sectors": "{ return (blocks * CELL_WORDS + shape.sector_words - 1) / shape.sector_words; }",
    "cell_offset": "{ return <cells> + n * CELL_WORDS; }",
    "check_word": """{
        int sum = 1469598103934665603;
        for (int i = 1; i < record.len() - 1; i += 1) { sum = wrapping_mul(sum ^ record[i], 1099511628211) ^ (sum >>> 29); }
        return sum; }""",
    "record_sound": "{ return record[0] == mark && record[record.len() - 1] == check_word(record); }",
    "no_root": "{ return new SavedRoot{number: 0, slot: 1, half: 1, blocks: 0, key: new List<int>(KEY_WORDS, 0)}; }",
    "read_root": """{
        List<int> r = new List<int>();
        for (int i = 0; i < ROOT_WORDS; i += 1) { r.push(area_word(s, a, <root> + i)); }
        bool sound = record_sound(r, ROOT_MARK) && r[1] >= 1 && r[1] < STORE_MAX_NUMBER && (r[2] == 0 || r[2] == 1) &&
            r[3] >= 0 && r[3] <= a.blocks;
        if (!sound) { return no_root(); }
        SavedRoot root = new SavedRoot{number: r[1], slot: slot, half: r[2], blocks: r[3], key: new List<int>()};
        for (int i = 0; i < KEY_WORDS; i += 1) { root.key.push(r[4 + i]); }
        return root; }""",
    "last_root": """{
        SavedRoot zero = read_root(s, a, 0);
        SavedRoot one = read_root(s, a, 1);
        if (one.number > zero.number) { return one; }
        return zero; }""",
    "clear_root": """{
        if (area_word(s, a, <root>) == ROOT_MARK) { area_set(s, a, <root>, 0); }
        s.chip.chip_settle();
        area_erase(s, a, slot);
        s.chip.chip_settle(); }""",
    "write_root": """{
        List<int> r = new List<int>();
        r.push(ROOT_MARK);
        r.push(root.number);
        r.push(root.half);
        r.push(root.blocks);
        for (int i = 0; i < KEY_WORDS; i += 1) { r.push(root.key[i]); }
        r.push(0);
        r[ROOT_WORDS - 1] = check_word(r);
        for (int i = 1; i < ROOT_WORDS; i += 1) { area_set(s, a, <root> + i, r[i]); }
        s.chip.chip_settle();
        area_set(s, a, <root>, ROOT_MARK);
        s.chip.chip_settle(); }""",
    "store_begin": """{
        if (!known_client(s, who)) { return StoreAnswer.No(TEXT); }
        Client c = s.clients[who];
        if (c.last.number >= STORE_MAX_NUMBER - 1) { return StoreAnswer.No(TEXT); }
        clear_root(s, c.area, 1 - c.last.slot);
        int half = 1 - c.last.half;
        for (int i = 0; i < c.area.half; i += 1) { area_erase(s, c.area, ROOT_SECTORS + half * c.area.half + i); }
        c.saving = true;
        c.next = 0;
        return StoreAnswer.Did; }""",
    "store_write": """{
        if (!known_client(s, who)) { return StoreAnswer.No(TEXT); }
        Client c = s.clients[who];
        if (!c.saving) { return StoreAnswer.No(TEXT); }
        if (n != c.next) { return StoreAnswer.No(TEXT); }
        if (n >= c.area.blocks) { return StoreAnswer.No(TEXT); }
        if (cell.len() != CELL_WORDS) { return StoreAnswer.No(TEXT); }
        int at = cell_offset(s.shape, c.area, 1 - c.last.half, n);
        for (int i = 0; i < CELL_WORDS; i += 1) { area_set(s, c.area, at + i, cell[i]); }
        c.next += 1;
        return StoreAnswer.Did; }""",
    "store_read": """{
        if (!known_client(s, who)) { return StoreAnswer.No(TEXT); }
        Client c = s.clients[who];
        if (c.last.number == 0) { return StoreAnswer.No(TEXT); }
        if (n < 0 || n >= c.last.blocks) { return StoreAnswer.No(TEXT); }
        if (cell.len() != CELL_WORDS) { return StoreAnswer.No(TEXT); }
        int at = cell_offset(s.shape, c.area, c.last.half, n);
        for (int i = 0; i < CELL_WORDS; i += 1) { cell[i] = area_word(s, c.area, at + i); }
        return StoreAnswer.Did; }""",
    "store_finish": """{
        if (!known_client(s, who)) { return StoreAnswer.No(TEXT); }
        Client c = s.clients[who];
        if (!c.saving) { return StoreAnswer.No(TEXT); }
        if (key.len() != KEY_WORDS) { return StoreAnswer.No(TEXT); }
        s.chip.chip_settle();
        SavedRoot root = new SavedRoot{number: c.last.number + 1, slot: 1 - c.last.slot, half: 1 - c.last.half, blocks: c.next, key: new List<int>()};
        for (int i = 0; i < KEY_WORDS; i += 1) { root.key.push(key[i]); }
        write_root(s, c.area, root);
        c.saving = false;
        c.last = root;
        return StoreAnswer.Did; }""",
    "known_client": "{ return who >= 0 && who < s.clients.len(); }",
}
# Pieces that must be in a function, in this order.
PIECES = {
    "read_head": ["for (int i = 0; i < HEAD_WORDS; i += 1) { r.push(chip.chip_read(slot * shape.sector_words + i)); }",
                  "new Head{number: r[1], slot: slot,"],
    "write_head": ["int at = h.slot * shape.sector_words;", "blank_words(chip, at, HEAD_WORDS)", "chip.chip_read(at)", "chip.chip_write(at, 0)",
                   "chip.chip_erase(h.slot)", "for (int i = 1; i < HEAD_WORDS; i += 1) { chip.chip_write(at + i, r[i]); }",
                   "chip.chip_write(at, HEAD_MARK)"],
    "store_open": ["ChipShape own_shape = new ChipShape{sectors: shape.sectors, sector_words: shape.sector_words};",
                   "if (!shape_valid(shape)) { return",
                   "Head h = new Head{number: 0, slot: 1, owners: new List<AreaWish>()};",
                   "for (int slot = 0; slot < HEAD_SECTORS; slot += 1) { if (let found = read_head(chip, shape, slot)) { if (found.number > h.number) { h = found; } } }",
                   "int known = h.owners.len();",
                   "for (int j = 0; j < i; j += 1) { if (wishes[i].owner == wishes[j].owner) { return",
                   "if (let areas = lay_out(shape, h.owners)) {",
                   "new Store<T>{chip: chip, shape: own_shape, clients: new List<Client>()};",
                   "for (int i = known; i < areas.len(); i += 1) { for (int slot = 0; slot < ROOT_SECTORS; slot += 1) { clear_root(s, areas[i], slot); } }",
                   "h.slot = 1 - h.slot;",
                   "for (int i = 0; i < wishes.len(); i += 1) { StoreArea a = areas[owned_at(h.owners, wishes[i].owner)];"
                   " s.clients.push(new Client{area: a, last: last_root(s, a), saving: false, next: 0}); }"],
}
AREA = {"area_word": "chip_read", "area_set": "chip_write", "area_erase": "chip_erase"}
HEAD = {"read_head": 1, "write_head": 5, "blank_words": 1, "never_used": 1}     # and how often each touches the chip
TOUCHES = set(AREA) | set(HEAD)
FOR_AN_AREA = {"read_root", "last_root", "clear_root", "write_root"}            # they are given it as `a`
# What a name in the four expressions stands for.
NAMES = {"a.first": "first i", "shape.sector_words": "sec", "offset": "o", "sector": "e", "area_sectors(a)": "len i", "+": "+", "*": "*"}
# And in those of a save, where w and k are the words of a sector and the sectors of a half.
SAVE_NAMES = {"shape.sector_words": "w", "s.shape.sector_words": "w", "a.half": "k", "half": "h", "slot": "s", "root.slot": "s",
              "(": "(", ")": ")", "+": "+", "*": "*"}
SAVE = ("root", "cells")

TOKEN = re.compile(r"\s+|//[^\n]*|(<(?:place|sector|next|begin|root|cells)>|\d+|\w+|\+=|==|!=|<=|>=|&&|\|\||[-+*/%<>=!&|^.,;:?(){}\[\]])")


def tokens(text):
    out, at = [], 0
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise Refused(f"cannot read {text[at:at + 20]!r}")
        if m.group(1):
            out.append(m.group(1))
        at = m.end()
    return out


def functions(src):
    """Every function: its parameters and its tokens."""
    head = re.compile(r"^(?:export )?[\w<>?]+ (\w+)(?:<[^\n(]*>)?\(([^)]*)\) (\{[^\n]*\}$|\{$.*?^\})", re.S | re.M)
    out = {}
    for m in head.finditer(src):
        if m.group(1) in out:
            raise Refused(f"two functions named {m.group(1)}")
        out[m.group(1)] = (m.group(2), tokens(m.group(3)))
    declared = re.findall(r"^(?:export )?[\w<>?]+ (\w+)(?:<[^\n(]*>)?\(", src, re.M)
    if sorted(declared) != sorted(out):
        raise Refused("a function was missed: " + ", ".join(sorted(set(declared) ^ set(out))))
    return out


def term(name, toks, consts):
    text = "".join(toks)
    out = []
    while text:
        for source, hol in sorted((SAVE_NAMES if name in SAVE else NAMES).items(), key=lambda n: -len(n[0])):
            if text.startswith(source):
                out.append(hol)
                text = text[len(source):]
                break
        else:
            m = re.match(r"[A-Z_]+", text)
            if not m or m.group(0) not in consts:
                raise Refused(f"the {name} of an area is worked out in a way that this cannot read: {text}")
            out.append(str(consts[m.group(0)]))
            text = text[m.end():]
    return " ".join(out)


def compare(name, found, expected, terms, consts):
    want, at = tokens(expected), 0
    for i, w in enumerate(want):
        if w[0] == "<" and len(w) > 2:
            after = want[i + 1:i + 4]                       # the expression goes on until what has to follow it
            end = next((e for e in range(at, len(found)) if found[e:e + len(after)] == after), None)
            if end is None:
                raise Refused(f"{name} is not what the proof is about, after: {' '.join(found[max(0, at - 6):at])}")
            said = term(w[1:-1], found[at:end], consts)
            if terms.setdefault(w[1:-1], said) != said:
                raise Refused(f"{name} finds the {w[1:-1]} of an area in another place: {said}")
            at = end
            continue
        if at < len(found) and w == "TEXT" and found[at].startswith("STR_"):
            at += 1
            continue
        if at >= len(found) or found[at] != w:
            raise Refused(f"{name} is not what the proof is about, near: {' '.join(found[max(0, at - 6):at + 6])}")
        at += 1
    if at != len(found):
        raise Refused(f"{name} goes on after what the proof is about")


def holds(name, found, pieces):
    at = 0
    for p in pieces:
        want = tokens(p)
        while at + len(want) <= len(found) and found[at:at + len(want)] != want:
            at += 1
        if at + len(want) > len(found):
            raise Refused(f"{name} no longer has: {p}")
        at += len(want)


def count(toks, word):
    return sum(1 for t in toks if t == word)


def argument(toks, at, n):
    """The nth argument of the call whose name is at `at`."""
    if toks[at + 1] != "(":
        raise Refused(f"{toks[at]} is used other than by calling it")
    depth, args, now = 0, [], []
    for t in toks[at + 1:]:
        if t in "([{":
            depth += 1
            if depth == 1:
                continue
        if t in ")]}":
            depth -= 1
            if depth == 0:
                break
        if t == "," and depth == 1:
            args.append(now)
            now = []
        else:
            now.append(t)
    return "".join((args + [now])[n])


def read(src):
    src = without_strings(src)
    consts = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(?:export )?const int (\w+) = (-?\d+);", src, re.M)}
    fns = functions(src)
    terms = {}
    for name, expected in TEXT.items():
        if name not in fns:
            raise Refused(f"there is no {name}")
        compare(name, fns[name][1], expected, terms, consts)
    for name, pieces in PIECES.items():
        holds(name, fns[name][1], pieces)
    if not (consts["HEAD_SECTORS"] == 2 and consts["HEAD_WORDS"] >= 1 and consts["ROOT_SECTORS"] == 2 and consts["BLANK"] == -1):
        raise Refused("the heads have another size than the proof is about")
    if not (consts["ROOT_WORDS"] == 13 and consts["KEY_WORDS"] == 8 and consts["CELL_WORDS"] >= 1 and consts["HEAD_WORDS"] >= consts["ROOT_WORDS"]):
        raise Refused("a root has another size than the proof is about")

    # The chip is touched nowhere else, and nobody else is handed it.
    for name, (_, toks) in fns.items():
        touched = sum(count(toks, c) for c in ("chip_read", "chip_write", "chip_erase"))
        if name in AREA and not (touched == 1 and count(toks, AREA[name]) == 1):
            raise Refused(f"{name} touches the chip in another way")
        if name in HEAD and touched != HEAD[name]:
            raise Refused(f"{name} touches the chip {touched} times, not {HEAD[name]}")
        if name not in TOUCHES and touched:
            raise Refused(f"{name} touches the chip itself")
        for i, t in enumerate(toks):
            if t == "chip" and toks[i - 1] == "." and not (toks[i - 2] == "s" and toks[i + 1] == "." and toks[i + 2].startswith("chip_")):
                raise Refused(f"{name} hands on the chip")
    outside = re.sub(r"(?s)^export interface Chip.*?^}", "", src, flags=re.M)
    if len(re.findall(r"\bchip_(?:read|write|erase)\b", outside)) != sum(sum(count(t, c) for c in ("chip_read", "chip_write", "chip_erase")) for _, t in fns.values()):
        raise Refused("the chip is touched outside a function")
    if not re.search(r"^export opaque struct Store<T> \{", src, re.M) or re.search(r"^export .*\b(StoreArea|Client)\b", src, re.M):
        raise Refused("other files could change a store")

    # An area is made in one place and never changed; a shape neither.
    if len(re.findall(r"new StoreArea\{", src)) != 1 or len(re.findall(r"new Client\{", src)) != 1 or len(re.findall(r"new Store<T>\{", src)) != 1:
        raise Refused("an area, a client or a store is made in a second place")
    for field in ("first", "half", "area", "shape", "clients", "sectors", "sector_words", "chip"):
        if re.search(r"\.%s\s*(?:[-+*/|&^]|<<|>>)?=[^=]" % field, src):
            if field != "half" or re.search(r"\b(?:a|area)\.half\s*[-+*/]?=[^=]", src):
                raise Refused(f"something changes `{field}` after it was made")
    if len(re.findall(r"clients\.\w+", src)) != len(re.findall(r"clients\.len\(", src)) + 1:
        raise Refused("the list of clients is changed in another way")
    if re.search(r"clients\[[^\]]*\]\s*=[^=]", src) or re.search(r"\bareas\[[^\]]*\]\s*=[^=]", src):
        raise Refused("an area or a client is replaced")

    # Each use of an area is the caller's own.
    for name, (params, toks) in fns.items():
        if name in TOUCHES or name in ("area_place", "area_sector", "area_sectors"):
            continue
        whose = {"a"} if name in FOR_AN_AREA and "StoreArea a" in params else set()
        text = " ".join(toks)
        if count(toks, "clients") and name not in ("known_client", "store_open"):
            if "int who" not in params or not text.startswith("{ if ( ! known_client ( s , who )"):
                raise Refused(f"{name} does not check who asks before anything else")
            if re.search(r"\bwho (?:[-+*/] )?(?:=|\+=) ", text) or "for ( int who" in text:
                raise Refused(f"{name} changes who asks")
            if re.search(r"clients \[ (?!who \])", text):
                raise Refused(f"{name} uses another client than the one who asks")
            if "Client c = s . clients [ who ] ;" in text:
                if text.count("Client") != 1 or re.search(r" c = (?!s \. clients \[ who \] ;)", text):
                    raise Refused(f"{name} changes which client it serves")
                whose = {"c.area"}
        if name == "store_open":
            whose = {"areas[i]", "a"}
        for i, t in enumerate(toks):
            if t in AREA or t in FOR_AN_AREA:
                if argument(toks, i, 0) != "s" or argument(toks, i, 1) not in whose:
                    raise Refused(f"{name} calls {t} for an area that may not be its own")
        if name in FOR_AN_AREA and re.search(r"(?<!\.) a = ", text):
            raise Refused(f"{name} changes which area it works on")
    return terms


def generate(root):
    terms = read(open(os.path.join(root, SOURCE), encoding="utf-8").read())
    out = ["// Generated by tools/hol_storage_check.py from kernel/storage/areas.cap: do not edit.", "//",
           "// Where area i of the storage lies on the chip, as HOL terms. The tool's first lines say what the names mean and",
           "// what it refuses; lib/hol/storage.cap uses the terms.", ""]
    said = {"begin": "The sector where the first area begins.", "next": "How many sectors after an area's first the next one begins.",
            "place": "The word that offset o of the area is.", "sector": "The sector that sector e of the area is.",
            "root": "The word of the area where root s begins, with sectors of w words.",
            "cells": "The word of the area where half h begins, with k sectors in each half."}
    for name in ("begin", "next", "place", "sector", "root", "cells"):
        out += [f"// {said[name]}", f'export string storage_{name}() {{ return "{terms[name]}"; }}', ""]
    return "\n".join(out[:-1]) + "\n"


def main():
    root = sys.argv[1]
    path = os.path.join(root, OUTPUT)
    try:
        text = generate(root)
    except Refused as e:
        print(f"{SOURCE}: {e}")
        return 1
    if "--check" in sys.argv[2:]:
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
            print(f"{OUTPUT} is not what {SOURCE} says; run tools/hol_storage_check.py")
            return 1
        print(f"{OUTPUT} is what {SOURCE} says")
        return 0
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
