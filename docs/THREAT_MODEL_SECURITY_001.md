# EDEN OS initial threat model — SECURITY-001

## Assets

- Workload inputs, outputs and resource commitments.
- Marble records, provenance links, verification outcomes and audit history.
- Device/service identities, credentials and cryptographic keys.
- Manifold ingress metadata: source, session, sequence and protocol version.
- EDEN Core APIs, scheduler decisions, execution policies and runtime state.
- CI workflows, release artifacts and deployment credentials.

## Trust boundaries

1. External caller -> EDEN API gateway.
2. Service -> service (Refinery, ChronoNav, Chrysalis, Manifold, Marble/Providence).
3. Device -> Manifold ingress.
4. Runtime -> persistent evidence store.
5. Source repository -> CI -> build artifact -> deployment.
6. EDEN decision output -> physical robot/actuator (high consequence; separate safety boundary).

## Adversaries and abuse cases

| ID | Threat | Potential impact | Initial mitigation / status |
|---|---|---|---|
| T01 | Network attacker alters request/response | Corrupt workload or result | Authenticated transport; proposed system-wide |
| T02 | Caller impersonates trusted component | Unauthorised operation | Strong service identity and scoped auth; incomplete |
| T03 | Captured message replayed | Duplicate execution or stale state | Manifold replay checks exist; SECURITY-001 replay primitive is process-local |
| T04 | Evidence record modified | False audit trail | Marble hashes and hash-chain tests; external anchoring absent |
| T05 | Forged source measurement | False physical claim | Independent instrumentation/source attestation required; unresolved |
| T06 | Secret/key theft | Message forgery and data exposure | Secret manager, rotation, revocation; deployment control required |
| T07 | Malformed/oversized input | Crash, resource exhaustion, parser abuse | Strict schema, bounds, fuzzing and rate limits; partial |
| T08 | Dependency/supply-chain compromise | Malicious code execution | SBOM, scanning, pinned actions and release provenance; pending |
| T09 | CI token overprivilege | Repository or release compromise | Least privilege and protected environments; audit required |
| T10 | Compromised component pivots laterally | Wider system compromise | Isolation, scoped identities and network policy; pending |
| T11 | Robot receives unsafe/forged command | Physical harm or equipment damage | Independent safety controller and command authorization; proposed |
| T12 | Evidence chain deleted/replaced wholesale | Loss of auditability | External root anchoring and replicated retention; pending |

## Risk prioritisation

**Critical before any real-world robotics/defence use:** device/service identity, key custody, command authorization, independent physical safety, update integrity, durable replay protection, incident response.

**High:** API exposure, network segmentation, dependency supply chain, CI permissions, denial-of-service controls, evidence anchoring.

**Medium:** report metadata integrity, local developer environment hardening, operational dashboards and alerting.

Risk ratings are qualitative triage, not a completed quantitative risk assessment. Validate likelihood and impact with the deployment owner and independent security assessor.

## Out of scope for this first milestone

- Exploit development against live third-party systems.
- Claims of resistance to a nation-state or advanced persistent threat.
- Formal verification of all EDEN components.
- Certification for safety-critical, defence or regulated deployment.
- Claims that a hash proves source truth or that a passing unit test proves system security.
