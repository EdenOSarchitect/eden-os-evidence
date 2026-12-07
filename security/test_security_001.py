import copy
import unittest

from security.primitives import (
    HashChainLedger, ReplayGuard, SecurityError, canonical_json_bytes,
    sha256_hex, sign_envelope, verify_envelope, verify_sha256,
)

KEY = b"EDEN-SECURITY-001-test-key-32-bytes-minimum!!"


class CanonicalisationTests(unittest.TestCase):
    def test_key_order_does_not_change_commitment(self):
        self.assertEqual(canonical_json_bytes({"b": 2, "a": 1}), canonical_json_bytes({"a": 1, "b": 2}))

    def test_non_finite_float_rejected(self):
        with self.assertRaises(SecurityError):
            canonical_json_bytes({"measurement": float("nan")})

    def test_unsupported_object_rejected(self):
        with self.assertRaises(SecurityError):
            canonical_json_bytes({"secret": object()})

    def test_hash_tamper_detected(self):
        raw = canonical_json_bytes({"result": "verified"})
        self.assertTrue(verify_sha256(raw, sha256_hex(raw)))
        self.assertFalse(verify_sha256(raw + b"x", sha256_hex(raw)))


class AuthenticatedEnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.envelope = sign_envelope(
            {"operation": "evaluate", "input_commitment": "abc"},
            key=KEY, key_id="test-device-01", nonce="nonce-0001", issued_at=1000,
        )

    def test_valid_envelope(self):
        self.assertTrue(verify_envelope(self.envelope, key=KEY, expected_key_id="test-device-01", now=1010))

    def test_payload_tampering_rejected(self):
        altered = copy.deepcopy(self.envelope)
        altered["payload"]["operation"] = "delete"
        self.assertFalse(verify_envelope(altered, key=KEY, expected_key_id="test-device-01", now=1010))

    def test_wrong_key_rejected(self):
        self.assertFalse(verify_envelope(self.envelope, key=b"x" * 32, expected_key_id="test-device-01", now=1010))

    def test_wrong_identity_rejected(self):
        self.assertFalse(verify_envelope(self.envelope, key=KEY, expected_key_id="other-device", now=1010))

    def test_expired_and_future_envelopes_rejected(self):
        self.assertFalse(verify_envelope(self.envelope, key=KEY, expected_key_id="test-device-01", now=1400, max_age_seconds=300))
        self.assertFalse(verify_envelope(self.envelope, key=KEY, expected_key_id="test-device-01", now=900))

    def test_short_key_rejected_at_signing(self):
        with self.assertRaises(SecurityError):
            sign_envelope({}, key=b"short", key_id="k", nonce="n")


class ReplayTests(unittest.TestCase):
    def test_first_nonce_accepted_duplicate_rejected(self):
        guard = ReplayGuard()
        self.assertTrue(guard.accept("device", "n1", now=100))
        self.assertFalse(guard.accept("device", "n1", now=101))

    def test_nonce_expires(self):
        guard = ReplayGuard()
        self.assertTrue(guard.accept("device", "n1", now=100, ttl_seconds=10))
        self.assertTrue(guard.accept("device", "n1", now=111, ttl_seconds=10))

    def test_capacity_fails_closed(self):
        guard = ReplayGuard(max_entries=1)
        self.assertTrue(guard.accept("device", "n1", now=100))
        self.assertFalse(guard.accept("device", "n2", now=100))


class HashChainTests(unittest.TestCase):
    def test_valid_chain(self):
        ledger = HashChainLedger()
        ledger.append({"event": "start"})
        ledger.append({"event": "verified", "count": 2})
        self.assertTrue(HashChainLedger.verify(ledger.records()))

    def test_record_tampering_detected(self):
        ledger = HashChainLedger()
        ledger.append({"event": "start"})
        ledger.append({"event": "verified"})
        altered = ledger.records()
        altered[0]["record"]["event"] = "forged"
        self.assertFalse(HashChainLedger.verify(altered))

    def test_reordering_detected(self):
        ledger = HashChainLedger()
        ledger.append({"event": "one"})
        ledger.append({"event": "two"})
        self.assertFalse(HashChainLedger.verify(list(reversed(ledger.records()))))

    def test_uncommitted_extra_field_rejected(self):
        ledger = HashChainLedger()
        ledger.append({"event": "one"})
        altered = ledger.records()
        altered[0]["trusted"] = True
        self.assertFalse(HashChainLedger.verify(altered))


if __name__ == "__main__":
    unittest.main()
