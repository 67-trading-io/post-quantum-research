<!-- Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0 -->

# Verify experiment 67-PQ-EXP-001

Use the directory containing this file. The verifier checks one recorded transfer. It cannot sign, request funds or send a transaction. You do not need a wallet or access to the signing source.

## Install

We tested with Python 3.12 on Linux. Use a virtual environment and the pinned dependencies.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Check the saved evidence

```sh
python verify.py
python -m unittest -v
```

The first command reads only local files. A successful run prints `PASS offline` and exits with code zero. The test suite also checks that the verifier rejects changes to the payer, recipient, amount, blockhash, version, scheme, bump, public key, signature and context.

The verifier checks the SHA-256 manifest, reconstructs the transfer and verifies the signature with the raw payer address as context. It recomputes the transaction ID using BLAKE3 over the ASCII domain `solana-tx-message-v1` followed by the message. It checks the ID in hexadecimal and Base58, then compares the signed bytes, execution metadata and balances in the saved responses.

For the successful run, the verifier expects one recorded simulation and one submission. It checks both transaction references and all request options, including signature verification and preflight. It compares the summary’s `block_time` with both saved `blockTime` values and the expected Unix timestamp (1797898706).

## Query edgenet

```sh
python verify.py --online
```

This runs the offline checks first. It then calls only `getGenesisHash`, `getTransaction` and `getBlock` at https://edgenet.solana.com. Both history requests specify finalized commitment and transaction version support through v2. The transaction and block returned by edgenet must both match the saved block time. Look for `PASS online` with slot 1906999 and the hexadecimal ID.

The command exits with a nonzero status if a check fails or the RPC service cannot supply the record. A cluster reset or pruned history can prevent online verification. An offline pass confirms consistency of the saved data. It cannot independently establish network finality.

For a separate RPC lookup, run the following command and compare the Base64 payload in `result.transaction[0]` with the encoded contents of `transaction.bin`.

```sh
curl -fsS https://edgenet.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getTransaction","params":["ee89f6a38b90b545513fca7a906a196c8f3ad0d6b49a9de8d123ec66493888d9",{"encoding":"base64","commitment":"finalized","maxSupportedTransactionVersion":2}]}'
```

## Files

| File under evidence/ | Contents |
| --- | --- |
| [transaction.bin](evidence/transaction.bin) | All 3,898 bytes submitted to edgenet |
| [message.bin](evidence/message.bin) | The first 164 bytes, including the version byte |
| [public-key.bin](evidence/public-key.bin) | Raw ML-DSA-44 public key |
| [signature.bin](evidence/signature.bin) | Raw signature without the scheme, bump or key |
| [transaction.json](evidence/transaction.json) | Addresses, amounts, hashes and both ID encodings |
| [rpc.json](evidence/rpc.json) | Selected RPC calls and responses from the successful run. The parameter @transaction stands for the Base64 encoding of transaction.bin. |
| [block.json](evidence/block.json) | Block metadata and the entry at index zero from getBlock |
| [SHA256SUMS](evidence/SHA256SUMS) | SHA-256 of the seven data files |

To check for accidental file changes on Linux, run `(cd evidence && sha256sum -c SHA256SUMS)`. The manifest shares the same distribution channel as the files. Use a trusted Git revision when comparing copies.

The public files allow readers to repeat verification. Repeating the original two-party signing ceremony would require the experimental signer. See [the report](README.md#scope-of-the-evidence) for the limits of the recorded evidence.
