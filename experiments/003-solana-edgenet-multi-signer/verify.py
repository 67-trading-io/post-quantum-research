# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
"""Read-only verifier for the two-signer transfer in 67-PQ-EXP-003."""

import argparse
import base64
import json
import sys
import urllib.request
from hashlib import sha256
from pathlib import Path, PurePosixPath

from blake3 import blake3
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from solders.hash import Hash
from solders.message import MessageV1, TransactionConfig, to_bytes_versioned
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer

ROOT = Path(__file__).resolve().parent / "evidence"
GENESIS = "AE5oKD8UMTERYvmqBFaUepp6YFXUHzaeZfsxm4swKqFC"
TXID = "2c516f02a883232a084c8132fdd8b76b3a8ac90b8d8065aa8852948c1929f237"
SLOT = 1007431
BLOCK_TIME = 1798232244
VERSION_INFO = {"feature-set": 1495167912, "solana-core": "5.0.0-alpha.2"}
MSG_LEN, PK_LEN, SIG_LEN = 196, 1312, 2420
ENTRY = 2 + PK_LEN + SIG_LEN
AMOUNT, FEE = 2000000, 10000
PRE = [10000000, 10000000, 0, 1]
POST = [9990000, 8000000, 2000000, 1]
CONFIG = {
    "commitment": "finalized",
    "encoding": "base64",
    "maxSupportedTransactionVersion": 2,
}
NEGATIVE = {
    "bad-standard-signature": "SignatureFailure",
    "bad-threshold-signature": "SignatureFailure",
    "entries-swapped": "SignatureFailure",
    "message-altered": "SignatureFailure",
    "missing-standard": -32602,
    "missing-threshold": -32602,
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def safe_name(name):
    parts = PurePosixPath(name).parts
    require(
        name
        and not name.startswith("/")
        and "\\" not in name
        and all(part not in ("", ".", "..") for part in parts)
        and PurePosixPath(*parts).as_posix() == name,
        f"unsafe manifest path {name!r}",
    )
    path = ROOT
    for part in parts:
        path = path / part
        require(not path.is_symlink(), f"symlink in manifest path {name!r}")
    require(path.is_file(), f"not a regular file {name!r}")
    return path


def read_bundle():
    require(not (ROOT / "SHA256SUMS").is_symlink(), "manifest is a symlink")
    lines = (ROOT / "SHA256SUMS").read_text().splitlines()
    require(all(len(line.split("  ", 1)) == 2 for line in lines), "manifest format")
    names = [line.split("  ", 1)[1] for line in lines]
    require(len(names) == len(set(names)), "duplicate manifest entry")
    files = {name: safe_name(name).read_bytes() for name in names}
    require(
        set(lines) == {digest(c) + "  " + n for n, c in files.items()}
        and {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
        == set(names) | {"SHA256SUMS"},
        "checksum manifest",
    )
    return files


def typed_signer(pk):
    return Pubkey.find_program_address(
        [b"typed-signer", b"\x01", sha256(pk).digest()], Pubkey.default()
    )


def entries(w):
    require(len(w) == MSG_LEN + 2 * ENTRY and w[0] == 130, "v2 layout")
    out = []
    for i in range(2):
        e = w[MSG_LEN + i * ENTRY : MSG_LEN + (i + 1) * ENTRY]
        require(e[0] == 1, "scheme ML-DSA-44")
        out.append((e[1], e[2 : 2 + PK_LEN], e[2 + PK_LEN :]))
    return out


def check_wire(w, t):
    msg = w[:MSG_LEN]
    (bump0, pk0, sig0), (bump1, pk1, sig1) = entries(w)
    payer, b0 = typed_signer(pk0)
    authority, b1 = typed_signer(pk1)
    require(
        (bump0, bump1) == (b0, b1) == (t["bump_fee_payer"], t["bump_transfer_authority"])
        and str(payer) == t["fee_payer"]
        and str(authority) == t["transfer_authority"],
        "typed signers",
    )
    dest = Pubkey.from_string(t["destination"])
    ix = transfer(TransferParams(from_pubkey=authority, to_pubkey=dest, lamports=AMOUNT))
    cfg = TransactionConfig(
        compute_unit_limit=100000, loaded_accounts_data_size_limit=1048576
    )
    ref = to_bytes_versioned(
        MessageV1.try_compile(payer, [ix], Hash.from_string(t["recent_blockhash"]), cfg)
    )
    require(ref[0] == 129 and msg == b"\x82" + ref[1:], "transfer message")
    # Each entry verifies with its own 32-byte address as the FIPS 204 context.
    MLDSA44PublicKey.from_public_bytes(pk0).verify(sig0, msg, bytes(payer))
    MLDSA44PublicKey.from_public_bytes(pk1).verify(sig1, msg, bytes(authority))
    for pk, sig, ctx in (
        (pk0, sig0, bytes(authority)),
        (pk1, sig1, bytes(payer)),
        (pk0, sig0, b""),
        (pk1, sig1, b""),
    ):
        try:
            MLDSA44PublicKey.from_public_bytes(pk).verify(sig, msg, ctx)
        except InvalidSignature:
            continue
        raise ValueError("signature accepted under a wrong context")
    h = blake3(b"solana-tx-message-v1" + msg).digest()
    require(
        h.hex() == TXID == t["returned_id"] and str(Hash(h)) == t["expected_id"],
        "transaction ID",
    )
    require(
        digest(msg) == t["message_sha256"] and digest(w) == t["wire_sha256"],
        "payload hashes",
    )
    return (pk0, sig0), (pk1, sig1)


def flip(w, at):
    b = bytearray(w)
    b[at] ^= 0x01
    return bytes(b)


def expected_negatives(w):
    """Rebuild the six altered transactions from the submitted bytes.

    Entry 0 is the fee payer (standard signer), entry 1 the transfer authority
    (threshold signer). A changed byte is XOR 0x01, at offset 100 inside the
    signature for the signature cases and at the last message byte otherwise.
    """
    m, e0, e1 = w[:MSG_LEN], w[MSG_LEN : MSG_LEN + ENTRY], w[MSG_LEN + ENTRY :]
    sig = 2 + PK_LEN + 100
    return {
        "bad-standard-signature": flip(w, MSG_LEN + sig),
        "bad-threshold-signature": flip(w, MSG_LEN + ENTRY + sig),
        "entries-swapped": m + e1 + e0,
        "message-altered": flip(w, MSG_LEN - 1),
        "missing-standard": m + e1,
        "missing-threshold": m + e0,
    }


def check_tx(tx, w):
    require(
        tx
        and tx["version"] == 2
        and tx["transaction"] == [base64.b64encode(w).decode(), "base64"],
        "recorded v2 bytes",
    )
    m = tx["meta"]
    require(
        m["err"] is None
        and m["fee"] == FEE
        and m["computeUnitsConsumed"] == 150
        and m["costUnits"] == 2501,
        "execution",
    )
    require(m["preBalances"] == PRE and m["postBalances"] == POST, "balances")


def offline():
    files = read_bundle()
    t = json.loads(files["transaction.json"])
    w = files["transaction.bin"]
    (pk0, sig0), (pk1, sig1) = check_wire(w, t)
    require(
        (w[:MSG_LEN], pk0, sig0, pk1, sig1)
        == (
            files["message.bin"],
            files["standard-public-key.bin"],
            files["standard-signature.bin"],
            files["threshold-public-key.bin"],
            files["threshold-signature.bin"],
        ),
        "detached artifacts",
    )
    require(t["amount_lamports"] == AMOUNT and t["fee_lamports"] == FEE, "amounts")
    require(
        t["message_bytes"] == MSG_LEN
        and t["wire_bytes"] == len(w) == MSG_LEN + 2 * ENTRY
        and t["slot"] == SLOT
        and t["block_time"] == BLOCK_TIME,
        "transaction metadata",
    )
    calls = json.loads(files["rpc.json"])

    def one(method):
        xs = [c for c in calls if c["method"] == method]
        require(len(xs) == 1, f"expected one {method} record")
        return xs[0]

    require(one("getGenesisHash")["reply"]["result"] == t["genesis"] == GENESIS, "genesis")
    require(one("getVersion")["reply"]["result"] == t["rpc_version"] == VERSION_INFO, "rpc version")
    require(
        one("getLatestBlockhash")["reply"]["result"]["value"]["blockhash"]
        == t["recent_blockhash"],
        "recent blockhash",
    )
    sim = one("simulateTransaction")
    require(
        sim["params"][0] == "@transaction"
        and sim["params"][1]["sigVerify"] is True
        and sim["params"][1]["replaceRecentBlockhash"] is False
        and sim["reply"]["result"]["value"]["err"] is None,
        "simulation",
    )
    send = one("sendTransaction")
    require(send["params"][0] == "@transaction" and send["reply"]["result"] == TXID, "submission")
    gts = [c for c in calls if c["method"] == "getTransaction"]
    require(
        {c["params"][1]["encoding"] for c in gts} == {"json", "base64"}
        and all(c["params"][0] == TXID and c["params"][1]["commitment"] == "finalized" for c in gts),
        "finalized queries",
    )
    tx = next(c["reply"]["result"] for c in gts if c["params"][1]["encoding"] == "base64")
    block = json.loads(files["block.json"])
    require(
        tx["slot"] == block["slot"] == t["slot"] == SLOT
        and block["index"] == 0
        and block["blockhash"] == t["blockhash"]
        and tx["blockTime"] == block["blockTime"] == t["block_time"] == BLOCK_TIME,
        "block metadata",
    )
    check_tx(tx, w)
    check_tx(block["transaction"], w)
    balances = {
        c["params"][0]: c["reply"]["result"]
        for c in calls
        if c["method"] == "getBalance" and c["params"][1].get("minContextSlot") == SLOT
    }
    for addr, amount in (
        (t["fee_payer"], POST[0]),
        (t["transfer_authority"], POST[1]),
        (t["destination"], POST[2]),
    ):
        require(
            balances[addr]["context"]["slot"] >= SLOT and balances[addr]["value"] == amount,
            "balance query",
        )
    negatives = json.loads(files["negative-simulations.json"])
    require({n["case"] for n in negatives} == set(NEGATIVE), "negative cases")
    rebuilt = expected_negatives(w)
    for n in negatives:
        b = files[n["file"]]
        require(
            n["file"] == f"negative/{n['case']}.bin" and b == rebuilt[n["case"]],
            f"negative {n['case']} differs from the rebuilt alteration",
        )
        require(
            digest(b) == n["sha256"]
            and n["bytes"] == len(b)
            and n["params"][0] == "@negative"
            and n["params"][1]["sigVerify"] is True
            and n["params"][1]["replaceRecentBlockhash"] is False,
            "negative file",
        )
        want, reply = NEGATIVE[n["case"]], n["reply"]
        if isinstance(want, str):
            require(reply["result"]["value"]["err"] == want, f"negative {n['case']}")
        else:
            require(reply["error"]["code"] == want, f"negative {n['case']}")
    print("PASS offline: v2 transfer, two ML-DSA-44 typed signers, ID, recorded RPC, block and negative simulations")
    return w, t


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(
        "https://edgenet.solana.com", body, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as reply:
        data = json.load(reply)
    require(
        data.get("id") == 1 and data.get("result") is not None,
        f"{method} unavailable: {data.get('error')}",
    )
    return data["result"]


def online(w, t):
    require(rpc("getGenesisHash", []) == GENESIS, "edgenet genesis changed")
    tx = rpc("getTransaction", [TXID, CONFIG])
    require(tx["slot"] == SLOT and tx["blockTime"] == BLOCK_TIME, "network transaction")
    check_tx(tx, w)
    block = rpc("getBlock", [SLOT, dict(CONFIG, transactionDetails="full", rewards=False)])
    require(block["blockhash"] == t["blockhash"] and block["blockTime"] == BLOCK_TIME, "network block")
    require(
        any(x["transaction"] == [base64.b64encode(w).decode(), "base64"] for x in block["transactions"]),
        "transaction in block",
    )
    print("PASS online: finalized transaction and block", SLOT, TXID)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="also query edgenet over HTTPS")
    args = parser.parse_args()
    try:
        wire, metadata = offline()
        if args.online:
            online(wire, metadata)
    except InvalidSignature:
        sys.exit("FAIL: invalid ML-DSA-44 signature")
    except (ValueError, KeyError, TypeError, IndexError, OSError, StopIteration) as error:
        sys.exit(f"Verification incomplete: {error}")
