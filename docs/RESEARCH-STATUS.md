<!--
Copyright (c) 2026 Kong Solutions EDPK
SPDX-License-Identifier: Apache-2.0
-->

# Research status

Last updated: 21 December 2026.

The current implementation is experimental. The following status distinguishes functional evidence from cryptographic security results.

| Research area | Status |
| --- | --- |
| ML-DSA-44 functionality | Functional testing performed |
| Distributed key generation | Experimental implementation |
| 2-of-2 threshold signing | Experimental implementation |
| Independent signature verification | Tested |
| 2-of-3 threshold signing | Preliminary research |
| Formal arithmetic properties | Partial proofs |
| Threshold unforgeability | Incomplete |
| Private-share confidentiality | Incomplete |
| Security against malicious participants | Incomplete |
| Complete QROM security proof | Not established |
| Side-channel assurance | Incomplete |

## Experimental evidence

The reported functional test results include:

- 25 ACVP key generation cases.
- 90 ACVP signature generation cases.
- 45 ACVP signature verification cases.
- 3,732 single-bit mutation tests.
- 10,000 seeded fuzzing cases.

These are implementation test results, not NIST certification or a cryptographic security proof.

The experimental two-party signing implementation produces a standard 2,420-byte ML-DSA-44 signature. Signature interoperability has been tested with independent implementations. The reported experiments were conducted on a single host; they do not establish security under deployment conditions.

## Formal analysis

Selected arithmetic properties have been formalised. A complete proof covering distributed key generation, threshold signing and their composition has not been established. The classical and quantum security arguments remain incomplete.

## Open research problems

- Security reductions for threshold unforgeability and private-share confidentiality.
- Distributed key generation in the presence of malicious participants.
- Selective aborts and security across repeated signing sessions.
- Correspondence between the formal models and the implementation.
- A complete security argument in the QROM.
- Implementation-level security, including constant-time behaviour and side-channel resistance.

Further evidence and formal results will be documented as the research progresses.

The implementation has not received an independent security audit or production security approval. It must not be used to protect real funds.
