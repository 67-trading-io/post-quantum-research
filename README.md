<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# 67 Post-Quantum Research

Research on post-quantum threshold signatures, distributed key generation, and formal cryptographic verification.

Our work investigates how multiple participants can jointly produce a standard ML-DSA signature without reconstructing the complete private signing key at any individual participant.

## Experimental results

On December 22, 2026, Solana edgenet finalized a native v2 transfer at slot 1,906,999. We used two processes on one host to produce a single ML-DSA-44 signature. The same address authorized the transfer and paid the fee.

[Read the report](experiments/001-solana-edgenet/README.md) · [Verify the signature](experiments/001-solana-edgenet/VERIFICATION.md) · [Inspect the evidence](experiments/001-solana-edgenet/evidence/) · [View the transaction](https://explorer.solana.com/tx/ee89f6a38b90b545513fca7a906a196c8f3ad0d6b49a9de8d123ec66493888d9?cluster=edgenet)

The public verifier checks the signature and the recorded transfer. The report explains what evidence we have for the two-party signing process.

## Research areas

- Threshold ML-DSA-44 signing.
- Distributed key generation.
- Security against malicious participants.
- Formal verification of cryptographic protocols.
- Classical and quantum random oracle models.
- Compatibility with independent ML-DSA implementations.

## Current status

We tested our experimental two-party signer against independent ML-DSA implementations.

Formal security analysis remains in progress. A complete security proof in the Quantum Random Oracle Model (QROM) has not yet been established.

## Documentation

- [Research objectives](docs/RESEARCH-OBJECTIVES.md)
- [Related work](docs/RELATED-WORK.md)

## Research notice

This work is experimental. It is not intended for production use or the protection of real funds.

## License

This project is licensed under the [Apache License, Version 2.0](LICENSE).

Copyright (c) 2026 Kong Solutions EDPK.
