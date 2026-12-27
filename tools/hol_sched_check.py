#!/usr/bin/env python3
"""Check that kernel/helm/sched.cap is what lib/hol/front_time.cap is about: that every program keeps its own time,
whoever is in front.

The theorem speaks of steps. One step is `sched_pick` and then `sched_charge`, and it takes four things on: the slot, the
time, when the slot began and the contexts of the threads. The source is held to the text here, comments and spacing aside,
because that text is what makes a step one of the theorem's:
  - TIME_STEP: `sched_charge` takes only a time from 1 to what `sched_pick` allowed, and each amount that sched_pick allows ends
    with the slot at the latest;
  - TIME_ON: the slot changes only when its time is up, and then the next one begins where it ended;
  - in a front slot, neither of the two reads or writes a context;
  - in a slot of a domain, neither of them reads who is in front. sched_charge sets it, at the end of a round, and
    sched_front notes who is next, and they set nothing else by it.
It also refuses a source in which anything but these functions writes the fields that a step is about, or in which
`sched_new` would take a slot that is over before the switch into it is done.

So a change to one of these functions has to be read by a person, who changes this too. What sched_pick does with
contexts in a domain's own slot is not held to more than that text: the theorem is true whatever that is.

usage: hol_sched_check.py ROOT [--check]    exit 1 if the source is not that
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_gate_ops import without_strings  # noqa: E402

SOURCE = "kernel/helm/sched.cap"


class Refused(Exception):
    pass


TEXT = {
    "sched_front": """{
        if (thread != SCHED_IDLE) {
            if (domain < 0 || domain >= s.domains.len()) { return false; }
            if (thread < 0 || thread >= s.domains[domain].threads.len()) { return false; }
        }
        s.next_domain = domain;
        s.next_thread = thread;
        return true; }""",
    "sched_in_front": "{ return s.slots[s.slot].domain == SCHED_FRONT; }",
    "release_due": """{
        for (int i = 0; i < threads.len(); i += 1) {
            SchedContext c = threads[i];
            if (s.now < c.next_release) { continue; }
            int begun = (s.now - c.next_release) / c.period + 1;
            if (c.ready) { c.missed += 1; }
            c.missed += begun - 1;
            c.next_release += begun * c.period;
            c.remaining = c.budget;
            c.ready = true;
        } }""",
    "sched_pick": """{
        s.started = true;
        SchedSlot slot = s.slots[s.slot];
        s.domain = slot.domain;
        s.thread = SCHED_IDLE;
        int usable_from = s.slot_start + s.switch_cost;
        if (s.now < usable_from) {
            s.allowed = usable_from - s.now;
            return;
        }
        if (slot.domain == SCHED_FRONT) {
            s.allowed = s.slot_start + slot.length - s.now;
            if (!s.front_rests && s.front_thread != SCHED_IDLE) {
                s.domain = s.front_domain;
                s.thread = s.front_thread;
            }
            return;
        }
        List<SchedContext> threads = s.domains[slot.domain].threads;
        release_due(s, threads);
        s.allowed = s.slot_start + slot.length - s.now;
        for (int i = 0; i < threads.len(); i += 1) {
            SchedContext c = threads[i];
            if (c.next_release - s.now < s.allowed) { s.allowed = c.next_release - s.now; }
            if (c.ready && (s.thread == SCHED_IDLE || c.priority > threads[s.thread].priority)) { s.thread = i; }
        }
        if (s.thread != SCHED_IDLE && threads[s.thread].remaining < s.allowed) {
            s.allowed = threads[s.thread].remaining;
        } }""",
    "sched_charge": """{
        if (used < 1 || used > s.allowed) { return false; }
        if (sched_in_front(s)) {
            if (done) { s.front_rests = true; }
        } else if (s.thread != SCHED_IDLE) {
            SchedContext c = s.domains[s.domain].threads[s.thread];
            c.remaining -= used;
            if (done) {
                c.ready = false;
            } else if (c.remaining == 0) {
                c.ready = false;
                c.overruns += 1;
            }
        }
        s.now += used;
        s.allowed = 0;
        if (s.now - s.slot_start >= s.slots[s.slot].length) {
            s.slot_start += s.slots[s.slot].length;
            s.slot = (s.slot + 1) % s.slots.len();
            s.front_rests = false;
            if (s.slot == 0) {
                s.front_domain = s.next_domain;
                s.front_thread = s.next_thread;
            }
        }
        return true; }""",
}
# What sched_new must refuse.
NEW = "if (s.length <= switch_cost || s.length > SCHED_MAX_FRAME) { return none; }"
# The fields that a step is about. Nothing else may write them, here or in another file of the kernel.
FIELDS = ("slot", "slot_start", "now", "allowed", "front_domain", "front_thread", "next_domain", "next_thread", "front_rests",
          "remaining", "next_release", "ready", "missed", "overruns", "switch_cost", "length", "budget", "period", "priority")
WRITES = re.compile(r"\.(%s)(?:\[[^\]]*\])?\s*(?:[-+*/%%&|^]|<<|>>)?=(?!=)" % "|".join(FIELDS))


def squeezed(text):
    return " ".join(re.findall(r"\w+|[^\w\s]", text))


def body_of(src, name):
    found = re.findall(r"^(?:export )?[\w<>?]+ %s\([^)]*\) (?=\{)" % name, src, re.M)
    if len(found) != 1:
        raise Refused("there must be one function " + name)
    start = end = src.index(found[0]) + len(found[0])
    depth = 0
    while True:
        depth += {"{": 1, "}": -1}.get(src[end], 0)
        end += 1
        if depth == 0:
            return start, end


def check(root):
    with open(os.path.join(root, SOURCE), encoding="utf-8") as f:
        src = without_strings(f.read())
    rest = src
    for name, want in TEXT.items():
        start, end = body_of(src, name)
        if squeezed(src[start:end]) != squeezed(want):
            raise Refused(name + " is not what the theorem in lib/hol/front_time.cap is about")
        rest = rest.replace(src[start:end], "{}", 1)
    start, end = body_of(src, "sched_new")
    if squeezed(NEW) not in squeezed(src[start:end]):
        raise Refused("sched_new must refuse a slot that is no longer than a switch")
    if m := WRITES.search(rest):
        raise Refused("another function writes %s" % m.group(1))
    return src


def elsewhere(root):
    """No other file writes to a scheduler, whatever it calls it."""
    folder = os.path.join(root, "kernel")
    for at, _, names in os.walk(folder):
        for name in sorted(names):
            path = os.path.join(at, name)
            if not name.endswith(".cap") or name.endswith("_tests.cap") or os.path.relpath(path, root) == SOURCE:
                continue
            with open(path, encoding="utf-8") as f:
                src = without_strings(f.read())
            if not re.search(r"\b(?:Scheduler|SchedContext|SchedSlot|SchedDomain|schedule)\b", src):
                continue
            if m := WRITES.search(src):
                raise Refused("%s writes %s" % (os.path.relpath(path, root), m.group(1)))


def main():
    try:
        check(sys.argv[1])
        elsewhere(sys.argv[1])
    except (Refused, OSError) as e:
        print("%s: %s" % (SOURCE, e))
        return 1
    print("the scheduler gives time as the theorem says, and no other code changes that")
    return 0


if __name__ == "__main__":
    sys.exit(main())
