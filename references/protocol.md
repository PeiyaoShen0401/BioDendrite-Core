# BioDendrite storage protocol v1

Read this reference only for setup, archive, merge, or verification. The local helper is the deterministic storage boundary; the agent performs scientific interpretation. UTF-8 Markdown is the human-readable data format. No model embeddings or network calls are required by the helper.

## Layout and commands

Default: `<confirmed project>/.biodendrite/`. Alternate: explicitly chosen `--store <absolute path>`, e.g. a user-selected private global project directory. Always use one store per project. The immutable project UUID and timezone are in `config.json`. Do not change the timezone of an existing store casually; prior dates are historical. The config has a list of explicitly bound source IDs. The generated local `.gitignore` ignores all store contents except itself; it cannot protect files already tracked, copied, or shared elsewhere. Verify Git rules when relevant; do not auto-publish research.

- `daily/YYYY-MM-DD.md`: source messages with length, checksum-derived reference, role, source, source item ID, date basis and attachment references. Exact text is stored in a fence whose delimiter cannot occur in the text. Re-imports are idempotent by source/message/version within a local day. Different message IDs or changed versions are retained even if the words repeat. Raw messages are never removed by this helper.
- `essence/{BACKGROUND,HYPOTHESES,EVIDENCE,REFERENCES,DECISIONS,PROGRESS,TODO}.md`: managed human-readable structured notes; the encoded machine state and rendered body are checked for consistency. Update with `merge`, not by editing their encoded header or derived text. Copy a manually edited file to a separate authorized location before reconciling; never overwrite it silently.
- `MEMORY.md`: compact editable orientation. Link to note IDs and/or relative files for important statements. Keep long details in Essence and Daily. This file is not an authoritative source of experimental results.
- `INDEX.md`: generated index of note IDs and titles; search first rather than loading it in full.
- `state/receipts/YYYY-MM-DD.json`: archival batch receipts with caller-reported completeness. `state/processed/YYYY-MM-DD.json`: non-destructive dispositions. The archive ledger records expected Daily references and receipt IDs, including verified-empty-day receipts; it detects missing data or receipts. State has a single-writer directory lock; do not remove a lock merely because it exists. Verify no writer is active and obtain authorization to clear a genuinely stale lock. Interruption after some atomic writes can usually be recovered by re-importing the same batch, re-running merge, and verifying. If a previously recorded receipt or Daily record is missing, stop and restore it from an authorized backup rather than silently rewriting history. Directory-level transactions and backups are not promised.

Commands (replace placeholders with confirmed paths and actual IDs):
```text
python3 <skill>/scripts/biodendrite.py --project <root> init --name "PhD project" --timezone Europe/Dublin
python3 <skill>/scripts/biodendrite.py --project <root> bind --kind codex --id <stable-source-id>
python3 <skill>/scripts/biodendrite.py --project <root> archive --input <batch.json>
python3 <skill>/scripts/biodendrite.py --project <root> pending --date 2026-12-16 --limit 20
python3 <skill>/scripts/biodendrite.py --project <root> messages --date 2026-12-16 --around <daily-reference> --source-id <stable-source-id>
python3 <skill>/scripts/biodendrite.py --project <root> show --ref <actual-reference>
python3 <skill>/scripts/biodendrite.py --project <root> show --ref <daily-reference> --start 0 --chars 12000
python3 <skill>/scripts/biodendrite.py --project <root> search --term OMV --term "outer membrane vesicle" --scope essence
python3 <skill>/scripts/biodendrite.py --project <root> merge --input <curation.json>
python3 <skill>/scripts/biodendrite.py --project <root> receipts --date 2026-12-16
python3 <skill>/scripts/biodendrite.py --project <root> status
python3 <skill>/scripts/biodendrite.py --project <root> verify
```
For all commands, `--store <path>` instead of `--project <root>` selects an explicit alternate store. Input JSON may use `--input -` (stdin). Keep staging data private and remove temporary files only after successful verification and when allowed. The helper does not require the project to be a Git repository.

## Archive input

One batch for one bound source and one day. Use the date and source ID actually verified, not the example below. Keep all distinct visible message items in original source order. Preserve a stable nonnegative integer `source_position` when available (optional). Late additions and revisions append to the journal, so the file may not be chronologically sorted; recover original context using timestamp, position and source identity. The bounded `messages` command lists neighboring journal records with metadata; filter by source and inspect their actual text with `show`. Use a source-provided stable message ID. If the reader supplies only stable turn/item positions, construct an ID from those positions and document the scheme. If identity cannot be made stable, stop or mark a manual import as a separate user-approved source. Do not generate IDs based only on text. Use an offset-bearing ISO 8601 timestamp; the helper checks it against the configured local day. With no timestamp, carry a confirmed date as `date_basis: source_date`; `user_assigned` dates require partial/unknown coverage. Do not invent timestamps. Text must be the exact accessible source string, not a reconstructed paraphrase. Preserve user/assistant messages only, do not collect hidden reasoning. Attachment references can be structured objects; do not conflate references with copied contents.

