# Changelog

## v0.13.3 — HUD & Visual Polish

- Add current gameplay captures, explicit GenAI attribution and optional manual Windows packaging for draft releases.

- Default MINIMAL HUD with content-sized translucent panels; lower-left driving status and lower-right map, including cockpit-aware placement.
- FULL retains detailed telemetry and LAN standings; CLEAN suppresses regular panels. F10 provides independent performance diagnostics.
- Compact replay controls and retained checkpoint, recovery and race-start cues. Live LAN peers use v0.13.3; compatible earlier replay files remain readable.

## v0.13.2 — First Public Source Release

- Record the maintainer-reported v0.13.1 full regression and privacy scan in the test documentation.
- Prepare source-only pre-release notes, publication procedure and roadmap; retain four-platform installation guides and known limitations.
- Update visible version and live LAN version; accept v0.13.1 replay archives with matching track hashes. No gameplay, geometry, AI or asset changes.
- Retain the one manual-only Windows build workflow unchanged. No native build or remote workflow run is claimed.

## v0.13.1 — Open Source Readiness

- Rewrite README, Manual, Roadmap and developer context for first-time public users, including GenAI experiment and retro inspirations.
- Add Linux/macOS/Windows/Pi source setup, contribution/security policies, source-provenance inventory, clean-history publication guide and issue templates.
- Add one opt-in Windows build workflow; no automatic CI.
- Remove retired coastal code and obsolete comparison material. Retain active stages and historical aggregate measurements.
- Bump live protocol version; keep compatible v0.13.0 replay archives. No gameplay changes intended. Physical/native platform checks remain open.

## v0.13.0 — Gameplay, Visual & Performance Review

- Preserve all stages, physics, AI, cockpit, controls and replay format; no feature expansion.
- Validate nested record entries and split times, use unique atomic record writes; reject whole malformed ghost timelines instead of silently dropping frames.
- Order LAN selection requests and lobby rosters; display pending selection acknowledgment and persistent handled setup/disconnect errors. Bump wire version; retain v0.12.7 replay compatibility.
- Defer road occlusion projection/edge preparation until first eligible query; unchanged conservative predicate. Mixed CPU-only timing results, no real FPS claim.
- Add five targeted tests, new release gate script, repeated stage/AI audit, paired timing samples, release review/checklist and illustration. 179 unit tests, three solo and eleven LAN integration checks passed. Physical play acceptance remains open.

## v0.12.7 — Multiplayer Completion

- Add LAN MULTIPLAYER entry to initial garage and keyboard Host/Join configuration model; existing CLI remains.
- Enable Adriatic Coastal GP Quick Race with mixed humans/CPU; 1/3/5 laps. Speedway and Park remain LAN Free Drive only.
- Host-authoritative per-car U/automatic recovery, checkpoint rollback, 5 s race penalties, no gate sweep or boost refill; deduplicated client request/ack. Add CPU stall recovery and conservative clear-lane passing targets.
- Client echo RTT, snapshot age/serial gaps, host peer age/input gaps, F10 HUD and optional F11 CSV fields. Bump live wire version, retain old compatible replay formats and archive recovery counts.
- Add eight tests, headless race reports for both circuits, LAN flow figure and updated English documentation. Keep all earlier visuals, independent timing results, geometry and core physics. Actual SDL and separate-PC testing remain open; shared stunt challenges deferred.

## v0.12.6 — World & Track Experience

- Replace active Podgorica–Adriatic stage with a new 2.677 km single closed coastal circuit (`adriatic_gp`, revision 0126); bridge, tunnel, lighthouse, village, coastal straight, asphalt/gravel and 22 directional gates. Existing saved records remain separate from the new circuit.
- Add 68 coastal landmark props and 34 clearance-checked props on six retained locations, plus selective pacenotes. No crossing roads or new stunts; eight retained roads/routes/stunts/cameras unchanged.
- Add coastal LAN Free Drive; Quick Race still polygon only. Live protocol v0.12.6; earlier supported replay formats retained subject to stage hash/revision. Preserve cockpit, vehicle dynamics and all earlier visuals.
- Add five tests, actual geometry figure, static and AI audit, comparison report and paired CPU sample. No new runtime dependencies.

