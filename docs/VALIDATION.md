# Validation record

## Local release-copy validation — 2026-12-16

The installed Core code and previously prepared workspace source matched. The release tree contains a clean copy of the active Skill files, plus publishing documentation and a synthetic archive example. The local process ran the actual release-copy regression suite:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/test_biodendrite.py
```

**Result: 12 tests passed; 0 failed.** The suite uses temporary synthetic stores and does not access real research data.

| Check | Result |
| --- | --- |
| Exact source-text round trip and archive idempotence | Pass |
| Distinct repeated messages and edits retained | Pass |
| Exact note deduplication and distinct scientific evidence | Pass |
| Semantic reuse provenance validation | Pass |
| Invalid merge rejection and deferred processing | Pass |
| Partial capture and timezone boundaries | Pass |
| Project isolation and source authorization | Pass |
| Tampering and stale lock detection | Pass |
| Missing core memory, Daily file, receipt and ledger detection | Pass |
| Bilingual keyword retrieval and pagination | Pass |
| Recovery after receipt-before-ledger interruption | Pass |
| Git ignore and portable store-copy integrity | Pass |

A separate run of the included synthetic archive example created 2 messages; an identical re-import created 0 new messages. Daily keyword search returned a matching source, and `verify` reported `ok: true` with coverage explicitly unverified.

## Scope of verification

These are local storage-engine tests, not verification of every possible external conversation reader or model-curation outcome. GitHub-hosted CI, complete native transcript capture, unattended scheduling and the planned Bridge integration require separate validation. The original source, local project memory and installed Skill were not modified as part of this release packaging.
