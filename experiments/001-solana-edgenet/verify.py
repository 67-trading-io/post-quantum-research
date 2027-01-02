# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
"""Read-only verifier for the single transfer in 67-PQ-EXP-001."""

import argparse
import base64
import json
import sys
import urllib.request
from hashlib import sha256
from pathlib import Path

from blake3 import blake3
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from solders.hash import Hash
from solders.message import MessageV1, TransactionConfig, to_bytes_versioned
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer

ROOT = Path(__file__).resolve().parent / "evidence"
GENESIS = "wnK3YuJPu95kQmNkCsSNZVphQBANPDxqXVrwBQndFWk"
TXID = "ee89f6a38b90b545513fca7a906a196c8f3ad0d6b49a9de8d123ec66493888d9"
SLOT = 1906999
BLOCK_TIME = 1797898706
CONFIG = {
    "commitment": "finalized",
    "encoding": "base64",
    "maxSupportedTransactionVersion": 2,
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def read_bundle():
    files = {
        name: (ROOT / name).read_bytes()
        for name in (
            "transaction.json",
            "rpc.json",
            "block.json",
            "transaction.bin",
            "message.bin",
            "public-key.bin",
            "signature.bin",
        )
    }
    expected = {digest(content) + "  " + name for name, content in files.items()}
    require(
        set((ROOT / "SHA256SUMS").read_text().splitlines()) == expected,
        "checksum manifest",
    )
    return files


def check_wire(w, t):
    require(len(w) == 3898 and w[0] == 130 and w[164] == 1, "v2 layout")
    msg, pk, sig = w[:164], w[166:1478], w[1478:]
    payer, bump = Pubkey.find_program_address(
        [b"typed-signer", b"\x01", sha256(pk).digest()], Pubkey.default()
    )
    require(
        w[165] == bump == t["bump"]
        and str(payer) == t["payer"]
        and msg[42:74] == bytes(payer),
        "typed signer",
    )
    dest = Pubkey.from_string(t["destination"])
    ix = transfer(TransferParams(from_pubkey=payer, to_pubkey=dest, lamports=2000000))
    cfg = TransactionConfig(
        compute_unit_limit=100000, loaded_accounts_data_size_limit=1048576
    )
    ref = to_bytes_versioned(
        MessageV1.try_compile(payer, [ix], Hash.from_string(t["recent_blockhash"]), cfg)
    )
    require(ref[0] == 129 and msg == b"\x82" + ref[1:], "transfer message")
    MLDSA44PublicKey.from_public_bytes(pk).verify(sig, msg, bytes(payer))
    h = blake3(b"solana-tx-message-v1" + msg).digest()
    require(
        h.hex() == TXID == t["returned_id"] and str(Hash(h)) == t["expected_id"],
        "transaction ID",
    )
    require(
        digest(msg) == t["message_sha256"] and digest(w) == t["wire_sha256"],
        "payload hashes",
    )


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
        and m["fee"] == 5000
        and m["computeUnitsConsumed"] == 150
        and m["costUnits"] == 1481,
        "execution",
    )
    require(
        m["preBalances"] == [10000000, 0, 1]
        and m["postBalances"] == [7995000, 2000000, 1],
        "balances",
    )


def check_block_time(t, tx, block):
    times = (t.get("block_time"), tx.get("blockTime"), block.get("blockTime"))
    require(
        all(type(value) is int and value == BLOCK_TIME for value in times), "block time"
    )


def offline():
    files = read_bundle()
    t = json.loads(files["transaction.json"])
    w = files["transaction.bin"]
    check_wire(w, t)
    require(
        (w[:164], w[166:1478], w[1478:])
        == (files["message.bin"], files["public-key.bin"], files["signature.bin"]),
        "detached artifacts",
    )
    require(t["amount_lamports"] == 2000000 and t["fee_lamports"] == 5000, "amounts")
    entries = json.loads(files["rpc.json"])

    def result(method, options=None):
        calls = [e for e in entries if e["method"] == method]
        require(len(calls) == 1, f"expected one {method} record")
        call = calls[0]
        if options is not None:
            # JSON distinguishes true/false from 1/0, unlike Python equality.
            expected = ["@transaction", options]
            require(
                json.dumps(call.get("params"), sort_keys=True)
                == json.dumps(expected, sort_keys=True),
                f"{method} parameters",
            )
        return call["reply"]["result"]

    require(result("getGenesisHash") == t["genesis"] == GENESIS, "genesis")
    require(
        result("getLatestBlockhash")["value"]["blockhash"] == t["recent_blockhash"],
        "recent blockhash",
    )
    simulation = result(
        "simulateTransaction",
        {
            "commitment": "confirmed",
            "encoding": "base64",
            "sigVerify": True,
            "replaceRecentBlockhash": False,
        },
    )
    submission = result(
        "sendTransaction",
        {
            "encoding": "base64",
            "skipPreflight": False,
            "preflightCommitment": "confirmed",
            "maxRetries": 0,
        },
    )
    require(
        simulation["value"]["err"] is None and submission == TXID,
        "simulation or submission",
    )
    require(
        [e["params"] for e in entries if e["method"] == "getTransaction"]
        == [[TXID, CONFIG]],
        "finalized query",
    )
    tx = result("getTransaction")
    block = json.loads(files["block.json"])
    require(
        tx["slot"] == block["slot"] == t["slot"] == SLOT
        and block["index"] == 0
        and block["blockhash"] == t["blockhash"],
        "block metadata",
    )
    check_tx(tx, w)
    check_block_time(t, tx, block)
    check_tx(block["transaction"], w)
    balances = {
        e["params"][0]: e["reply"]["result"]
        for e in entries
        if e["method"] == "getBalance"
        and e["params"][1] == {"commitment": "finalized", "minContextSlot": SLOT}
    }
    for addr, amount in [(t["payer"], 7995000), (t["destination"], 2000000)]:
        require(
            balances[addr]["context"]["slot"] >= SLOT
            and balances[addr]["value"] == amount,
            "balance query",
        )
    print("PASS offline: v2 transfer, PDA, ML-DSA-44, ID, recorded RPC and block data")
    return w, t


def rpc(method, params):
    body = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    ).encode()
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
    require(tx["slot"] == SLOT, "network slot")
    check_tx(tx, w)
    block = rpc(
        "getBlock", [SLOT, dict(CONFIG, transactionDetails="full", rewards=False)]
    )
    require(
        block["blockhash"] == t["blockhash"],
        "network block",
    )
    check_block_time(t, tx, block)
    check_tx(block["transactions"][0], w)
    print("PASS online: finalized transaction and block", SLOT, TXID)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--online", action="store_true", help="also query edgenet over HTTPS"
    )
    args = parser.parse_args()
    try:
        wire, metadata = offline()
        if args.online:
            online(wire, metadata)
    except InvalidSignature:
        sys.exit("FAIL: invalid ML-DSA-44 signature")
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        OSError,
        StopIteration,
    ) as error:
        sys.exit(f"Verification incomplete: {error}")