## v0.12.5 — Banked Turns, Speedway III & Park III

- Add two smoothly tapered 25° banks on existing Speedway alignment, bank-aware deck/terrain/shoulder geometry, signed downhill acceleration, banked opponent poses and additional landmarks.
- Completely replace Stunt Park II six-road layout with a 15 m wide, 2.114 km continuous circuit; three ramps, two loops, gravel sweepers, optional off-road mud zones and two routes. No crossings or connectors.
- New track revisions and LAN version 0.12.5; Speedway bank array included in track hash. Other seven stage data unchanged. LAN Quick Race remains Rallycross only.
- Preserve previous documentation, previews, cockpit and flat-road physics parameters; add actual map/crossfall figure, tests and audit. No new runtime dependencies.

## v0.12.4 — Cockpit 2.0 & Rendering Integrity

- Rework seven original static cockpit overlays, larger analog gauges and wheel, richer shading and model-specific trim; retain dynamic telemetry, cache invalidation and controls.
- Add presentation-only distant grounded-prop envelope and conservative whole-bound opaque road rejection, extend cached ridge rejection to all stages. Partial overlaps and painter limitations remain.
- No changes to stages, physical handling, AI, session/race logic or runtime dependencies. LAN version label bumps; previous archives remain readable.
- Include independent Golf three-lap result, offline cockpit previews, visibility diagram and banked/Speedway/coastal concepts. See [Testing](TESTING.md) for mixed CPU timing results.

## v0.12.3 — LAN Quick Race and mixed CPU grid

- Add host `--mode race --stage polygon --players N --ai M --laps 1|3|5 --difficulty EASY|NORMAL|HARD`, 2–4 cars total, including single-human practice. Free Drive remains the default, AI-free.
- Host creates configured CPU slots at start, then runs the same full vehicle/contact simulation for humans and CPUs. Add countdown, ordered checkpoints, lap progression and authoritative finish order/status. Render shared standings and next gate; host replay captures every vehicle and latest results metadata.
- Protocol v0.12.3 required on both ends; preserve old archive compatibility and host controls. Preserve all previous docs/images and measurements. No geometry, single-player physics/AI or runtime dependency changes.
- Limit race mode to Rallycross; Speedway loops, CPU recovery/advanced passing, ready flags and latency diagnostics remain deferred. Real multi-PC and SDL acceptance pending.

## v0.12.2 — LAN Session Control & Instant Replay

- Host F5 / Pause freezes or resumes the authoritative simulation for every participant, while snapshots and input heartbeats continue. Host I starts or exits a read-only instant replay of the latest 15 seconds; clients see the frozen live world, not the replay feed. Returning restores the prior live/paused mode.
- Host R archives the preceding run, resets every vehicle and tick counter, retains peer connections/settings, then waits in PAUSED for F5. If the archive save fails, the UI cancels restart. P continues to save the rolling five-minute archive. Tab cycles focus in both instant and offline playback; all four camera modes follow the selected car.
- Protocol 0.12.2 adds monotonically increasing snapshot serial, control epoch and phase. Clear interpolation samples at epoch changes; stale-epoch input cannot drive the new world. Do not mix v0.12.1 and v0.12.2 clients/hosts. Existing v0.12.1 archives are readable with unchanged track validation.
- Preserve the Host IP patch, independent benchmarks and all illustrations. Add a session-control diagram and practical loopback tests. No new dependencies or changes to stage layouts, vehicle dynamics, single-player AI or contact solver.
- 146 unit tests (139 previous + 7 new), three LAN and three single-player SDL-stub integration checks passed. Physical multi-PC gameplay, graphics, sound and latency still need acceptance. Race rules and AI filling move to v0.12.3.

## v0.12.1 — Host IP display patch

- Display local IPv4 candidates and bound UDP port in the host lobby and print copyable client commands at launch. Linux interface enumeration, hostname fallback, labelled loopback fallback; no network probe or additional dependencies. Wire version unchanged. Include the expanded practical LAN acceptance guide. 139 unit tests and three LAN SDL-stub integration checks passed.

