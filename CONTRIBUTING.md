# Contributing

Bug reports and focused improvements are welcome. This is an experimental retro driving game; keep the software renderer lightweight, preserve driving feel and simple course layouts, and avoid unnecessary runtime dependencies.

1. Read [README](README.md), [Manual](MANUAL.md) and [Roadmap](ROADMAP.md). Work in a branch from the current public source.
2. Use Python 3.12 and a virtual environment. Run `python tools/release_check.py` locally; for changes to core systems run `python tools/release_check.py --full`.
3. Describe platform, Python/Pygame versions, exact release, reproduction steps and expected/actual behavior. A screenshot or a carefully anonymized F11 trace can help. Do not include personal paths, IP addresses, credentials, or unrelated desktop content.
4. Update tests and documentation when behavior changes. Separate actual playtest results from simulated SDL or headless results.
5. Submit a focused PR. Confirm that you have permission to submit all code/assets, identify third-party material and its license, and disclose meaningful GenAI assistance. Review generated code and do not submit confidential prompts, secrets or unverified copied assets. By contributing original material you agree it may be distributed under the project's MIT license; third-party material requires explicit review.

There are no automatic GitHub Actions runs; maintainers run regression checks locally. Be respectful and constructive; see [Code of conduct](CODE_OF_CONDUCT.md). Report security issues privately as described in [Security](SECURITY.md).
