# BioDendrite Core

[简体中文](README.zh-CN.md) · [User guide](docs/USER_GUIDE.md) · [用户手册](docs/USER_GUIDE.zh-CN.md)

**High-fidelity, source-traceable research memory for AI-assisted science.**

BioDendrite Core is a local-first research memory system and Agent Skill for Codex. It preserves accessible research conversations, organizes independently useful scientific knowledge, and restores relevant context across sessions without requiring the model to reread the entire project history.

BioDendrite takes inspiration from the layered memory approach used by OpenClaw, but runs independently of it. Its focus is scientific fidelity: retain experimental details, uncertainty, reasoning, conflicting evidence, and provenance rather than simply compressing conversations into summaries.

> **Development status:** Core is implemented and has passed local regression tests. Platform-specific conversation capture and unattended scheduling must be verified in the target environment before use.

## Why BioDendrite?

Long-running research projects inevitably accumulate fragmented conversations, papers, hypotheses, experimental observations, and decisions. Conventional chat history makes retrieving the right information difficult, while aggressive summarization can remove scientifically meaningful details.

BioDendrite separates the original record from its curated knowledge layer:

- **Daily** preserves exact accessible, user-visible source messages and their provenance.
- **Essence** organizes scientific knowledge by topic, merges truly equivalent information, and retains substantive differences.
- **Core memory** provides concise orientation for new research sessions.
- **Targeted retrieval** retrieves relevant notes first and traces them to original messages when precision matters.

The guiding principle is to reduce redundant information and context-loading costs without deliberately sacrificing scientific detail.

## Architecture

```mermaid
flowchart TD
    A["Authorized research conversation or export"] --> B["Archive and validate"]
    B --> D["Daily — source records"]
    D --> C["Scientific curation"]
    C --> E["Essence — structured knowledge"]
    E --> M["Core memory and index"]
    Q["New research question"] --> R["Targeted retrieval"]
    M --> R
    E --> R
    R -->|"When evidence or detail is needed"| D
    R --> X["Source-aware research response"]
```

Daily records are append-only by policy. Re-importing the same source message/version is idempotent; different messages and revisions remain identifiable. Essence notes link to Daily records and can retain relationships such as supporting, contradicting, or superseding earlier knowledge.

## Features

| Capability | Description |
| --- | --- |
| Local-first storage | Human-readable Markdown, versioned project configuration, and local state; no external database service. |
| Research-aware memory | Separates background, hypotheses, evidence, references, decisions, progress, and open tasks. |
| Conservative deduplication | Exact structured matches merge provenance. Semantic equivalence requires assessment of claims, conditions, evidence, and uncertainty. |
| Scientific provenance | Each curated claim links to source records; revised or conflicting interpretations can coexist. |
| Incremental processing | Tracks pending records, archival receipts, and curation dispositions. |
| Selective retrieval | Bounded lexical search, optional bilingual keywords, and direct source lookup. |
| Integrity checks | Detects missing records or receipts, altered source text, broken provenance, and inconsistent derived files. |
| Project isolation | Uses separate project stores and explicitly registered conversation or import sources. |
| Scheduler integration | Provides a workflow for supported native automations; no scheduler is bundled. |

## Requirements

- Python 3.9 or later and IANA timezone data (for example, `Europe/Dublin` or `UTC`).
- Permission to read and write the chosen project directory.
- Codex, or another compatible Agent Skills host with access to the project, for agent-assisted scientific curation.

The storage helper uses the Python standard library. It does not require OpenClaw, a vector database, embeddings, an API key, or a separately deployed model. Using a connected AI host is subject to that host's own subscription and usage limits.

## Installation

The repository root is the Skill bundle and contains `SKILL.md`, `agents/`, `references/`, and `scripts/`.

On Codex installations supporting user-level filesystem Skill discovery, clone or download this repository, then run the following from the repository root:

```bash
DEST="$HOME/.agents/skills/biodendrite"
mkdir -p "$HOME/.agents/skills"

# Install without overwriting an existing version.
if [ ! -e "$DEST" ]; then
  mkdir "$DEST" &&
  cp -R SKILL.md agents references scripts "$DEST/"
else
  printf 'BioDendrite already exists at %s\n' "$DEST"
fi
```

For a project-specific installation, use the project's `.agents/skills/biodendrite/` directory instead. If your host uses a different Skill installation mechanism, use its supported interface. Start a new session and invoke `$biodendrite` in Codex.

Do not copy a personal research memory database into the distributed Skill.

## Quick start

### 1. Initialize a research project

Open an existing research folder in Codex, then ask:

> Use $biodendrite to initialize this research project. Confirm the project root and timezone, create the project memory store, and verify its integrity. Do not bind any chat or activate automation until I authorize it.

The default location is `<project>/.biodendrite/`. The standalone helper can also initialize the store:

