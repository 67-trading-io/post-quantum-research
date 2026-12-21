<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# Related work

This document identifies standards, research and implementations relevant to the study of threshold ML-DSA signatures.

## Standardisation

- [NIST FIPS 204: Module-Lattice-Based Digital Signature Standard](https://csrc.nist.gov/pubs/fips/204/final). Defines ML-DSA, including ML-DSA-44, signature generation and verification. It specifies the underlying signature scheme, not a threshold signing protocol.

## Threshold ML-DSA

- [Efficient Threshold ML-DSA, Celi et al.](https://www.usenix.org/conference/usenixsecurity26/presentation/celi). Related research on threshold ML-DSA.
- [Threshold-ML-DSA](https://github.com/Threshold-ML-DSA/Threshold-ML-DSA). Public implementation related to threshold ML-DSA research.
- [thmldsa-rs](https://github.com/tectonic-labs/thmldsa-rs). A Rust implementation relevant to the study of threshold ML-DSA.

These works are reference points for comparing protocol design, assumptions, security arguments and implementation approaches.

## Independent post-quantum implementations

- [liboqs](https://github.com/open-quantum-safe/liboqs). An open-source library of post-quantum cryptographic algorithms, relevant to implementation interoperability.

## Relationship to this research

Our work investigates distributed key generation, threshold ML-DSA-44 signing, malicious-participant security and formal verification in classical and quantum security models.

Security results from related protocols do not automatically apply to our construction. Such a connection requires an explicit argument relating the protocol definitions, assumptions and security models. This document does not claim that the research is the first of its kind.
