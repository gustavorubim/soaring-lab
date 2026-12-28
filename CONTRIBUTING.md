# Contributing to Soaring Lab

Thanks for helping improve this project. Keep changes reviewable: open a focused issue or pull request, describe the problem and expected result, and include evidence for the change.

## Development

Read [the packaging guide](docs/packaging.md) for Node, Python and platform-specific prerequisites. Use disposable simulator profiles and test data; never use a real glider profile.

## Before submitting a pull request

Run the applicable package and smoke checks in the packaging guide. State the tested OS. Simulator integration is a separate manual check and must not be claimed when only headless tests ran.

- Keep implementation changes separate from formatting or documentation cleanup. Avoid checking in caches, credentials, or unrelated generated artifacts.
- Describe what you tested and any limitations or skipped checks. Preserve attribution, fixture provenance and reproducibility information.
- For documentation, check relative links, images and diagrams in GitHub's rendered preview.
- Do not use this project for real-world flight operations; examples and results concern simulation or research only.
- Do not overwrite a user's simulator installation or publish licensed assets without verifying rights.
