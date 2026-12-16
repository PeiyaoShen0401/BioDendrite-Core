# Synthetic archive example

This example contains two fictional messages, not experimental data or a real exported conversation. Run from the repository root in a disposable project directory:

```bash
PROJECT="$(mktemp -d)"
python3 scripts/biodendrite.py --project "$PROJECT" init --name "Synthetic example" --timezone UTC
python3 scripts/biodendrite.py --project "$PROJECT" bind --kind import --id synthetic-example
python3 scripts/biodendrite.py --project "$PROJECT" archive --input examples/archive.sample.json
python3 scripts/biodendrite.py --project "$PROJECT" status
python3 scripts/biodendrite.py --project "$PROJECT" search --term "hypotheses" --scope daily
python3 scripts/biodendrite.py --project "$PROJECT" verify
```

Re-run the archive command to check idempotence. Expected results: two archived messages, no curated notes yet, and a passing local integrity check. The declared coverage is partial, not complete. For agent-assisted curation, use the merge schema in [the storage protocol](../references/protocol.md); source references must come from the actual archive output.
