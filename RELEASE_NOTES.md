# Poly Rally 4x4 v0.13.3 — HUD & Visual Polish

This source pre-release improves forward visibility, particularly on steep mountain roads.

- Compact translucent MINIMAL HUD by default; driving information and minimap move to the lower corners.
- Cockpit-aware placement preserves the instrument cluster. FULL retains detailed telemetry and LAN standings; CLEAN hides regular driving panels. F10 opens diagnostics independently.
- Checkpoint, recovery, loop, replay and race-start information remain available.
- No changes to vehicle physics, track geometry, AI or runtime dependencies. Live LAN peers require v0.13.3; matching earlier replay archives remain readable.

See `README.md` and `MANUAL.md` for Linux, macOS, Windows and experimental Raspberry Pi installation. This is an experimental pre-release. If a Windows x64 portable ZIP is attached, it is unsigned and interactive Windows testing is pending. Real graphics, audio, FPS and multi-PC acceptance remain separate from automated validation. Automated validation: 183 unit tests and 16 full-gate checks passed. See `TESTING.md` for results and `THIRD_PARTY_NOTICES.md` for licensing.
