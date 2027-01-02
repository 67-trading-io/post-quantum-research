# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
import copy
import unittest

from verify import check, load_record


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.r = load_record()

    def test_record(self):
        self.assertEqual(len(check(self.r)), 3962)

    def test_reject_modified_metadata(self):
        changes = [
            ("authority", self.r["destination"]),
            ("mint", self.r["source"]),
            ("destination", self.r["source"]),
            ("source", self.r["destination"]),
            ("amount", 2),
            ("transaction_id", "0" * 64),
            ("wire_sha256", "0" * 64),
            ("message_sha256", "0" * 64),
        ]
        for key, value in changes:
            with self.subTest(key=key):
                clone = copy.deepcopy(self.r)
                clone[key] = value
                with self.assertRaises(ValueError):
                    check(clone)

    def test_reject_changed_token_delta(self):
        self.r["transfer_rpc"]["meta"]["postTokenBalances"][0]["uiTokenAmount"]["amount"] = "8"
        with self.assertRaises(ValueError):
            check(self.r)

    def test_reject_changed_cost_units(self):
        self.r["transfer_rpc"]["meta"]["costUnits"] = 9999
        with self.assertRaises(ValueError):
            check(self.r)

    def test_reject_nonfinalized_status(self):
        self.r["status_rpc"]["confirmationStatus"] = "confirmed"
        with self.assertRaises(ValueError):
            check(self.r)

    def test_reject_changed_block_wire(self):
        self.r["block_transaction"]["transaction"][0] = "AA=="
        with self.assertRaises(ValueError):
            check(self.r)


if __name__ == "__main__":
    unittest.main()
