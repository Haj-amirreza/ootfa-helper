import json
import tempfile
import unittest
from pathlib import Path

from ootfa_qa.lint import Linter, safe_fix, main

Z = "\u200c"


def entries(*texts_list):
    return {"format": "ootfa-translation-segments-v1",
            "entries": [{"id": f"0x{i:04X}", "texts": list(t), "status": "draft"} for i, t in enumerate(texts_list)]}


def run(*texts_list, glossary=None, extra=None):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.json"
        p.write_text(json.dumps(entries(*texts_list), ensure_ascii=False), encoding="utf-8")
        return Linter(glossary, extra).run([p])


def rules(issues):
    return {i.rule for i in issues}


class SafeFix(unittest.TestCase):
    def test_arabic_letters_and_digits(self):
        self.assertEqual(safe_fix("كيف ٣"), "کیف ۳")

    def test_zwnj_edges(self):
        self.assertEqual(safe_fix(f"سلام{Z} دنیا{Z}"), "سلام دنیا")

    def test_mi_prefix(self):
        self.assertEqual(safe_fix("من می روم و نمی خواهم"), f"من می{Z}روم و نمی{Z}خواهم")

    def test_keeps_segment_edge_spaces(self):
        self.assertEqual(safe_fix(" را گرفتی! "), " را گرفتی! ")


class Rules(unittest.TestCase):
    def test_clean_text_has_no_issues(self):
        self.assertEqual(run(["تو هستی!", " را گرفتی!"]), [])

    def test_hex_labels_ignored(self):
        self.assertEqual(run(["01a1"]), [])

    def test_errors(self):
        r = rules(run(["كتاب"], ["٣ تا"], [f"{Z}سلام"]))
        self.assertTrue({"arabic-letter", "arabic-digit", "zwnj-edge"} <= r)

    def test_latin(self):
        r = rules(run(["دکمه START را بزن"], ["سوراخ «Z»"], ["سلام, دوست"]))
        self.assertTrue({"latin-word", "latin-letter", "latin-punct"} <= r)

    def test_laughter_is_not_plural(self):
        self.assertNotIn("ha-space", rules(run(["وا ها ها!"])))
        self.assertIn("ha-space", rules(run(["خانه ها زیبا هستند"])))

    def test_spacing_variant(self):
        r = run(["هیچ وقت"], [f"هیچ{Z}وقت"], [f"هیچ{Z}وقت"])
        sv = [i for i in r if i.rule == "spacing-variant"]
        self.assertEqual(len(sv), 1)
        self.assertIn(f"هیچ{Z}وقت", sv[0].suggestion)

    def test_glossary_variant(self):
        g = {"terms": [{"source": "Hyrule", "target": f"های{Z}رول"}]}
        self.assertIn("term-variant", rules(run(["قلعه هایرول"], glossary=g)))
        self.assertNotIn("term-variant", rules(run([f"قلعه های{Z}رول"], glossary=g)))

    def test_extra_variant(self):
        x = {"terms": [{"source": "Triforce", "target": f"تری{Z}فورس", "variants": [f"ترای{Z}فورس"]}]}
        self.assertIn("term-variant", rules(run([f"ترای{Z}فورس"], extra=x)))


class Cli(unittest.TestCase):
    def test_fix_dir_writes_copy_and_never_touches_input(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = d / "t.json"
            original = json.dumps(entries(["كتاب"]), ensure_ascii=False)
            src.write_text(original, encoding="utf-8")
            code = main([str(src), "--fix-dir", str(d / "out"), "--extra-terms", str(d / "none.json")])
            self.assertEqual(code, 1)  # خطا در ورودی گزارش می‌شود
            self.assertEqual(src.read_text(encoding="utf-8"), original)
            fixed = json.loads((d / "out" / "t.json").read_text(encoding="utf-8"))
            self.assertEqual(fixed["entries"][0]["texts"], ["کتاب"])

    def test_fix_dir_refuses_non_empty(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "t.json").write_text(json.dumps(entries(["سلام"]), ensure_ascii=False), encoding="utf-8")
            (d / "out").mkdir(); (d / "out" / "x").write_text("x")
            with self.assertRaises(SystemExit):
                main([str(d / "t.json"), "--fix-dir", str(d / "out")])


if __name__ == "__main__":
    unittest.main()


class Allow(unittest.TestCase):
    def test_spacing_allow_suppresses(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.json"
            p.write_text(json.dumps(entries(["تو هم"], ["توهم"]), ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any(i.rule == "spacing-variant" for i in Linter().run([p])))
            self.assertFalse(any(i.rule == "spacing-variant" for i in Linter(spacing_allow=["توهم"]).run([p])))


class Proposals(unittest.TestCase):
    def test_apply_checks_old_text_and_keeps_input(self):
        from ootfa_qa.apply_proposals import apply
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); src = d / "src"; src.mkdir()
            original = json.dumps(entries(["هیچ وقت", "سلام"]), ensure_ascii=False)
            (src / "a.json").write_text(original, encoding="utf-8")
            props = [
                {"kind": "spacing", "file": "a.json", "id": "0x0000", "segment": 0, "old": "هیچ وقت", "new": f"هیچ{Z}وقت"},
                {"kind": "spacing", "file": "a.json", "id": "0x0000", "segment": 1, "old": "تغییرکرده", "new": "x"},
            ]
            applied, rejected, _ = apply(src, props, d / "out")
            self.assertEqual((len(applied), len(rejected)), (1, 1))
            self.assertEqual((src / "a.json").read_text(encoding="utf-8"), original)
            out = json.loads((d / "out" / "a.json").read_text(encoding="utf-8"))
            self.assertEqual(out["entries"][0]["texts"], [f"هیچ{Z}وقت", "سلام"])
