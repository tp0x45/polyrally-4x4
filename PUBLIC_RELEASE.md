# Release process

Source pre-releases are published separately from stable releases and optional native binaries. This guide is for maintainers.

## Before release

- Review code, staged files, dependency notices and asset permissions, including screenshots and contributed or AI-assisted materials. See [Third-party notices](THIRD_PARTY_NOTICES.md).
- Check repository history, author/tag metadata and accessible remote content for secrets or personal data before changing visibility. The source scan is heuristic; it cannot review Git history, images or rights. Revoke exposed credentials if necessary.
- Run the automated checks and start the actual game. Review installation instructions, README links and release notes. For stable-release criteria see [Release review](RELEASE_REVIEW.md).

```bash
python tools/public_source_check.py
python tools/release_check.py --full
python polyrally.py
```

## Tag and draft release

Review the staged changes and confirm the intended repository before pushing. Use a new version/tag for a published revision; do not move existing release tags. For example, after committing a release on main:

```bash
git status
git remote -v
git diff --check
git tag -a v0.13.3 -m "HUD & Visual Polish"
git push origin main
git push origin v0.13.3
gh release create v0.13.3 --verify-tag --draft --prerelease \
  --title "Poly Rally 4x4 v0.13.3 — HUD & Visual Polish" \
  --notes-file RELEASE_NOTES.md
gh release view v0.13.3 --web
```

Use the existing tag if it has already been created. Review the draft before publishing. GitHub generates source ZIP and tar.gz archives; do not attach local user data. The optional Windows workflow is manual only and attaches its ZIP to an existing draft pre-release; it does not publish the draft. See [Distribution](DISTRIBUTION.md) and [GitHub release create](https://cli.github.com/manual/gh_release_create).

## Publish

Publish a draft as a pre-release until stable acceptance is complete. For the example above, `gh release edit v0.13.3 --draft=false --prerelease` publishes the draft. Verify the release links and source download. Review binary dependency licenses before distribution and identify any candidate that has not passed interactive platform testing. For security reporting see [Security](SECURITY.md).
