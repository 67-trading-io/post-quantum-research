<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# Typed ML-DSA-44 Transaction Sizes on Solana Edgenet

67 Post-Quantum Research · Research Note 03 (RN-0003) · December 31, 2026

## Abstract

Three recorded native TxV2 experiments on Solana edgenet produced serialized transactions of 3,898, 7,664, and 3,962 bytes. The 7,664-byte transaction had two ML-DSA-44 signatures: an ordinary single-key fee payer and an experimental two-party threshold transfer authority, according to the internal run record. The edgenet client accepted and finalized that transaction even though it exceeded the 4,096-byte v1 transaction limit. This observation does **not** determine the TxV2 maximum. The three experiments used two different edgenet genesis hashes because the cluster was reset between runs; their slots must not be read as one continuous history.

## Evidence set

| Experiment | Recorded operation | Genesis | Message | Typed entries | Wire | Execution CU | Cost units | Fee |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [EXP-001](../experiments/001-solana-edgenet/README.md) | System transfer; threshold signer also fee payer | `wnK3YuJP…FWk` | 164 B | 1 | 3,898 B | 150 | 1,481 | 5,000 lamports |
| [EXP-003](../experiments/003-solana-edgenet-multi-signer/README.md) | System transfer; ordinary fee payer and threshold transfer authority | `AE5oKD8U…KqFC` | 196 B | 2 | 7,664 B | 150 | 2,501 | 10,000 lamports |
| [EXP-004](../experiments/004-solana-edgenet-spl-transfer/README.md) | SPL `TransferChecked`; threshold signer also fee payer | `AE5oKD8U…KqFC` | 228 B | 1 | 3,962 B | 105 | 1,759 | 5,000 lamports |

Each typed ML-DSA-44 entry is 3,734 bytes: one scheme byte, one PDA bump byte, a 1,312-byte public key, and a 2,420-byte signature. Thus the wire totals in these three records are respectively `164 + 3,734`, `196 + 2 × 3,734`, and `228 + 3,734` bytes. These are measurements of three specific transactions, not a general size benchmark for every instruction mix.

## Two-signer transaction

EXP-003 was finalized at slot 1,007,431 on the post-reset genesis. Its two required signers signed the same 196-byte message using their respective 32-byte typed addresses as FIPS 204 contexts. The first entry belongs to the single-key fee payer; the second belongs to the transfer authority whose two-party origin is reported from internal records. The transaction contains no Ed25519 signature. The recorded fee was 10,000 lamports, 150 execution compute units, and 2,501 cost units.

Before submission, the experiment simulated six altered transactions with signature verification enabled. Changes to either signature, the signed message, or entry order were rejected; removing an entry failed deserialization. These recorded simulations test this transaction's signature and format checks. They do not prove that a missing threshold participant could not sign.

The [EXP-003 evidence](../experiments/003-solana-edgenet-multi-signer/evidence/) contains the serialized transaction and message, public keys and signatures, selected RPC and block responses, the altered transactions and simulation replies, and a SHA-256 manifest. The [offline verifier](../experiments/003-solana-edgenet-multi-signer/VERIFICATION.md) reconstructs the message and checks both signatures, addresses, ID, bytes and metadata. The public evidence excludes the internal signing ceremony.

## Interpretation

The 7,664-byte observation demonstrates acceptance by the experimental edgenet TxV2 client of this **particular** transaction above the 4,096-byte v1 limit. It does not show the actual maximum TxV2 size, a mainnet limit, or general acceptance of all larger transactions. SIMD-0759 is a proposal; the typed ML-DSA signer path observed here is specific to the tested edgenet client.

The distinction between the proposal, the client behavior, and the effective maximum must be kept explicit. The pinned revision of SIMD-0759 states that "a v2 transaction has the same maximum size as a v1 transaction" (lines 215–216), and the same revision records a 4,096-byte limit, treating any increase to 8,192 bytes as the subject of SIMD-0742. Our experimental edgenet observation shows acceptance of a 7,664-byte TxV2 transaction. We have not established which implementation change enabled this behavior or determined the effective maximum transaction size. Three separate things follow: the limit described in the cited proposal revision, the behavior of the experimental edgenet implementation, and the real measured maximum, which remains unknown.

EXP-001 ran under genesis `wnK3YuJPu95kQmNkCsSNZVphQBANPDxqXVrwBQndFWk`; EXP-003 and EXP-004 ran under `AE5oKD8UMTERYvmqBFaUepp6YFXUHzaeZfsxm4swKqFC`. The reset explains why EXP-003 has a lower slot number than EXP-001. EXP-001 cannot now be re-queried for live finality; saved evidence can still be checked offline.

The compute-unit values are network **execution** metadata, not measurements of off-chain threshold signing or native ML-DSA verification. The operations differ (System transfers versus SPL token transfer), so the CU and cost-unit figures are not a controlled comparison of signature schemes. A standard signature and a public chain record do not independently attest to its two-party origin. None of these experiments proves security of the threshold signing protocol, recovery, or production readiness.

## Conclusion

The public records show native TxV2 acceptance of one- and two-signer ML-DSA-44 transactions with the measured wire sizes above. The observed 7,664-byte acceptance is a concrete point, not a measured maximum. The formal security claims for the experimental two-party signer remain open.

## Sources

- [EXP-001 evidence and verifier](../experiments/001-solana-edgenet/VERIFICATION.md)
- [EXP-003 evidence and verifier](../experiments/003-solana-edgenet-multi-signer/VERIFICATION.md)
- [EXP-004 evidence and verifier](../experiments/004-solana-edgenet-spl-transfer/VERIFICATION.md)
