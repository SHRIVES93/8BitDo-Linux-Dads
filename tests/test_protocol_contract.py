"""A single status schema supplies client types and runtime validation."""
import unittest
import json
from tools import protocol_contract as contract


class ContractTests(unittest.TestCase):
    def test_generated_client_matches_schema(self):
        self.assertEqual(contract.OUTPUT.read_text(), contract.rendered())

    def test_unknown_schema_keywords_cannot_silently_drop_validation(self):
        with self.assertRaises(ValueError):
            contract.typescript({"type": "string", "not": {"type": "string"}})

    def test_required_boolean_is_not_a_number_or_missing(self):
        spec = {"type": "object", "properties": {"ready": {"type": "boolean"}}, "required": ["ready"]}
        self.assertTrue(contract.validate(spec, {"ready": False, "additive": "allowed"}))
        self.assertFalse(contract.validate(spec, {"ready": 0}))
        self.assertFalse(contract.validate(spec, {}))

    def test_shared_legacy_and_recovery_fixtures_validate(self):
        for path in (contract.ROOT / "protocol/fixtures").glob("*.json"):
            with self.subTest(path=path.name):
                self.assertTrue(contract.validate(contract.schema(), json.loads(path.read_text())))