## v0.12.1 — LAN Multiplayer (experimental Free Drive)

- Add host-authoritative standard-library UDP adapter, 2–4 humans, independent vehicle selection, shared stage/profile/boost policy, sequenced inputs, bounded snapshots, stage geometry hash and per-peer token. Graphical lobby after terminal launch; host Enter starts after slots fill.
- Reuse existing renderer on each PC, 45 ms remote snapshot interpolation, symmetric mass-aware contacts, stale command braking and timeout. No prediction, race, AI fill or recovery yet.
- Host rolling telemetry archive and offline playback; preserve ordinary single-player behavior, tracks and record namespaces.
- Record independent v0.12.0 benchmark, interpretation and four new SVG/PNG illustration pairs (contacts, timing, host architecture, lobby concept); English manual and test plan.
- 137 automated tests, three existing and three LAN SDL-stub integration checks. Real localhost UDP tested for 2 and 4 participants. Real LAN/display/audio acceptance pending. No new runtime dependencies.

## v0.12.0 — Multi-Vehicle Architecture

- Extract the original full-player fixed step into a Pygame-independent module; the single-player compatibility bridge still owns race/recovery/replay/audio and existing AI contacts.
- Add headless 1–4 slot simulation, immutable snapshots, mass-aware symmetric rectangle contacts and static-obstacle recheck. No playable LAN or split-screen yet.
- 130 unit tests, three stub integration checks, exact old/new step comparison (8,580 ticks, 27 scenarios), headless CPU demo, updated illustrated English documentation. No geometry, audio, renderer, record or dependency changes.

## v0.11.9 — Single Player Polish & Performance

- Reuse terrain screen-space coordinates per camera/frame, cache tree mesh and face planes at load, reject offscreen static meshes conservatively, and avoid duplicate depth sorting of mountain landmarks.
- Assign individual rock faces and mud patches explicit camera depth keys in mountain scenes. Preserve cut terrain, shoulder ribbons and shared depth queue; no Z-buffer or global detail downgrade.
- Enrich F11 capture with session/route/car, resolution, render mode, physics profile, FPS cap, replay flag and world position/speed. Add standard-library `tools/analyze_performance.py`, accepting older CSVs. Add paired static CPU benchmark and SVG/PNG illustration.
- No changes to the nine stage definitions, basic physics, AI, stunt rules, replay/record compatibility or audio. Local SDL and performance acceptance still pending. LAN and controller support deferred.

## v0.11.8 — Mountain Rally Refinement

- Durmitor: flat cleared initial approach, 0.85 m gravel-coloured crest ramp, more open summit scenery and revised co-driver notes. Retain main switchbacks and snow/wet mix.
- Lovcen: 9.6 m road (previously 9 m), short descent in the middle of the uphill route, 170 m elevation range, rock/summit landmarks and advisory turn signs.
- Moraca: wet canyon climb and gravel ridge sectors; preserve centerline, gates, bridge and tunnel geometry.
- Mountain-only road-corridor clipping at load time; merge coplanar fragments, pre-cache seam ribbons, conform physical roadside ground locally. Conservative extra scenery clearance (3.2 m beyond enclosing radius and road half-width). Shared camera-depth queue for static ground, road and scenery, world-space four-face spruces; no per-pixel depth buffer. Cars and effects retain separate rendering.
- Five new targeted regressions, route archives, full audit, benchmark data, two reproducible SVG/PNG figures. Six other stage definitions and core driving/audio modules unchanged. Three revised record namespaces; old records retained. CPU stub cost increases on mountain stages; local visual/FPS acceptance is mandatory before further expansion.

## v0.11.7 — Montenegro Rally Redesign I

