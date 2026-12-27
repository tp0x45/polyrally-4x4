# Release review and acceptance gate — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Current status

The v0.13.3 automated gate passed 183 unit tests and all 16 full checks. These are regression results, not physical play acceptance. The [Testing guide](TESTING.md) records the Linux v0.13.1 run and subsequent version-specific automated results. Source pre-releases and native binaries have separate release gates. Actual graphics, audio, FPS and multi-PC play remain acceptance tasks.

## Historical stabilization review (v0.13.0)

The stabilization release preserved the vehicle dynamics, nine stages, cockpit design, solo/LAN race rules and recovery while addressing the issues below.

## Review findings and changes

| Area | Finding | v0.13.0 action / remaining check |
|---|---|---|
| Driving | Playtesting identified lateral slip and drifting as strengths; the existing numeric tests are useful regression guards, not proof of feel. | Preserve dynamics, tyre parameters, banking, stunt geometry and AI algorithms. |
| Stage layout | The v0.12.6 static audit is reproducible: 13,092 sampled road positions, 723 checked passive props, zero unexpected corridor intrusions. | No stage edits. Remaining sampled positive terrain deviations: Park 0.005 m, Rallycross 0.094 m, Skadar 0.049 m, Extreme Trail 0.540 m; trail terrain is intentional but this number is not proof of visual correctness. |
| Visibility | Road occlusion setup used CPU time even in frames with no eligible distant scenery query. The painter remains approximate. | Defer projected quad/edge preparation until first eligible query; preserve the existing rejection predicate. Partial occlusion artifacts remain a visual acceptance item. |
| Cockpit | Static layers are cached; user previously asked for higher visual quality and readability. | Preserve Cockpit 2.0; verify all seven cabins, gauge readability and view clearance in actual SDL before RC. |
| Records | Malformed nested record entries could break timing or finish UI. | Validate best/split values, keep valid records, ignore invalid splits/entries; atomic replacement with unique temporary file. Invalid entries are omitted on the next normal save. Not a concurrent merge. |
| Ghost | A damaged trace could silently shorten the recorded timeline by dropping individual frames. | Reject the entire invalid trace; bounded decompressed read, type/range validation, no partial playback. Existing valid format unchanged. |
| LAN lobby | UDP reordering could restore a previous car selection or roster. | Monotonic selection sequence, acknowledged selection and lobby serial; show pending confirmation. Host should wait for confirmation before starting; not a ready-lock protocol. |
| LAN failure | A GUI launch could close with useful error only in the terminal. | Persistent error screen with Enter/Esc to close, for handled setup failures and live disconnects. No reconnect or migration. |
| LAN races | Two circuits support mixed humans/CPU; four free-drive venues. | Preserve race/AI/recovery rules. Repeat local tests; physical two-/four-PC acceptance remains open. |
| Build | Source ZIP, shell installers and one-file build recipe exist. | Preserve executable modes and old artwork. No binaries built or tested here; Linux/Windows packaging needs real testing. |

## Acceptance criteria before RC

- [ ] Source package: run `python3 tools/release_check.py --full`; all checks exit successfully.
- [ ] Real SDL startup on Linux Mint; start/exit/restart, sound on/off, five supported display sizes, HIGH/LOW, all three render modes, all four cameras. Check `--software-safe` on the affected GPU setup if relevant.
- [ ] Drive all nine stages. Specifically: Speedway bank entry/exit and both loops; Park simple lap; Rallycross mud and ramp; Durmitor snow and ramp; Coastal bridge/tunnel/village; Lovcen switchbacks; Skadar wet/gravel sectors; Moraca tunnels/bridge; Extreme Trail low range and ford. Test both physics profiles and assist on/off. Check U recovery and J debug.
- [ ] Inspect all seven F1 interiors in real motion and verify HUD modes H, visibility of instruments and road, particularly on Lovcen climbs. Record F12 evidence of any object apparently visible through/below road; note stage, camera, x/z from F11 and version.
- [ ] Compare matched F11 captures with v0.12.7 at 800x600 and 1280x760; same car/route/AI count/camera, at least two repeats, audio on/off separately. Compare P95, P99, 1% low and visible hitching; do not use stub CPU timing as real FPS. Target 60 FPS where hardware permits; investigate repeatable regressions and stalls rather than requiring an arbitrary rate on every machine.
- [ ] Solo Quick Race/Time Trial/Ghost: ordered gates, lap/finish, saved record, restart, P/I and replay controls. Check malformed files only using a disposable user-data backup, not the real records.
- [ ] One-PC LAN loopback: change client car rapidly, wait for acknowledgment, host start, F5/I/R/P, Tab replay focus, U recovery, disconnect and error display. Test mixed race 1+3 and 2+2 on both circuits.
- [ ] Physical two-PC then four-PC LAN: same version, stable lobby, different cars, contacts/recovery, network metrics F10/F11, replay saved by host, expected behavior on disconnect. Trusted IPv4 network only. Real RTT and input feel recorded separately.
- [ ] Native binary: build/run Linux executable and verify desktop launcher; Windows executable/installer on Windows if offered. Source package is currently the only tested distribution artifact.

## Release rules

RC1 follows after critical functional/visual bugs and reproducible severe stalls are addressed. RC2 only if changes are needed after acceptance. v1.0.0 is the first stable release, not a claim that all desired future features exist. Keep loop-course LAN CPU racing, editor, gamepad/wheel calibration, shared stunt challenges and internet networking out of the RC unless essential. Retain benchmark methodology and version-specific compatibility notes.

## Evidence and navigation

[Testing and current measurements](TESTING.md) · [LAN acceptance](MULTIPLAYER.md) · [Driver manual](MANUAL.md) · [Roadmap](ROADMAP.md) · [World integrity](WORLD_INTEGRITY.md) · [Cockpit](COCKPIT_DESIGN.md)

[Static/solo-AI audit](docs/data/world_audit_v0_13_0.json) · [CPU-only paired samples](docs/data/render_0130_stub.json)
