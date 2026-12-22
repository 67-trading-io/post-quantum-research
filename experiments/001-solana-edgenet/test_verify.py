# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
import json
import unittest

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


if __name__ == "__main__":
    unittest.main()
