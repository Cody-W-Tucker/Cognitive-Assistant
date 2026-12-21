import unittest

import opportunities


class OpportunityTests(unittest.TestCase):
    def test_minimal_pairs_and_independent_sources(self) -> None:
        inventory = {
            "needs": [{"id": "n", "requires": ["x", "y"], "evidence": ["recipient"]}],
            "capabilities": [
                {"id": "a", "provides": ["x"], "evidence": ["demo1"]},
                {"id": "b", "provides": ["y"], "evidence": ["demo2"]},
                {"id": "ab", "provides": ["x", "y"], "evidence": ["demo3"]},
                {"id": "wish", "provides": ["x", "y"], "evidence": ["recipient"]},
            ],
        }
        result = opportunities.match(inventory)["matches"][0]
        self.assertEqual(result["single"], ["ab"])
        self.assertEqual(result["pairs"], [("a", "b")])
        inventory["needs"][0]["requires"].append("z")
        result = opportunities.match(inventory)["matches"][0]
        self.assertEqual(result["unsupported"], ["z"])
        self.assertFalse(result["pairs"])
