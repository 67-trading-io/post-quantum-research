<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# Native Post-Quantum Transaction Signing on Solana: Experimental Evidence from Solana Edgenet

67 Post-Quantum Research · Research Note 01 (RN-0001) · December 31, 2026

> This note describes EXP-001 using its public transaction and RPC records. The reported
> two-party origin comes from internal execution records; the public signature does not attest
> to the signing process. The signer construction and private build artifacts are omitted.

---

## 1. Abstract

We report a single experiment in which the Solana edgenet test cluster finalized a native
version-2 (TxV2) transaction authorized **only** by ML-DSA-44 signatures, with no Ed25519
signature present. According to the experiment's internal execution records, the authorizing key
was produced and used by an experimental two-party (2-of-2) threshold signer that jointly generated
one 1,312-byte ML-DSA-44 public key and signed without reconstructing the complete private key;
this origin is reported from our records and is not independently attested by the public evidence.
The resulting ML-DSA-44 signer was the **sole** signer of the transaction and paid the transaction
fee itself. The transaction transferred 2,000,000 test lamports, called only the System Program,
and was finalized at slot 1,906,999. The serialized transaction was 3,898 bytes and consumed 150
compute units for execution. Anyone can verify the signature offline against the exact signed
message and the public key from the published evidence. Edgenet has since been reset to a different
genesis; the saved records remain offline-verifiable, but the transaction can no longer be
re-queried for live finality (see §7). The experiment demonstrates *interoperability* — that a
distributed signer can produce a signature the network accepts through its native transaction
format — and nothing more: a valid signature does not by itself establish that two parties produced
it, and this note makes no claim about the security of the threshold protocol.

## 2. Research motivation

Ed25519, the signature scheme Solana uses today, is not secure against a cryptographically relevant
quantum adversary. Standardized post-quantum signatures such as ML-DSA-44 (FIPS 204) are much
larger — a 1,312-byte public key and a 2,420-byte signature, versus 32 and 64 bytes — which raises
a concrete integration question before any security question: can a wallet that keeps its signing
material **distributed across two parties** still produce a signature that a Solana validator
accepts through the network's *native* transaction format, without an on-chain program to perform
the verification?

The research question for this experiment is narrow and deliberately so:

> Can a 2-of-2 threshold ML-DSA-44 signer authorize a native Solana TxV2 transaction — including
> paying the fee — such that the live network finalizes it?

We made the distributed signer responsible for *both* the transfer and the fee. A separate fee
payer would have left the second half of the question open. We used a fresh address and tested
neither migration nor recovery of an existing account; those are separate questions.

## 3. Experimental architecture

The signer is an experimental two-party (2-of-2) threshold implementation of ML-DSA-44. Two parties
jointly hold the signing capability: each retains a separate secret share, neither party holds the
complete signing key, and the complete key is not reconstructed during signing. The signer exposes
a single 1,312-byte ML-DSA-44 public key — not a per-party key — and this public key determines the
on-chain address. The internal construction of the threshold signer is confidential and is not
described here.

The on-chain identity is a **typed-signer program-derived address (PDA)** under the System Program,
following the proposed SIMD-0759. The PDA seeds are the UTF-8 bytes of `typed-signer`, the scheme byte `0x01`
(ML-DSA-44), and the SHA-256 digest of the 1,312-byte public key; the canonical bump was 255. The
raw 32-byte PDA address is used as the FIPS 204 signing **context string**, so the signature is
bound to this specific address.

## 4. ML-DSA-44 transaction signing

The transaction is a native TxV2 transaction. Its wire form is the signed message followed by one
*typed signature* per signer. A single ML-DSA-44 typed signature is:

| Field | Bytes |
| --- | ---: |
| Scheme identifier (`0x01`) | 1 |
| PDA bump (`0xff`) | 1 |
| Public key | 1,312 |
| Signature | 2,420 |
| **Typed signature total** | **3,734** |

The message (164 bytes, beginning with the version byte `0x82`) names one writable signer (the
threshold PDA, which is both fee payer and transfer authority), one writable recipient, and the
System Program, and carries one transfer instruction. The threshold signer produced one ML-DSA-44
signature over exactly these 164 bytes, with the PDA address as the FIPS 204 context. The verifier
needs only public data: the message, the public key, and the signature.

## 5. Experimental environment

| Component | Value |
| --- | --- |
| Cluster | `https://edgenet.solana.com` (test network) |
| Genesis hash | `wnK3YuJPu95kQmNkCsSNZVphQBANPDxqXVrwBQndFWk` |
| RPC / client version | `5.0.0-alpha.2`, feature set `1495167912` |
| Agave revision (per edgenet) | `apfitzge/agave@4a6dd2f873daba301e5e67733742a0cde7295a42` |
| SDK revision | `blueshift-gg/solana-sdk@68650ae75301f169e060698457594c9339b1bb4f` |
| Independent verifiers (authors) | OpenSSL 3.5.10; Python `cryptography` |

