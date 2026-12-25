<!-- Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0 -->

# Native Post-Quantum Multi-Signer Transactions on Solana: Combining Threshold MPC and Independent ML-DSA-44 Signing

67 Post-Quantum Research · 67-PQ-EXP-003 · Version 1.0 · December 25, 2026

[Verify the result](VERIFICATION.md) · [Evidence files](evidence/) · [Solana Explorer](https://explorer.solana.com/tx/2c516f02a883232a084c8132fdd8b76b3a8ac90b8d8065aa8852948c1929f237?cluster=edgenet)

## Result

Solana edgenet finalized a transfer of 2,000,000 test lamports at slot 1,007,431. The transaction needed two ML-DSA-44 signers, and it contains no Ed25519 signature.

- The **transfer authority** signed with the experimental 67 Wallet two-party threshold signer.
- The **fee payer** signed with an ordinary, single-key ML-DSA-44 signer.

Edgenet verified both signatures against the same message and executed the transfer. Each signature is a standard ML-DSA-44 signature. The network did not need to know that one of them came from a two-party protocol.

Anyone can check both signatures against the exact message and compare the bytes with the network record. **The signatures alone cannot establish that two parties produced the threshold signature.** The account of the signing process below comes from our implementation and run record.

## Research question

Can a signature from our threshold signer sit next to a signature from an independent ML-DSA-44 signer in one native Solana transaction? Can the two hold different roles, transfer authority and fee payer, without an on-chain program or a programmable account?

This extends [67-PQ-EXP-001](../001-solana-edgenet/README.md). There, one threshold ML-DSA-44 signer both authorized the transfer and paid the fee.

## How we signed

| | Fee payer | Transfer authority |
| --- | --- | --- |
| Signing method | standard ML-DSA-44, one key | 2-of-2 threshold ML-DSA-44 |
| Private key | held by the driver process | split between two processes, U and S |
| Address | `6zo1QEZY9XGkAhBF9kC4qKK4Pfeb2AbN7aPpGuD7ThF9` | `Dj2JMgK45NaQWUkSjZBBWzZYf4eknjjvDbWzfv5WyF8B` |
| Signature | 2,420 bytes | 2,420 bytes |

**Threshold key.** The user process (U) launched the server process (S) on the same host, as in EXP-001. They ran distributed key generation over inherited pipes, and each retained its own share.

**Standalone key.** The driver generated the standalone ML-DSA-44 key itself, from 32 bytes read from the operating system's random source.

**Addresses.** Each address is the typed-signer program-derived address (PDA) under the System Program. The seeds are the UTF-8 bytes of `typed-signer`, the scheme byte `0x01` and the SHA-256 digest of the public key. Both canonical bumps were 255.

**Message.** The driver obtained 10,000,000 test lamports for each address from the edgenet faucet and fetched a finalized blockhash. It then built a 196-byte message with these parts:
- two writable signers, the fee payer first;
- one writable recipient;
- the System Program;
- one transfer instruction from the transfer authority;
- explicit limits of 100,000 compute units and 1,048,576 bytes of loaded account data.

**Signing.** U and S jointly signed the message, with the transfer authority's 32-byte address as the FIPS 204 context string. The run evaluated 12 candidate lanes and took 267 ms, and U recorded 70,348 outgoing protocol bytes. The standalone signer signed the same bytes with its own address as context, in 1.7 ms.

**Checks before sending.** Before submission, the driver verified both signatures with our implementation and with the independent RustCrypto `ml-dsa` 0.1.2 verifier. The processes exited after signing. Both keys were disposable. The verifier needs only public data.

## What the validator received

| Byte range, inclusive | Field | Bytes |
| --- | --- | ---: |
| 0–195 | Message beginning with version byte 0x82 | 196 |
| 196 | Fee payer: ML-DSA-44 scheme identifier 0x01 | 1 |
| 197 | Fee payer: PDA bump 0xff | 1 |
| 198–1509 | Fee payer: public key | 1,312 |
| 1510–3929 | Fee payer: signature | 2,420 |
| 3930 | Transfer authority: scheme identifier 0x01 | 1 |
| 3931 | Transfer authority: PDA bump 0xff | 1 |
| 3932–5243 | Transfer authority: public key | 1,312 |
| 5244–7663 | Transfer authority: signature | 2,420 |
| | Total | 7,664 |

The signature entries follow the order of the first two account keys. The transaction is 7,664 bytes, larger than the 4,096-byte v1 limit. We expected the transaction to be refused for its size. Edgenet accepted it. This was our first observation of the size edgenet allows. We did not determine the actual limit.

## Network record

| Field | Value |
| --- | --- |
| Cluster | https://edgenet.solana.com |
| Genesis hash | `AE5oKD8UMTERYvmqBFaUepp6YFXUHzaeZfsxm4swKqFC` |
| RPC version | `5.0.0-alpha.2`, feature set `1495167912` |
| Transaction ID returned by RPC | `2c516f02a883232a084c8132fdd8b76b3a8ac90b8d8065aa8852948c1929f237` |
| Block hash | `F1cqYuCiNjUFpHo82AeXRXJR3Lr15S3b9hvUxysiTXxg` |
| Slot and position | 1,007,431, index 0 |
| Block time | 2026-12-25 20:57:24 UTC (Unix 1798232244) |
| Commitment requested | finalized |
| Execution error | null |
| Fee | 10,000 lamports (5,000 per signature) |
| Compute units | 150 |

| Account | Before (lamports) | After (lamports) | Change |
| --- | ---: | ---: | ---: |
| Fee payer (standard) | 10,000,000 | 9,990,000 | −10,000 |
| Transfer authority (threshold) | 10,000,000 | 8,000,000 | −2,000,000 |
| Recipient | 0 | 2,000,000 | +2,000,000 |

Separate finalized balance queries, with a minimum context slot of 1,007,431, matched the transaction metadata. The 150 compute units measure transaction execution. They do not measure the cost of the two-party signing protocol.

The transaction ID is BLAKE3 over the ASCII domain `solana-tx-message-v1` followed by the message, as in EXP-001.

Edgenet was reset between EXP-001 and this experiment, so the genesis hashes of the two records differ. EXP-001 can no longer be queried online. Its saved evidence is unaffected.

## Rejected variants

Before submission, we simulated six altered transactions with signature verification enabled. We did not submit any of them.

| Variant | Simulation result |
| --- | --- |
| One byte of the standard signature changed | `SignatureFailure` |
| One byte of the threshold signature changed | `SignatureFailure` |
| Last message byte changed after signing | `SignatureFailure` |
| The two signature entries swapped | `SignatureFailure` |
| Standard entry removed | refused: failed to deserialize transaction |
| Threshold entry removed | refused: failed to deserialize transaction |

The saved files are in [evidence/negative/](evidence/negative/). The recorded responses are in [negative-simulations.json](evidence/negative-simulations.json).

**What the simulations do not show.** They do not show that a missing protocol participant prevents a valid threshold signature. That is a property of the signing protocol, not of the network, and these tests do not establish it.

## What happened during execution

The record for this run contains:
- one simulation of the valid transaction, which passed with signature verification enabled;
- the six simulations above;
- one `sendTransaction` call with preflight enabled.

The record cannot rule out submissions outside the capture.

An earlier run on the same day used fresh disposable keys and only simulated. Its result was the same, and it submitted nothing.

**History queries.** Our first history queries requested transaction version 1 and were refused for version 2. We repeated them with version 2 support. All requests are in the run record. The selected calls are in [rpc.json](evidence/rpc.json).

**Byte comparison.** We compared all 7,664 bytes with the finalized transaction response and with the entry in the finalized block.

**Offline verification.** OpenSSL 3.6.3 accepted both signatures, using our own SPKI encoding and each signer's address as context. It rejected each signature under the other signer's address and under an empty context. [openssl/verify-openssl.sh](openssl/verify-openssl.sh) repeats these six checks with the OpenSSL command line only; [openssl/openssl-verification.log](openssl/openssl-verification.log) records its output for OpenSSL 3.6.3 and 4.1.0. The public verifier repeats the checks with Python `cryptography`.

**Latency.** We did not measure confirmation or finality latency reliably, so this report gives no figure.

## Scope of the evidence

| Question | What a reader can check |
| --- | --- |
| Are both signatures valid for this exact transfer? | Reconstruct the message, derive both addresses and verify both ML-DSA-44 signatures offline. |
| Did edgenet require and accept both signers? | The message declares two required signers, and edgenet charged the fee for two signatures. The saved responses show a finalized transaction with no error. They are records from the public RPC endpoint. |
| Were altered transactions refused? | The saved simulation responses for the six variants. |
| Did U and S jointly produce the threshold signature? | The process description and counters are our observations. The package contains no independent process attestation and no signing implementation. |
| Is the threshold protocol secure? | Not shown by this experiment. A one-run interoperability test does not establish unforgeability or key privacy against a malicious participant. That analysis is in progress. |

## Implementation and references

The signing build used Rust 1.100.1. We recorded the following identifiers for provenance. The signing source and executable are private.

- Signer library revision `34c517c02bb3baeed1922de3bc82e07b46fe8f85`, with source files unchanged from that revision.
- Experiment driver source SHA-256 `13aaf0b1c9ad30ab744872a1edcd3375c0dcac3504fda159cd6aa60e63c7e2c5`. The driver is not committed.
- Driver executable SHA-256 `6f77c8db9f1996093b366577715f443eebb84c140457aef5a86c3a70d3d793aa`.
- [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) defines ML-DSA. Our threshold protocol is experimental.
- [SIMD-0759](https://github.com/solana-foundation/solana-improvement-documents/blob/74c50984158b8fd7271cd4af95e274aa9b0e96e7/proposals/0759-typed-transaction-signers.md) specifies typed signers and extends the SIMD-0385 message layout.
- [Solana Foundation overview of post-quantum transaction signing](https://solana.com/upgrades/post-quantum-transaction-signing)
