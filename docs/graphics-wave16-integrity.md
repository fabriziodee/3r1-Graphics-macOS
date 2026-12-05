# MetalBridge Wave 16.1

## Runtime Integrity and Provider Manifest

Tracking issue: #53.

The manifest verifier checks explicitly selected files
against independently supplied expected SHA-256 hashes.

Manifest schema version 1:
- components: non-empty list.
- id: unique component identifier.
- path: explicit absolute local path.
- sha256: expected SHA-256 digest.

Exit codes:
- 0: all hashes match.
- 1: one or more components failed verification.
- 2: invalid or unreadable manifest.

Matching hashes do not establish authorized provenance,
runtime compatibility or gameplay readiness.

The verifier never launches a runtime and does not
modify its inputs. Reports omit local installation paths.

Local manifests must not be published.

## Synthetic validation

    python3 -B -I tests/test_wave16_runtime_manifest.py

Issue #51 remains open.
No new performance claim is made.