```bash
PROJECT="$HOME/Documents/Research/example-project"
SKILL="$HOME/.agents/skills/biodendrite"

mkdir -p "$PROJECT"
python3 "$SKILL/scripts/biodendrite.py" --project "$PROJECT" \
  init --name "Example Research Project" --timezone UTC

python3 "$SKILL/scripts/biodendrite.py" --project "$PROJECT" verify
```

Initialization is a one-time action. Use the actual project timezone and do not reinitialize an existing store.

### 2. Archive authorized research content

Bind a verified source ID and import source messages as a structured JSON batch:

```bash
python3 "$SKILL/scripts/biodendrite.py" --project "$PROJECT" \
  bind --kind import --id "my-authorized-export"

python3 "$SKILL/scripts/biodendrite.py" --project "$PROJECT" \
  archive --input /path/to/validated-batch.json
```

See [the storage protocol](references/protocol.md) for the batch schema, date boundaries, coverage declarations, and message identity rules. For a Markdown transcript, keep the original export and ask the Skill to prepare a validated batch. Do not copy arbitrary files directly into the managed Daily directory.

### 3. Curate, retrieve, and continue

Ask the Skill to process pending messages, curate source-linked scientific notes, and update the core memory. In a new authorized session, request:

> Use $biodendrite to restore this project's research context. Search Essence for the current question and trace relevant claims to Daily whenever methods, numerical results, uncertainty, or conflicting evidence matter.

Example targeted search:

```bash
python3 "$SKILL/scripts/biodendrite.py" --project "$PROJECT" \
  search --term "PCR" --term "polymerase chain reaction" --scope essence

python3 "$SKILL/scripts/biodendrite.py" --project "$PROJECT" status
python3 "$SKILL/scripts/biodendrite.py" --project "$PROJECT" verify
```

## Project storage

```text
example-project/
└── .biodendrite/
    ├── config.json
    ├── MEMORY.md
    ├── INDEX.md
    ├── daily/
    │   └── YYYY-MM-DD.md
    ├── essence/
    │   ├── BACKGROUND.md
    │   ├── HYPOTHESES.md
    │   ├── EVIDENCE.md
    │   ├── REFERENCES.md
    │   ├── DECISIONS.md
    │   ├── PROGRESS.md
    │   └── TODO.md
    └── state/
```

`MEMORY.md` is a concise orientation, not a substitute for primary evidence. Essence files are managed through the merge protocol; do not edit their generated state directly. Daily, Essence, and state together make up the portable project memory. An explicit alternative store is supported via `--store`.

## Scientific integrity

BioDendrite treats what a researcher said, what an AI inferred, what a publication reports, and what an experiment demonstrated as distinct kinds of information. Curation should preserve quantities and units, experimental models and strains, controls, methods, assumptions, negative findings, alternative interpretations, and verification status. Exact duplication does not justify deleting source messages.

Core performs deterministic storage, retrieval, and integrity operations. Scientific interpretation, semantic equivalence, and literature verification are agent-assisted tasks, not guarantees provided by the storage engine. A successful integrity check confirms local structural consistency, not the completeness of an external transcript or the truth of a scientific claim.

## Automation and platform limitations

Codex can use the local Skill without an additional MCP server when the host exposes the required tools and permissions. A native automation may run the archival and curation workflow at midnight in the project's configured timezone, but it must be explicitly configured and tested for source access and local storage access.

Core does not independently retrieve arbitrary ChatGPT history, install background schedulers, clear conversations, or guarantee continuous or unattended capture. Ordinary ChatGPT sessions that cannot access the local store require a compatible connector or an export/import workflow. BioDendrite Bridge is the planned optional integration layer for that use case.

## Privacy and publishing

Project memory may contain unpublished research, personal data, and proprietary information. The helper creates ignore rules for the store, but ignore rules do not protect previously tracked files or encrypt its contents. Review Git staging, access controls, and private backups before publishing. Release only the Skill, code, documentation, and synthetic test fixtures—not real research stores or conversation exports.

## Testing

From the repository root:

```bash
python3 scripts/test_biodendrite.py
```

The current regression suite covers exact-text round trips, idempotent imports, retention of differing evidence, provenance, source authorization, project isolation, date boundaries, bilingual retrieval, corruption detection, and interruption recovery. The tests use isolated synthetic data rather than real research projects.

For further details, see:

- [Storage protocol](references/protocol.md)
- [Research curation guidelines](references/research.md)
- [Platform integration](references/platform.md)
- [Synthetic archive example](examples/README.md)
- [Contribution guide](CONTRIBUTING.md)
- [Local validation record](docs/VALIDATION.md)

## Contributing

Contributions are welcome in research curation, retrieval quality, provenance preservation, portability, data integrity, and platform-specific adapters. Prefer reproducible synthetic fixtures and regression tests. Changes to the storage protocol should preserve compatibility or document an explicit migration path.

## Author

BioDendrite Core is created and maintained by **Peiyao Shen**.

## License

Released under the [MIT License](LICENSE). The license applies to the distributed project materials, not to users' private research data or third-party content.

BioDendrite is an independent project. It is not affiliated with or endorsed by OpenAI or OpenClaw.
