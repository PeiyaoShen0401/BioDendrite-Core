# BioDendrite Core

**Long-term research memory for Codex.**

BioDendrite is an open-source Skill designed for researchers who use AI to discuss scientific questions, plan experiments, interpret results and develop hypotheses over time. It preserves research discussions locally and helps Codex recover relevant knowledge when you start a new conversation.

## Why BioDendrite?

- **Daily:** Preserves accessible original discussions, including experimental details, corrections and uncertainty, in date-based Markdown files.
- **Essence:** Organizes scientific knowledge into topics and consolidates equivalent information without discarding meaningful differences. Each note links to its original source.
- **Core Memory:** Provides a concise overview of the project, its progress and open questions.
- **Selective retrieval:** Searches relevant knowledge first and returns to the original discussion when specific details are needed.

Unlike a single conversation summary, BioDendrite keeps original records separate from curated knowledge.

## Workflow

```mermaid
flowchart TD
    A["Research discussions<br/>Codex sessions or imported transcripts"] --> D["DAILY<br/>Original discussions and source records"]
    D --> C["Scientific curation<br/>Consolidate equivalent information"]
    C --> E["ESSENCE<br/>Hypotheses, evidence, methods and decisions"]
    E --> M["CORE MEMORY<br/>Project overview and open questions"]
    Q["New research session"] --> R["SELECTIVE RETRIEVAL<br/>Relevant knowledge and project context"]
    M --> R
    E --> R
    R --> G{"Need original details?"}
    G -->|Yes| T["SOURCE TRACE<br/>Read relevant Daily records"]
    D -.-> T
    T --> X["Context-aware research discussion"]
    G -->|No| X
    X -.->|Continue research| A
    classDef input fill:#E8EEF7,stroke:#61799B,color:#182E4D,stroke-width:1.5px
    classDef daily fill:#FFF1D6,stroke:#BD8527,color:#52350C,stroke-width:2px
    classDef curation fill:#F0F3F6,stroke:#8392A2,color:#26384A
    classDef essence fill:#DDF3E9,stroke:#27876C,color:#104F3F,stroke-width:2px
    classDef memory fill:#E8E7FA,stroke:#7772B6,color:#302B67,stroke-width:2px
    classDef retrieval fill:#DCEEF8,stroke:#337BA5,color:#153F5A,stroke-width:2px
    classDef decision fill:#F7F1E8,stroke:#9C7D55,color:#503D25
    classDef trace fill:#FBE5D9,stroke:#B66C44,color:#62381F,stroke-width:1.5px
    classDef output fill:#174D50,stroke:#174D50,color:#FFFFFF,stroke-width:2px
    class A,Q input
    class D daily
    class C curation
    class E essence
    class M memory
    class R retrieval
    class G decision
    class T trace
    class X output
```

Multiple conversations from the same project and day are archived in the same Daily file while retaining their separate sources. Different projects have separate memory stores.

## Installation

**Requirements:** Codex with local file access, Python 3.9 or later and IANA timezone data.

Download or clone this repository, open its folder in Codex and ask:

> Install BioDendrite as a user-level Skill from this repository. Do not overwrite an existing installation without asking me.

Start a new Codex session after installation and invoke `$biodendrite`.

<details>
<summary>Manual installation (macOS / Linux)</summary>

Run from the downloaded repository folder:

```bash
DEST="$HOME/.agents/skills/biodendrite"
mkdir -p "$HOME/.agents/skills"
if [ ! -e "$DEST" ]; then
  mkdir "$DEST" && cp -R SKILL.md agents references scripts "$DEST/"
else
  printf 'BioDendrite already exists at %s\n' "$DEST"
fi
```

</details>

## How to use

Open your research project folder in Codex. You can use natural language instead of command-line instructions.

| When | What to type in Codex |
| --- | --- |
| First use | `$biodendrite Initialize this research project and verify its memory store.` |
| Save today's work | `$biodendrite Archive and curate this conversation. Verify the result.` |
| Start a new conversation | `$biodendrite Restore this project's research memory and register this session if possible.` |
| Import previous discussions | `$biodendrite Import this transcript, preserving the original accessible text.` |
| Find previous findings | `$biodendrite Retrieve our previous discussion of this topic and cite its memory sources.` |

You can also configure a daily archive at midnight in your project's timezone if your Codex environment supports scheduling and has access to the authorized conversations and local project folder. Verify the first scheduled run. Invoking the Skill alone does not activate automation.

## Where is my memory stored?

By default, BioDendrite creates a `.biodendrite/` folder inside each research project:

```text
.biodendrite/
  daily/       Original discussions by date
  essence/     Organized research knowledge
  MEMORY.md    Project overview
  INDEX.md     Knowledge index
```

Your research stays in local files. Keep the entire store backed up privately, and do not publish unpublished research or conversation exports. Local storage is not encryption.

## Scientific integrity

BioDendrite distinguishes experimental evidence, literature findings, hypotheses and AI interpretations. It preserves meaningful differences in methods, conditions, results and uncertainty. Local integrity checks do not establish scientific accuracy or guarantee that inaccessible conversation content was captured. Original chats are not automatically deleted.

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Research curation guidelines](references/research.md)
- [Validation and tests](docs/VALIDATION.md)
- [Contributing](CONTRIBUTING.md)

## Author and license

Created and maintained by **Peiyao Shen**. Released under the [MIT License](LICENSE).

Inspired by the layered memory approach of OpenClaw. BioDendrite is an independent project and is not affiliated with OpenAI or OpenClaw.
