from datetime import datetime, timezone

from tests.helpers import StoreTestCase
from common_ground import concepts as c
from common_ground import estimator as est

T0 = "2026-12-01T00:00:00Z"
NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def ev(concept, kind, at=T0, eid=None, session=None, note=""):
    r = {"concept": concept, "kind": kind, "at": at, "eid": eid or f"{concept}-{kind}-{at}", "note": note}
    if session:
        r["session"] = session
    return r


class EstimatorTest(StoreTestCase):
    def setUp(self):
        super().setUp()
        for i in ("goal", "pre", "a", "b", "other"):
            c.add_concept(i, f"Concept {i}")

    def est(self, concept, evidence, now=NOW):
        return est.estimate(c.load_graph(), evidence, concept, now)

    def test_no_evidence_is_prior(self):
        e = self.est("goal", [])
        self.assertEqual(e.p, 0.30)
        self.assertEqual(e.band, "unknown")

    def test_demonstrated_from_prior(self):
        e = self.est("goal", [ev("goal", "demonstrated")])
        self.assertEqual(round(e.p, 2), 0.66)
        self.assertEqual(e.band, "unsure")

    def test_contradicted_from_prior(self):
        e = self.est("goal", [ev("goal", "contradicted", note="thinks refresh is client-side")])
        self.assertEqual(round(e.p, 2), 0.05)
        self.assertEqual(e.misconceptions, ["thinks refresh is client-side"])

    def test_explained_barely_moves(self):
        self.assertEqual(round(self.est("goal", [ev("goal", "explained")]).p, 3), 0.335)

    def test_two_demonstrated_is_known(self):
        evs = [ev("goal", "demonstrated", eid="1"), ev("goal", "demonstrated", eid="2")]
        self.assertEqual(self.est("goal", evs).band, "known")

    def test_propagates_up_not_down(self):
        c.add_link("goal", "needs_first", "pre")
        e = self.est("pre", [ev("goal", "demonstrated")])
        self.assertEqual(round(e.p, 2), 0.49)
        self.assertEqual(e.steps[0].via, "goal")
        self.assertEqual(self.est("goal", [ev("pre", "demonstrated")]).p, 0.30)

    def test_detail_of_propagates_to_parent(self):
        c.add_link("a", "detail_of", "b")
        self.assertEqual(round(self.est("b", [ev("a", "demonstrated")]).p, 2), 0.49)

    def test_related_does_not_propagate(self):
        c.add_link("a", "related", "b")
        self.assertEqual(self.est("b", [ev("a", "demonstrated")]).p, 0.30)

    def test_decay_halves_distance_after_half_life(self):
        later = datetime(2027, 3, 31, tzinfo=timezone.utc)  # 120 days: 60, doubled by the demonstration
        e = self.est("goal", [ev("goal", "demonstrated")], now=later)
        self.assertAlmostEqual(e.p, 0.30 + (0.27 / 0.41 - 0.30) * 0.5, places=3)

    def test_saying_it_back_counts_by_whose_words(self):
        p = {k: self.est("goal", [ev("goal", k)]).p for k in ("repeated", "applied_with_help", "restated", "demonstrated")}
        self.assertEqual(sorted(p, key=p.get), ["repeated", "applied_with_help", "restated", "demonstrated"])
        self.assertAlmostEqual(p["repeated"], 0.36, places=2)
        self.assertAlmostEqual(p["restated"], 0.61, places=2)

    def test_later_demonstration_overrides_mixups(self):
        mixups = [ev("goal", "contradicted", eid=f"x{i}", note="old belief") for i in range(3)]
        clean = self.est("goal", [ev("goal", "demonstrated")]).p
        e = self.est("goal", mixups + [ev("goal", "demonstrated")])
        self.assertAlmostEqual(e.p, clean)
        self.assertEqual(e.misconceptions, [])
        self.assertEqual(len(e.steps), 4)

    def test_mixup_after_demonstration_still_counts(self):
        e = self.est("goal", [ev("goal", "demonstrated"), ev("goal", "contradicted", note="new belief")])
        self.assertLess(e.p, 0.40)
        self.assertEqual(e.misconceptions, ["new belief"])

    def test_inferred_credit_does_not_override_a_mixup(self):
        c.add_link("goal", "needs_first", "pre")
        e = self.est("pre", [ev("pre", "contradicted", note="old belief"), ev("goal", "demonstrated")])
        self.assertEqual(e.misconceptions, ["old belief"])

    def test_retracted_entry_ignored(self):
        evs = [ev("goal", "demonstrated", eid="x1"), {"type": "retract", "eid": "x1", "at": T0}]
        self.assertEqual(self.est("goal", evs).p, 0.30)

    def test_evidence_on_merged_id_counts_for_target(self):
        c.merge("a", "b")
        self.assertEqual(round(self.est("b", [ev("a", "demonstrated")]).p, 2), 0.66)

    def test_cycle_terminates(self):
        c.add_link("a", "needs_first", "b")
        c.add_link("b", "needs_first", "a")
        all_ = est.estimate_all(c.load_graph(), [ev("a", "demonstrated")], NOW)
        self.assertEqual(len(all_["b"].steps), 1)
        self.assertEqual(len(all_["a"].steps), 1)

    def test_cleared_includes_propagated(self):
        c.add_link("goal", "needs_first", "pre")
        evs = [ev("goal", "demonstrated", session="s1"), ev("other", "demonstrated", session="s2")]
        self.assertEqual(est.cleared(c.load_graph(), evs, "s1"), {"goal", "pre"})

    def test_evidence_missing_concept_ignored(self):
        evs = [{"kind": "demonstrated", "at": T0, "eid": "z"}, ev("goal", "demonstrated")]
        self.assertEqual(round(self.est("goal", evs).p, 2), 0.66)

    def test_unprompted_from_prior_is_known(self):
        e = self.est("goal", [ev("goal", "demonstrated_unprompted")])
        self.assertEqual(round(e.p, 2), 0.79)
        self.assertEqual(e.band, "known")

    def test_unprompted_propagates_and_clears(self):
        c.add_link("goal", "needs_first", "pre")
        evs = [ev("goal", "demonstrated_unprompted", session="s1")]
        self.assertEqual(self.est("pre", evs).steps[0].via, "goal")
        self.assertEqual(est.cleared(c.load_graph(), evs, "s1"), {"goal", "pre"})

    def test_inferred_credit_capped_at_sources(self):
        c.add_link("a", "needs_first", "pre")
        c.add_link("b", "needs_first", "pre")
        evs = [ev("a", "demonstrated", eid="1"), ev("b", "demonstrated", eid="2")]
        e = self.est("pre", evs)
        self.assertEqual(round(e.p, 2), 0.66)
        self.assertEqual(e.capped_by, "a")

    def test_cap_does_not_lower_direct_evidence(self):
        c.add_link("a", "needs_first", "pre")
        evs = [ev("a", "demonstrated", eid="1"), ev("pre", "demonstrated_unprompted", eid="2")]
        e = self.est("pre", evs)
        self.assertGreater(e.p, 0.79)
        self.assertIsNone(e.capped_by)

    def test_omitted_lowers_slightly(self):
        e = self.est("pre", [ev("pre", "omitted", note="left out when explaining goal")])
        self.assertEqual(round(e.p, 2), 0.22)
        self.assertEqual(e.band, "unknown")
        self.assertEqual(e.misconceptions, [])