- Rallycross Proving Ground: 1.106 km compact circuit, 12 m wide, asphalt/gravel/mud, low gravel jump, tight bends and solo sprint alternative.
- Skadar Gravel Rally II: 1.633 km point-to-point road, two low gravel-surfaced ramps including a 90-degree placement, mud corner, village asphalt and a revised dry lakeshore corridor. No new bridge or fluid model.
- Adriatic Rally II: 2.657 km point-to-point road, city and highway approach, 54 m ridge, short gravel pass, descent and coastal sprint. Rebuilt shoreline; old bridge-pylon landmark removed rather than pretending it is a functional crossing. Apply existing mountain camera/shoulder/visibility treatment to this stage.
- New directional routes, pacenotes, camera placements, turn signs and provisional medals. Existing six stages unchanged; 0117 record namespaces for changed stages.
- Add actual before/after route SVG/PNG, JSON archives, reproducible preview script, five new tests and full nine-stage audit. No new runtime dependencies. Local handling, rendering and performance acceptance pending.

## v0.11.6 — Stunt & Trail Expansion

- Speedway II: 2.30 km circuit, 22 ordered gates, two major jumps, two smaller rhythm ramps, two loops, north-side chicane, new native surface sectors and camera placements. Preserve tunnel, bridge and original stunt geometry. Rotate three ramps and the second loop by 180 degrees.
- Stunt Park II: remove central cross street and rolling hill lane; add a 54 m wide gravel drift/battle pad, concentrate cones/rocks in the eastern skills area, retain the original jumps and loops, add a drift free-drive route.
- Extreme Trail II: allow third gear and a 40 km/h soft target on open links, restrict automatic gears and targets through the technical sectors. Retain ford, crossfall, rocks and grade geometry; do not hard-clamp speed.
- Orientation-aware loop HUD, conservative cached stunt mesh bounds for view rejection, updated route/sector information.
- Three stage-specific record revisions (0116); prior results/ghost files remain stored. Other six locations and base vehicle dynamics unchanged.
- Add reproducible actual-route illustration (SVG + PNG), archive before/after data, 109 unit tests and static audit. Local SDL and playability acceptance pending.

## v0.11.5 — World Integrity & Recovery

- U manual and bounded automatic recovery, recent grounded anchors, traffic checks, timed +5 s and UNRANKED; no teleport gate sweep. J collision footprint overlay.
- Match building colliders to visible axis-aligned geometry; retain deliberate rock/cone and bridge contacts.
- Cached mountain road shoulder ribbons, ordinary-road distance bound, conservative cached terrain occlusion for small scenery, camera-depth sorting and Lovćen camera clearance. Painter and physical heightfield limitations remain.
- Orientation-aware local ramp and loop mesh/contact/launch helpers, player/rival heading; existing stunt placements unchanged.
- `--software-safe` SDL compatibility hints, static `tools/track_audit.py` and JSON baseline.
- Three new illustrated technical/design documents; seven SVG/PNG plates. Preserve all previous visual assets and real screenshots.
- Track expansion and LAN remain planned. Existing road coordinates, drivetrain, and record namespaces retained; collision response for buildings changes deliberately.

## v0.11.4 — HUD & Stability

- Compact upper-left sector, stunt and pacenote messages; H cycles FULL/MINIMAL/CLEAN.
- F10 adds P99, maximum, slow-frame counts and tick wait; F11 records bounded CSV traces.
- Cache terrain outcodes and reject offscreen triangles before sorting/drawing; no physical terrain changes.
- Ordinary road top-face rejection and extra mountain camera clearance; bridge, water and debug exceptions.
- Prime engine queue with two 60 ms blocks, preserving synthesis formula but increasing buffering latency.
- Include all five player-supplied captures, two new diagrams and content pacing roadmap; preserve prior assets.
- 94 unit tests and both stub smoke tests pass. Real SDL acceptance pending. No track geometry, records or dependencies changed.

## v0.11.3 — Visual Polish & Track Refinement

- Refresh procedural landscape artwork, responsive garage and route overview (actual road geometry, cached per stage/size).
- Add six sparse advisory turn boards to Durmitor and Morača; no driveable geometry or collision changes.
- Preserve all previous SVGs and offline previews; include exact prior engineering PNGs plus reconstructed camera storyboard and spatial-audio concept in SVG and PNG.
- 90 automated tests; control-flow and ford stub tests. No runtime dependency or record changes; real SDL acceptance pending.

