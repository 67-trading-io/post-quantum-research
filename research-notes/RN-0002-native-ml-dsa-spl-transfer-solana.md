<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# A Native ML-DSA-44 SPL Token Transfer on Solana Edgenet

67 Post-Quantum Research · Research Note 02 (RN-0002) · December 31, 2026

## Abstract

A Solana edgenet client finalized a version-2 SPL Token `TransferChecked` transaction at slot 1,945,301. The transaction contains one native ML-DSA-44 typed signer, which authorized the transfer and paid the fee; it contains no Ed25519 signature. According to the experiment's internal run record, the signature came from an experimental two-party threshold signer. The public signature and network record do not independently establish that origin. The 3,962-byte transaction transferred one unit of a disposable zero-decimal test token, consumed 105 compute units during execution, and paid 5,000 lamports. This is an interoperability observation on an experimental test cluster, not a proof of threshold-protocol security or a production Solana capability.

## Question and setup

The experiment asks whether one ML-DSA-44 typed signer can serve as both SPL token transfer authority and fee payer through the edgenet client's native TxV2 path. The source held ten test-token units before the transfer; the destination held none. The mint and token accounts were prepared in a **separate legacy transaction with disposable Ed25519 keys**. The subsequent transfer is the post-quantum signed transaction studied here. It does not show a post-quantum-only asset lifecycle, recipient post-quantum ownership, or a DEX trade.

The typed signer address was derived from the ML-DSA-44 public key. The 32-byte address served as the FIPS 204 signing context. The internal two-party construction is not described in this note.

## Recorded transaction

| Item | Recorded value |
| --- | --- |
| Cluster and genesis | Solana edgenet, `AE5oKD8UMTERYvmqBFaUepp6YFXUHzaeZfsxm4swKqFC` |
| Transaction ID | `f28c07c9563da13574a9f3726e45690534e86b947890a2e81bc88f52d708d239` |
| Slot and status | 1,945,301; finalized in the saved RPC/status records; no execution error |
| Transaction version and signatures | TxV2; one ML-DSA-44 signature; no Ed25519 signature |
| Message and wire size | 228 and 3,962 bytes |
| Execution and transaction cost | 105 compute units; 1,759 cost units; 5,000 lamports |
| Token change | Source 10 → 9; destination 0 → 1; amount 1 with 0 decimals |

The public `record.json` contains the complete 3,962-byte wire transaction. Its single typed-signature entry is 3,734 bytes: scheme and bump bytes, a 1,312-byte public key, and a 2,420-byte signature. The remaining 228 bytes are the signed message. The public verifier reconstructs that message and compares it byte-for-byte with the wire prefix.

## Verification and reproducibility

The [EXP-004 evidence](../experiments/004-solana-edgenet-spl-transfer/evidence/) contains the recorded transfer RPC response, signature status, block entry, setup transaction, hashes and manifest. The [read-only verifier](../experiments/004-solana-edgenet-spl-transfer/VERIFICATION.md) checks the manifest, wire and message digests, derived address, reconstructed `TransferChecked` message, BLAKE3 transaction ID, ML-DSA-44 signature with the address as context, balances, fee, and saved execution metadata. It rejects five altered message/signature/context variants offline. These are cryptographic checks, not negative network submissions. The experiment also records an independent OpenSSL check accepting the signature and rejecting altered input.

The saved transfer was compared byte-for-byte with a fresh finalized RPC response on December 28, 2026. A later live query can fail if edgenet history is pruned or reset; offline checks establish consistency and signature validity of the saved records, not present-day network finality.

## Limits

The 105 compute units measure **transaction execution**. They do not measure off-chain two-party signing or the cost of native ML-DSA verification. The signer origin is reported from internal execution records; an ordinary ML-DSA-44 signature cannot prove to a public verifier that two parties produced it. This experiment does not establish EUF-CMA security, share secrecy, malicious-participant security, recovery, or native authorization on standard Solana mainnet. Typed ML-DSA signers were accepted by this experimental edgenet client under the proposed SIMD-0759 path, not by every Solana deployment. No real assets were involved.

## Conclusion

The saved record and offline checks support a narrow result: this edgenet client accepted a native ML-DSA-44 signature for an SPL `TransferChecked` operation, with the same typed address paying the fee. The two-party origin remains an internal run-record observation and the protocol's security remains open.

## Sources

- [EXP-004 report and verifier](../experiments/004-solana-edgenet-spl-transfer/README.md)
- [EXP-004 evidence manifest](../experiments/004-solana-edgenet-spl-transfer/evidence/SHA256SUMS)
- [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
