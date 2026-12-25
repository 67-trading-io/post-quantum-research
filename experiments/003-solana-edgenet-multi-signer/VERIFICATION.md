<!-- Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0 -->

# Verify experiment 67-PQ-EXP-003

Run these commands from the directory containing this file. The verifier checks one recorded transfer that has two ML-DSA-44 signers. It cannot sign, request funds or send a transaction. You need neither a wallet nor the signing source.

## Install

We tested with Python 3.12. Use a virtual environment with the pinned dependencies, which are the same as for EXP-001.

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

The first command reads only local files. A successful run prints `PASS offline` and exits with code zero.

The verifier performs these checks:

- **Manifest.** It checks the SHA-256 manifest and makes sure no file is missing from it or added to it.
- **Signers and message.** It derives both typed-signer addresses and reconstructs the transfer message with solders.
- **Signatures.** It verifies the fee payer's signature with the fee payer's address as context, and the transfer authority's signature with the transfer authority's address as context. It also checks that each signature fails under the other address and under an empty context, four rejections in all.
- **Transaction ID.** It recomputes the transaction ID with BLAKE3 over the ASCII domain `solana-tx-message-v1` followed by the message.
- **Network record.** It compares the signed bytes, the execution metadata (fee 10,000, 150 compute units) and the balances with the saved transaction, block and balance responses.
- **Negative simulations.** It rebuilds the six altered transactions from `transaction.bin` and compares each, byte for byte, with its saved file. The alterations are: one byte XOR 0x01 at offset 100 inside either signature, the last message byte changed, the two entries swapped, and either entry removed. It then checks the saved simulation response.
- **Metadata and manifest.** It checks the message and wire sizes, the block index and the recorded RPC version. It also requires every manifest path to be a relative regular file inside `evidence/`, with no `..`, no symlink and no duplicate.

The test suite alters, then re-seals, the following in copies of the evidence, and checks that the verifier rejects each change:
- in the transaction bytes: the message, the version, and each entry's scheme, bump, key and signature;
- in the metadata: the recipient, the blockhash, the transfer authority and the amount;
- a negative-simulation record and each negative file;
- the manifest itself: `..`, absolute and `./` paths, a duplicate entry and a symlinked evidence file.

## Check the signatures with OpenSSL

```sh
sh openssl/verify-openssl.sh /path/to/openssl
```

This needs OpenSSL 3.5 or later and no Python. It wraps each raw ML-DSA-44 key in a SubjectPublicKeyInfo (a fixed 22-byte prefix with OID 2.16.840.1.101.3.4.3.17). It takes each signer's 32-byte address from bytes 42–73 and 74–105 of `message.bin` and verifies both signatures with `openssl pkeyutl -verify -rawin`. It also checks that each signature fails under the other address and under an empty context. Look for `PASS openssl: 6/6`. Our output is in [openssl/openssl-verification.log](openssl/openssl-verification.log).

## Query edgenet

```sh
python verify.py --online
```

This runs the offline checks first. It then calls only `getGenesisHash`, `getTransaction` and `getBlock` at https://edgenet.solana.com. Both history requests use finalized commitment and support transaction versions up to v2. Look for `PASS online` with slot 1007431 and the hexadecimal ID.

If a check fails, or the RPC service cannot supply the record, the command exits with a nonzero status. Edgenet has been reset before, and a reset or pruned history can prevent online verification. An offline pass confirms that the saved data is consistent. It cannot independently establish network finality.

For a separate RPC lookup, run the following command. Compare the Base64 payload in `result.transaction[0]` with the encoded contents of `transaction.bin`.

```sh
curl -fsS https://edgenet.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getTransaction","params":["2c516f02a883232a084c8132fdd8b76b3a8ac90b8d8065aa8852948c1929f237",{"encoding":"base64","commitment":"finalized","maxSupportedTransactionVersion":2}]}'
```

## Files

| File under evidence/ | Contents |
| --- | --- |
| [transaction.bin](evidence/transaction.bin) | All 7,664 bytes submitted to edgenet |
| [message.bin](evidence/message.bin) | The first 196 bytes, including the version byte |
| [standard-public-key.bin](evidence/standard-public-key.bin), [standard-signature.bin](evidence/standard-signature.bin) | Fee payer: raw ML-DSA-44 public key and signature |
| [threshold-public-key.bin](evidence/threshold-public-key.bin), [threshold-signature.bin](evidence/threshold-signature.bin) | Transfer authority: raw ML-DSA-44 public key and signature |
| [transaction.json](evidence/transaction.json) | Addresses, amounts, hashes, both ID encodings and the signing counters |
| [rpc.json](evidence/rpc.json) | Selected RPC calls and responses from the run. `@transaction` stands for the Base64 encoding of transaction.bin. |
| [block.json](evidence/block.json) | Block metadata and the transaction entry from getBlock |
| [negative-simulations.json](evidence/negative-simulations.json), [negative/](evidence/negative/) | The six altered transactions and their simulation responses |
| [SHA256SUMS](evidence/SHA256SUMS) | SHA-256 of every file listed above |

Outside evidence/, [openssl/](openssl/) holds the OpenSSL check script and its recorded output. They are not part of the manifest.

To check for accidental changes to the files, run `(cd evidence && sha256sum -c SHA256SUMS)`. The manifest is distributed through the same channel as the files, so compare copies against a trusted Git revision.

The public files let readers repeat the verification. Repeating the original two-party signing ceremony would require the experimental signer. [The report](README.md#scope-of-the-evidence) describes the limits of the recorded evidence.
