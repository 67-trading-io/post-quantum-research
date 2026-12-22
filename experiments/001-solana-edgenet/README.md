<!-- Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0 -->

# Native Solana v2 transaction signing with 2-of-2 threshold ML-DSA-44

67 Post-Quantum Research · 67-PQ-EXP-001 · Version 1.0 · December 22, 2026

[Verify the result](VERIFICATION.md) · [Evidence files](evidence/) · [Solana Explorer](https://explorer.solana.com/tx/ee89f6a38b90b545513fca7a906a196c8f3ad0d6b49a9de8d123ec66493888d9?cluster=edgenet)

## Result

Solana edgenet finalized a transfer of 2,000,000 test lamports at slot 1,906,999. One ML-DSA-44 signer authorized the transfer and paid the fee. The transaction contains no Ed25519 signature and calls only the System Program.

We generated the signature with the experimental 67 Wallet signer. Two processes jointly generated a public key and signed the transaction while retaining separate private shares. The signing path did not reconstruct the complete private key.

Anyone can check the signature against the exact message and compare the bytes with the network record. **The signature alone cannot establish that two parties produced it.** The account of the signing process below comes from our implementation and run records.

## Research question

Can a wallet keep its signing material distributed while producing a signature that Solana accepts through its native transaction format? We tested this by making the distributed signer responsible for both the transfer and the fee. A separate fee payer would have left the second part of the question open.

Our earlier local tests used a custom authorization envelope. For this experiment we submitted a native v2 transaction directly to edgenet. We used a new address and tested neither migration nor recovery of an existing account.

## How we signed

The user process (U) launched the server process (S) on the same host. They exchanged public identity keys through inherited pipes and ran distributed key generation. Each retained its own share. The resulting 1,312-byte public key determined the fee payer address.

We derived the payer’s program-derived address (PDA) under the System Program using the UTF-8 bytes of `typed-signer`, the scheme byte `0x01` and the SHA-256 digest of the public key. The canonical bump was 255. Both processes used the raw 32-byte payer address as the FIPS 204 signing context.

The driver obtained 10,000,000 test lamports from the edgenet faucet and fetched a recent blockhash. U and S signed the same 164-byte message. The run evaluated two candidate lanes in one batch. U recorded 11,778 outgoing protocol bytes during signing. This count excludes DKG and does not measure total traffic in both directions.

The processes exited after signing. The experiment used disposable shares. The verifier needs only public data.

## What the validator received

| Byte range, inclusive | Field | Bytes |
| --- | --- | ---: |
| 0–163 | Message beginning with version byte 0x82 | 164 |
| 164 | ML-DSA-44 scheme identifier 0x01 | 1 |
| 165 | PDA bump 0xff | 1 |
| 166–1477 | Public key | 1,312 |
| 1478–3897 | Signature | 2,420 |
| | Total | 3,898 |

The message names one writable signer, one writable recipient and the System Program. It contains one transfer instruction. The public verifier compiles the corresponding v1 message using solders and substitutes the v2 prefix as specified in the pinned SDK. It compares all 164 bytes before checking the signature.

## Network record

| Field | Value |
| --- | --- |
| Cluster | https://edgenet.solana.com |
| Genesis hash | `wnK3YuJPu95kQmNkCsSNZVphQBANPDxqXVrwBQndFWk` |
| Transaction ID returned by RPC | `ee89f6a38b90b545513fca7a906a196c8f3ad0d6b49a9de8d123ec66493888d9` |
| Block hash | `C8k5LPSneCSstnv1hgAQhLeVsCJretbRxs41ud7AeVKr` |
| Slot and position | 1,906,999, index 0 |
| Block time | 2026-12-22 00:18:26 UTC |
| Payer | `2THkgMSGMwUqT6vXmEpfCsNMhmJotSvYwZe5My3PfXFL` |
| Recipient | `76Z3LcBa3PnbXxv8i9TYachiQHiktLqpi97wohNxAAKN` |
| Commitment requested | finalized |
| Execution error | null |

| Account | Before (lamports) | After (lamports) | Change |
| --- | ---: | ---: | ---: |
| Payer | 10,000,000 | 7,995,000 | −2,005,000 |
| Recipient | 0 | 2,000,000 | +2,000,000 |

The 5,000-lamport difference is the fee. Separate balance queries at slots 1,907,151 and 1,907,160 matched the transaction metadata. The 150 compute units reported by RPC measure transaction execution. They do not measure the cost of the two-party signing protocol.

## What happened during execution

The first simulation returned `MaxLoadedAccountsDataSizeExceeded` with an empty transaction configuration. We did not submit that transaction. We generated fresh shares for the second run and set explicit limits of 100,000 compute units and 1,048,576 bytes of loaded account data.

The second simulation passed with signature verification enabled. The record for this run contains one `sendTransaction` call with preflight enabled. The record cannot rule out submissions outside the capture. The driver retrieved the finalized transaction, then stopped because it compared the hexadecimal RPC ID with a Base58 string. Both representations decode to the same 32 bytes. We corrected the comparison and completed the remaining checks using read-only queries. We did not resubmit.

We compared all 3,898 bytes with both the transaction response and the entry in the finalized block. OpenSSL 3.5.10 and Python cryptography accepted the signature with the payer address as context. The public tests include altered messages, a changed signature and incorrect contexts.

## Scope of the evidence

| Question | What a reader can check |
| --- | --- |
| Is the signature valid for this exact transfer? | Reconstruct the message, derive the address and verify ML-DSA-44 offline. |
| Did edgenet include the transfer? | Query the finalized transaction and block while the cluster retains them. The saved responses are records from our RPC endpoint. |
| Did U and S jointly sign? | The process description and counters are our observations. The package contains no independent process attestation or signing implementation. |
| Could a malicious participant compromise the scheme? | This experiment does not answer that question. |

The two processes shared a trusted host. We did not test independent devices, an adversarial transport or loss of one participant. Formal security analysis remains in progress, including the quantum random oracle model. This experiment provides no assurance for production custody.

## Implementation and references

The signing build used Rust 1.100.1. We recorded the following identifiers for provenance. The signing source and executable are private.

- Signing source revision `be5ee094729c0b6baf300772f454b2aa8711962e`
- Signing executable SHA-256 `937ba0c14835936e6d3a3b8efd1cd5924599de30c600cfa487a72ccb04a15aa1`
- RPC version `5.0.0-alpha.2`, feature set `1495167912`
- [Agave revision listed by edgenet](https://github.com/apfitzge/agave/tree/4a6dd2f873daba301e5e67733742a0cde7295a42) and [SDK revision](https://github.com/blueshift-gg/solana-sdk/tree/68650ae75301f169e060698457594c9339b1bb4f)
- [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) defines ML-DSA. Our threshold protocol is experimental.
- [SIMD-0759](https://github.com/solana-foundation/solana-improvement-documents/blob/74c50984158b8fd7271cd4af95e274aa9b0e96e7/proposals/0759-typed-transaction-signers.md) specifies typed signers and extends the SIMD-0385 message layout.
- [Solana Foundation overview of post-quantum transaction signing](https://solana.com/upgrades/post-quantum-transaction-signing)
