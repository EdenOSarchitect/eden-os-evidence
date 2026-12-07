# EDEN SECURITY-001 — Security foundation and executable validation

**Status:** IMPLEMENTED reference harness; PROPOSED system-wide controls; NOT independently validated.  
**Branch:** `eden-security-001`  
**Scope:** software security foundations for EDEN OS evidence, authenticated messages and component boundaries.

## Objective

Establish reproducible controls and tests that make unauthorised modification, message forgery, stale-message acceptance and evidence-chain tampering detectable. This milestone is deliberately additive: it does not replace existing Marble, Manifold, ChronoNav or EDEN Core implementations.

## Included implementation

- `security/primitives.py`: deterministic JSON encoding with strict type/depth checks; SHA-256 verification; HMAC-SHA-256 authenticated envelopes; timestamp and key-id checks; bounded process-local replay guard; hash-chain evidence ledger.
- `security/test_security_001.py`: negative and positive tests for canonicalisation, tampering, wrong keys/identities, expiry, replay, capacity fail-closed behaviour and ledger integrity.
- `security/run_security_001.py`: repeatable test runner that emits a JSON report and report commitment.
- `.github/workflows/security-001.yml`: CI execution on relevant changes and manual dispatch.

## Security properties and limits

| Control | What it establishes | What it does not establish |
|---|---|---|
| Canonical JSON | Stable bytes for supported JSON values | Universal cross-language canonicalisation standard |
| SHA-256 | Detects byte changes when expected digest is trusted | Origin authenticity or truth of source measurements |
| HMAC-SHA-256 | Integrity/authentication for parties sharing a secret | Public-key identity, non-repudiation or protection after key theft |
| Timestamp window | Rejects stale and implausibly future envelopes | Trusted time source |
| ReplayGuard | Duplicate nonce rejection within one process | Durable, distributed or restart-safe replay protection |
| Hash-chain ledger | Detects edits/reordering within the supplied chain | External anchoring, deletion of the whole chain, or truthful source data |

## Run locally

From repository root:

```bash
python3 security/run_security_001.py
```

Or:

```bash
python3 -m unittest discover -s security -p 'test_security_001.py' -v
```

The runner writes `security/SECURITY_001_REPORT.json`. Preserve the report with the commit SHA and CI run when collecting evidence.

## Threat model (initial)

Protect against accidental or malicious alteration of records, forged authenticated envelopes, wrong-key/wrong-identity messages, stale messages, duplicate nonces, malformed canonicalisation inputs and tampering/reordering of an evidence chain.

Assume the attacker may control an untrusted network, submit arbitrary JSON, replay previously observed messages and modify unanchored local records. Do not assume the attacker has compromised the endpoint process, host kernel, trusted key store or CI identity; those are separate high-priority threats for later milestones.

## Required next controls before deployment

1. Replace process-local replay state with a durable atomic store shared by all replicas; define nonce scope and retention.
2. Use mutually authenticated transport (e.g. TLS 1.3 with mTLS) for service-to-service traffic; validate certificates and identities.
3. Store keys in an OS/hardware-backed secret manager; define rotation, revocation, backup and incident procedures. Never commit secrets.
4. Bind device identity, session, sequence, protocol version, audience and operation scope into authenticated data; reject downgrade and cross-service substitution.
5. Apply least-privilege service identities, network segmentation, request size/time limits and rate limiting.
6. Add dependency and secret scanning, SBOM generation, pinned CI actions, protected branches and least-privilege CI permissions.
7. Add external timestamping/anchoring for evidence roots and independent verification tooling.
8. Perform threat-led penetration testing, fuzzing and independent code review.
9. For robotics, enforce safety limits in an independent controller; EDEN must not be the sole safety mechanism.

## Acceptance criteria

- All reference tests pass in local Python and CI.
- Every negative test fails closed.
- Security report includes test counts, runtime version, status and report digest.
- No secrets or production credentials are required by the test suite.
- Documentation retains the distinction between IMPLEMENTED, MEASURED, PROPOSED and INDEPENDENTLY VALIDATED.

## Evidence boundary

A passing test suite is evidence that the tested software behaved as specified under those test cases. It is not a penetration test, formal verification, hardware attestation, system-wide security certification, proof of measurement truth or proof of secure deployment.
