import io
import json
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.helpers import StoreTestCase
from common_ground import concepts as c
from common_ground import store
from common_ground.cli import main


class MentionedTest(StoreTestCase):
    def ids(self, text):
        return [x.id for x in c.mentioned(c.load_graph(), text)]

    def test_label_inside_a_long_message(self):
        c.add_concept("outbox-pattern", "Transactional outbox pattern", aliases=["outbox"])
        self.assertEqual(self.ids("ok so should we write it to an outbox first, then send?"), ["outbox-pattern"])

    def test_plural(self):
        c.add_concept("shadow-run", "Shadow run")
        self.assertEqual(self.ids("are shadow runs worth it?"), ["shadow-run"])

    def test_part_of_a_word_is_not_a_match(self):
        c.add_concept("art", "Art")
        self.assertEqual(self.ids("let's start the party"), [])

    def test_word_shared_by_many_concepts_does_not_match_them_all(self):
        for name in ("case grant", "login membership", "agent attribution"):
            c.add_concept("acme-" + name.replace(" ", "-"), f"Acme: {name}")
        self.assertEqual(self.ids("how does acme handle a login?"), [])
        self.assertEqual(self.ids("how does the grant on a case work in acme?"), ["acme-case-grant"])

    def test_ordinary_message_matches_nothing(self):
        c.add_concept("a", "Who owns what (work product)")
        self.assertEqual(self.ids("what is the plan, and who is on it?"), [])


class HookTest(StoreTestCase):
    def hook(self, raw):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(raw)), redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["hook"]), 0)
        return out.getvalue()

    def context(self, **event):
        out = json.loads(self.hook(json.dumps(event)))["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], event["hook_event_name"])
        return out["additionalContext"]

    def seed(self):
        c.add_concept("shadow-run", "Shadow run")
        c.add_concept("outbox", "Outbox")
        c.add_concept("untouched", "Untouched")
        store.append("evidence", {"concept": "shadow-run", "kind": "contradicted", "note": "thought both checks decide"})
        store.append("evidence", {"concept": "outbox", "kind": "demonstrated_unprompted"})

    def test_session_start_gives_profile(self):
        self.seed()
        text = self.context(hook_event_name="SessionStart")
        self.assertIn("Unknown: Shadow run\n", text)
        self.assertIn("Known: Outbox\n", text)
        self.assertNotIn("Untouched", text)

    def test_profile_lists_every_topic_and_rules_out_quizzing(self):
        for i in range(40):
            c.add_concept(f"topic-{i}", f"Topic number {i}")
            store.append("evidence", {"concept": f"topic-{i}", "kind": "claimed_unknown"})
        text = self.context(hook_event_name="SessionStart")
        self.assertTrue(all(f"Topic number {i}" in text for i in range(40)))
        self.assertIn("Never ask a question whose answer you already have", text)

    def test_empty_store_still_points_to_the_record_skill(self):
        text = self.context(hook_event_name="SessionStart")
        self.assertIn("nothing is recorded yet", text)
        self.assertIn("common-ground:record", text)

    def test_prompt_gives_only_mentioned_concepts(self):
        self.seed()
        text = self.context(hook_event_name="UserPromptSubmit", prompt="is a shadow run worth it?")
        self.assertIn("Shadow run [unknown", text)
        self.assertIn("thought both checks decide", text)
        self.assertNotIn("Outbox", text)

    def test_every_message_gets_the_record_reminder_but_not_the_guide(self):
        self.seed()
        for prompt in ("yes", "is a shadow run worth it?"):
            text = self.context(hook_event_name="UserPromptSubmit", prompt=prompt)
            self.assertIn("common-ground:record", text)
            self.assertNotIn("How to use this", text)

    def test_can_be_turned_off(self):
        self.seed()
        with mock.patch.dict("os.environ", {"COMMON_GROUND_HOOK": "off"}):
            self.assertEqual(self.hook('{"hook_event_name": "SessionStart"}'), "")

    def test_silent_for_background_task_results(self):
        self.seed()
        self.assertEqual(self.hook('{"hook_event_name": "UserPromptSubmit", "prompt": "<task-notification> shadow run"}'), "")

    def test_profile_says_how_to_look_up_a_listed_topic(self):
        self.seed()
        text = self.context(hook_event_name="SessionStart")
        self.assertRegex(text, r"`/\S+/bin/cg show '<topic name>'`")

    def test_silent_for_messages_matching_the_skip_pattern(self):
        self.seed()
        with mock.patch.dict("os.environ", {"COMMON_GROUND_SKIP_PATTERN": r"^(\[App:|Build \d+ finished)"}):
            for prompt in ("[App: a bot sent this] shadow run", "Build 12 finished: shadow run"):
                self.assertEqual(self.hook(json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": prompt})), "")
            self.assertIn("Shadow run", self.context(hook_event_name="UserPromptSubmit", prompt="about [App: shadow run"))

    def test_bad_skip_pattern_skips_nothing(self):
        self.seed()
        with mock.patch.dict("os.environ", {"COMMON_GROUND_SKIP_PATTERN": "(unclosed"}):
            self.assertIn("Shadow run", self.context(hook_event_name="UserPromptSubmit", prompt="shadow run"))

    def test_bad_input_never_fails(self):
        self.assertEqual(self.hook("not json"), "")
        self.assertEqual(self.hook("[]"), "")

    def test_hook_writes_nothing(self):
        self.seed()
        before = [store.read(f) for f in store.FILES]
        self.context(hook_event_name="UserPromptSubmit", prompt="shadow run")
        self.assertEqual([store.read(f) for f in store.FILES], before)
