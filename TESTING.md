# Testing — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## v0.13.3 — HUD regression

183 unit tests and all 16 full-gate checks passed. Four HUD tests cover all five display sizes and four cameras, panel sizing, alpha caching and the live-version guard. The Lovcen smoke test also checks MINIMAL/CLEAN/FULL and omission of the redundant F1 speed overlay. Earlier matching-track v0.13.2 and v0.12.7 LAN replay files pass compatibility checks. Nine-stage static audit and all 42 solo AI finish times match v0.13.2. The HUD tests use a stub SDL API; verify actual visibility, alpha blending, instrument readability and FPS in real play.

## v0.13.2 — automated regression

The full automated gate completed successfully in the development container: **179/179 unit tests** (43.410 seconds), **16/16 full checks**, three solo and eleven LAN stub-SDL checks, nine-stage static audit and 42 solo AI finishes. All reported track metrics and solo AI finish times match the maintainer's v0.13.1 report. A separate compatibility check accepted a matching-track v0.13.1 replay archive, rejected a v0.13.1 live UDP message and accepted a v0.13.2 message. This is not a native platform or real play test. Real Pygame startup and native builds were not tested in that run. The optional Windows workflow was not run.

Changes were limited to version identifiers, replay compatibility, smoke-test version expectations and documentation. No runtime dependencies were added.

## v0.13.1 — maintainer regression confirmation (25 December 2026)

The maintainer subsequently ran `python tools/public_source_check.py` and `python tools/release_check.py --full` in the clean source directory on Linux. Reported results: **179/179 unit tests** (62.649 seconds), **16/16 full checks** (three solo and eleven LAN control-flow checks, unit suite and track audit), 42 solo AI route finishes, nine audited stages with zero unexpected corridor props, and 217 scanned text files with zero review findings. Expected negative CLI/screenshot error messages appeared during tests; the final results were OK/PASS. [Numeric results](docs/data/release_validation_0131.json) preserves the audit and AI times.

This is not evidence of interactive SDL, audio, FPS, real multi-PC networking or native builds. v0.13.2 changes version identifiers, compatible replay version acceptance and publication documentation; its own checks are recorded separately.

## v0.13.1 — additional source checks

All nine active stage objects matched v0.13.0 under a fixed hash seed and interpreter. Targeted hardening/coastal tests (10) and two LAN smoke checks passed in a fresh local clone. The earlier full run was incomplete; the subsequent Linux run above completed all checks. Python syntax, local Markdown links, SVG parsing and the manual-only workflow structure were also checked. No native builds or real SDL tests were performed in that earlier run.

## v0.13.0 — release regression

179/179 unit tests pass (five added for record/ghost validation, deferred occlusion preparation, stale UDP lobby/selection packets and the error screen). Three solo and eleven LAN integration checks pass; the live smoke paths use real loopback UDP with fake SDL. Repeated static/solo AI audit is identical to v0.12.6: 13,092 sampled road positions, 723 passive props, zero unexpected intruders and 42/42 solo route-following AI finishes. No claim of physical play acceptance. Previous full-physics LAN AI results retained; not rerun in this release since the physical/race modules are byte-identical. [Audit](docs/data/world_audit_v0_13_0.json).

### Paired static-start CPU samples

800×600, three solo AI, 80 frames per run, one run per cell, old then new, no simultaneous test jobs. Fake SDL; no actual raster/present/audio costs and no moving opponents. Changes are mixed; repeat locally with F11.

| Scene | Detail | Median 0.12.7 / 0.13.0 (ms) | Median change | P95 0.12.7 / 0.13.0 (ms) |
|---|---|---:|---:|---:|
| Speedway | LOW | 5.20 / 4.20 | -19.3% | 6.33 / 7.33 |
| Speedway | HIGH | 9.06 / 7.85 | -13.4% | 14.13 / 8.69 |
| Durmitor | LOW | 3.98 / 3.85 | -3.4% | 7.70 / 5.46 |
| Durmitor | HIGH | 6.05 / 5.74 | -5.1% | 8.36 / 8.20 |
| Coastal GP | LOW | 3.20 / 3.31 | +3.5% | 3.81 / 5.84 |
| Coastal GP | HIGH | 4.36 / 4.43 | +1.5% | 5.39 / 5.43 |

[Raw results](docs/data/render_0130_stub.json). Use `python3 tools/release_check.py --full` to rerun unit, integration and static/solo AI checks. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

## v0.12.7 — LAN completion evidence

174 unit tests pass (8 new tests: Coastal mixed race/replay, client recovery ACK and phase restrictions, checkpoint rollback and penalty, invalid-state recovery, CPU stall detection, RTT/gap telemetry, setup bounds and straight-line passing/occupied-lane rejection). Three single-player and eleven LAN control-flow runs pass using fake SDL; live tests use real loopback UDP. The initial garage LAN setup is exercised by `menu-host`; both Coastal race Host and Client are tested. No real SDL pixel, audio or physical multi-PC testing. No new runtime dependency.

Headless CPU full-physics race demo (no recovery, network or renderer) results:

| Circuit | Profile / difficulty | Finished | Last finish (s) | Median (ms) | P95 (ms) |
|---|---|---:|---:|---:|---:|
| Rallycross | Arcade Normal | 4/4 | 86.20 | 0.7942 | 1.0833 |
| Rallycross | Balanced Normal | 4/4 | 87.65 | 0.8005 | 1.1792 |
| Rallycross | Arcade Easy | 4/4 | 101.90 | 0.8277 | 1.1870 |
| Rallycross | Arcade Hard | 4/4 | 78.72 | 0.8426 | 1.1841 |
| Coastal GP | Arcade Normal | 4/4 | 150.28 | 0.6808 | 0.9207 |
| Coastal GP | Balanced Normal | 4/4 | 151.55 | 0.6857 | 0.9617 |
| Coastal GP | Arcade Easy | 4/4 | 180.50 | 0.6642 | 0.9531 |
| Coastal GP | Arcade Hard | 4/4 | 135.57 | 0.5429 | 0.8324 |

Golf II three laps: Rallycross 15,099 ticks (251.65 s), Coastal GP 26,855 ticks (447.58 s); both finish all ordered gates. The earlier independent Golf result remains in this document and in its original JSON. All eight four-car races finish (32 vehicle finishes), plus two individual three-lap finishes. Recorded timing runs overlapped other work, so do not compare them as a strict benchmark or FPS estimate. The new passing policy is specifically tested with a synthetic slower car and occupied lane; the ordinary race trajectory/times happen to match the prior baseline for Rallycross. This does not prove passing under real human interference. Raw reports: [Rallycross](docs/data/lan_race_0127_polygon.json), [Coastal](docs/data/lan_race_0127_coast.json).

Reproduce: `python3 tools/demo_lan_race.py --stage polygon` and `python3 tools/demo_lan_race.py --stage adriatic_gp`; `python3 -m unittest discover -s tests`; `python3 tools/smoke_lan.py menu-host`, `coast-race-host`, `coast-race-client` (run each mode separately). Local F10/F11 network metrics are receipt-time and sequence estimates, not true loss or input latency. Follow the updated [LAN acceptance protocol](MULTIPLAYER.md) on one PC, then separate PCs.