## v0.11.2 — Cinematic Replay & Racing Atmosphere

- F3 broadcast director: trackside, nearby battle, aerial and stunt views with shot holds and filtered pan/zoom.
- F12 local PNG screenshots, replay shot label and illustrated camera documentation.
- No new dependencies, physics, race rule or record format changes.

## v0.11.1 — Racing Intelligence & Spatial Audio

- Stereo opponent sound: cached 200 ms loops, RPM bands, distance, pan, bounded Doppler and replay telemetry.
- Easy/Normal/Hard, committed passing lanes, individual lookahead and two-sided longitudinal contact response (approximate).
- Preserve player physics and solo records; new Quick Race namespace. Add engineering illustration and tests.

## v0.10.9 — Performance II

- Precompute road deck vertices, reuse camera projections of shared road and landmark vertices, sort road segments by camera depth.
- Bounded fog palette cache and simpler near-clip path; retain approximate painter ordering.
- Hoist PCM loop invariants; preserve chunk size and mixer behavior; F10 separates audio service and shows unexpected queue restarts, CPU sum and road cache hits.
- 77 automated tests, standard and ford stub integration; add two engineering SVGs and PCM benchmark. No new gameplay, dependencies or record changes. Real SDL acceptance pending.

## v0.10.8 — Performance & Fluidity

- Interpolate live presentation poses and fractional replay samples without changing fixed-step physics or records.
- Conservative scenery and road frustum culling; opponent screen-size LOD with hysteresis; shared body vertex transforms.
- Cache static overview map, HUD text and terrain cell colors; precompute road bounds.
- F10 rolling frame times, P95, 1% low and component timings through display flip.
- 72 tests and two stub integration paths; CPU-only benchmark shows reduced processing time. Real SDL FPS, visual flicker and tearing remain local acceptance items.

## v0.10.7 — 4×4 Extreme Trail

- Add ninth stage: 831 m solo technical trial with 9 gates, ford bed and depth-dependent resistance, mud, 31.9% climb, crossfall and intentional rock slalom.
- Trail-only first/second gears, soft speed targets and low-range pull; disable AI, boost and weather override. Preserve existing route geometry and normal drivetrain calibration.
- Opaque ford deck, submerged-face clipping, cached water spray and splash audio. Add reproducible actual geometry illustration and updated English docs.
- 66 automated tests plus standard and isolated ford control-flow smoke tests; no actual SDL/FPS validation.

## v0.10.6 — Mountain Rally Redesign

- Revise Durmitor and Morača centerlines for tighter bends, climbs, crests and descents. Preserve canyon portals and bridge. Rebuild checkpoints, scenery and camera placements.
- Reject roadside rail meshes that intrude into the road corridor at load time; retain existing passive-prop audit.
- Add restrained mountain cockpit pitch and camera terrain clearance; preserve physics, audio, AI algorithms and controls.
- Route-specific 0106 records and ghosts for the changed courses only; six others retain 0101.
- Add before/after route and elevation illustrations, archived baseline data and optional reproducible preview tool. Technical trail is next, not implemented. 58 tests and stub integration pass; real SDL playtesting pending.

## v0.10.5 — Illustrated Documentation & Track Design

- Rebuild README as a visual entrypoint; preserve original procedural previews and clearly mark them as offline, not screenshots.
- Add ten original SVG illustrations: runtime, render modes, driving aids, shared stunt geometry, race finish, road clearance/bridge, current mountain elevation baseline, proposed technical trail, impact feedback and silhouette direction.
- Expand technical and driver documentation; clarify historical versus current behavior and add an explicit future track design/validation plan for Durmitor, Morača and a slow 4×4 trail.
- Add a visual asset index and screenshot capture checklist. No new gameplay, physics, audio, renderer, track, AI or record-format changes; only release version strings in the game source. No new runtime dependencies.

## v0.10.4 — Render Mode Hotfix

