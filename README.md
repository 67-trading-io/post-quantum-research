<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# 67 Post-Quantum Research

Research on post-quantum threshold signatures, distributed key generation, and formal cryptographic verification.

Our work investigates how multiple participants can jointly produce a standard ML-DSA signature without reconstructing the complete private signing key at any individual participant.

## Research areas

- Threshold ML-DSA-44 signing.
- Distributed key generation.
- Security against malicious participants.
- Formal verification of cryptographic protocols.
- Classical and quantum random oracle models.
- Compatibility with independent ML-DSA implementations.

## Current status

A two-party experimental implementation has been developed and tested for functional correctness and signature interoperability.

Formal security analysis remains in progress. A complete security proof in the Quantum Random Oracle Model (QROM) has not yet been established.

This repository documents the research objectives, experimental results, limitations, and related work.

## Documentation

- [Research objectives](docs/RESEARCH-OBJECTIVES.md)
- [Research status](docs/RESEARCH-STATUS.md)
- [Related work](docs/RELATED-WORK.md)

## Research notice

This work is experimental. It is not intended for production use or the protection of real funds.

## License

This project is licensed under the [Apache License, Version 2.0](LICENSE).

Copyright (c) 2026 Kong Solutions EDPK.