```json
{
  "source_kind": "codex",
  "source_id": "example-verified-source",
  "day": "2026-12-16",
  "coverage": "partial",
  "coverage_note": "Only two visible messages were supplied; earlier pages not verified.",
  "messages": [
    {"id":"turn-1/user-1","role":"user","timestamp":"2026-12-16T10:00:00+00:00","text":"Does the test strain produce OMVs?","attachments":[]},
    {"id":"turn-1/assistant-1","role":"assistant","timestamp":"2026-12-16T10:01:00+00:00","text":"This is a hypothesis; experimental confirmation is required.","attachments":[]}
  ]
}
```

Coverage is caller-reported: `complete` means all source messages in this local-date window were actually obtained, non-truncated, with verified boundaries. `partial` means known missing material; `unknown` means completeness cannot be determined. When a provider exposes only text, report multimedia/attachment limitations in `coverage_note`. For no activity, record an empty complete batch only if the entire window was checked. For incomplete material, retain the receipt and retry on the next available run. Do not infer completion from an empty result or integrity check. Receipts do not remove previously recorded versions.

## Essence merge input

Each entry includes a category, classification, status, title, standalone statement (preserving exact numbers/units, context and caveats where relevant), details (supporting reasoning, methods, evidence, limitations), external references (real links/DOIs only, with verification status in text), sources (actual Daily refs), optional retrieval keywords (project language and English equivalents, abbreviations, gene/protein aliases, exact identifiers where supported), and optional relations (`supports`, `contradicts`, `supersedes` to actual existing note IDs). Use the same structured payload for exact re-imports; source refs and retrieval keywords are excluded from exact content identity. Adding valid aliases improves retrieval without creating a duplicate scientific claim. Each new claim is distinct if a field changes. Exact duplicates merge provenance. The helper cannot judge semantics or scientific truth. Reuse an existing note only after manual/model semantic verification of equivalence, include a specific rationale and all new source refs. If any uncertainty, create a separate entry. Never rewrite a note to hide old conclusions; create a related note version and update orientation with the latest qualified view.

Categories: BACKGROUND, HYPOTHESES, EVIDENCE, REFERENCES, DECISIONS, PROGRESS, TODO.

Classifications: background, experimental_observation, experimental_result, literature_claim, hypothesis, inference, decision, progress, open_question, task, research_preference.

Statuses: reported, unverified, verified, provisional, disputed, superseded, open, completed. Use verified only when the claimed verification is documented; a model answer alone does not verify any scientific claim. A user's result is normally reported with experimental context unless independent validation is actually available.

A disposition tracks whether an archived message has been processed: represented, duplicate, not_research_relevant, defer. For represented/duplicate, link every applicable note, whose provenance must include that message. Use `@<key>` for notes in the same merge batch, or previously returned real note IDs. A nonresearch disposition requires a reason and is not deletion. A defer remains pending. If one message contains multiple research facts, use multiple notes and list all in its disposition; if only part is handled, defer the disposition until all important content is represented. Notes can be created before a disposition. Carry exact or overlapping sources in each meaningful entry rather than claiming that a summary covers everything.

Illustrative placeholders, replace REF_* and actual note IDs with verified references:
```json
{
  "entries": [
    {
      "key":"h1",
      "category":"HYPOTHESES",
      "classification":"hypothesis",
      "status":"provisional",
      "title":"OMV production by the test strain",
      "statement":"OMV production in the target strain remains a hypothesis, not a demonstrated result.",
      "details":["Experimental verification was explicitly identified as necessary."],
      "external_refs":[],
      "keywords":["OMV","outer membrane vesicle","外膜囊泡"],
      "sources":["REF_USER","REF_ASSISTANT"],
      "relations":{}
    }
  ],
  "reuse": [],
  "dispositions": [
    {"ref":"REF_USER","outcome":"represented","note_ids":["@h1"],"reason":"Research question preserved as a provisional hypothesis."},
    {"ref":"REF_ASSISTANT","outcome":"represented","note_ids":["@h1"],"reason":"Uncertainty and required verification preserved."}
  ]
}
```

For semantically identical new discussion after checking every distinctive field, use `"reuse":[{"note_id":"ACTUAL_NOTE_ID","sources":["NEW_DAILY_REF"],"reason":"Compared strain, mechanism, conditions, evidence and conclusion; no new information."}]` plus a duplicate disposition. Do not use a semantic similarity threshold as proof of identity. Different evidence or reasoning should be documented as its own entry or linked distinction, not discarded. An empty merge rebuilds the derived index after notes are validated; this is not data recovery for missing archives.

## Verification and recoverability

`verify` checks local transcript identities, exact text lengths, note identities, rendered note consistency, provenance and receipts, and the derived index. It also checks expected archive/receipt IDs and core memory presence. It does not certify external source completeness, capture of attachments, the truth of claims, confidentiality of the underlying storage, or backups. `status` may scan all Daily locally; avoid at normal startup. `search` returns bounded lexical matches and previews; use `show` to read actual content or chunk long messages. Chinese/English scientific synonyms and curated retrieval keywords improve recall. Use `--offset` or narrow/refine the query if `more` is true; this is lexical retrieval, not a vector index. No embeddings are mandatory. Never proactively load all raw history into the model. Back up the entire store with the user's chosen private backup mechanism; test restoration to an isolated directory and run verify. Do not automatically delete files, publish data, or migrate across schema versions.