- Fix undefined `f_c` in Retro Wire box rendering; use camera-space `q_c`.
- Handle non-quad static faces safely in Retro Wire; use actual squared prop distance for structure LOD.
- Add three render-helper regression tests and exercise HIGH/LOW with all three V modes in the integration stub. 53 tests pass; no changes to gameplay, dependencies or record namespace. Real SDL rendering remains locally unverified.

## v0.10.3 — Cockpit & Racing Immersion

- Animated five/six-speed H-pattern gear lever in all seven cockpit themes, including neutral/reverse and replay-derived 150 ms shift motion.
- Shaded fascia, center console, flexible boot, live low-range lever and cockpit-friendly replay control placement.
- No changes to physics, opponents, race rules, sound or 0101 records. Opponent audio, camera refinements, mirrors and detachable parts deferred.
- 50 automated tests, syntax and stub integration pass; offline Pillow previews regenerated. Real SDL visuals, sound and FPS still require local testing.

## v0.10.2 — Cockpit & Impact Feedback

- Seven original cockpit themes; cached dashboard artwork, numbered analog dials, live speed/gear, animated steering wheel and wipers. Replaces decorative rearview and H-gate display with cleaner gauges and status indicators.
- Severity-gated, cooldown-limited player contact and hard-landing events appended to replay telemetry; bounded smoke/sparks and subtle F1/F2 shake. No changes to physical responses, audio or opponents.
- Distance palette haze on Durmitor/Morača in Solid; no volumetric effects. Existing 0101 records/ghosts retained.
- 46 automated tests, compile and non-SDL integration smoke test; local SDL visuals/audio/FPS remain unverified.

## v0.10.1 — Race Logic & Collision Refinement

- Common three-second Quick Race countdown; start/finish road markings; frozen player time and validity; live race results table.
- Later gates register after a missed gate. Forward finish crossing plus sufficient signed progress allows unranked finishes without awarding shortcut records.
- Wrong-lane forward loop approach rebounds with crash feedback; existing valid left entry/right exit/repeat retained.
- Both bridge decks fitted to the road mesh; opaque Solid/Retro Wire deck, closed shell, rails and approximate contact. Draw lower supports before deck from above.
- Rivals coast and park beyond finish; player traffic participates in lane choice. Approximate height-gated one-sided player/rival contacts; no symmetric rigid bodies or opponent audio.
- New record namespace 0101. 41 automated tests and stub smoke pass; actual Pygame/SDL validation still pending. Core handling and audio synthesis unchanged.

## v0.10.0 — Racing & Driving Assist

- Quick Race (1–3 AI rivals), 1/3/5 laps on two closed main circuits; point-to-point main routes one run. AI independent states, shared drivetrain, constrained road following, basic traffic avoidance and guided stunts. No car-to-car collisions or full player/AI physics unification.
- Time Trial and persistent cyan-wireframe best-run ghost, multi-car painter queue and replay telemetry, race position/lap HUD and minimap markers.
- Keyboard Smart Throttle ON/OFF, Shift + Up speed hold, Ctrl + Up Arcade boost (legacy B). No changes to core player handling. Stock shift chirps limited to low gears; tuned chirps more permissive.
- Load-time scenery clearance audit removes accidental intrusions on all routes; directional gates on all seven supported main routes. New record namespace 0100, separate race/assist records.
- 34 automated tests pass; non-SDL stub smoke test passes. Local SDL visuals, sound, playability and FPS remain to be verified.

## v0.9.9 — Scenic Rally & Stunt Refinement

- Added Morača Canyon Rally (3.68 km, 22 ordered gates, two tunnels, river terrain, raised bridge, rails and houses).
- Split-lane guided loops: left entry, right descent/exit, optional low return branch if Left held at 270 degrees. Painted guides and HUD prompts.
- Shared landmark painter queue, cached distant loop geometry; still no full Z-buffer.
- Durmitor snow/wet-asphalt sectors and roadside scenery; coast shoreline and new houses/rails.
- Quieter gear shift click, conditional chirp, reduced tuned pop. Core vehicle physics and meshes unchanged.
- New record namespace 099, 26 passing tests, refreshed offline track diagrams and documentation. Interactive SDL test pending.

