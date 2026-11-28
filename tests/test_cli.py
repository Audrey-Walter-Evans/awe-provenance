import contextlib, io, json, tempfile, unittest
from pathlib import Path
from awe_provenance import cli


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = cli.main(list(argv))
    return code, buf.getvalue()


class Gates(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "a.txt").write_text("alpha")
        (self.d / "b.txt").write_text("beta")

    def test_manifest_then_verify_passes(self):
        m = self.d / "m.json"
        self.assertEqual(run("manifest", str(self.d / "a.txt"), str(self.d / "b.txt"), "-o", str(m), "--root", str(self.d))[0], 0)
        self.assertEqual(run("verify", str(m), "--root", str(self.d))[0], 0)

    def test_changed_file_fails(self):
        m = self.d / "m.json"
        run("manifest", str(self.d / "a.txt"), "-o", str(m), "--root", str(self.d))
        (self.d / "a.txt").write_text("changed")
        code, out = run("verify", str(m), "--root", str(self.d))
        self.assertEqual(code, 1)
        self.assertIn("MISMATCH", out)

    def test_manifest_never_overwrites(self):
        m = self.d / "m.json"
        run("manifest", str(self.d / "a.txt"), "-o", str(m), "--root", str(self.d))
        before = m.read_text()
        code, _ = run("manifest", str(self.d / "b.txt"), "-o", str(m), "--root", str(self.d))
        self.assertEqual(code, 2)
        self.assertEqual(m.read_text(), before)

    def test_append_keeps_old_rows(self):
        m = self.d / "m.json"
        run("manifest", str(self.d / "a.txt"), "-o", str(m), "--root", str(self.d))
        first = json.loads(m.read_text())["files"][0]
        run("manifest", str(self.d / "a.txt"), str(self.d / "b.txt"), "-o", str(m), "--root", str(self.d), "--append")
        rows = json.loads(m.read_text())["files"]
        self.assertEqual(rows[0], first)
        self.assertEqual(len(rows), 2)

    def test_look_finds_by_name_and_hash(self):
        self.assertIn("FOUND", run("look", "a.t", str(self.d))[1])
        h = cli.sha256_file(self.d / "b.txt")
        self.assertIn("b.txt", run("look", h[:16], str(self.d))[1])

    def test_gaps(self):
        ok = self.d / "ok.csv"
        ok.write_text("item_missing,owner,date_asked,request\nplates 1-5,AW,2026-11-28,ask library\n")
        bad = self.d / "bad.csv"
        bad.write_text("item_missing,owner,date_asked,request\nplates 1-5,,2026-11-28,\n")
        self.assertEqual(run("gaps", str(ok))[0], 0)
        self.assertEqual(run("gaps", str(bad))[0], 1)

    def test_pagemap(self):
        ok = self.d / "ok.csv"
        ok.write_text("item_id,source_label,volume,printed_page,pdf_page\n1,X 1,1,10,46\n2,X 2,1,11,47\n")
        dup = self.d / "dup.csv"
        dup.write_text("item_id,source_label,volume,printed_page,pdf_page\n1,X 1,1,10,46\n1,X 2,1,11,47\n")
        self.assertEqual(run("pagemap", str(ok))[0], 0)
        self.assertEqual(run("pagemap", str(dup))[0], 1)

    def test_cite(self):
        self.assertIn("Cite as Audrey Walter-Evans", run("cite")[1])


if __name__ == "__main__":
    unittest.main()