## v0.12.6 — world and track experience

166 unit tests pass (five new tests for coastal geometry, dry shoulders, tunnel/bridge contact, landmark safety, solo rivals and UDP Free Drive; historical coastal/bridge expectations updated). Three single-player and eight LAN control-flow checks pass with stub SDL, including new coastal host, client and replay. All 42 constrained solo AI finishes pass across seven supported venues and both profiles. These are not full-physics LAN CPU tests; LAN Quick Race remains polygon-only. Audit checks 723 passive props, with zero unexpected corridor intrusions; new coast has 1,932 road samples with zero sampled physical terrain intrusion, 322 safe anchor candidates and 22 ordered gates. Existing small terrain discrepancies on other tracks remain. Geometry comparison confirms eight retained road/route/stunt/camera datasets match v0.12.5. [World audit](docs/data/world_audit_v0_12_6.json) · [Comparison against v0.12.5](docs/data/experience_comparison_0126.json).

A single paired CPU-only static start test (800×600 LOW, three solo rivals, 80 sampled frames per version) compared the old coastal rally against the new GP: v0.12.5 median/P95 3.285/4.444 ms, v0.12.6 3.466/4.219 ms. Different scenes, not a matched-geometry performance regression or an SDL FPS test. See [raw sample](docs/data/world_benchmark_0126.json). Actual FPS, visibility, bridge/tunnel feel, cockpit and real LAN are unverified. Local acceptance: run three coastal laps, test F1/F2/F3/F4 near water, bridge and tunnel and check gravel village navigation, then repeat LAN Free Drive. F10/F11 compare frame statistics with earlier builds. Run `python3 -m unittest discover -s tests` and `python3 tools/track_audit.py --simulate`.

## v0.12.5 — banking and Park III

161 unit tests passed (five new banking and Park tests; historical assertions updated for revised venue geometry). The normal single-player control-flow smoke uncovered a missing static Park map for Stunt Lap; fixed and rerun successfully. Mountain and trail smoke tests, LAN Free Drive host and Rallycross race client smoke checks passed. SDL was simulated; actual pixels, FPS, sound, handling feel and physical LAN are not verified.

[Static audit](docs/data/world_audit_v0_12_5.json) shows Speedway 2302.4 m, zero sampled terrain intrusion, Park 2114.0 m and maximum sampled intrusion 0.005 m, no unexpected passive scenery obstacles in either stage. Compared serialized roads/routes/ramps/loops/scenery/solids/box solids/TV cameras against v0.12.4; all seven unrevised stages matched. Speedway maintains the original centerline and stunt approaches; Park is a single closed road with no centerline intersections. The signed-force test compares outward slip with banking enabled/disabled at the same initial state. Existing constrained solo AI tests cover all four Speedway jumps and both loops in each profile; full-physics LAN AI races remain restricted to Rallycross.

### CPU-only Speedway static start benchmark

800×600, three opponents, 80 sampled frames, one run per cell, same stub API. Not representative of actual SDL FPS or driving through the new banks.

| Detail | v0.12.4 median / P95 (ms) | v0.12.5 median / P95 (ms) |
|---|---:|---:|
| LOW | 3.57 / 5.07 | 4.50 / 5.81 |
| HIGH | 5.09 / 7.10 | 5.54 / 7.02 |

The expanded corridor and shared painter have a cost; median increased in both samples. No FPS improvement claim. [Raw timing data](docs/data/banking_benchmark_0125.json). Local acceptance: drive both banking sectors with different vehicles and profiles; verify ground contact, steering and approach/exit transitions in F1/F2/F3/F4, HIGH/LOW; test both loops and all ramps; confirm Park navigation and Stunt Lap/minimap; compare F11 captures, including on LAN Free Drive. Test with `python3 -m unittest discover -s tests` and `python3 tools/track_audit.py`.

## v0.12.4 — visual refinement and external evidence

All prior test cases retained. Added four tests covering cache reuse for each car/display size, visibility envelope, convex projected road occlusion, and rejected invalid/near quads. Three single-player and five LAN SDL-stub control-flow checks passed. No actual SDL rendering or physical LAN tested.

### Independent v0.12.3 three-lap test

[Exact supplied JSON](docs/data/lan_race_0123_user_golf.json): Golf, 3 laps, 15,099 ticks, 1 finish, 0 contacts, result `[0,3,9,15099]`, median 0.2311 ms, P95 0.3077 ms. At 60 Hz this is 251.65 s total (83.88 s/lap), identical to the developer run for this specific scenario. Median/P95 use 1.39%/1.85% of a 16.67 ms tick budget. One CPU car only; not a network/FPS measure; no other independent scenarios were recorded.

### Static chase rendering benchmark (SDL stub)

[Captured measurements](docs/data/render_0124_stub.json), 800×600, three AI, 80 frames per run. One run per condition, no actual pixel draws/audio, not a cockpit-specific benchmark. Twelve of sixteen planned runs completed before timeout (Morača not completed).

| Stage | Detail | Old median ms | New median ms | Old P95 ms | New P95 ms |
|---|---|---:|---:|---:|---:|
| Speedway | HIGH | 5.22 | 6.06 | 6.37 | 9.00 |
| Speedway | LOW | 3.65 | 4.33 | 4.80 | 5.84 |
| Durmitor | HIGH | 7.73 | 7.91 | 11.04 | 11.81 |
| Durmitor | LOW | 4.95 | 4.37 | 8.48 | 9.32 |
| Lovcen | HIGH | 5.83 | 6.12 | 10.49 | 11.91 |
| Lovcen | LOW | 4.46 | 3.98 | 7.31 | 7.06 |

Mixed results: Speedway median and P95 regress in this sample; do not claim FPS improvement. F1 actual performance and the reported occlusion defect need local F10/F11/F12 verification.

## v0.12.3 validation — LAN Quick Race

152/152 unit tests passed (146 previous + six new Quick Race tests). New tests exercise real UDP loopback with 1+3, 2+2, 3+1 and 4+0 slot configurations, frozen countdown, human and CPU movement, synchronized result rows, pause/restart and archive metadata, ordered directional gates, lap transitions, fixed finish ticks, rank order and invalid settings/results. Actual SDL and physical LAN remain unverified. Five LAN SDL-stub checks (Free Drive host/client, archive replay, race host/client) and three existing single-player stubs passed. All tests operate on the unchanged Rallycross main route; no claims about AI driving on Speedway or other tracks.

### Full-physics CPU validation

`python3 tools/demo_lan_race.py --json docs/data/lan_race_0123.json` runs deterministic headless driving; the four-vehicle tests use Duster, Niva, Yugo and Golf. In these scenarios all vehicles are CPU-commanded to verify movement, contacts and gate completion without manual control. One three-lap Golf test exercises repeated finish crossing. The CPU and human paths share the same `VehicleSession`, so these are full-dynamics tests, not the legacy path-constrained single-player rival model. Exact results: [JSON data](docs/data/lan_race_0123.json).

