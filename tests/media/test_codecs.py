"""The record of Halyard's codecs, and builds with one of them left out (docs/media/CODEC-COMPLIANCE.json)."""
import importlib.util
import re
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("media_codecs", ROOT / "scripts/media-codecs.py")
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)

PLAYED = '''
// What a film comes to: how many pictures and pieces of sound, what is wrong with it, and with its sound.
string left_out_plays(Bytes data) {
    Film film = film_open();
    int pictures = 0;
    int sounds = 0;
    ByteInt at = 0;
    for (int turn = 0; turn < 10000; turn += 1) {
        ByteInt found = film_next(film);
        if (found == FILM_WRONG || found == FILM_OVER) { break; }
        if (found == FILM_PICTURE) { pictures += 1; }
        if (found == FILM_SOUND) { sounds += 1; }
        if (found == FILM_MORE) {
            if (at >= data.len()) { film_end(film); } else {
                ByteInt to = video_less(at + 1000, data.len());
                if (!film_push(film, data.slice(at, to))) { return "not taken"; }
                at = to;
            }
        }
    }
    string saw = "nothing";
    if (pictures > 0) { saw = "pictures"; }
    if (sounds > 0) { saw = saw + " and sound"; }
    return saw + ":" + film_why(film) + ":" + film_sound_why(film);
}

Bytes left_out_film(List<string> rows) {
    ByteBuffer made = byte_buffer(0);
    for (int i = 0; i < rows.len(); i += 1) { made.append(halyard_test_bytes(rows[i])); }
    return made.freeze();
}

'''


class Record(unittest.TestCase):
    def setUp(self):
        self.record = tool.load(ROOT / tool.RECORD)

    def refuses(self, words):
        self.assertTrue(any(words in e for e in tool.errors_of(self.record)), tool.errors_of(self.record))

    def test_the_record_is_whole(self):
        self.assertEqual(tool.errors_of(self.record), [])

    def test_nothing_is_cleared(self):
        for c in self.record["codecs"]:
            self.assertEqual({c["legal_review"], c["patent_review"], c["licence_review"]}, {"not-reviewed"})

    def test_clearing_needs_a_name(self):
        self.record["codecs"][0]["patent_review"] = "reviewed-clear"
        self.refuses("nobody is named")

    def test_the_whole_review_comes_last(self):
        self.record["codecs"][0].update(legal_review="reviewed-clear", reviewed_by="somebody")
        self.refuses("before the other two")

    def test_conforming_needs_the_official_suite(self):
        self.record["codecs"][1]["conformance"]["status"] = "conforms"
        self.refuses("cannot conform")

    def test_a_missing_part_is_refused(self):
        del self.record["codecs"][2]["distribution_restrictions"]
        self.refuses("distribution_restrictions")

    def test_a_file_that_belongs_to_nobody_is_refused(self):
        self.record["codecs"][0]["files"].remove("vp9_turn.cap")
        self.refuses("vp9_turn.cap")

    def test_a_codec_that_another_leans_on_is_refused(self):
        vp9 = self.record["codecs"][0]["files"]
        self.record["codecs"][1]["files"].append(vp9.pop(vp9.index("vp9_bits.cap")))
        self.refuses("cannot be left out")

    def test_a_key_twice_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.json"
            p.write_text('{"codecs": [], "codecs": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                tool.load(p)

    def test_a_release_leaves_out_what_nobody_cleared(self):
        out = subprocess.run(["python3", "-I", str(ROOT / "scripts/media-codecs.py"), "files", "--release"], capture_output=True, text=True, check=True).stdout.split()
        for name in ("vp9", "av1", "opus"):
            self.assertIn(f"lib/halyard/left_out/{name}_read.cap", out)
            self.assertNotIn(f"lib/halyard/{name}_read.cap", out)

    def test_an_unknown_codec_is_refused(self):
        self.assertEqual(subprocess.run(["python3", "-I", str(ROOT / "scripts/media-codecs.py"), "files", "--without", "mp3"], capture_output=True).returncode, 2)


class Builds(unittest.TestCase):
    """The same program over the same film.cap: what is left out answers "left_out", and the rest plays."""

    CASES = {
        "": ("pictures and sound::", "pictures::"),
        "vp9": ("nothing and sound:left_out:", "pictures::"),
        "av1": ("pictures and sound::", "nothing:left_out:"),
        "opus": ("pictures::left_out", "pictures::"),
        "vp9 av1 opus": ("nothing:left_out:left_out", "nothing:left_out:"),
    }

    def one(self, without):
        music, newer = self.CASES[without]
        with tempfile.TemporaryDirectory() as d:
            to = Path(d) / "halyard"
            tool.stage(self.record, set(without.split()), to)
            film = (to / "film.cap").read_text(encoding="utf-8")
            begin = film.index("\ntest ")
            # The film's own tests are for a build with everything in it. Their films are used here.
            helpers = "".join(re.findall(r"^List<string> film_test_\w+_rows\(\) \{.*?^\}\n", film, re.M | re.S))
            (to / "film.cap").write_text(film[:begin] + PLAYED + helpers + f'''

test "what is left out says so" {{
    assert(left_out_plays(left_out_film(film_test_music_rows())) == "{music}");
    assert(left_out_plays(left_out_film(film_test_newer_rows())) == "{newer}");
}}
''', encoding="utf-8")
            r = subprocess.run([str(ROOT / "bin/capstan"), "test", str(to / "film.cap")], capture_output=True, text=True, timeout=300)
            return without, r.stdout + r.stderr

    def test_each_build(self):
        self.record = tool.load(ROOT / tool.RECORD)
        with ThreadPoolExecutor(3) as pool:
            for without, out in pool.map(self.one, self.CASES):
                with self.subTest(without=without):
                    self.assertIn("pass  what is left out says so", out)


if __name__ == "__main__":
    unittest.main()