The scheme is ML-DSA-44 as standardized in FIPS 204; typed signers follow the proposed SIMD-0759, which extends
the SIMD-0385 message layout. The threshold protocol over ML-DSA-44 is our experimental addition
and is not part of any standard. SIMD-0759 is a **proposal**, not an adopted standard; the acceptance of ML-DSA-44 typed signers is an experimental capability of this edgenet client (version `5.0.0-alpha.2`, feature set `1495167912`) and is **not** a feature of standard or mainnet Solana, nor is it present across all Solana versions. Throughout this note, *native* denotes acceptance through the cluster's native transaction-format path — not general ML-DSA support in Solana. Edgenet is a test cluster using test lamports; its history may be
pruned or reset (see §7).

## 6. Transaction construction and submission

1. The driver obtained 10,000,000 test lamports for the threshold PDA from the edgenet faucet and
   fetched a recent blockhash.
2. A first simulation, run with an empty transaction configuration, returned
   `MaxLoadedAccountsDataSizeExceeded`; that transaction was **not** submitted.
3. The submitted transaction set explicit limits of 100,000 compute units and 1,048,576 bytes of
   loaded account data. The threshold signer produced the signature over the 164-byte message.
4. Simulation then passed with signature verification enabled (`sigVerify: true`). The run record
   contains one `sendTransaction` call with preflight enabled; the record cannot rule out
   submissions outside the capture.
5. The finalized transaction was retrieved and the checks completed with read-only queries. (The
   RPC transaction ID is reported in hexadecimal and the client library in Base58; both decode to
   the same 32 bytes.) The transaction was **not** resubmitted.

## 7. On-chain evidence

The transaction was finalized. From the recorded RPC and block responses:

| Field | Value |
| --- | --- |
| Transaction ID (RPC, hex) | `ee89f6a38b90b545513fca7a906a196c8f3ad0d6b49a9de8d123ec66493888d9` |
| Same ID (Base58) | `H4A3mDYW79kqrNkbQ6LUvYMXonDTKU9xdTx9bW2f2zsS` (identical 32 bytes) |
| Slot, index | 1,906,999, index 0 |
| Block time | 2026-12-22 00:18:26 UTC (Unix 1797898706) |
| Block hash | `C8k5LPSneCSstnv1hgAQhLeVsCJretbRxs41ud7AeVKr` |
| Payer (threshold PDA) | `2THkgMSGMwUqT6vXmEpfCsNMhmJotSvYwZe5My3PfXFL` |
| Recipient | `76Z3LcBa3PnbXxv8i9TYachiQHiktLqpi97wohNxAAKN` |
| Execution status | `Ok` (no execution error) |
| Message SHA-256 | `f9c3e6244c232b8cb1c26f7859c5446b9f13bdbbbc91c4237aea32f4cf989e9c` |
| Wire SHA-256 | `47350fe490f995e5f74036b30408b2a0eb445fe2f70cb358d7d36de368a5a4db` |

Balance change (confirms the transfer and the fee):

| Account | Before (lamports) | After (lamports) | Change |
| --- | ---: | ---: | ---: |
| Payer (threshold PDA) | 10,000,000 | 7,995,000 | −2,005,000 |
| Recipient | 0 | 2,000,000 | +2,000,000 |

The 5,000-lamport difference is the fee, paid by the threshold PDA. Separate balance queries at
later slots matched the transaction metadata. We compared all 3,898 wire bytes against both the RPC
transaction response and the entry in the finalized block.

**Finality caveat.** Edgenet has since been reset to a different genesis hash, so EXP-001 can no
longer be queried online; the saved evidence is unaffected and remains offline-verifiable. An
offline pass confirms the internal consistency and signature validity of the saved data; it does
**not** independently re-establish live-network finality.

## 8. Results and measurements

| Metric | Value |
| --- | --- |
| Signature scheme | ML-DSA-44 (FIPS 204) |
| Signing parties (per internal records) | 2-of-2 threshold (sole signer; also fee payer) |
| Ed25519 signatures in transaction | 0 |
| Public key size | 1,312 bytes |
| Signature size | 2,420 bytes |
| Message size | 164 bytes |
| Serialized transaction size | **3,898 bytes** |
| Compute units consumed (execution) | **150** |
| Cost units | **1,481** |
| Fee | **5,000 lamports** |
| Transfer amount | 2,000,000 test lamports |
| Status | **FINALIZED**, no execution error |

Independent cryptographic verification by the authors: OpenSSL 3.5.10 and Python `cryptography`
both accepted the recorded signature over the exact message with the PDA address as context, and
rejected altered messages, an altered signature, and incorrect contexts.

