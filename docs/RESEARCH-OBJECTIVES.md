<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# Research objectives

The research investigates threshold signing for ML-DSA-44, as specified in [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final). The objective is to produce a standard ML-DSA signature jointly, without any individual signing participant reconstructing the complete private key.

## Distributed key generation

Develop and analyse a distributed key generation protocol in which participants establish a shared public key and retain separate private shares. Investigate correctness, share confidentiality and resistance to malicious deviations during key generation.

## Threshold signing

The current experimental implementation uses a two-party (2-of-2) signing protocol. A 2-of-3 threshold construction is a separate research direction. Its correctness and security cannot be inferred from the two-party implementation.

## Cryptographic security

Study unforgeability, privacy of private shares and security against malicious participants. The current formal analysis considers one statically corrupted participant. Adaptive aborts and repeated signing sessions require separate analysis; this is not a claim of security against adaptive corruption.

## Formal verification

Use Lean and EasyCrypt to formalise selected mathematical properties and cryptographic arguments. Establish the assumptions under which each result holds and relate the formal models to the implemented protocol.

## Classical and quantum security models

Develop security arguments in the classical Random Oracle Model (ROM) and investigate their extension to the Quantum Random Oracle Model (QROM), which permits quantum queries to the oracle. A complete QROM security proof for the threshold protocol is a research objective, not an established result.

## Implementation assurance

Evaluate functional correctness, compatibility with independent ML-DSA implementations and behaviour under invalid inputs. Investigate implementation-level security, including side-channel resistance and correspondence between the implementation and the formal specification.

This is experimental research. A valid standard signature does not, by itself, establish security of the protocol that generated it.
