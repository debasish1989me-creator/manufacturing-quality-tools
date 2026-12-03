"""Run:  python -m unittest -v"""
import datetime as dt
import hashlib
import os
import tempfile
import unittest

import study_record as s


class Kit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.reg = os.path.join(self.d, "data_register.csv")
        os.makedirs(os.path.join(self.d, "data"))
        self.f1 = os.path.join(self.d, "data", "a.csv")
        with open(self.f1, "w", encoding="utf-8") as f:
            f.write("layer,temp_c,operator,flag\n1,20.5,ann,\n2,21,bob,x\n3,,ann,\n")
        self.meta = dict(dataset="Demo set", publisher="Demo publisher", url="https://example.org/data", licence="public domain", accessed="2026-12-02")

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, path=None):
        return s.register_add(self.reg, path or os.path.join(self.d, "data"), **self.meta)

    def test_checksum_matches_hashlib(self):
        self.assertEqual(s.sha256(self.f1), hashlib.sha256(open(self.f1, "rb").read()).hexdigest())

    def test_register_add_and_verify(self):
        self.assertEqual(self.add(), 1)
        self.assertEqual(self.add(), 0)                              # adding again changes nothing
        row = s.read_rows(self.reg)[0]
        self.assertEqual(row["file"], "data/a.csv")
        self.assertEqual(row["bytes"], str(os.path.getsize(self.f1)))
        self.assertEqual(s.register_verify(self.reg)["ok"], ["data/a.csv"])

    def test_changed_and_missing_files_are_reported(self):
        self.add()
        with open(self.f1, "a", encoding="utf-8") as f:
            f.write("4,22,ann,\n")
        self.assertEqual(s.register_verify(self.reg)["changed"], ["data/a.csv"])
        with self.assertRaises(ValueError):                          # a changed file cannot silently replace its record
            self.add()
        os.remove(self.f1)
        self.assertEqual(s.register_verify(self.reg)["missing"], ["data/a.csv"])

    def test_register_rejects_bad_date_and_url(self):
        with self.assertRaises(ValueError):
            s.register_add(self.reg, self.f1, "x", "y", "https://example.org", "z", "12/02/2026")
        with self.assertRaises(ValueError):
            s.register_add(self.reg, self.f1, "x", "y", "example.org", "z", "2026-12-02")

    def test_dictionary_facts(self):
        out = os.path.join(self.d, "dict.csv")
        self.assertEqual(s.dictionary_draft(self.f1, out), 4)
        rows = {r["column"]: r for r in s.read_rows(out)}
        self.assertEqual(rows["layer"]["type"], "integer")
        self.assertEqual((rows["temp_c"]["type"], rows["temp_c"]["missing"], rows["temp_c"]["minimum"], rows["temp_c"]["maximum"]), ("number", "1", "20.5", "21"))
        self.assertEqual((rows["operator"]["type"], rows["operator"]["distinct"]), ("text", "2"))
        self.assertEqual(rows["flag"]["missing"], "2")

    def test_dictionary_keeps_what_was_written_and_checks_gaps(self):
        out = os.path.join(self.d, "dict.csv")
        s.dictionary_draft(self.f1, out)
        self.assertEqual(len(s.dictionary_check(out)), 4)
        rows = s.read_rows(out)
        for r in rows:
            r["description"] = "described"
            if r["column"] == "temp_c":
                r["unit"] = "degC"
        s.write_rows(out, s.DICT_FIELDS, rows)
        s.dictionary_draft(self.f1, out)                              # refresh must not wipe the descriptions
        todo = s.dictionary_check(out)
        self.assertEqual(len(todo), 1)                                # only 'layer' (a number) still lacks a unit
        self.assertIn("layer", todo[0])

    def test_lock(self):
        plan = os.path.join(self.d, "ANALYSIS_PLAN.md")
        with open(plan, "w", encoding="utf-8") as f:
            f.write("Horizon: [TO BE FILLED IN]\n")
        with self.assertRaises(ValueError):                           # open choices cannot be locked
            s.lock_write(plan)
        with open(plan, "w", encoding="utf-8") as f:
            f.write("Horizon: 20 layers\n")
        rec = s.lock_write(plan, dt.datetime(2026, 12, 2, 15, 0, tzinfo=dt.timezone.utc))
        self.assertEqual(rec["locked_utc"], "2026-12-02T15:00:00Z")
        self.assertTrue(s.lock_check(plan))
        with self.assertRaises(ValueError):                           # no re-locking
            s.lock_write(plan)
        with open(plan, "a", encoding="utf-8") as f:
            f.write("Horizon: 40 layers\n")
        self.assertFalse(s.lock_check(plan))


if __name__ == "__main__":
    unittest.main()