| Physics | Difficulty | Laps | Finishes | Finish times (s) | Contact events | Median tick (ms) | P95 tick (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| ARCADE | NORMAL | 1 | 4/4 | 84.75–86.20 | 103 | 0.5981 | 0.8860 |
| BALANCED | NORMAL | 1 | 4/4 | 86.08–87.65 | 249 | 0.5635 | 0.9215 |
| ARCADE | EASY | 1 | 4/4 | 100.07–101.90 | 39 | 0.5734 | 0.9328 |
| ARCADE | HARD | 1 | 4/4 | 77.37–78.72 | 178 | 0.5880 | 1.1086 |
| ARCADE | NORMAL | 3 | 1/1 | 251.65–251.65 | 0 | 0.1334 | 0.2249 |

Timing includes CPU commands, shared vehicle physics, contact resolution and race progress. Collected in the development environment while regression tests also ran; indicative only, not a controlled comparison with the independent v0.12.0 measurements. No graphics, audio, socket transport, packet serialization, real input latency or FPS measured here. Contact events are not unique crashes. These scenarios do not cover arbitrary interference or a stopped human blocking an AI lane. The earlier external measurement and explanations remain unchanged below.

```bash
python3 -m unittest discover -s tests -v
python3 tools/demo_lan_race.py
python3 tools/smoke_lan.py race-host
python3 tools/smoke_lan.py race-client
```

See [practical LAN acceptance](MULTIPLAYER.md) for one-PC practice and real multi-PC checks.

## v0.12.2 validation — host controls

146/146 unit tests passed (139 baseline, seven new session-control tests). The real IPv4 UDP loopback tests cover four participants paused for 660 simulated 60 Hz ticks (11 s of injected monotonic time, greater than the 8 s timeout), identical frozen poses/history, continued snapshots and resume; host-local replay isolation, 900-frame limit, focus cycling, return to previous phase, restart at tick zero with identical slots/configurations/tokens, stale snapshot and stale-epoch input rejection, disconnect detection during pause and v0.12.1 archive compatibility. The clock is advanced programmatically; this is not an 11 s real network endurance measurement. Host/client/offline renderer control-flow stubs passed, including pause, replay/focus, restart and save-before-restart; normal, trail and mountain single-player stubs also passed. The previous external user benchmark remains unchanged below. No new actual FPS or network-latency measurement is claimed.

![Session control behavior and network separation](docs/images/diagrams/lan_session_control_0122.svg)

Run:

```bash
python3 -m unittest discover -s tests -v
python3 tools/smoke_lan.py host
python3 tools/smoke_lan.py client
python3 tools/smoke_lan.py replay
```

Real display/audio, latency, long-run LAN operation and actual keyboard interaction are still unverified here. Follow [the one-PC and physical LAN acceptance guide](MULTIPLAYER.md).

## Host IP display patch (v0.12.1)

Verify that the host prints its actual bound port and candidate IPv4 addresses, displays join endpoints in the lobby, and labels loopback-only addresses. Multiple adapters may require manual selection of the address on the client LAN. The local interface enumeration is best-effort and does not establish actual reachability. See [Practical LAN acceptance test](MULTIPLAYER.md). Patch validation: 139 unit tests passed (nine LAN tests); host, client and replay SDL-stub integration passed. Host smoke asserts the displayed loopback endpoint and actual bound port is checked by a unit test. Physical multi-interface LAN reachability and real lobby rendering remain unverified.

## v0.12.1 validation and external v0.12.0 measurements

### Independent measurement (15 December 2026)

An independent run of `python3 tools/demo_multivehicle.py` was recorded; hardware was not specified. Exact values are preserved in [independent benchmark](docs/data/multi_vehicle_0120_user.json), with the earlier [development data](docs/data/multi_vehicle_0120.json) retained unchanged.

| Vehicles | Ticks | Development median (ms) | Development P95 (ms) | Independent median (ms) | Independent P95 (ms) | Independent contact events | Independent final speeds (km/h) |
|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 600 | 0.0568 | 0.1245 | 0.0926 | 0.1054 | 0 | 71.06 |
| 2 | 600 | 0.1163 | 0.1956 | 0.1943 | 0.2043 | 0 | 71.06, 7.74 |
| 3 | 600 | 0.2689 | 0.4062 | 0.3839 | 0.4206 | 309 | 106.28, 7.74, 99.03 |
| 4 | 600 | 0.3590 | 0.5789 | 0.5322 | 0.6525 | 541 | 106.28, 10.24, 99.03, 10.24 |

![Actual headless timings](docs/images/diagrams/lan_timing_0121.svg)

- `median_ms`: median time of one headless fixed simulation step, including contact resolution and snapshot construction; `p95_ms`: nearest-rank 95th percentile of the 600 samples. Lower is better.
- `contact_events`: sum of contact events reported per step; repeated contact across ticks and sometimes multiple contact iterations counts repeatedly, not unique crashes. No contacts in the one- and two-vehicle scenarios; 309/541 in the three/four cases. This is not a controlled scaling benchmark because traffic scenarios differ.
- `final_speeds_kmh`: terminal speeds of slot order Duster, Niva, Golf, Yugo (as included). The scripted input accelerates for the first 80% of ticks and then brakes, with no steering. Differences reflect the vehicle/traffic scenario, not a ranking of vehicle quality.
- Four vehicles: median 0.5322 ms, about 3.19% of the 16.67 ms budget of a 60 Hz tick; P95 0.6525 ms, about 3.92%. This is encouraging headroom for host logic, **not FPS or network performance**. No SDL drawing, audio, sockets, recovery or race rules in the v0.12.0 benchmark.

### v0.12.1 acceptance results

- 137/137 automated tests passed (130 previous, 7 new LAN tests).
- Real IPv4 loopback UDP with two and four human slots; lobby reselection, host-only settings, authoritative pushing reaching the client, token/sequence rejection, malformed packets, stale input/timeout, saved archive and offline playback.
- Three existing single-player SDL-stub smoke tests (normal, trail, Lovcen) and three new LAN SDL-stub modes (host, client, replay) passed. No physical network or display/audio hardware verification.
- Four SVG/PNG pairs and independent benchmark data added. All nine world layouts, vehicle equations and ordinary single-player record keys preserved.

### v0.12.1 acceptance procedure

Run `python -m unittest discover -s tests -v`, `python tools/smoke_control_flow.py` (also `--trail`, `--mountain`) and `python tools/smoke_lan.py host`, `client`, `replay` in separate processes. New tests use real localhost UDP sockets with a synthetic tick clock: 2 and 4 participants, host selection/boost policy, car selections, sequenced packets, token rejection, malformed packet, timeout, replay archive and offline playback. Stub SDL smoke tests are not real hardware acceptance. Use `F10` and `F11` on each physical PC during a 2-player drive; compare 800×600 HIGH/LOW to 1280×760, distinct vehicles, steady drive, pushing, loop attempts, abrupt steering, host P replay capture, host/client exit. Note local and remote responsiveness and whether visual corrections occur. Then test four PCs, wired vs Wi-Fi as available. No actual LAN throughput, latency, packet loss, real FPS or rendered screenshot measurements have been made here. Replay file saves can cause brief host stalls. No claim of four-PC validation until that test.

## Historical release validation (v0.12.0)

- 130/130 automated tests; three non-SDL control-flow smoke tests (normal, trail, Lovcen).
- Direct comparison of the original v0.11.9 inline block from its trusted release ZIP with the extracted step: 27 scenarios, 8,580 ticks. Every state field and emitted event matched exactly on this machine; all seven cars in both profiles, multiple rally/trail starts, four ramp approaches and two completed loops. Not an end-to-end replay comparison or hardware/controller validation.
- Historical comparison: the original tool and matching v0.12.0 source are preserved in the private development archive; it is not a current regression command. [Results](docs/data/dynamics_comparison_0120.json).
- Headless 1–4 slot simulation, 600 ticks each: median 0.0568 / 0.1163 / 0.2689 / 0.3590 ms; P95 0.1245 / 0.1956 / 0.4062 / 0.5789 ms. Different traffic scenarios, not a controlled scaling benchmark. No rendering, audio, sockets, recovery or race rules included. Contact event count includes repeated contacts, not unique crashes. [Results](docs/data/multi_vehicle_0120.json). Run `python tools/demo_multivehicle.py`.
- Same nine stage definitions, legacy AI and record namespaces, renderer and audio. Real SDL and network acceptance are pending; there is no playable multiplayer in this release.


## Historical automated validation (v0.10.8)

`python -m unittest discover -s tests -v` — 72 passing tests. Existing 0.9.4/0.9.6 regression tests retained; intentional content/mesh limits updated for eight locations and smaller models. Additional tests verify RPM-based shifting across all seven cars in stock/tuned, shared ramp seams and height, continuous repeat loop and separate right exit, bridge elevation and bounded deterministic spray. Earlier tests verify directional gates and order, surface agreement on road centerline, terrain-conforming mud polygons, white Duster, mesh edge reduction, corrected tread winding and braking distances. All Python files compile. Offline actual mesh projection and circuit map generated from runtime data. Pygame unavailable here; no actual SDL runtime, sound, interactive gameplay or FPS measurement. No native build provided.

## Local acceptance checklist

1. Garage: inspect white Duster, Panda, Niva, Defender, Yugo, Golf and Samurai; compare V Solid / Retro Wire / Debug Mesh. Confirm silhouette and lights from front and rear.
2. Default Stunt Speedway, Arcade, Rally Tuned, 800x600 HIGH. Follow road arrows and gates, approach ramp straight, then enter the marked left lane at 65+ km/h. Check HUD CP progression, JUMP/LOOP, mud/gravel warning, bridge and finish. Use I/P for replays and F3/F4. No boost for ranked lap.
3. Intentionally cross gate backwards / outside width, skip loop, take a shortcut or use B/E mid-run; confirm no ranked record. Verify later gates still register and a sufficiently complete lap finishes unranked; verify a direct shortcut does not finish.
4. M selects the original Stunt Park. Test free drive, N timed routes and both mud areas; check boundary matches grip. Test other locations.
5. Compare Arcade vs Balanced braking at speed; confirm reverse still works and handbrake feels responsive. Check E while moving. Engine tone should sound as before; verify the quieter shift click, occasional chirp and distinct landing sound.
6. Compare 800x600 and 1280x760 HIGH/LOW, V modes, F9 unlimited and F10 timing. Note minimum FPS at loop, tunnel, bridge and replay. Restore 60 cap after measurement. No FPS claim until this test.
7. Verify joystick, menu exit, resolution changes and local build if needed.

8. Golf II automatic, Stock and Rally Tuned: accelerate on a long straight (including E while driving); watch all five gears and RPM transitions, then brake and accelerate. Repeat on gravel.
9. Test ramp in cockpit/chase/TV, marked left entry, right exit, left-held repeat, and wrong-lane collision, slow loop rejection, tunnel interior and bridge approaches. Inspect snow, mud and gravel spray in HIGH and verify LOW omits it. Check for painter-layer artifacts.

10. New Morača stage: verify both tunnels, river visibility, bridge crossing and all 22 directional gates; verify finish without stunt requirement. Check coast scenery and snow/wet asphalt transitions in Durmitor. Compare 800 and 1280 pixel resolutions and F9/F10 timings.
11. New unit tests exercise branch continuity, lane separation, distant loop LOD, canyon length/checkpoint crossing/bridge height, and scenic surface mapping. These do not replace local visual/audio/FPS acceptance.

## 0.10.0 validation

`python -m unittest discover -s tests -v` — 34 tests pass, including speed-hold convergence, smart throttle bypass, stock/tuned chirps, all-road scenery clearance, directional gates, three AI rivals completing every supported main route, five-lap circuit, and multi-car replay/ghost persistence.

`python tools/smoke_control_flow.py` — passes with stub Pygame API; exercises menu, Quick Race, Shift/Ctrl, cameras, replay entry/exit, stage/route changes, restart, Time Trial and Ghost. The stub does not draw pixels, generate audio or measure FPS. Pygame installation was unavailable in the build environment.

Local test priorities: select Quick Race, Duster, 800×600 HIGH, 3 opponents and 1 lap; compare Time Trial. Try Shift+Up around 80–90 km/h, cancel with brake/boost, disable ASSIST and compare cornering. Use Ctrl+Up in Arcade, verify boost and recharge. Test Stock Yugo/Golf shift sound. Check Durmitor scenery. Complete a clean Time Trial then restart in Ghost using identical setup. Run 3 laps with jump and loop on each; verify result, AI rank, minimap and multi-car replay. Compare F10/F9 performance at 800 and 1280 with 1 and 3 opponents. AI lane/pace/contacts and actual SDL remain preliminary.

## 0.10.1 regression and local acceptance

41 automated tests pass. New tests cover wrong-lane swept entry rejection versus correct entry/airborne/outside cases, skipped-gate recognition, sufficient signed route progress across every supported main stage including subsequent laps, shortcut rejection, both bridge tops matching cached road edges, rival runoff/frozen timestamps and height-gated player contact. Updated stub smoke test allows the countdown to elapse and asserts live AI stepping. These tests are numerical/control-flow only; no real Pygame/SDL display, audio, FPS or full manual drive was possible here.

Local priorities: (1) approach the Speedway loop from the right and left; test repeat and exit; (2) inspect both bridges from cockpit/chase/TV in Solid and Retro Wire, rail contact; (3) intentionally miss one gate and complete the route, verify UNRANKED finish/time freeze; (4) drive clean and check valid finish, 3/5 laps and record/ghost; (5) wait at GO and confirm timer and AI start; (6) observe AI runoff and table; (7) bump a rival on a straight, test passing and replay; (8) compare FPS with 0.10.0 at the same settings.

## 0.10.2 regression and acceptance

46 tests pass (five new tests: themes/layout, dial clamp, impact thresholds and lifetime, deterministic bounded replay events, haze range). Python compile and non-SDL integration smoke test pass. Optional Pillow tool generates the actual cockpit overlay on a mock background, not a Pygame screenshot. Local priorities: inspect F1 at 800x600 and 1280x760 on all vehicles; verify both needles, speed/gear, steering wheel and wipers; compare soft/strong contact and landing in F1/F2/F3 and replay; verify LOW/wire omit particles; compare Durmitor/Morača haze and FPS to 0.10.1. Check old 0101 ghosts and records remain accessible. Real SDL, sound and measured FPS are not verified in the development container.

## 0.10.3 regression and acceptance

50 automated tests pass (four new tests: all vehicle gear patterns, neutral-gate interpolation and replay sampling, empty/mismatched telemetry, bounds for every transition). Python compile and non-SDL integration smoke pass. Optional Pillow previews include all seven interiors and Duster gear positions. Local check: F1 shift through 1–6 in Duster and 1–5 in other cars, automatic/manual, N/R, low-range lever, F1 replay slow/pause/reverse, 800x600 and 1280x760. Verify speed/RPM and road visibility, compare FPS and confirm existing records. Real SDL display, sound and measured FPS remain unverified.

## 0.10.4 render-mode regression

53 automated tests pass, including three new renderer tests (box in all modes, near-plane clipped Retro Wire box, static triangles/quads in all modes). The Pygame API stub integration cycles F8/V through all six detail/render combinations and asserts box rendering in all three modes. It does not validate actual pixels, SDL, audio or FPS. Local check: start with LOW + RETRO WIRE, drive near houses, then toggle V and F8 in both orders; repeat in replay and near ramps/loops/bridges.

## 0.10.5 documentation acceptance

Run the existing unit suite and stub integration unchanged. Compare the source against v0.10.4: only the three visible/header version strings in `polyrally.py` may differ. Verify every relative Markdown link, SVG parse and image preview; retain the five original preview files at their original paths. Actual Pygame/SDL display, audio and performance are still local acceptance items, not inferred from the documentation diagrams. No real screenshots are included yet; use the [capture checklist](docs/images/screenshots/README.md). Future mountain and trail concepts are not testable gameplay in this release.

Documentation release verification: 53/53 unit tests passed, compileall and non-SDL integration smoke passed, 69 relative Markdown link targets resolved (archived historical handoff excluded), all 10 new SVGs parsed and rendered successfully, and the packaged Python/shell/requirements files and existing PNGs match v0.10.4 byte-for-byte except for the three version string substitutions in `polyrally.py`.

## 0.10.6 mountain acceptance

58/58 unit tests passed; new tests compare geometry to the archived baseline, check road contact and TV camera ground clearance, flat tunnel approaches, river/bridge alignment, rail clearance and Balanced AI completion. Existing Arcade AI and ordered-gate/progress tests pass across all stages. Three stock opponents finish both revised courses in both physics profiles; this is a path-following numerical simulation, not interactive driving. Non-SDL control-flow smoke passed. Local checklist: drive both revised tracks in F1/F2 and TV replay, compare assist ON/OFF, brake before snow hairpins, inspect both portals and bridge, test LOW/Retro Wire, verify race finish and compare FPS. Capture true screenshots if possible. No new dependencies; matplotlib is optional for regenerating the documentation chart only.


## 0.10.7 acceptance

66/66 automated tests pass, including geometry, gates, ford depth, crossfall contact, traction/gear behavior, water-plane clipping, spray, intentional obstacles and ideal centerline Balanced drivetrain traversals for Niva/Panda/Defender/Samurai. `python tools/smoke_control_flow.py` passes the legacy control flow and `python tools/smoke_control_flow.py --trail` spawns inside the ford to exercise native water, no AI, two gears, clipping, cameras/replay and V/F8 changes with the Pygame API stub. Actual SDL pixels, audio, human steering, completion time, and FPS remain unverified. Local checklist: try Niva first, drive from start through all gates, compare low range ON/OFF on the climb, check manual first/second, test reverse recovery, R restart, crossfall, rocks and finish, view ford from F1–F4 and replay, toggle V/F8. Check legacy rally stages after leaving the trail.

## 0.10.8 CPU-only comparison

`python tools/benchmark_render.py /path/to/extracted-v0.10.7` executes each release against its own stub, at 800×600, static initial chase-camera scenes, 80 measured frames after warm-up. No SDL pixel rasterization, active AI motion, real audio, cap sleep or GPU present. These are median processing times, not FPS or a full-system benchmark.

| Scene | Detail | 0.10.7 ms | 0.10.8 ms |
|---|---|---:|---:|
| Speedway solo | HIGH | 5.99 | 4.33 |
| Speedway +3 AI | HIGH | 9.32 | 5.05 |
| Durmitor solo | HIGH | 6.82 | 5.77 |
| Durmitor +3 AI | HIGH | 10.57 | 6.61 |
| Speedway +3 AI | LOW | 5.68 | 3.88 |
| Durmitor +3 AI | LOW | 6.68 | 3.84 |

Six added tests exercise interpolation, angle wrap, discontinuities, rival identity, frustum, LOD hysteresis and mesh, fractional/reverse replay and rolling monitor. Standard and ford smoke tests exercise F10 and all graphics modes. Local visual acceptance is essential: verify opponent LOD transitions, scenery at screen edges, bridges, steep bends, replay cuts, and water.

## 0.10.9 Performance II comparison

Same static 800×600 stub benchmark as 0.10.8, 80 frames each. This run excludes real SDL drawing, mixer, cap waits and active AI. Both medians and P95 are process timings, not FPS. Results vary with machine load.

| Scene | Detail | 0.10.8 median / P95 ms | 0.10.9 median / P95 ms |
|---|---|---:|---:|
| Speedway solo | HIGH | 4.23 / 4.82 | 4.13 / 4.54 |
| Speedway +3 AI | HIGH | 5.20 / 5.72 | 5.04 / 5.98 |
| Durmitor solo | HIGH | 5.44 / 6.14 | 4.75 / 6.46 |
| Durmitor +3 AI | HIGH | 6.53 / 7.20 | 6.08 / 7.03 |
| Speedway +3 AI | LOW | 3.60 / 4.24 | 3.86 / 4.78 |
| Durmitor +3 AI | LOW | 3.86 / 4.32 | 3.44 / 3.77 |

The strongest additional median improvement was on Durmitor; not all timing metrics improve. `python tools/benchmark_audio.py /path/to/extracted-v0.10.8` compares isolated engine synthesis with identical synthetic oscillator/noise inputs, 400 chunks. Median 0.425 → 0.349 ms; P95 0.629 → 0.427 ms; all 352,800 PCM samples identical in this test. Actual mixer playback and timing remain unverified. New tests cover deck seams and banks, ford elevation, projection reuse, fog error/cache bounds, clipping and PCM phase/range. Total: 77 tests. Standard and ford integration pass using the Pygame stub.

Local acceptance: compare F10 at the same camera, resolution and opponents; note whether audio queue restarts rise, whether S mute helps, and whether flicker is local to road/terrain or the full screen. No claim of universal FPS or complete flicker elimination.

## v0.11.1 — Racing Intelligence & Spatial Audio

82 unit tests expected (77 previous + five new): pan/distance/Doppler, RPM bands, bounded stereo cache and pause, replay telemetry, difficulty ordering on Speedway and contact reaction. Actual SDL sound, latency, FPS, AI balance and passing remain local checks.

## v0.11.2 — Cinematic Replay & Racing Atmosphere

New tests cover shot hold, rewind/pause, battle/stunt framing, camera clearance, screenshot path/error and F12 in stub smoke. Real SDL graphics, audio and screenshot PNG output must be confirmed locally.

### v0.11.2 CPU-only regression spot check

One 80-frame static HIGH/800×600/3-rival run per configuration, using the existing Pygame stub. Audio, real SDL drawing, active opponent decisions and display are excluded. These readings were noisy (especially Speedway); they are not evidence of an FPS improvement or a confirmed regression.

| Stage | 0.10.9 median / P95 ms | 0.11.1 median / P95 ms | 0.11.2 median / P95 ms |
|---|---:|---:|---:|
| Speedway | 11.86 / 25.60 | 10.87 / 15.73 | 7.51 / 13.79 |
| Durmitor | 7.95 / 13.87 | 7.90 / 15.00 | 8.36 / 14.12 |

Player mono synthesis regression (before stereo duplication): 352,800 samples identical against 0.10.9, max delta 0. Real stereo mixing remains untested. Run local F10 comparisons with audio ON/OFF and F2/F3 on the same replay.

## v0.11.3 — Visual polish regression

90 unit/numerical tests (87 existing + 3 visual design tests). Tests cover the panel layout at all five resolutions, all nine route thumbnails, new sign orientation/clearance and absence of collision primitives. Compare SHA-256 of serialized road data, routes and collision solids from both releases: identical (`5a7102b33b7795f173a8a551c3376a0c99068b223f3e7730267524f2a69307d0`). Control-flow and isolated ford smoke tests exercise the Python paths using a stub, not real SDL.

CPU-only static start-scene spot check, 800×600 HIGH, three rivals, 80 observed frames per case (sequential run, same benchmark script):

| Stage | 0.11.2 median / P95 (ms) | 0.11.3 median / P95 (ms) |
|---|---:|---:|
| Durmitor | 8.12 / 11.62 | 8.62 / 11.86 |
| Speedway | 7.14 / 10.29 | 7.98 / 11.50 |

This run shows slower times even on Speedway, whose driving scenery is unchanged; noise and scheduling limit conclusions. It does not measure real SDL, audio, or active driving and is not a performance guarantee. Local A/B with F10, including the approach to signs, remains required. Sign face count is bounded to three polygons per visible board; menu artwork and route thumbnails are cached and are not rendered during driving.

Visual acceptance: all five menu sizes, route thumbnail labels, rotating garage in all render modes, Durmitor and Morača approach-side arrows, screenshot capture, replay and FPS/P95. No real screenshots were generated here; optional `python tools/preview_menu.py` creates the offline menu artwork preview with Pillow.

## v0.11.4 — HUD & Stability

94 automated tests pass. Four new tests cover conservative frustum rejection (including crossing triangles), upward road-plane orientation, tail metrics and bounded CSV serialization. Standard and ford stub smoke tests pass; standard smoke exercises H and F11. The source physics/world/rivals modules remain unchanged. Real SDL and mixer not available in this build environment.

### Local baseline supplied by player (v0.11.3, 1280×760)

| Capture | Detail / sound | FPS | Mean ms | P95 ms | 1% low FPS | Work ms | Ground ms | Cars ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [Visible player only](docs/images/screenshots/speedway_solo_visible_high.webp) | HIGH / ON | 61 | 16.4 | 16.8 | 28 | 12.0 | 3.9 | 1.6 |
| [Four cars at start](docs/images/screenshots/speedway_four_cars_37fps.png) | HIGH / ON | 37 | — | — | — | — | — | — |
| [Four cars](docs/images/screenshots/speedway_high_sound_on.png) | HIGH / ON | 62 | 16.1 | 16.8 | 58 | 12.6 | 3.3 | 2.7 |
| [Jump approach](docs/images/screenshots/speedway_high_sound_off.webp) | HIGH / OFF | 61 | 17.9 | 25.4 | 27 | 15.3 | 5.4 | 2.7 |
| [After jump](docs/images/screenshots/speedway_low_sound_off.webp) | LOW / OFF | 62 | 16.1 | 16.8 | 58 | 10.8 | 2.9 | 3.3 |

![HIGH detail, sound enabled](docs/images/screenshots/speedway_high_sound_on.png)

![HIGH detail, sound disabled](docs/images/screenshots/speedway_high_sound_off.webp)

Different positions and speeds, not controlled A/B trials. First capture still has three AI opponents, outside the view. Instant FPS is not equivalent to rolling frame-time statistics. These observations do not establish a causal audio or car rendering bottleneck.

### CPU-only static start benchmark (80 frames, HIGH, 800×600, 3 AI)

| Stage | v0.11.3 median / P95 ms | v0.11.4 median / P95 ms |
|---|---:|---:|
| Speedway | 5.105 / 5.958 | 4.730 / 5.294 |
| Durmitor | 5.953 / 6.497 | 5.082 / 5.702 |

Single paired run after the final cache optimization, simulated Pygame only; an earlier intermediate implementation was slower on Speedway. No actual rasterization, audio, live opponents or monitor FPS measured. Verify real performance with F11 traces from comparable runs. Test H modes at 800×600 and 1280×760, F1–F4 mountain crests, bridge and loop, and sound ON/OFF. Exclude F12 captures from normal timing analysis. Check shift response with the larger audio queue.

## v0.11.5 — World Integrity & Recovery

- 102 automated tests: 94 inherited and eight new tests of building AABB response, scenery clearance, safe anchor/traffic selection, invalid-state and hazard rejection, shoulder seams and distance bounds, conservative terrain occlusion, and rotated ramps/loops. Run `python -m unittest discover -s tests -q`.
- Standard stub control flow, isolated ford and dedicated Lovćen world smoke (`python tools/smoke_control_flow.py --mountain`). The latter exercises U, J, four cameras and the three render modes; verifies successful recovery and the timed UNRANKED HUD message. Stub tests are not SDL pixel tests.
- `python tools/track_audit.py --simulate --json docs/data/world_audit_v0_11_5.json`: all nine locations scanned, 859 ordinary scenery entries checked, zero unintended passive corridor intrusions under the existing clearance rule. 114 building box colliders; 1,827 potential safe main-road anchor samples. All eight strict single-road routes have ordered gates; multi-road routes and custom nonstrict alternatives require manual review. Seven AI-supported stages × two profiles × three rivals = 42 simulated AI finishes, all completed within 300 seconds. This does not validate human dynamics, full contact/traffic or pixel visibility.
- Source comparison: identical SHA-256 digest of serialized road points, widths, surfaces, banks, bridge indices, routes and all existing ramp/loop data (including meshes) for v0.11.4 and v0.11.5: `f133f05c5de1fe294aaa8ae9e21f9af2ad5e4c98129a64f92f38d38bb1a7ffe6`. `physics.py`, `vehicles.py`, `trail.py`, `driving_assist.py` and `audio.py` byte-identical. Recovery and building contact are deliberate new behavior, not changes to handling parameters.

### Static render benchmark (three rivals, 800×600)

80 sampled frames per case, one run per configuration, same stub harness. No real SDL drawing, live rival motion or mixer costs. Values are not FPS or definitive evidence of a regression.

| Stage / detail | v0.11.4 median / P95 (ms) | v0.11.5 median / P95 (ms) |
|---|---:|---:|
| Speedway HIGH | 5.380 / 9.687 | 5.382 / 6.662 |
| Speedway LOW | 3.497 / 3.950 | 3.633 / 4.155 |
| Durmitor HIGH | 5.101 / 5.565 | 5.448 / 7.537 |
| Durmitor LOW | 3.717 / 4.272 | 3.783 / 4.769 |

The Durmitor HIGH median is about 6.8% higher in this run; the extra road ribbons and conservative occlusion add Python work. They may reduce actual overdraw but real SDL measurements are necessary. Do not label this an FPS improvement. Check F11 traces at matched locations, especially 1280×760 HIGH, and do not ship further track complexity blindly if the real P95/1% low worsens substantially. J debug overlay is off by default; disable it during benchmarking.

### Known limits / local acceptance

Physical ground versus road discrepancies remain (Lovćen sampled maximum 1.15 m of coarse terrain intrusion). The visual ribbons and visibility rules mitigate only some manifestations. Far mountain road draw distance is intentionally reduced; structural bridges remain exempt. No full terrain remesh, unified Z-buffer, swept collision engine, physical rail system or new tracks. Current stunt placements are unchanged; rotated new placement and landing validation come in v0.11.6. See [World Integrity](WORLD_INTEGRITY.md) for the local acceptance checklist and [Level Design](LEVEL_DESIGN.md) for plans.

Final asset checks: 214 local Markdown links resolve; 28 SVG files parse; all 112 files in the v0.11.4 archive remain present, and all pre-existing PNG, WebP and SVG assets are byte-identical. Seven new SVG figures plus PNG previews are included.

## v0.11.6 — Stunt & Trail Expansion

- `python -m unittest discover -s tests`: 109 tests. Existing tests for ramp seams, loop lane entry and loop mesh now transform rotated world coordinates back to stunt-local coordinates; the intended gate count is 22. Seven targeted tests cover new counts, actual ramp deck contact/bounds, orientation-aware approach warnings, both AI loop traversals and four airborne episodes per rival, park zones, trail pacing and four ideal centerline drivetrain completions.
- `python tools/smoke_control_flow.py`, `--trail`, `--mountain`: all pass using the Pygame API stub. The ford test still exercises only gears 1–2; third-gear behavior is covered by the unit/longitudinal tests. No real SDL display or mixer acceptance.
- `python tools/track_audit.py --simulate --json docs/data/world_audit_v0_11_6.json`: nine stages, zero unintended passive scenery intrusions, 42/42 AI finishes across seven supported stages and both profiles. Speedway AI traversed both loops and four airborne episodes in the targeted test; path-following is not human steering or a full collision validation.
- Archived authored geometry in [0115](docs/data/expansion_0115.json) and [0116](docs/data/expansion_0116.json). Other six stages' authored road, surface, route, ramp and loop data compare equal. `physics.py`, `vehicles.py`, `driving_assist.py`, `audio.py` unchanged. Three revised stage record namespaces use revision 0116.
- Ideal centerline Balanced full-throttle comparison, low range and lock enabled; no steering/rock avoidance, timing includes neither recovery nor collisions:

| Vehicle | Previous two-gear pacing (s) | New sector pacing (s) |
|---|---:|---:|
| Niva | 135.5 | 125.8 |
| Panda | 135.8 | 126.1 |
| Defender | 135.7 | 126.0 |
| Samurai | 135.7 | 126.0 |

Peak modeled speed about 26.5 vs 40.0 km/h. Actual driving times may differ substantially. Speedway provisional medal targets 78/96/120 s; trail targets retained (210/270/360 s) pending human tests.

CPU-only static-start benchmark, 800×600, HIGH, 3 opponents, 80 frames per case. Concurrent audit may contribute to variability. Not actual FPS, audio or SDL pixel fill. The unchanged Durmitor is a comparison/control; no claim of speedup or no regression.

| Stage | v0.11.5 median / P95 (ms) | v0.11.6 median / P95 (ms) |
|---|---:|---:|
| Speedway | 5.51 / 6.54 | 5.69 / 8.87 |
| Durmitor | 5.62 / 9.09 | 4.81 / 5.59 |

Local acceptance: full Speedway lap in both modes, 3 laps with AI, especially jump B and loop B left entry/exit and rhythm-ramp landing; slow before chicane and gravel bend. Try all V modes, H, J, F3 replay and U recovery. Stunt Park N route cycling and drift pad/skills, trail third gear and ford transition in automatic and manual. Use F11 CSV at 1280×760 and 800×600, 0/3 AI. Verify later stages unchanged and compare real P95/P99. Do not confuse the new map with actual screenshots.

## v0.11.7 — Rally redesign verification

- `python -m unittest discover -s tests`: 114 tests passed (five new checks). The previous turn-sign test now includes the three intentional new sign locations while retaining all clearance assertions.
- `python tools/smoke_control_flow.py` and `--trail`, `--mountain`: all passed using simulated Pygame, no actual SDL or mixer.
- [World audit](docs/data/world_audit_v0_11_7.json): zero unexpected passive-scenery intrusions across nine stages; all 42 route-following AI completions on seven supported main routes in both profiles. All three AI cars launch once on Rallycross and twice on Skadar in the targeted tests. Gate order, dry road/shoulder samples, camera height, ramp alignment and 35 m centerline landing samples pass. These are not human driving tests.
- Direct JSON comparison of roads, routes, stunts, scenery and colliders against the 0116 package confirms the six unchanged stages are identical. Core `physics.py`, `vehicles.py`, `rivals.py`, `audio.py` unchanged.

| Stage | Arcade AI finish seconds (Yugo / Golf / Niva) | Balanced |
|---|---|---|
| Rallycross | 49.83 / 47.38 / 45.48 | 54.92 / 52.10 / 50.28 |
| Skadar | 61.02 / 54.42 / 56.03 | 65.83 / 59.47 / 61.07 |
| Adriatic | 88.78 / 77.20 / 84.25 | 93.63 / 83.45 / 89.93 |

CPU static-start benchmark using `tools/benchmark_render.py --worker`, 800×600, HIGH, three AI, 80 frames per configuration. Different authored scenes and normal run variability mean this is not an isolated performance test or actual FPS.

| Stage | 0116 median / P95 (ms) | 0117 median / P95 (ms) |
|---|---:|---:|
| Rallycross | 5.13 / 8.51 | 5.27 / 6.11 |
| Skadar | 4.69 / 7.65 | 5.02 / 6.29 |
| Adriatic | 4.47 / 5.44 | 4.09 / 5.26 |

Local acceptance: Rallycross three laps with opponents, both Skadar jumps and mud bend, coastal pass/descent and roadside visibility, U recovery, F3 replay, F10/F11 on HIGH and LOW at 800×600 and 1280×760. Test all vehicles and tune preliminary medals. Actual SDL, FPS, audio and visual occlusion remain unverified.

## v0.11.8 — Mountain verification

- `python -m unittest discover -s tests -q`: 119 tests passed. Five new tests cover area-preserving clipping/merge, actual cut cells and ribbon boundary heights, shared painter order and bypass, crest/grade/surface properties, and all three mountain AI completions including the crest launch. Legacy coarse-field interpolation test now explicitly uses `coarse_height_at`; prior mountain tests follow stage IDs rather than the old revision, and Lovcen is included in the turn-sign clearance test.
- All three simulated Pygame integration tests (`tools/smoke_control_flow.py`, `--trail`, `--mountain`) passed on the final code. Python compilation, 271 local Markdown links and all 32 SVG files passed.
- [Nine-stage audit](docs/data/world_audit_v0_11_8.json): all 42 AI completions, no unintended audited ordinary scenery intrusion. On the sampled ordinary road interiors the physical ground intrusion is 0 m for all three mountain stages (previously 0.506 / 1.150 / 0.433 m); the bridge remains elevated and a 2.677 m ground gap near Moraca structural transitions remains. This is numerical, not visual acceptance.
- Six other stages' geometry/routes/props/solids/cameras/notes compare identical to the extracted 0117 ZIP. `physics.py`, `vehicles.py`, `rivals.py`, `audio.py`, `stunts.py`, `replay.py`, `trail.py` byte-identical.
- [CPU static-start benchmark](docs/data/performance_0118_stub.json), 800×600, three AI, 80 observed frames; simulated Pygame, no real SDL drawing, mixer or moving AI. Earlier intermediate runs varied; final run below is preserved without cherry-picking.

| Stage / detail | 0117 median / P95 (ms) | 0118 median / P95 (ms) |
|---|---:|---:|
| Speedway HIGH | 8.19 / 10.61 | 8.61 / 11.63 |
| Speedway LOW | 5.08 / 9.95 | 5.92 / 6.77 |
| Durmitor HIGH | 7.65 / 9.17 | 11.28 / 27.25 |
| Durmitor LOW | 4.56 / 5.17 | 6.68 / 15.09 |
| Lovcen HIGH | 3.79 / 5.84 | 6.02 / 8.15 |
| Lovcen LOW | 2.97 / 4.50 | 3.66 / 5.35 |
| Moraca HIGH | 4.25 / 6.54 | 4.46 / 8.07 |
| Moraca LOW | 2.97 / 3.28 | 3.49 / 4.72 |

Mountain static composition has an additional CPU cost, particularly Durmitor and Lovcen. Merging terrain fragments reduces geometry count (Durmitor 1,059 to 660 in affected cells) but does not eliminate the measured regression. F10 Scenery now includes shared world raster flush; Ground and Road include preparation. The total remains comparable, component totals are not directly comparable to older versions. Local acceptance: capture F11 through Lovcen switchbacks, Durmitor jump and open summit, Moraca bridges/tunnel exits, all four cameras and Solid/Retro/Debug modes. Compare HIGH/LOW at 800×600 and 1280×760, with three opponents and solo; prioritize P95/P99, visual stability and 1% low. Do not assume the artifact is fully solved; a per-pixel Z-buffer and player/AI depth occlusion remain deferred.


## v0.11.9 — Single-player performance and acceptance

- All 123 unit tests pass, including four new regressions for structural bounding spheres, cached tree-facing planes, conservative offscreen polygon rejection and CSV tail statistics. Standard, ford and mountain smoke tests pass against the simulated Pygame interface; standard smoke also checks new F11 fields. No actual SDL execution.
- [Fresh nine-stage audit](docs/data/world_audit_v0_11_9.json) is identical to the v0.11.8 JSON, including all 42 AI finish times and zero unintended audited ordinary scenery intrusions. Geometry, driving/audio/race/record modules and all previous images are unchanged.
- [Raw paired CPU results](docs/data/performance_0119_stub.json): two sequential repetitions, alternate release order, 80 observed intervals per configuration and repetition, static start, 800×600, three opponents. No real SDL pixel drawing, mixer, cap sleep or moving opponents. Below are the medians of the two run medians and the two run P95 values (not pooled percentiles). Do not convert them to actual FPS.

| Stage | 0118 median / P95 (ms) | 0119 median / P95 (ms) | Median change |
|---|---:|---:|---:|
| Speedway HIGH | 5.16 / 8.59 | 4.70 / 6.63 | -9.0% |
| Speedway LOW | 3.67 / 4.56 | 3.12 / 3.78 | -15.0% |
| Durmitor HIGH | 8.32 / 13.08 | 6.47 / 8.28 | -22.2% |
| Durmitor LOW | 4.28 / 4.96 | 3.81 / 4.86 | -11.1% |
| Lovcen HIGH | 5.03 / 5.86 | 5.16 / 7.13 | +2.6% |
| Lovcen LOW | 4.04 / 5.76 | 3.64 / 4.89 | -9.9% |
| Moraca HIGH | 4.42 / 5.75 | 5.14 / 9.25 | +16.3% |
| Moraca LOW | 3.58 / 5.62 | 3.37 / 4.17 | -5.9% |

Durmitor HIGH and Speedway benefit in this run; Lovcen HIGH is marginally slower, Moraca HIGH is mixed across the two pairs and aggregate is slower. LOW medians improve on all four start scenes. No claim of universal improvement: P95 is noisy with short samples and no SDL. Preserve both results for review. Real drive traces remain the release-acceptance gate.

![Optimization pipeline and CPU comparison](docs/images/diagrams/performance_polish_0119.svg)

Repeat the paired test from the project root, with the previous release extracted into a different directory:

```bash
python3 tools/benchmark_polish.py /path/to/extracted-v0.11.8 --repeat 2
python3 tools/preview_polish.py  # optional matplotlib; figures already included
```

### Local acceptance protocol

Capture at least 30–60 seconds with F11 at matched route, car, camera, resolution, mode, detail, FPS cap, sound and opponent count. Start after countdown, do not take screenshots during the benchmark unless necessary. Compare the same track sectors in both releases (Lovcen switchbacks, Durmitor approach and snow pass, Moraca tunnel exits and bridge, Speedway with four visible cars). Drive the other five locations at least once for playability, recovery, finish and replay. F11 adds version, session, route, car, race mode, physics profile, width/height, render mode, cap, replay flag, position and speed. The frame interval belongs to the preceding frame, including the following cap wait. F12-tagged intervals are excluded by default in the offline analyzer. Audio restart delta is a cumulative-counter difference between retained endpoints, not proof of causation.

```bash
python3 tools/analyze_performance.py capture_0118.csv capture_0119.csv --skip-first 60 --json summary.json
```

The analyzer handles older captures without the new columns. It groups contiguous runs, reports frame-time mean, P95/P99, 1% low and longest frames, and provides positions when available. The release deliberately does not change medals, track content, underlying physics, audio, AI or LAN architecture. No per-pixel depth buffer or full visual acceptance yet.
