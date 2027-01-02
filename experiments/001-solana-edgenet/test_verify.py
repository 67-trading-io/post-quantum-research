# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey

import verify


class TransferTests(unittest.TestCase):
    def setUp(self):
        files = verify.read_bundle()
        self.wire = files["transaction.bin"]
        self.t = json.loads(files["transaction.json"])
        self.key = MLDSA44PublicKey.from_public_bytes(files["public-key.bin"])

    def test_reference(self):
        verify.offline()

    def test_context(self):
        for context in [b"", bytes(32)]:
            with self.assertRaises(InvalidSignature):
                self.key.verify(self.wire[1478:], self.wire[:164], context)

    def test_message(self):
        with self.assertRaises(InvalidSignature):
            self.key.verify(
                self.wire[1478:],
                self.wire[:163] + bytes([self.wire[163] ^ 1]),
                self.wire[42:74],
            )

    def test_signature(self):
        with self.assertRaises(InvalidSignature):
            verify.check_wire(self.wire[:-1] + bytes([self.wire[-1] ^ 1]), self.t)

    def test_fields(self):
        for field, index in {
            "version": 0,
            "blockhash": 8,
            "payer": 42,
            "destination": 74,
            "amount": 156,
            "scheme": 164,
            "bump": 165,
            "public_key": 166,
        }.items():
            bad = bytearray(self.wire)
            bad[index] ^= 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify.check_wire(bytes(bad), self.t)

    def test_trailing_byte(self):
        with self.assertRaises(ValueError):
            verify.check_wire(self.wire + b"\0", self.t)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.files = verify.read_bundle()
        self.entries = json.loads(self.files["rpc.json"])
        self.block = json.loads(self.files["block.json"])
        self.info = json.loads(self.files["transaction.json"])

    def entry(self, method):
        return next(e for e in self.entries if e["method"] == method)

    def rejected(self, label, *, refresh=True):
        # Recompute the manifest so a checksum failure cannot mask a semantic gap.
        files = self.files.copy()
        for name, obj in [
            ("rpc.json", self.entries),
            ("block.json", self.block),
            ("transaction.json", self.info),
        ]:
            files[name] = json.dumps(obj).encode()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, data in files.items():
                (root / name).write_bytes(data)
            source = files if refresh else self.files
            (root / "SHA256SUMS").write_text(
                "".join(
                    f"{verify.digest(data)}  {name}\n" for name, data in source.items()
                )
            )
            with (
                patch.object(verify, "ROOT", root),
                self.assertRaisesRegex(ValueError, label),
            ):
                verify.offline()

    def test_simulation_signature_verification_disabled(self):
        self.entry("simulateTransaction")["params"][1]["sigVerify"] = False
        self.rejected("simulateTransaction")

    def test_preflight_disabled(self):
        self.entry("sendTransaction")["params"][1]["skipPreflight"] = True
        self.rejected("sendTransaction")

    def test_duplicate_submission(self):
        self.entries.append(self.entry("sendTransaction"))
        self.rejected("sendTransaction")

    def test_duplicate_simulation(self):
        self.entries.append(self.entry("simulateTransaction"))
        self.rejected("simulateTransaction")

    def test_missing_call(self):
        for method in ("simulateTransaction", "sendTransaction"):
            with self.subTest(method=method):
                item = self.entry(method)
                index = self.entries.index(item)
                self.entries.pop(index)
                self.rejected(method)
                self.entries.insert(index, item)

    def test_wrong_transaction_reference(self):
        for method in ("simulateTransaction", "sendTransaction"):
            with self.subTest(method=method):
                params = self.entry(method)["params"]
                params[0] = "@other"
                self.rejected(method)
                params[0] = "@transaction"

    def test_wrong_options(self):
        for method, key, value in [
            ("simulateTransaction", "replaceRecentBlockhash", True),
            ("simulateTransaction", "commitment", "processed"),
            ("simulateTransaction", "encoding", "base58"),
            ("simulateTransaction", "sigVerify", 1),
            ("sendTransaction", "preflightCommitment", "processed"),
            ("sendTransaction", "encoding", "base58"),
            ("sendTransaction", "maxRetries", 1),
            ("sendTransaction", "skipPreflight", 0),
        ]:
            with self.subTest(method=method, key=key):
                options = self.entry(method)["params"][1]
                with patch.dict(options, {key: value}):
                    self.rejected(method)

    def test_recorded_block_time_mismatch(self):
        self.block["blockTime"] = 0
        self.entry("getTransaction")["reply"]["result"]["blockTime"] = 0
        self.rejected("block time")

    def test_wrong_summary_time(self):
        self.info["block_time"] = 0
        self.rejected("block time")

    def test_online_block_time_mismatch(self):
        tx = self.entry("getTransaction")["reply"]["result"]
        block = {**self.block, "transactions": [self.block["transaction"]]}
        for tx_time, block_time in [(0, 0), (0, 1797898706), (1797898706, 0)]:
            with self.subTest(tx_time=tx_time, block_time=block_time):
                replies = [
                    verify.GENESIS,
                    {**tx, "blockTime": tx_time},
                    {**block, "blockTime": block_time},
                ]
                with (
                    patch.object(verify, "rpc", side_effect=replies),
                    self.assertRaisesRegex(ValueError, "block time"),
                ):
                    verify.online(self.files["transaction.bin"], self.info)

    def test_wrong_finalized_commitment(self):
        self.entry("getTransaction")["params"][1]["commitment"] = "confirmed"
        self.rejected("finalized query")

    def test_wrong_post_balances(self):
        self.entry("getTransaction")["reply"]["result"]["meta"]["postBalances"][0] += 1
        self.rejected("balances")

    def test_wrong_execution_fee(self):
        self.block["transaction"]["meta"]["fee"] += 1
        self.rejected("execution")

    def test_wrong_cost_units(self):
        self.block["transaction"]["meta"]["costUnits"] += 1
        self.rejected("execution")

    def test_wrong_recorded_cost_units(self):
        self.entry("getTransaction")["reply"]["result"]["meta"]["costUnits"] += 1
        self.rejected("execution")

    def test_manifest_mismatch(self):
        self.block["blockTime"] = 0
        self.rejected("checksum manifest", refresh=False)


if __name__ == "__main__":
    unittest.main()
