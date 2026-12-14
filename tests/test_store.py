import io
import os
from contextlib import redirect_stderr
from pathlib import Path

from tests.helpers import StoreTestCase
from common_ground import store


class StoreTest(StoreTestCase):
    def test_append_then_read_roundtrip(self):
        store.append("evidence", {"concept": "a"})
        store.append("evidence", {"concept": "b"})
        records = store.read("evidence")
        self.assertEqual([r["concept"] for r in records], ["a", "b"])
        for r in records:
            self.assertEqual(len(r["eid"]), 8)
            self.assertTrue(r["at"].endswith("Z"))

    def test_append_keeps_given_eid_and_at(self):
        store.append("evidence", {"eid": "deadbeef", "at": "2026-01-01T00:00:00Z"})
        r = store.read("evidence")[0]
        self.assertEqual((r["eid"], r["at"]), ("deadbeef", "2026-01-01T00:00:00Z"))

    def test_unknown_file_rejected(self):
        with self.assertRaises(ValueError):
            store.append("other", {})

    def test_corrupt_line_skipped(self):
        store.append("evidence", {"concept": "a"})
        with open(Path(self.home) / "evidence.jsonl", "a", encoding="utf-8") as f:
            f.write('{"half": ')
        store.append("evidence", {"concept": "b"})
        err = io.StringIO()
        with redirect_stderr(err):
            records = store.read("evidence")
        self.assertEqual([r["concept"] for r in records], ["a", "b"])
        self.assertIn("evidence.jsonl", err.getvalue())

    def test_home_respects_env(self):
        self.assertEqual(store.home(), Path(self.home))

    def test_read_missing_file_is_empty(self):
        self.assertEqual(store.read("stuck"), [])
