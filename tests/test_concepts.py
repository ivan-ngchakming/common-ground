from tests.helpers import StoreTestCase
from common_ground import concepts as c


class ConceptsTest(StoreTestCase):
    def test_add_and_find_by_alias(self):
        c.add_concept("outbox-pattern", "Transactional outbox pattern", aliases=["outbox"])
        g = c.load_graph()
        self.assertEqual(c.find(g, "Outbox")[0].id, "outbox-pattern")

    def test_duplicate_alias_refused(self):
        c.add_concept("outbox-pattern", "Transactional outbox pattern", aliases=["outbox"])
        with self.assertRaises(ValueError):
            c.add_concept("other", "Something else", aliases=["Outbox"])

    def test_duplicate_id_refused(self):
        c.add_concept("a", "A")
        with self.assertRaises(ValueError):
            c.add_concept("a", "Another")

    def test_non_slug_id_refused(self):
        with self.assertRaises(ValueError):
            c.add_concept("Not A Slug", "x")

    def test_find_token_overlap(self):
        c.add_concept("outbox-pattern", "Transactional outbox pattern")
        c.add_concept("db-index", "Database index")
        ids = [x.id for x in c.find(c.load_graph(), "transactional outbox")]
        self.assertEqual(ids, ["outbox-pattern"])

    def test_link_requires_existing_and_valid_kind(self):
        c.add_concept("a", "A")
        c.add_concept("b", "B")
        with self.assertRaises(ValueError):
            c.add_link("a", "needs_first", "missing")
        with self.assertRaises(ValueError):
            c.add_link("a", "depends", "b")
        with self.assertRaises(ValueError):
            c.add_link("a", "needs_first", "a")
        c.add_link("a", "needs_first", "b")
        self.assertIn(("a", "needs_first", "b"), c.load_graph().links)

    def test_unlink_removes_link(self):
        c.add_concept("a", "A")
        c.add_concept("b", "B")
        c.add_link("a", "related", "b")
        c.unlink("a", "related", "b")
        self.assertEqual(c.load_graph().links, set())
        with self.assertRaises(ValueError):
            c.unlink("a", "related", "b")

    def test_add_alias(self):
        c.add_concept("a", "Alpha")
        c.add_alias("a", "first letter")
        self.assertEqual(c.find(c.load_graph(), "first letter")[0].id, "a")

    def test_merge_chain_resolves(self):
        for i in ("a", "b", "c", "x"):
            c.add_concept(i, f"Concept {i.upper()} thing")
        c.add_link("x", "needs_first", "a")
        c.merge("a", "b")
        c.merge("b", "c")
        g = c.load_graph()
        self.assertEqual(g.resolve("a"), "c")
        ids = [x.id for x in c.find(g, "Concept A thing")]
        self.assertEqual(ids[0], "c")
        self.assertNotIn("a", ids)
        self.assertNotIn("b", ids)
        self.assertEqual(ids.count("c"), 1)
        self.assertIn(("x", "needs_first", "c"), g.links)
        self.assertNotIn("a", g.concepts)

    def test_slugify(self):
        self.assertEqual(c.slugify("Token Refresh (JWT)"), "token-refresh-jwt")

    def test_merged_id_findable_and_not_reusable(self):
        c.add_concept("aaa", "Alpha")
        c.add_concept("ccc", "Gamma")
        c.merge("aaa", "ccc")
        self.assertEqual(c.find(c.load_graph(), "aaa")[0].id, "ccc")
        with self.assertRaises(ValueError):
            c.add_concept("aaa", "Alpha again")

    def test_malformed_concept_events_ignored(self):
        from common_ground import store
        store.append("concepts", {"type": "link", "from": "a"})
        store.append("concepts", {"type": "concept"})
        c.add_concept("b", "B")
        self.assertEqual(list(c.load_graph().concepts), ["b"])
