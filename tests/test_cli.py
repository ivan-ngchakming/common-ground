import io
import json
import os
import shutil
import subprocess
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tests.helpers import StoreTestCase
from common_ground import store, transcript
from common_ground.cli import main

ROOT = Path(__file__).parent.parent


class CliTest(StoreTestCase):
    def setUp(self):
        super().setUp()
        self._cfg = tempfile.TemporaryDirectory()
        self._old_cfg = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = self._cfg.name

    def tearDown(self):
        if self._old_cfg is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = self._old_cfg
        self._cfg.cleanup()
        super().tearDown()

    def run_cg(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_cg(*args)
        self.assertEqual(code, 0, err)
        return out

    def test_record_unknown_concept_suggests(self):
        self.ok("concept", "add", "outbox-pattern", "--name", "Transactional outbox pattern")
        code, _, err = self.run_cg("record", "outbox-patern", "demonstrated")
        self.assertEqual(code, 1)
        self.assertIn("outbox-pattern", err)
        self.assertEqual(store.read("evidence"), [])

    def test_record_invalid_kind_rejected(self):
        self.ok("concept", "add", "a", "--name", "A")
        self.assertEqual(self.run_cg("record", "a", "knows")[0], 1)

    def test_record_past_evidence_keeps_its_time(self):
        self.ok("concept", "add", "a", "--name", "A")
        self.ok("record", "a", "demonstrated", "--at", "2026-01-02T03:04:05Z")
        self.assertEqual(store.read("evidence")[0]["at"], "2026-01-02T03:04:05Z")
        for bad in ("yesterday", "2999-01-01T00:00:00Z"):
            self.assertEqual(self.run_cg("record", "a", "demonstrated", "--at", bad)[0], 1)
        self.assertEqual(len(store.read("evidence")), 1)

    def test_show_reports_estimate(self):
        self.ok("concept", "add", "a", "--name", "A")
        self.ok("record", "a", "demonstrated", "--note", "predicted it")
        out = self.ok("show", "a")
        self.assertIn("0.66", out)
        self.assertIn("unsure", out)
        self.assertIn("predicted it", out)

    def test_show_takes_a_name_or_alias(self):
        self.ok("concept", "add", "outbox", "--name", "Transactional outbox", "--alias", "outbox pattern")
        self.assertIn("outbox — Transactional outbox", self.ok("show", "transactional outbox"))
        self.assertIn("outbox — Transactional outbox", self.ok("show", "Outbox pattern"))

    def test_show_hints_from_parent(self):
        self.ok("concept", "add", "auth", "--name", "Auth")
        self.ok("concept", "add", "enc", "--name", "Token encoding")
        self.ok("link", "enc", "detail_of", "auth")
        self.ok("record", "auth", "demonstrated")
        self.assertIn("auth", self.ok("show", "enc").split("hint", 1)[-1])

    def test_map_cycle_terminates(self):
        self.ok("concept", "add", "a", "--name", "A")
        self.ok("concept", "add", "b", "--name", "B")
        self.ok("link", "a", "needs_first", "b")
        self.ok("link", "b", "needs_first", "a")
        self.assertIn("(see above)", self.ok("map", "a"))

    def test_cleared_cli(self):
        self.ok("concept", "add", "a", "--name", "A")
        sid = self.ok("session", "new").strip()
        self.ok("record", "a", "demonstrated", "--session", sid)
        self.assertEqual(self.ok("cleared", "--session", sid).split(), ["a"])

    def test_find_lists_candidates(self):
        self.ok("concept", "add", "outbox-pattern", "--name", "Transactional outbox pattern", "--alias", "outbox")
        self.assertIn("outbox-pattern", self.ok("find", "outbox"))

    def test_profile_lists_known_and_misconceptions(self):
        self.ok("concept", "add", "a", "--name", "A")
        self.ok("concept", "add", "b", "--name", "B")
        self.ok("record", "a", "demonstrated")
        self.ok("record", "a", "demonstrated")
        self.ok("record", "b", "contradicted", "--note", "thinks B is sync")
        out = self.ok("profile")
        self.assertIn("a", out)
        self.assertIn("thinks B is sync", out)

    def _put_fixture(self, project):
        d = transcript.project_dir(project)
        d.mkdir(parents=True)
        shutil.copy(ROOT / "tests" / "fixtures" / "transcript_picker.jsonl", d / "s.jsonl")

    def test_stuck_from_transcript_picker(self):
        self._put_fixture("/tmp/proj")
        self.ok("stuck", "add", "--from-transcript", "--project", "/tmp/proj", "--note", "no idea")
        [cap] = json.loads(self.ok("stuck", "list", "--json"))
        self.assertTrue(cap["verbatim"])
        self.assertEqual(cap["question_kind"], "picker")
        self.assertEqual(cap["note"], "no idea")
        self.assertIn("Which delivery guarantee", cap["question"])

    def test_stuck_uses_session_id_from_env(self):
        self._put_fixture("/session/start/dir")
        os.environ["CLAUDE_CODE_SESSION_ID"] = "s"
        try:
            self.ok("stuck", "add", "--from-transcript", "--project", "/some/subfolder")
        finally:
            os.environ.pop("CLAUDE_CODE_SESSION_ID")
        [cap] = json.loads(self.ok("stuck", "list", "--json"))
        self.assertEqual(cap["question_kind"], "picker")

    def test_stuck_nothing_to_capture(self):
        code, _, err = self.run_cg("stuck", "add", "--from-transcript", "--project", "/nowhere")
        self.assertEqual(code, 2)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_stuck_from_question_file_not_verbatim(self):
        f = Path(self.home) / "q.txt"
        f.write_text("REST or gRPC?")
        self.ok("stuck", "add", "--question-file", str(f))
        [cap] = json.loads(self.ok("stuck", "list", "--json"))
        self.assertFalse(cap["verbatim"])
        self.assertEqual(cap["question"], "REST or gRPC?")

    def test_stuck_tag_and_helped_applied_in_list(self):
        self._put_fixture("/tmp/proj")
        eid = self.ok("stuck", "add", "--from-transcript", "--project", "/tmp/proj").split()[0]
        self.ok("concept", "add", "outbox-pattern", "--name", "Outbox")
        self.ok("stuck", "tag", eid, "outbox-pattern")
        self.ok("stuck", "helped", eid, "yes")
        [cap] = json.loads(self.ok("stuck", "list", "--json"))
        self.assertEqual(cap["concepts"], ["outbox-pattern"])
        self.assertIs(cap["helped"], True)

    def test_retract_and_log_marks_it(self):
        self.ok("concept", "add", "a", "--name", "A")
        eid = self.ok("record", "a", "demonstrated").strip()
        self.ok("retract", eid)
        self.assertIn("[retracted]", self.ok("log"))
        self.assertIn("0.30", self.ok("show", "a"))
        self.assertEqual(self.run_cg("retract", "nope")[0], 1)

    def test_merge_cli(self):
        self.ok("concept", "add", "a", "--name", "A")
        self.ok("concept", "add", "b", "--name", "B")
        self.ok("merge", "a", "--into", "b")
        self.ok("record", "a", "demonstrated")
        self.assertIn("0.66", self.ok("show", "b"))

    def test_bin_cg_help(self):
        r = subprocess.run([str(ROOT / "bin" / "cg"), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_link_typo_suggests(self):
        self.ok("concept", "add", "outbox-pattern", "--name", "Transactional outbox pattern")
        self.ok("concept", "add", "db-tx", "--name", "DB transactions")
        code, _, err = self.run_cg("link", "outbox-patern", "needs_first", "db-tx")
        self.assertEqual(code, 1)
        self.assertIn("outbox-pattern", err)

    def test_merge_and_alias_typo_suggest(self):
        self.ok("concept", "add", "outbox-pattern", "--name", "Transactional outbox pattern")
        self.assertIn("outbox-pattern", self.run_cg("concept", "alias", "outbox-patern", "ob")[2])
        self.assertIn("outbox-pattern", self.run_cg("merge", "outbox-patern", "--into", "x")[2])

    def test_map_shows_details(self):
        self.ok("concept", "add", "auth", "--name", "Auth")
        self.ok("concept", "add", "enc", "--name", "Token encoding")
        self.ok("link", "enc", "detail_of", "auth")
        out = self.ok("map", "auth")
        self.assertIn("enc", out)

    def test_map_does_not_walk_detail_back_to_parent(self):
        self.ok("concept", "add", "auth", "--name", "Auth")
        self.ok("concept", "add", "enc", "--name", "Token encoding")
        self.ok("link", "enc", "detail_of", "auth")
        out = self.ok("map", "auth")
        self.assertNotIn("detail_of auth", out)
        self.assertNotIn("(see above)", out)

    def test_show_inferred_step_hides_source_note(self):
        self.ok("concept", "add", "goal", "--name", "Goal")
        self.ok("concept", "add", "pre", "--name", "Pre")
        self.ok("link", "goal", "needs_first", "pre")
        self.ok("record", "goal", "demonstrated", "--note", "explained the goal loop")
        out = self.ok("show", "pre")
        self.assertNotIn("explained the goal loop", out)
        self.assertIn("inferred from demonstrating goal", out)

    def test_show_explains_cap(self):
        for i in ("a", "b", "pre"):
            self.ok("concept", "add", i, "--name", i.upper())
        self.ok("link", "a", "needs_first", "pre")
        self.ok("link", "b", "needs_first", "pre")
        self.ok("record", "a", "demonstrated")
        self.ok("record", "b", "demonstrated")
        out = self.ok("show", "pre")
        self.assertIn("capped", out)
        self.assertIn("0.66", out.splitlines()[0])

    def test_profile_labels_not_yet_known(self):
        self.ok("concept", "add", "a", "--name", "A")
        self.ok("record", "a", "demonstrated")
        out = self.ok("profile")
        self.assertNotIn("Weakest", out)
        self.assertIn("Not yet known", out)
