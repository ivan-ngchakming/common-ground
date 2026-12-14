import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from common_ground import transcript as tr

FIX = Path(__file__).parent / "fixtures"


class TranscriptTest(unittest.TestCase):
    def test_picker_question_extracted(self):
        q = tr.last_question(FIX / "transcript_picker.jsonl")
        self.assertEqual(q["kind"], "picker")
        self.assertIn("Which delivery guarantee should the job queue use?", q["text"])
        self.assertIn("- At-least-once: Retry until acked; handlers must be idempotent.", q["text"])
        self.assertIn("- Exactly-once via outbox: Write messages in the same DB transaction.", q["text"])
        self.assertNotIn("Capturing", q["text"])

    def test_plain_text_question_extracted(self):
        q = tr.last_question(FIX / "transcript_text.jsonl")
        self.assertEqual(q, {"kind": "text", "text": "Should we use REST or gRPC between the billing and ledger services?"})

    def test_sidechain_ignored(self):
        q = tr.last_question(FIX / "transcript_text.jsonl")
        self.assertNotIn("sidechain", q["text"])

    def test_no_question_returns_none(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.jsonl"
            p.write_text(json.dumps({"type": "user", "message": {"content": "hi"}}) + "\n")
            self.assertIsNone(tr.last_question(p))


class LocateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = self._tmp.name

    def tearDown(self):
        if self._old is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = self._old
        self._tmp.cleanup()

    def test_project_dir_encoding(self):
        self.assertEqual(tr.project_dir("/Users/x/Documents/my.proj"),
                         Path(self._tmp.name) / "projects" / "-Users-x-Documents-my-proj")

    def test_find_transcript_newest(self):
        d = tr.project_dir("/p")
        d.mkdir(parents=True)
        (d / "old.jsonl").write_text("")
        past = time.time() - 100
        os.utime(d / "old.jsonl", (past, past))
        (d / "new.jsonl").write_text("")
        self.assertEqual(tr.find_transcript("/p"), d / "new.jsonl")

    def test_find_transcript_by_session_id(self):
        d = tr.project_dir("/elsewhere")
        d.mkdir(parents=True)
        (d / "abc.jsonl").write_text("")
        self.assertEqual(tr.find_transcript("/p", "abc"), d / "abc.jsonl")

    def test_find_transcript_missing(self):
        self.assertIsNone(tr.find_transcript("/nothing-here"))
