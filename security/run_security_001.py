#!/usr/bin/env python3
"""Run EDEN SECURITY-001 reference tests and emit a claim-controlled report."""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import pathlib
import platform
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main() -> int:
    suite = unittest.defaultTestLoader.discover(str(ROOT / "security"), pattern="test_security_001.py", top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {
        "schema": "eden.security.report.v1",
        "experiment": "EDEN-SECURITY-001",
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "evidence_class": "MEASURED_SOFTWARE_TESTS",
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "status": "PASS" if result.wasSuccessful() else "FAIL",
        "scope": "stdlib reference primitives only; not a penetration test or production certification",
    }
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":")).encode()
    report["report_sha256"] = hashlib.sha256(canonical).hexdigest()
    out = ROOT / "security" / "SECURITY_001_REPORT.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
