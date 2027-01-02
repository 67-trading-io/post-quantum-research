# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
"""Read-only verification of the recorded native TxV2 SPL Token transfer."""
import argparse
import base64
import hashlib
import json
import struct
import urllib.request
from pathlib import Path

from blake3 import blake3
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from solders.hash import Hash
from solders.instruction import AccountMeta, Instruction
from solders.message import MessageV1, TransactionConfig, to_bytes_versioned
from solders.pubkey import Pubkey
from solders.transaction import Transaction

HERE = Path(__file__).resolve().parent
RPC = "https://edgenet.solana.com"
TXID = "f28c07c9563da13574a9f3726e45690534e86b947890a2e81bc88f52d708d239"
GENESIS = "AE5oKD8UMTERYvmqBFaUepp6YFXUHzaeZfsxm4swKqFC"
TOKEN = Pubkey.from_string("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
SLOT = 1945301


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def wire_of(tx):
    require(tx["transaction"][1] == "base64", "encoding")
    return base64.b64decode(tx["transaction"][0], validate=True)


def check_balances(meta, r):
    expected = {1: (r["authority"], 10, 9), 2: (None, 0, 1)}
    for rows, pos in [(meta["preTokenBalances"], 1), (meta["postTokenBalances"], 2)]:
        require(len(rows) == 2, "token balance row count")
        require({row["accountIndex"] for row in rows} == set(expected), "token indexes")
        for row in rows:
            owner, *amounts = expected[row["accountIndex"]]
            require(row["mint"] == r["mint"] and row["programId"] == str(TOKEN), "mint/program")
            require(owner is None or row["owner"] == owner, "source owner")
            require(row["uiTokenAmount"]["decimals"] == 0, "decimals")
            require(int(row["uiTokenAmount"]["amount"]) == amounts[pos-1], "token balance")
    require(meta["preTokenBalances"][1]["owner"] == meta["postTokenBalances"][1]["owner"],
            "destination owner")
    require(meta["preBalances"][0] - meta["postBalances"][0] == 5000, "fee debit")
    require(meta["preBalances"][1:] == meta["postBalances"][1:], "other lamport balances")


def check(r):
    tx = r["transfer_rpc"]
    wire = wire_of(tx)
    require(r["transaction_id"] == TXID and r["genesis"] == GENESIS, "identity")
    require(len(wire) == 3962 and sha(wire) == r["wire_sha256"], "wire size/hash")
    msg, entry = wire[:228], wire[228:]
    require(msg[0] == 0x82 and len(entry) == 3734 and entry[0] == 1, "v2/scheme")
    require(sha(msg) == r["message_sha256"], "message hash")
    pk, sig = entry[2:1314], entry[1314:]
    payer, bump = Pubkey.find_program_address(
        [b"typed-signer", bytes([1]), hashlib.sha256(pk).digest()], Pubkey.default())
    require(str(payer) == r["authority"] and bump == entry[1], "typed payer")
    require(msg[42:74] == bytes(payer), "payer context")
    require(r["amount"] == 1 and r["decimals"] == 0, "transfer amount")
    # Recompile the protocol message from the public instruction and accounts.
    ix = Instruction(TOKEN, struct.pack("<BQB", 12, 1, 0), [
        AccountMeta(Pubkey.from_string(r["source"]), False, True),
        AccountMeta(Pubkey.from_string(r["mint"]), False, False),
        AccountMeta(Pubkey.from_string(r["destination"]), False, True),
        AccountMeta(payer, True, False)])
    v1 = to_bytes_versioned(MessageV1.try_compile(
        payer, [ix], Hash.from_bytes(msg[8:40]),
        TransactionConfig(compute_unit_limit=100000, loaded_accounts_data_size_limit=1048576)))
    require(v1[0] == 0x81 and b"\x82" + v1[1:] == msg, "recompiled TransferChecked")
    require(blake3(b"solana-tx-message-v1" + msg).hexdigest() == TXID, "transaction ID")
    key = MLDSA44PublicKey.from_public_bytes(pk)
    key.verify(sig, msg, bytes(payer))
    # Offline cryptographic negatives, not network simulations.
    for offset in (42, 170, 219):  # payer, mint, instruction amount
        changed = bytearray(msg)
        changed[offset] ^= 1
        reject(key, sig, bytes(changed), bytes(payer))
    reject(key, bytes([sig[0] ^ 1]) + sig[1:], msg, bytes(payer))
    reject(key, sig, msg, b"")
    meta = tx["meta"]
    require(tx["version"] == 2 and tx["slot"] == SLOT and meta["err"] is None, "execution")
    require(meta["fee"] == 5000 and meta["computeUnitsConsumed"] == 105
            and meta["costUnits"] == 1759, "fee/CU")
    check_balances(meta, r)
    status = r["status_rpc"]
    require(status["slot"] == SLOT and status["confirmationStatus"] == "finalized"
            and status["err"] is None, "recorded finality status")
    require(r["block_transaction"]["transaction"] == tx["transaction"]
            and {k: v for k, v in r["block_transaction"]["meta"].items() if k != "rewards"}
            == {k: v for k, v in meta.items() if k != "rewards"}, "block record")
    require(r["block"]["blockTime"] == tx["blockTime"], "block time")
    setup = r["setup_rpc"]
    legacy = Transaction.from_bytes(wire_of(setup))
    require(str(legacy.signatures[0]) == r["setup_id"], "setup ID")
    require(setup["version"] == "legacy" and setup["slot"] < SLOT
            and setup["meta"]["err"] is None, "separate setup")
    rows = setup["meta"]["postTokenBalances"]
    require({(row["mint"], row["owner"], row["uiTokenAmount"]["amount"]) for row in rows}
            == {(r["mint"], r["authority"], "10"),
                (r["mint"], meta["preTokenBalances"][1]["owner"], "0")}, "setup balances")
    return wire


def reject(key, signature, message, context):
    try:
        key.verify(signature, message, context)
    except InvalidSignature:
        return
    raise ValueError("altered signature/message/context was accepted")


def rpc(method, params=None):
    data = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params or []}).encode()
    req = urllib.request.Request(RPC, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as f:
        reply = json.load(f)
    require("error" not in reply and reply.get("result") is not None, f"RPC {method}")
    return reply["result"]


def online(r):
    require(rpc("getGenesisHash") == GENESIS, "live genesis")
    cfg = {"encoding": "base64", "commitment": "finalized", "maxSupportedTransactionVersion": 2}
    tx = rpc("getTransaction", [TXID, cfg])
    require(tx == r["transfer_rpc"], "live finalized transaction differs")
    status = rpc("getSignatureStatuses", [[TXID], {"searchTransactionHistory": True}])["value"][0]
    require(status == r["status_rpc"], "live status differs")
    block = rpc("getBlock", [SLOT, {**cfg, "transactionDetails": "full", "rewards": False}])
    require(any(entry == r["block_transaction"] for entry in block["transactions"]), "live block")
    require({k: v for k, v in block.items() if k != "transactions"} == r["block"], "live block metadata")
    require(rpc("getTransaction", [r["setup_id"], cfg]) == r["setup_rpc"], "live setup")


def load_record():
    raw = (HERE / "evidence/record.json").read_bytes()
    manifest = (HERE / "evidence/SHA256SUMS").read_text()
    require(manifest == sha(raw) + "  record.json\n", "manifest")
    return json.loads(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    record = load_record()
    check(record)
    print("PASS offline: wire, PDA, message, BLAKE3 ID, ML-DSA-44, 5 cryptographic negatives, recorded metadata")
    if args.online:
        online(record)
        print("PASS online: genesis, finalized transfer, status, block and legacy setup")