**Reading of the 150 compute units.** The 150 compute units and 1,481 cost units are the execution
metadata the network reported for a System Program transfer. They measure on-chain **transaction
execution**; they are **not** a measurement of the cost of the two-party (off-chain) signing
protocol, and must not be read as the cost of ML-DSA-44 verification. ML-DSA-44 signature
verification is performed by the validator's native signature-verification path for typed signers,
not by the executed program, and is not what these compute units count.

## 9. Security and experimental limitations

This is a single interoperability experiment on a test cluster. The following limits are explicit:

- **A valid signature does not establish two-party production.** The 2-of-2 origin of the signature
  is an observation from our implementation and run records. The published evidence contains **no**
  independent attestation of the signing process and **no** signing implementation. A valid
  ML-DSA-44 signature does not, by itself, establish whether it was produced by a single signer
  or by multiple participants in a threshold protocol.
- **No security claim about the threshold protocol.** This note does **not** prove, and must not be
  read as evidence for, the security of the 2-of-2 construction — not EUF-CMA unforgeability, not
  share secrecy / key privacy, and not any recovery property. Those are the subject of separate,
  ongoing formal work and are not addressed here.
- **Compute units are execution metadata**, not the cost of the two-party signing protocol (§8).
- **Scope of the account.** A fresh address was used; neither account migration nor recovery was
  tested.
- **Capture completeness.** The run record cannot rule out submissions outside the capture.
- **Finality.** Saved RPC responses are records from the RPC endpoint used; offline verification
  establishes consistency and signature validity, not current network finality, and edgenet has
  since reset.
- **Not for production.** The work is experimental, on a test cluster with test lamports, and is not
  intended for real funds.

What was genuinely demonstrated, and all that was demonstrated: a signer reported by our internal
records as a 2-of-2 threshold ML-DSA-44 signer produced a signature that live Solana edgenet
accepted and finalized through its native TxV2 format, as the transaction's sole signer, including
payment of the fee.

## 10. Reproducibility

The experiment directory holds an evidence package and an offline verifier. Public artifacts
include the serialized transaction (`transaction.bin`, 3,898 B), the signed message
(`message.bin`, 164 B), the public key and signature (`public-key.bin`, `signature.bin`), the RPC
and block records (`rpc.json`, `block.json`), and a SHA-256 manifest (`evidence/SHA256SUMS`). The
signing source and executable are **not** published.

To verify offline (Python 3.12, pinned dependencies), from the repository root:

```sh
cd experiments/001-solana-edgenet
python3.12 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python verify.py          # expects: PASS offline
python -m unittest -v
```

The experiment's public artifacts are linked directly:

- [EXP-001 report and verifier](../experiments/001-solana-edgenet/README.md)
- [EXP-001 offline verifier](../experiments/001-solana-edgenet/VERIFICATION.md)
- [EXP-001 evidence](../experiments/001-solana-edgenet/evidence/)
- [EXP-001 evidence manifest](../experiments/001-solana-edgenet/evidence/SHA256SUMS)

The offline verifier checks the SHA-256 manifest; reconstructs the message; verifies the ML-DSA-44
signature with the PDA address as context; recomputes the transaction ID as BLAKE3 over the ASCII
domain `solana-tx-message-v1` followed by the message; and checks the saved execution metadata and
balances. An online mode (`verify.py --online`) uses only `getGenesisHash`, `getTransaction` and
`getBlock`; it no longer applies to EXP-001 because edgenet was reset.

## 11. Conclusion

Per the experiment's internal run records, a distributed, non-reconstructing 2-of-2 threshold
ML-DSA-44 signer authorized and paid for a native Solana TxV2 transaction that the live edgenet
cluster finalized, with no Ed25519 signature involved and no on-chain verification program. This
establishes interoperability between an experimental threshold signer producing a standardized
ML-DSA-44 signature and this edgenet client's typed-signer transaction format, together with concrete measurements (3,898-byte
transaction, 150 compute units, 5,000-lamport fee). It does **not** establish the security of the
threshold protocol, which remains the subject of separate formal work. Documenting this
already-performed experiment does not depend on the completion of that formal work, provided — as
this note does throughout — the experimental result is kept strictly separate from the unproven
security guarantees of the construction.

---

### References

- NIST FIPS 204, ML-DSA — https://csrc.nist.gov/pubs/fips/204/final
- SIMD-0759, Typed Transaction Signers — https://github.com/solana-foundation/solana-improvement-documents/blob/74c50984158b8fd7271cd4af95e274aa9b0e96e7/proposals/0759-typed-transaction-signers.md
- Solana Foundation, Post-Quantum Transaction Signing — https://solana.com/upgrades/post-quantum-transaction-signing
