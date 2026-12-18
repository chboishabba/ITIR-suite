"""Offline negative controls for the existing ITIR formal gap-join CLI."""
import importlib.util
import pathlib
import unittest

PATH = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "formal_gap_join.py"
SPEC = importlib.util.spec_from_file_location("formal_gap_join", PATH)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class GapJoinTests(unittest.TestCase):
    def setUp(self):
        self.item = {
            "obligation_ref": "DASHI.Obligation.Hecke",
            "query": "Hecke prime-power recurrence",
            "target_prover": "lean",
            "statement_digest": "a"*64,
        }

    @staticmethod
    def good(payload):
        return {"candidate_only": True, "establishes_proof": False,
                "authority_kind": "obligation_routing", "summary": {},
                "evidence_digest": "b"*64,
                "route_binding": {
                    **{k: payload[k] for k in ("query", "demand_ref",
                        "external_obligation_ref", "statement_digest", "target_prover")},
                    "requested_limit": payload["limit"], "route_id": "route",
                    "external_route_id": "external-route", "absence_status": "search_incomplete",
                    "debt_kind": "discovery-debt", "recommended_backend": "repository-discovery",
                    "generation_permitted": False},
                "discovery": {"candidate_only": True, "establishes_proof": False,
                              "authority_kind": "similarity", "summary": {},
                              "evidence_digest": "c"*64},
                "candidate_matches": [], "candidate_match_count": 0,
                "candidate_matches_truncated": False}

    def test_one_route_and_exact_statement_digest(self):
        seen = []
        def route(payload):
            seen.append(payload)
            return self.good(payload)
        output = mod.join_one({**self.item, "limit": 3}, route)
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0]["statement_digest"], "a"*64)
        self.assertEqual(seen[0]["limit"], 3)
        self.assertEqual(output["route"]["binding"]["external_route_id"], "external-route")
        self.assertEqual(output["discovery"]["provider_evidence_digest"], "c"*64)
        self.assertTrue(output["shared_route_discovery"])
        self.assertTrue(output["candidate_only"])
        self.assertFalse(output["discharges_obligation"])

    def test_refuse_actor_supplied_promotion(self):
        with self.assertRaisesRegex(ValueError, "non-candidate"):
            mod.join_one(self.item, lambda _: {"candidate_only": False, "establishes_proof": True})
        def promoted_discovery(payload):
            r = self.good(payload)
            r["discovery"]["establishes_proof"] = True
            return r
        with self.assertRaisesRegex(ValueError, "non-candidate"):
            mod.join_one(self.item, promoted_discovery)

    def test_refuse_missing_or_foreign_binding(self):
        for key in ("statement_digest", "demand_ref", "requested_limit"):
            def fake(payload):
                r = self.good(payload)
                r["route_binding"][key] = "foreign"
                return r
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "scope"):
                mod.join_one(self.item, fake)
        def missing(payload):
            r = self.good(payload)
            del r["discovery"]
            return r
        with self.assertRaisesRegex(ValueError, "route discovery"):
            mod.join_one(self.item, missing)

    def test_no_duplicate_or_invalid_batch_before_provider(self):
        def forbidden(_):
            raise AssertionError("must not invoke provider")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            mod.run([self.item, self.item], forbidden)
        with self.assertRaises(ValueError):
            mod.run([self.item, {**self.item, "obligation_ref": "other",
                                 "statement_digest": "bad"}], forbidden)

    def test_reject_invalid_digest_prover_and_demand(self):
        for override in ({"statement_digest": "incorrect"},
                         {"target_prover": "ai"}, {"demand_ref": 42},
                         {"demand_ref": ""}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                mod.join_one({**self.item, **override}, self.good)

    def test_bounded_batch(self):
        def forbidden(_):
            raise AssertionError("must not invoke provider")
        with self.assertRaisesRegex(ValueError, "bounded batch"):
            mod.run([self.item] * 501, forbidden)

    def test_match_projection_count_is_not_search_completeness(self):
        def bad(payload):
            r = self.good(payload)
            r["candidate_match_count"] = 20
            return r
        with self.assertRaisesRegex(ValueError, "projection"):
            mod.join_one(self.item, bad)

    def test_deterministic_and_no_proof_promotion(self):
        b = {**self.item, "obligation_ref": "second"}
        result = mod.run([b, self.item], self.good)
        self.assertEqual([x["obligation_ref"] for x in result],
                         ["DASHI.Obligation.Hecke", "second"])
        self.assertTrue(all(x["establishes_proof"] is False for x in result))
        self.assertEqual(result, mod.run([self.item, b], self.good))


if __name__ == "__main__":
    unittest.main()
