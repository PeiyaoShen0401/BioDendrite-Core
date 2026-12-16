# Contributing to BioDendrite Core

Thanks for helping improve high-fidelity research memory.

- Use isolated temporary stores and synthetic inputs. Never attach unpublished research, personal conversations, credentials, or real project paths to public issues or pull requests.
- Reproduce issues with a small source batch, expected behavior, actual output, and environment details.
- Keep source-message identities, versions, provenance, coverage declarations, and project boundaries intact. Do not equate similar wording with factual equivalence.
- Avoid unreviewed changes to a user's installed Skill or existing memory stores. Document storage protocol migrations explicitly.
- Run `python3 scripts/test_biodendrite.py` from the repository root and add regression tests for new behavior.
- Separate local engine results from host-specific transcript access and unattended automation results.

GitHub Actions is configured to run the regression suite on Linux and macOS with Python 3.9 and 3.12. This workflow is provided for future runs on GitHub; its hosted results must be checked after publishing.

Report security problems without exposing sensitive data in a public issue. If there is no private disclosure channel configured, ask the repository maintainer for one first.