## v0.9.8 — Track Design & Stunt Experience

- Replaced default course layout with wider, smoother 2.28 km Speedway, 20 directional gates, tunnel, raised canal bridge, grandstand and updated scenery and TV cameras. Durmitor centerline and scenery refined. New record namespace 098.
- Shared curved ramp deck/contact mesh, full-width swept loop entry, continuous guided loop exit and stable chase view; free-drive repeat loops retained.
- Replaced opaque dust/snow/mud balls with bounded cached translucent wheel spray. Cached stunt geometry, distant loop LOD and frustum filtering.
- Automatic RPM-based shifts with hysteresis and calibrated RPM mapping; smaller Duster tail lamps and Yugo/Golf silhouette tweaks. Base handling, braking and synth audio preserved.
- 23 automated tests pass; offline previews and English docs updated. No SDL FPS, native build or interactive validation. True multi-layer surfaces and new menu artwork remain future work.

## v0.9.7 — Art Direction & Racing Experience

- Individually authored body profiles, white Duster, fewer polygons, integrated cladding and corrected wheel tread winding.
- V now cycles Solid, Retro Wire and Debug Mesh; cached feature edges and painter-based masking reduce wire clutter.
- Added separate single-road Stunt Circuit as default, with redesigned return leg, mud/gravel slalom, 18 forward gates, finish gate, mandatory stunts for ranked runs, off-course invalidation, overview minimap and direction/distance indicator. Stunt Park retained.
- Terrain-conforming shared mud regions, clear road surface cues, less abrupt service braking. Audio and replay core preserved. New record namespace 097.
- 18 automated tests pass; offline actual mesh and circuit previews supplied. Actual Pygame driving, FPS, native builds and audio not verified.

## v0.9.6 — combined 0.9.5/0.9.6 expansion

- Rebuilt four existing vehicle meshes; added Yugo, Golf II, Samurai. Model-specific details, arch geometry, cleaner shading. Actual offline mesh preview in docs.
- Added cached terrain/road buckets and off-road triangulated height sampling. Expanded arena to seven roads, four routes including free drive, three ramps and two loops. New Lovcen and Skadar stages, preliminary contacts and collision sound.
- Added live tune switching, boost, unranked rule, jump/loop/drift score, instant replay and recorded tune, bounded dust/skid traces. Default Arcade.
- Stage-dependent original procedural menu backgrounds, existing live rotating garage retained. F9 FPS cap and F10 CPU timing, bounded terrain and road work.
- Expanded English documentation and tests. 12 core tests pass; actual Pygame gameplay, rendering performance, sound and packaging not yet validated. No new dependencies.
- Not included: full illustrated independent menu screens, bridge deck collisions, movable props, multiplayer, fully generalized stunt physics, persistent stunt leaderboards.


## v0.9.4 — Foundation & Arcade Feel

- Added fixed-step timing and drivetrain helper module; revised throttle, reverse, gear shifts, drag and slope influence.
- Added Balanced and Arcade profiles, new 800×600 resolution, HIGH/LOW detail switch, FPS counter.
- Added model-specific trim and wheel rims/hubs; Defender round spare in HIGH.
- Added shared road-edge joins and cached geometry, high-detail shoulders and spruce layers, ground-referenced shadow, smoothed chase camera and resolution-scaled projection.
- Aligned stunt approach, single ramp-lip launch, reduced air control, jump/landing sounds and guarded loop entry.
- Preserved VCR mode; restore live state, block configuration changes during replay, use bounded deque.
- Enforce ordered checkpoints on all five routes and namespace records by tune/profile/surface; reset state consistently.
- Explicit mixer format, reserved audio channels, atomic local record writes, English documentation and core tests.
- Retained four vehicles, four stages, five routes, four cameras, wireframe and synthesized audio. No new vehicle or full terrain/collision engine in this iteration.

## v0.9.3

Original uploaded baseline; see historical context in `docs/`.
