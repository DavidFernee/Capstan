#!/usr/bin/env python3
"""Check that kernel/helm/boxes.cap is what lib/hol/across.cap is about: that a question between processor cores reaches its
service once and whole, and so does its answer.

The theorem speaks of steps of two kernels, each of which goes by what that kernel knows and reads. The source is held to the text
here, comments and spacing aside, because that text is what makes each step one of the theorem's:
  - ask_elsewhere writes a question's words first and its number last. The number is a new one, larger than any before (`newer`),
    and says for which door the question is. From then on the program waits, and no program asks while it waits;
  - has_answer reads the answer's words only when its number is that of the program's last question;
  - serve_elsewhere reads the number alone, and notes it. It reads on only if the question is for a service of this core;
  - tell_front and front_told are no question: one word says which app is in front, and the last that was written is all that counts;
  - take reads the question, and answer writes an answer's words first and the number noted last. While one is owed, no other is taken.
It also refuses a source in which anything else in the kernel writes a box, or what these functions note; in which two pages
have one place; or in which the compiler's words of a box are not written with `stlr` and read with `ldar`.

So a change to one of these functions has to be read by a person, who changes this too.

usage: hol_box_check.py ROOT [--check]    exit 1 if the source is not that
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_gate_ops import without_strings  # noqa: E402
from hol_sched_check import Refused, body_of, squeezed  # noqa: E402

SOURCE = "kernel/helm/boxes.cap"
LIVE = "kernel/helm/live.cap"
PLAN = "kernel/helm/plan.cap"
COMPILER = "compiler/native_schooner_arm.cap"

TEXT = {
    "ask_elsewhere": """{
            int at = i * BOX_PAGE;
            for (int w = 0; w < words.len(); w += 1) { machine_set_box(at + WORDS + w, words[w]); }
            machine_set_box(at + CALLS, flag(call));
            machine_set_box(at + WAITS, flag(wait));
            machine_set_box(at + COUNT, words.len());
            machine_set_box(at + START, starts);
            b.asked[i] = (b.asked[i] / PLAN_DOORS + 1) * PLAN_DOORS + slot;
            machine_set_box(at, b.asked[i]);
            b.waits_for[i] = b.served_on[slot]; }""",
    "flag": """{
            if (set) { return 1; }
            return 0; }""",
    "has_answer": """{
            int from = b.waits_for[i];
            int at = (ANSWERS + i) * BOX_PAGE;
            if (from < 0 || machine_box(from, at) != b.asked[i]) { return false; }
            b.waits_for[i] = -1;
            t.result = machine_box(from, at + RESULT);
            t.asker = machine_box(from, at + BADGE);
            t.message = machine_box(from, at + HAS_MESSAGE) == 1;
            t.count = machine_box(from, at + COUNT);
            t.start = machine_box(from, at + START);
            if (t.count < 0 || t.count > OBJ_WORDS) { t.count = 0; }
            for (int w = 0; w < t.count; w += 1) { t.words[w] = machine_box(from, at + WORDS + w); }
            return true; }""",
    "serve_elsewhere": """{
            for (int i = 0; i < b.runs_on.len(); i += 1) {
                if (b.runs_on[i] == b.core) { continue; }
                if (b.open[i]) {
                    if (runnable(s.kernel, s.threads[i])) {
                        b.open[i] = false;
                        answer(b, s.kernel, s.threads[i], i, said(s.kernel.pages[s.threads[i]].result), true);
                    }
                    continue;
                }
                int number = machine_box(b.runs_on[i], i * BOX_PAGE);
                if (number == b.taken[i]) { continue; }
                b.taken[i] = number;
                if (number < 0 || b.served_on[number % PLAN_DOORS] != b.core) { continue; }
                take(b, s, d, i, number % PLAN_DOORS);
            } }""",
    "take": """{
            int from = b.runs_on[i];
            int at = i * BOX_PAGE;
            int count = machine_box(from, at + COUNT);
            KResult r = KResult.BadArgument;
            if (count >= 0 && count <= OBJ_WORDS) {
                List<int> words = d.messages[count];
                for (int w = 0; w < count; w += 1) { words[w] = machine_box(from, at + WORDS + w); }
                if (k_anew(s.kernel, s.threads[i], machine_box(from, at + START)) != KResult.Done) {
                    answer(b, s.kernel, s.threads[i], i, said(KResult.BadArgument), false);
                    return;
                }
                r = k_send(s.kernel, s.threads[i], slot, words, d.no_caps, machine_box(from, at + CALLS) == 1, machine_box(from, at + WAITS) == 1);
            }
            if (r == KResult.Blocked) { b.open[i] = true; } else { answer(b, s.kernel, s.threads[i], i, said(r), false); } }""",
    "answer": """{
            int at = (ANSWERS + i) * BOX_PAGE;
            ObjPage t = k.pages[thread];
            int count = 0;
            if (message) { count = t.count; }
            for (int w = 0; w < count; w += 1) { machine_set_box(at + WORDS + w, t.words[w]); }
            machine_set_box(at + RESULT, result);
            machine_set_box(at + HAS_MESSAGE, flag(message));
            machine_set_box(at + BADGE, t.badge);
            machine_set_box(at + COUNT, count);
            machine_set_box(at + START, t.from_start);
            machine_set_box(at, b.taken[i]); }""",
    "tell_front": """{
            b.front = (b.front / FRONTS + 1) * FRONTS + badge;
            machine_set_box(FRONT, b.front); }""",
    "front_told": """{
            int told = machine_box(desktop, FRONT);
            if (told == b.front) { return -1; }
            b.front = told;
            if (told < 0 || told % FRONTS > b.runs_on.len()) { return 0; }
            return told % FRONTS; }""",
    "all_said": """{
            int began = machine_clock();
            for (int core = 0; core < cores; core += 1) {
                while (machine_box(core, word) == 0) {
                    if ((machine_clock() - began) / machine_clock_rate() >= PATIENCE) { return false; }
                    machine_rest(100);
                }
            }
            return true; }""",
    "cores_fault_now": """{
            if (cores == 1) { return STR; }
            List<int> mine = plan_words(p, images);
            if (mine.len() + 1 > (BOXES_END - PLAN) * BOX_PAGE) { return STR; }
            for (int i = 0; i < mine.len(); i += 1) { machine_set_box(PLAN * BOX_PAGE + 1 + i, mine[i]); }
            machine_set_box(PLAN * BOX_PAGE, mine.len());
            if (!all_said(cores, PLAN * BOX_PAGE)) { return STR; }
            for (int core = 0; core < cores; core += 1) {
                if (machine_box(core, PLAN * BOX_PAGE) != mine.len()) { return STR; }
                for (int i = 0; i < mine.len(); i += 1) { if (machine_box(core, PLAN * BOX_PAGE + 1 + i) != mine[i]) { return STR; } }
            }
            return STR; }""",
    "all_in_place": """{
            if (cores == 1) { return true; }
            machine_set_box(STARTED * BOX_PAGE, 1);
            return all_said(cores, STARTED * BOX_PAGE); }""",
}
# What only the functions above may write.
NOTES = re.compile(r"\.(asked|waits_for|taken|open)\[[^\]]*\]\s*(?:[-+*/%&|^]|<<|>>)?=(?!=)")
BOX = re.compile(r"\bmachine_(?:set_)?box\(")
# Where a program that waits is kept from running, where a question is sent, and where boxes are looked at, each once.
IN_LIVE = (
    "if (l.ended[i] != STILL_RUNNING || l.boxes.waits_for[i] >= 0 || !runnable(l.system.kernel, me)) { decision_over(l, true); return; }",
    "if (l.here[i] < 0 || !has_answer(l.boxes, i, l.answer)) { continue; }",
    "serve_elsewhere(l.boxes, l.system, l.desk);",
    "ask_elsewhere(l.boxes, i, l.system.kernel.pages[l.system.threads[i]].starts, slot, take_words(l.desk, r, count), call, wait); return true;",
    "if (asks_elsewhere(l, i)) {",
)
WRITE = "load(g, RCX, RBP, arg_disp(1, 2)); arm_code(g, \"c89ffc01\");"      # stlr x1, [x0]
READ = "arm_code(g, \"c8dffc00\");"                                       # ldar x0, [x0]


def read(root, path):
    with open(os.path.join(root, path), encoding="utf-8") as f:
        return f.read()


def number(src, name):
    found = re.findall(r"^(?:export )?const int %s = (\w+);" % name, src, re.M)
    if len(found) != 1:
        raise Refused("there must be one constant " + name)
    return found[0]


def places(src, plan):
    """Each page of the boxes has one use, and every word of a question or an answer has a place of its own."""
    most, doors = int(number(plan, "PLAN_MAX_PROGRAMS")), int(number(plan, "PLAN_DOORS"))
    if doors != 16:
        raise Refused("a number is new, by `newer`, for 16 doors")
    if int(number(src, "ANSWERS")) != most or 2 * most > int(number(src, "STARTED")) or int(number(src, "STARTED")) >= int(number(src, "PLAN")):
        raise Refused("two pages of the boxes have one place")
    page = int(number(src, "BOX_PAGE"))
    if int(number(src, "BOX_SPOKEN")) // page != int(number(src, "STARTED")) or int(number(src, "BOX_SPOKEN")) % page == 0:
        raise Refused("the word that is left to a system lies in another page")
    front = int(number(src, "FRONT"))
    if front // page != int(number(src, "STARTED")) or front % page == 0 or front == int(number(src, "BOX_SPOKEN")) or int(number(src, "FRONTS")) <= most:
        raise Refused("the word that says which app is in front has another use")
    heads = [[int(number(src, n)) for n in names] for names in (("CALLS", "WAITS", "COUNT", "START", "WORDS"), ("RESULT", "HAS_MESSAGE", "BADGE", "COUNT", "START", "WORDS"))]
    for head in heads:
        if sorted(set(head)) != sorted(head) or min(head) < 1 or max(head) != head[-1]:
            raise Refused("two words of a page have one place")


def check(root):
    src = without_strings(read(root, SOURCE))
    places(src, read(root, PLAN))
    rest = src
    for name, want in TEXT.items():
        start, end = body_of(src, name)
        if re.sub(r"\bSTR_\d+", "STR", squeezed(src[start:end])) != squeezed(want):
            raise Refused(name + " is not what the theorem in lib/hol/across.cap is about")
        rest = rest.replace(src[start:end], "{}", 1)
    if NOTES.search(rest) or BOX.search(rest):
        raise Refused("another function writes a box or what is noted about one")
    live = squeezed(without_strings(read(root, LIVE)))
    for text in IN_LIVE:
        if live.count(squeezed(text)) != 1:
            raise Refused("%s does not say once: %s" % (LIVE, text))
    box = squeezed(re.sub(r"//[^\n]*", "", read(root, COMPILER)[slice(*body_of(read(root, COMPILER), "arm_box"))]))
    if squeezed("if (write) { " + WRITE + " } else { " + READ + " }") not in box:
        raise Refused("%s does not write a box with stlr and read it with ldar" % COMPILER)


def elsewhere(root):
    """No other file writes a box, but for the one word that is left to it, or what is noted about one."""
    for at, _, names in os.walk(os.path.join(root, "kernel")):
        for name in sorted(names):
            path = os.path.relpath(os.path.join(at, name), root)
            if not name.endswith(".cap") or name.endswith("_tests.cap") or path in (SOURCE, "kernel/helm/machine.cap"):
                continue
            src = without_strings(read(root, path))
            if re.search(r"\bmachine_set_box\((?!BOX_SPOKEN,)", src):
                raise Refused(path + " writes a box")
            if re.search(r"\bboxes%s" % NOTES.pattern, src) or len(re.findall(r"\bBoxes>? +\w|<Boxes\b", src)) != (path == LIVE):
                raise Refused(path + " writes what is noted about a box")
            if path != LIVE and re.search(r"\b(?:ask_elsewhere|has_answer|serve_elsewhere|tell_front|front_told)\(", src):
                raise Refused(path + " uses a box")


def main():
    try:
        check(sys.argv[1])
        elsewhere(sys.argv[1])
    except (Refused, OSError) as e:
        print("%s: %s" % (SOURCE, e))
        return 1
    print("questions between cores are asked, taken and answered as the theorem says, and no other code writes a box")
    return 0


if __name__ == "__main__":
    sys.exit(main())
