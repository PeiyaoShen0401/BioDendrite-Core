# BioDendrite Core

**Long-term research memory for Codex.**

**Early Preview (v0.1.0)**

BioDendrite Core is under active development. Feedback and contributions from the research community are welcome.

BioDendrite is an open-source Skill designed for researchers who use AI to discuss scientific questions, plan experiments, interpret results and develop hypotheses over time. It preserves research discussions locally and helps Codex recover relevant knowledge when you start a new conversation.

## Why BioDendrite?

- **Research continuity:** Recover relevant project knowledge in new conversations for more personalized scientific discussions.
- **Efficient retrieval:** Search Essence, a structured and conservatively deduplicated knowledge base, to reduce repeated context and token use.
- **Scientific traceability:** Preserve original discussions, hypotheses, experimental details and corrections in Daily to support research reasoning and manuscript writing.
- **Local data ownership:** Keep each project's memory in local files under your control.

## Workflow

![BioDendrite workflow: accumulate local research memory across days, retrieve relevant Essence knowledge, revisit Daily records for details, and search for new evidence when needed.](assets/workflow.png)

*Scheduled archiving requires configuration and authorized source access. Literature search depends on the tools available in your Codex session.*

## Installation

**Requirements:** Codex with local file access, Python 3.9 or later and IANA timezone data. Python 3.11 and 3.12 are recommended. No third-party Python packages are required.

### Option 1: Install with Codex (no coding required)

Open Codex and send this message:

```text
Install BioDendrite from https://github.com/PeiyaoShen0401/BioDendrite-Core as a Skill.
```

Allow the repository download and local installation if requested. If Codex cannot access the repository, download the ZIP below, extract it, and ask Codex to install the Skill from that folder.

### Option 2: Download and install manually

[Download the complete Skill (ZIP)](https://github.com/PeiyaoShen0401/BioDendrite-Core/archive/refs/heads/main.zip) or clone this repository. For macOS and Linux, extract the ZIP if needed, open a terminal in the repository folder, and run:

```bash
DEST="$HOME/.agents/skills/biodendrite"
mkdir -p "$HOME/.agents/skills"
if [ ! -e "$DEST" ]; then
  mkdir "$DEST" && cp -R SKILL.md agents references scripts "$DEST/"
else
  printf 'BioDendrite already exists at %s\n' "$DEST"
fi
```

For developers, the [Python implementation](scripts/biodendrite.py) can also be used from the command line. Run `python3 scripts/biodendrite.py --help` from the repository folder. Install the complete Skill bundle for agent-assisted research workflows.

After either installation, open your research project in a new Codex session and enter `$biodendrite`.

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
