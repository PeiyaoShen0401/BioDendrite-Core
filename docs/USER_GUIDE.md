# BioDendrite Core — User Guide

[简体中文](USER_GUIDE.zh-CN.md) · [README](../README.md)

## 1. Start here

BioDendrite is a project-scoped research memory system. Daily retains accessible original messages; Essence organizes research knowledge with traceable sources. The model uses a concise orientation and selected notes instead of loading every previous conversation.

Install the Skill following the [README](../README.md). Open the research project's folder in a compatible Codex host. Use a separate project folder per independent research topic.

## 2. Everyday commands

These are natural-language Skill invocations, not a separate command-line interface. You do not need to memorize a fixed vocabulary.

| Situation | What to type in Codex |
| --- | --- |
| First use | `$biodendrite Initialize this research project and verify its store.` |
| Start a new session | `$biodendrite Restore this project's research memory and register this session if its identity is verifiable.` |
| Start using memory halfway through a discussion | `$biodendrite Bind this conversation and archive all previously accessible research messages.` |
| Save today's work now | `$biodendrite Archive and curate this conversation incrementally. Verify the result.` |
| Retrieve earlier findings | `$biodendrite Find our earlier discussion of this topic and cite its memory sources.` |
| Import another chat transcript | `$biodendrite Import the attached authorized transcript into this project, preserving accessible original text and declaring coverage.` |
| Check memory | `$biodendrite Check the project store, archival coverage, pending records and integrity.` |
| Configure automation | `$biodendrite Configure a native daily archive at 00:00 in the project's timezone, only after confirming the necessary permissions.` |
| Inspect the last scheduled run | `$biodendrite Check the last scheduled run and report actual archival coverage, changes, errors and verification.` |

Typing `$biodendrite` invokes the Skill; it does not by itself guarantee that the host archives the conversation, enrolls it for automatic capture, or creates a scheduled task. State the desired operation when it matters. Once a conversation's project context has been established, normal research discussion can continue without repeating the invocation on every turn.

## 3. Multiple chats, one project

You may use several conversations on the same day. Register each authorized source with the same project store and successfully archive it. Its messages are appended to that day's Daily file, retaining separate identities and versions. Essence consolidates truly equivalent scientific content across sources while retaining meaningful differences.

The project timezone determines the daily boundary. A conversation that spans midnight can contribute to two daily files. Re-imports are idempotent when source, message identity and version are unchanged.

## 4. Import historical research

Keep the original transcript export. Attach or place it in an explicitly authorized project location and ask BioDendrite to import it through the Core archive protocol. Do not copy arbitrary Markdown files directly into the managed `daily/` directory. Missing IDs, dates, attachments or messages must be reported; a summary is not a verbatim transcript.

## 5. Inspect and restore memory

The default store is `<project>/.biodendrite/`. A leading dot makes it hidden in many file managers. On macOS Finder, Command + Shift + Period toggles hidden files. Core's installed code and the project's memory store are separate. Ask the agent to report the actual absolute store path if uncertain.

- `MEMORY.md`: orientation.
- `INDEX.md`: generated index.
- `daily/`: preserved accessible source records.
- `essence/`: structured research knowledge with provenance.
- `state/` and `config.json`: processing, identity, and integrity state.

Read Markdown files directly if desired, but use the Skill's managed archive/merge workflows to change them. Back up the entire store privately.

## 6. Automation is optional

A native scheduler must be separately configured and verified for access to the authorized source conversations and the local store. Midnight means the beginning of a new local day, so the job processes the calendar day that has just ended. If the machine is offline or authorization expires, the job may fail; retry a missed day rather than assuming success.

Until actual unattended execution is verified, use a manual save at the end of research discussions. Check the subsequent run's logs, archive receipts, counts and integrity. Do not delete the original chat simply because the local store passes verification.

## 7. A minimal acceptance test

1. Initialize an isolated project, or use an authorized real research project without introducing test data into its memory.
2. Import an authorized transcript and manually archive a new discussion.
3. Re-run the archive with unchanged input: no duplicate source records should be added.
4. Check that genuinely different conditions, evidence and uncertainties remain distinct in Essence.
5. Start a fresh conversation and ask a question whose answer depends on history. Compare the returned sources with original records.
6. If automation was explicitly enabled, check the following day's actual scheduler result separately.

Successful `verify` demonstrates local consistency, not external transcript completeness or scientific correctness.

## 8. Troubleshooting

| Problem | What to do |
| --- | --- |
| Project folder looks empty | Show hidden files, then ask for the actual store path. Do not reinitialize blindly. |
| Skill is not found | Verify the installation location and open a fresh Codex session. |
| History cannot be read | Use an authorized export; mark missing portions as partial or unknown. |
| Archive appears incomplete | Compare receipts and message boundaries; retry the same verified batch safely. |
| A search misses a known result | Search synonyms, symbols and relevant languages; broaden to Daily or inspect more results. |
| Two sessions attempt writes simultaneously | Respect the writer lock; retry when the other writer completes. Do not clear an active lock. |
| Integrity check fails | Stop modifying the store and investigate the missing or damaged file; restore from a verified backup if needed. |
| ChatGPT cannot see the local project | Use export/import today. BioDendrite Bridge remains a planned integration. |

Do not publish your project's memory, raw transcript exports, or other confidential research files.
