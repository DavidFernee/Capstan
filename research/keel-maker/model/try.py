#!/usr/bin/env python3
"""Asks a language model that runs on this computer for sheets, and holds it and the maker's own word reader to the same dozen asks (asks.json).
python3 try.py MODEL.gguf free|held     after page.sh; `held` lets the model write nothing but a sheet's own words. Every answer is read by the maker itself, as a stranger's."""
import json, os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(here, "../../.."))
LISTS = [("place", "sea meadow desert snow"), ("light", "day sunset night"), ("weather", "clear rain fog"), ("player", "boat buggy plane"), ("pace", "slow steady fast"),
         ("challenge", "easy fair hard"), ("goal", "collect survive score clear"), ("shoots", "no yes")]
KINDS = "coin star gem crate barrel apple duck sheep shark crab ghost ufo snowman rock tree pine palm cactus house buoy lighthouse balloon cone iceberg ship car fish barrier"
DOES, MEANS, SIZE = "stands wanders chases flees crosses", "collect hurts blocks scenery target", "small normal giant"
either = lambda words: "(" + " | ".join(f'"{w}"' for w in words.split()) + ")"
def head(place, player): return " ".join(f'"{n} " {either({"place": place, "player": player}.get(n, w))} "\\n"' for n, w in LISTS)
# A boat is at sea and a buggy is not. That no kind is on it twice is more than a grammar can say: `once` sees to it.
GRAMMAR = f'root ::= "keel-sheet-1\\n" ({head("sea", "boat plane")} | {head("meadow desert snow", "buggy plane")})' + ' "seconds " two "\\n" "lives " [1-9] "\\n" thing thing? thing? thing? thing? thing?\n' \
    + 'two ::= [1-9] [0-9] | [1-5] [0-9] [0-9]\nmany ::= [1-9] | [1-3] [0-9] | "40"\n' + f'thing ::= "thing " many " " {either(KINDS)} " " {either(DOES)} " " {either(MEANS)} " " {either(SIZE)} "\\n"\n'
SAY = "You turn what somebody asks for into a small game, written as a sheet and nothing else. A sheet has these lines in this order, each with one of the words given:\nkeel-sheet-1\n" \
    + "".join(f"{n} {'|'.join(w.split())}\n" for n, w in LISTS) + "seconds 10 to 600\nlives 1 to 9\nthing MANY KIND DOES MEANS SIZE\n" \
    + f"There are one to six `thing` lines. MANY is 1 to 40. KIND is one of: {KINDS}. DOES is one of: {DOES}. MEANS is one of: {MEANS} (collect: to be got; hurts: dangerous; blocks: solid; target: to be shot). " \
    + f"SIZE is one of: {SIZE}. No kind twice. A boat is only at sea, and a buggy never is. goal clear needs shoots yes and targets. Use the nearest kind for anything not on the list."
SHOWN = [("Fly a plane at night over the snow and shoot down 8 UFOs", "keel-sheet-1\nplace snow\nlight night\nweather clear\nplayer plane\npace steady\nchallenge fair\ngoal clear\nshoots yes\nseconds 120\nlives 3\nthing 8 ufo wanders target normal\nthing 18 pine stands blocks normal\n"),
         ("A sunset harbour where I row a boat and collect crates while three giant sharks chase me", "keel-sheet-1\nplace sea\nlight sunset\nweather clear\nplayer boat\npace steady\nchallenge fair\ngoal collect\nshoots no\nseconds 120\nlives 3\nthing 10 crate stands collect normal\nthing 3 shark chases hurts giant\nthing 5 buoy stands blocks normal\n")]
def once(text):
    """The first line about each kind of thing, and none of the later ones."""
    seen, kept = set(), []
    for line in text.split("\n"):
        w = line.split(); kind = w[2] if w[:1] == ["thing"] and len(w) > 2 else line
        if kind not in seen: seen.add(kind); kept.append(line)
    return "\n".join(kept)
def reads(how, texts):
    """The maker's own module takes each: 0 a sheet, 1 an ask. Gives the sheet, or nothing."""
    out = subprocess.run(["node", os.path.join(here, "read.js"), "build/maker.wasm"], input=json.dumps([how, texts]), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)
def held_to(sheet, want):
    if not sheet: return 0
    lines = [l.split() for l in sheet.split("\n") if l]; said = {l[0]: l[1:] for l in lines if l[0] != "thing" and len(l) > 1}; things = {l[2]: l[1:2] + l[3:] for l in lines if l[0] == "thing"}
    return sum(all(w in (said.get(k) or things.get(k) or []) for w in v.split()) for k, v in want.items())
def tells(name, sheets, seconds):
    good = [held_to(s, a["want"]) for s, a in zip(sheets, asks)]; all_ = [len(a["want"]) for a in asks]
    print(f"{name}: {sum(1 for s in sheets if s)} of {len(asks)} are sheets, {sum(good)} of {sum(all_)} things asked for are there, {sum(g == n for g, n in zip(good, all_))} asks met in full, {seconds:.0f} s each", flush=True)
asks = json.load(open(os.path.join(here, "asks.json")))
if len(sys.argv) < 3: tells("word reader", reads(1, [a["ask"] for a in asks]), 0); sys.exit()
from llama_cpp import Llama, LlamaGrammar
llm = Llama(sys.argv[1], n_ctx=3000, n_threads=int(os.environ.get("CORES", "4")), verbose=False, seed=1); held = LlamaGrammar.from_string(GRAMMAR, verbose=False) if sys.argv[2] == "held" else None
wrote, began = [], time.time()
for a in asks:
    talk = [{"role": "system", "content": SAY}] + [m for q, s in SHOWN for m in ({"role": "user", "content": q}, {"role": "assistant", "content": s})] + [{"role": "user", "content": a["ask"]}]
    text = llm.create_chat_completion(talk, temperature=0, max_tokens=260, grammar=held)["choices"][0]["message"]["content"]; wrote.append((once(text.strip()) if held else text.strip()) + "\n")
    if os.environ.get("SHOW"): print("> " + a["ask"] + "\n" + text, flush=True)
tells(os.path.basename(sys.argv[1]) + " " + sys.argv[2], reads(0, wrote), (time.time() - began) / len(asks))
