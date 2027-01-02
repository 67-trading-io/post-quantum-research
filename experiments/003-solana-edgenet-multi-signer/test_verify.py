# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
"""The verifier accepts the saved evidence and rejects altered copies."""

import json
import shutil
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from cryptography.exceptions import InvalidSignature

import verify

HERE = Path(__file__).resolve().parent


class Tampered(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        shutil.copytree(HERE / "evidence", self.dir / "evidence")
        self.saved = verify.ROOT
        verify.ROOT = self.dir / "evidence"

    def tearDown(self):
        verify.ROOT = self.saved
        shutil.rmtree(self.dir)

    def reseal(self):
        root = verify.ROOT
        files = sorted(p for p in root.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
        (root / "SHA256SUMS").write_text(
            "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n" for p in files)
        )

    def flip(self, name, at):
        p = verify.ROOT / name
        b = bytearray(p.read_bytes())
        b[at] ^= 1
        p.write_bytes(bytes(b))

    def edit_json(self, name, fn):
        p = verify.ROOT / name
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d))

    def rejects(self):
        with self.assertRaises((ValueError, KeyError, InvalidSignature, StopIteration)):
            verify.offline()

    def test_saved_evidence_passes(self):
        verify.offline()

    def test_unsealed_change_is_caught_by_manifest(self):
        self.flip("transaction.bin", 10)
        self.rejects()

    def test_resealed_wire_changes(self):
        m, e = verify.MSG_LEN, verify.ENTRY
        cases = {
            "message": 50,
            "version": 0,
            "standard scheme": m,
            "standard bump": m + 1,
            "standard key": m + 2 + 7,
            "standard signature": m + 2 + verify.PK_LEN + 9,
            "threshold scheme": m + e,
            "threshold bump": m + e + 1,
            "threshold key": m + e + 2 + 7,
            "threshold signature": m + e + 2 + verify.PK_LEN + 9,
        }
        for label, at in cases.items():
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                self.flip("transaction.bin", at)
                self.reseal()
                self.rejects()

    def test_resealed_metadata_changes(self):
        for key, value in (
            ("destination", "11111111111111111111111111111112"),
            ("recent_blockhash", "11111111111111111111111111111111"),
            ("transfer_authority", "11111111111111111111111111111112"),
            ("amount_lamports", 2000001),
        ):
            with self.subTest(key):
                self.tearDown()
                self.setUp()
                self.edit_json("transaction.json", lambda d: d.__setitem__(key, value))
                self.reseal()
                self.rejects()

    def test_resealed_negative_file_changes(self):
        for case in verify.NEGATIVE:
            with self.subTest(case):
                self.tearDown()
                self.setUp()
                name = f"negative/{case}.bin"
                self.flip(name, 20)
                # keep the record consistent with the altered file
                data = (verify.ROOT / name).read_bytes()
                self.edit_json(
                    "negative-simulations.json",
                    lambda d: [n.__setitem__("sha256", sha256(data).hexdigest()) for n in d if n["case"] == case],
                )
                self.reseal()
                self.rejects()

    def test_unsafe_manifest_paths(self):
        manifest = verify.ROOT / "SHA256SUMS"
        good = manifest.read_text()
        first = good.splitlines()[0]
        digest_, name = first.split("  ", 1)
        for label, extra in (
            ("parent", f"{digest_}  ../{name}"),
            ("absolute", f"{digest_}  /{name}"),
            ("dot", f"{digest_}  ./{name}"),
            ("duplicate", first),
        ):
            with self.subTest(label):
                manifest.write_text(good + extra + "\n")
                self.rejects()
        manifest.write_text(good)
        target = verify.ROOT / "message.bin"
        moved = verify.ROOT / "message.real"
        target.rename(moved)
        target.symlink_to(moved.name)
        self.rejects()

    def test_negative_record_change(self):
        self.edit_json(
            "negative-simulations.json",
            lambda d: d[0]["reply"]["result"]["value"].__setitem__("err", None),
        )
        self.reseal()
        self.rejects()

    def test_negative_cost_units_change(self):
        self.edit_json(
            "block.json",
            lambda d: d["transaction"]["meta"].__setitem__("costUnits", 9999),
        )
        self.reseal()
        self.rejects()


if __name__ == "__main__":
    unittest.main()
