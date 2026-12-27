# Architecture — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Driving HUD

`hud.py` provides resolution-aware anchors and a bounded cache of alpha panel backgrounds. The driving status and radar share the lower screen edge, or the lower windshield edge in cockpit view. Static radar backgrounds are cached per stage/radius; moving radar surfaces are reused and cleared per frame. Text uses the existing bounded text cache. F10 diagnostics remain independent. No simulation or replay payload fields are added.


## Current architecture

`polyrally.py` handles input, menus and presentation. `vehicle_dynamics.py` implements the shared driving step; `vehicle_session.py` and `vehicle_contacts.py` handle multi-car simulation. World geometry is built by `world.py` and stage-specific modules, with `terrain.py`, `stunts.py`, `banking.py` and `world_integrity.py` providing road/contact queries and recovery. Solo opponents use `rivals.py`; LAN CPU drivers use `lan_race.py` and the shared dynamics. `lan.py` owns host-authoritative UDP sessions, while `lan_setup.py` provides the lobby configuration. The renderer uses CPU projection and approximate depth sorting; `cockpit.py` caches static art, and audio is synthesized by `audio.py` and `spatial_audio.py`. Live peers require matching versions. See [Multiplayer](MULTIPLAYER.md) for the current venues and protocol.

## Historical design and implementation notes

### v0.13.0 — bounded hardening

`persistence.py` validates the record schema and writes via a uniquely named temporary file and atomic replacement. `ghost.py` validates the complete trace and limits decompressed input. `lan.py` adds selection sequence/ack and welcome roster serial; live version 0.13.0, old replay version 0.12.7 accepted. `polyrally.py` shows handled LAN errors until acknowledgment. `visibility.py` lazily prepares projected road quads only on an eligible query, preserving the previous convex containment/depth predicate. No core simulation or world data edits. `tools/release_check.py` collects headless acceptance checks. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

### v0.12.7 — LAN setup, recovery, CPU race venues and diagnostics

`lan_setup.py` contains a bounded configuration model and keyboard setup page, delegates validation to `lan.options`, and feeds the existing lobby without opening sockets until launch. The startup garage has LAN MULTIPLAYER; the in-drive solo garage retains the solo controls. `lan_recovery.py` owns per-slot safe anchors paired with lap/gate/distance, cooldown, lost/stall timers and checkpoint rollback. Host alone consumes recovery commands (client request IDs acknowledged in snapshots), resets the dynamic vehicle state, retains boost/stunt counters, suppresses gate observation on the restore tick, and adds `Progress.penalty` to finish time. No independent client simulation. CPU passing targets are constrained to straight dry approaches and clear adjacent lanes; CPU recovery resets driver policy. `lan.py` v0.12.7 adds recovery metadata, ping/pong echo RTT, peer/input sequence and snapshot age/gap telemetry. `stability.py` exports optional LAN CSV fields; `polyrally.py` displays them. Wire versions must match; old archives remain readable subject to track compatibility. `vehicle_dynamics.py`, `vehicle_session.py`, `vehicle_contacts.py`, all stage builders, cockpit and renderer geometry are unchanged.

![LAN flow](docs/images/diagrams/lan_completion_0127.svg)

### v0.12.6 — authored coastal circuit and landmarks

`world_experience.py` builds `adriatic_gp` and applies deterministic landmark groups after road preparation and before existing clearance/ground preparation. The existing corridor renderer cuts terrain along the new ordinary road, excluding structural bridge segments; the same deck is used by physics. Tunnel shell and wall contacts use the established structure system. All other route definitions and camera arrays match v0.12.5; no change to vehicle dynamics, contacts, AI, or cockpit. LAN stage allowlist adds coastal Free Drive and protocol version increments, without changing transport or race rules. The retired coastal builder was removed in v0.13.1. The added props on six existing routes are far outside the driving corridor, but rocks/buildings do add off-road collision objects.

### v0.12.5 — banked corridor and simple park

`banking.py` supplies signed cosine-tapered crossfall profiles and a simplified downhill lateral force. `world.py` opts Speedway into banking; `terrain.road_info` interpolates crossfall, and `mountain_world` builds the bank-aware pre-cut terrain corridor/ribbons at load time. Renderer uses the same bank values at shared deck edges; no runtime polygon boolean operations or new library. `vehicle_dynamics.step_vehicle` applies projected grade and downhill acceleration only on opted-in banked road segments, with a bounded grounded-follow correction. Existing constrained solo opponents follow the deck height and roll; their steering algorithm is not replaced. LAN track hash includes bank arrays for the opted-in stage; all other track hashes remain compatible. Stunt Park is one authored loop and an ordered alternate route. [Track elements](TRACK_ELEMENTS.md).

### v0.12.4 — cockpit and visibility

`Cockpit.build` draws the richer static overlay only on car/size change. `draw` composites one alpha surface and dynamic telemetry. `visibility.py` limits small scenery to the drawn ground envelope (visual LOD) and rejects fully hidden camera-space bounds behind a convex opaque road quad; cached terrain ridge checks also apply outside mountain scenes. No general depth buffer, no physics or world changes. [Cockpit design](COCKPIT_DESIGN.md).

![Visibility policy](docs/images/diagrams/road_visibility_0124.svg)

### v0.12.3 — Host race orchestration

`lan_race.py` contains `LanRace`, per-slot `Progress`, `CpuDriver`, gate-clamped rank, and staggered race spawn. `Host` creates CPU slots only after all required humans join. Each 60 Hz LIVE tick beyond the 180-tick countdown gathers remote and local human commands plus CPU analog commands, calls the unchanged `VehicleSession.step`, then observes the actual post-contact poses for ordered directional gate crossing. Rank/finish rows `[slot,lap,gate,finish_ticks_or_null]` travel with state snapshots; clients validate shape, IDs, counts and lap ranges and never compute race authority. A race countdown tick records frozen poses. The race mode/settings are carried in the welcome message. `polyrally.py` renders the same existing vehicle rows with shared standings and next-gate cues; no solo race records are written. Pause/replay freeze race state; restart recreates progress and preserves CPU slots, peer tokens and selections. Archive adds latest result metadata while retaining the historical pose schema. No client prediction or reliable results protocol; the complete result table is repeated with each snapshot.

![Host mixed-race data flow](docs/images/diagrams/lan_race_0123.svg)

The CPU uses existing `rivals.Course` sampling/projection for pure-pursuit steering, speed envelopes based on lookahead curvature/surface and simple following avoidance. It sends normal analog `VehicleCommand`s to the full dynamics; no path-constrained position updates. Only Rallycross race is enabled; existing single-player `RaceField` is untouched. No yaw impulse, recovery, advanced overtaking or loop-driving AI in this release.

### v0.12.2 — Session phases and independent replay cursor

`Host` owns `LIVE`, `PAUSED` and `REPLAY` phases. Only LIVE spends fixed-step budget, increments the simulation tick and appends to `history`. Phase changes clear accumulated time and remote driving commands. Each transition increments `epoch`; host inputs from a remote slot only apply in LIVE and with the current epoch. Client input messages continue to act as authenticated heartbeats when frozen. Snapshots carry `serial`, `epoch`, `phase`, `tick` and authoritative rows. `serial` always increases even while tick is unchanged or reset; phase changes force a snapshot and a 100 ms elapsed-time fallback republishes current state when ticks do not advance. Clients discard old serials/epochs and clear interpolation history on epoch changes; no extrapolation. Version 0.12.2 is required at both live endpoints. UDP state is repeated, not a reliable command stream; host control is local and clients receive the latest complete state.

`ReplayCursor` reads an isolated list of at most 900 frames for instant replay, or the validated full archive for offline playback. The host keeps live rows separate from playback rows; no replay frame feeds back into the simulation or network state. Camera focus is a presentation-only slot index. Returning from I restores the prior phase and P1 view. R in live/paused mode saves the previous rolling archive before replacing `VehicleSession` with a freshly spawned one using the existing configurations; preserves sockets, tokens and slot IDs, resets tick, contact counts and history, advances epoch, and holds PAUSED. Replay, contact and state snapshots use the same existing vehicle row schema; old 0.12.1 archives remain readable. There is no live replay streaming, prediction or automatic reconnect.

![Host phases, snapshots and replay isolation](docs/images/diagrams/lan_session_control_0122.svg)

See [testing](TESTING.md) and [practical LAN test](MULTIPLAYER.md).

### Historical v0.12.1 — LAN Free Drive prototype

One authoritative host and up to three clients. The host selects stage, physics profile, boost policy and exact human slot count. Each participant selects a car, tuning and assist independently; resolution/detail/camera are local. Launch through command-line Host/Join, then select a car in the graphical lobby with 1–7; the host presses Enter when all configured slots are occupied. Existing single-player mode is unchanged. LAN currently supports free drive on Stunt Park II, Speedway II and Rallycross; automatic transmission, keyboard input, no AI, no ranked race or recovery. See [LAN guide](MULTIPLAYER.md) and [testing](TESTING.md).

![Authoritative host and four human slots](docs/images/diagrams/lan_host_plan_0121.svg)

`lan.py` is a transport adapter around `VehicleSession`: Host owns physics and contact resolution, records bounded 60 Hz telemetry, sends state every two ticks; Client submits validated sequenced input and interpolates state with 45 ms buffering. The existing `polyrally.py` renderer consumes a presentation row for the local player and remote vehicle poses; it does not execute solo race logic during LAN. Offline `Playback` reads host archive and interpolates without simulation or sockets. No new runtime dependencies. Current protocol is trusted-LAN only.

![Mass-weighted contact pipeline](docs/images/diagrams/lan_contacts_0121.svg)

### Historical v0.12.0 — Multi-Vehicle Architecture

The normal game remains single-player. The original full driving step is now in `vehicle_dynamics.py`: independent `VehicleState`, `VehicleConfig`, `VehicleCommand`, `step_vehicle()` and presentation events. The existing main loop uses an explicit compatibility bridge for race, recovery, replay, audio and rendering. `surfaces.py` shares the original surface definitions. The headless `vehicle_session.py` manages 1–4 slots at 60 Hz, validates input and returns immutable snapshots; `vehicle_contacts.py` resolves mass-weighted planar contacts using approximate oriented rectangular footprints, bounded separation and a static-obstacle recheck. Loop occupants and vertically separated cars are excluded. No yaw impulse, damage, swept vehicle collision, race state or recovery integration in this new session yet. The normal single-player AI contact path is unchanged.

![Implemented vehicle dynamics and proposed four-player LAN architecture](docs/images/diagrams/multi_vehicle_0120.svg)

LAN, lobby, AI slot filling, client prediction and split-screen are **not implemented**. The next step is an authoritative Host/Join prototype (test two computers first, design for four), followed by 4-player and mixed AI validation. See [Multiplayer](MULTIPLAYER.md) and [Testing](TESTING.md).


The project uses a Pygame software renderer and fixed 60 Hz simulation. v0.10.0 adds single-player races with multiple AI vehicles, persistent ghost telemetry and keyboard driving aids. No GPU library or new runtime dependency was introduced. Historically the player's handling lived in the main loop; v0.12.0 moves its fixed step to `vehicle_dynamics.py`; the AI lateral dynamics are a separate lightweight path follower, not the full player physics model.

```mermaid
flowchart TD
    UI[Menu + procedural artwork] --> Session[polyrally.py session]
    Input[Keyboard / joystick] --> Assist[driving_assist.py]
    Assist --> Session
    Session --> Physics[physics.py drivetrain, 60 Hz]
    Session --> Ground[terrain.py road sampling + heightfield + contacts]
    World[world.py roads, routes, scenery] --> Ground
    Vehicles[vehicles.py specs + meshes] --> Physics
    Body[bodywork.py individual profiles] --> Vehicles
    Vehicles --> Edges[mesh_edges.py feature masks]
    Edges --> Render
    Session --> Race[race.py directional gate checks]
    Session --> Rivals[rivals.py Course / RaceField / Rival]
    Rivals --> Physics
    Rivals --> Replay
    Session --> Ghost[ghost.py persistent best-run frames]
    Ghost --> Replay
    Session --> Replay[replay.py telemetry ring]
    Replay --> Render[Software 3D + camera + HUD]
    Ground --> Render
    World --> Render
    Stunts[stunts.py shared deck / loop] --> Session
    Stunts --> Render
    Scenery[scenery.py cached structures] --> World
    Replay --> Spray[particles.py deterministic spray]
    Spray --> Render
    Vehicles --> Render
    Session --> Audio[audio.py synthesized engine and effects]
```

![Runtime architecture](docs/images/diagrams/runtime.svg)

*Conceptual module/data-flow diagram reconstructed from the current source and earlier design discussions. Player state remains in the session; AI lateral dynamics are deliberately simplified.*

### Terrain and tracks

Roads retain Catmull–Rom curves and precomputed segment and edge data. `terrain.py` builds 64 m road buckets and lazily caches 16 m terrain grid vertices. A road-aware blending function flattens the terrain around roads and creates local hills beyond the shoulders. Off-road contact uses triangle interpolation of the same sampled heights used by rendering, with a small visual offset. Road contact uses exact nearest segment height instead of coarse grid interpolation. Scenery is grounded against the terrain. Arena connectors and secondary roads participate in nearest-road searches. The Speedway bridge is an elevated ordinary road segment over a carved canal; overlapping roads at different heights are still not supported.

```mermaid
flowchart LR
    A[World X/Z] --> B[Nearby segment lookup]
    B --> C{Within road width?}
    C -->|Yes| D[Road surface / elevation / grade]
    C -->|No| E[Triangular height interpolation + off-road surface]
    D --> F[Vehicle contact]
    E --> F
```

### Geometry and rendering

Vehicle geometry uses independent authored station profiles and cabin footprints in bodywork.py, shared lower-shell construction, material boundaries and actual arch cutouts. mesh_edges.py precomputes significant shared-edge masks. Retro Wire uses back-face culling and painter-sorted dark fills before drawing feature edges; Debug Mesh retains dense technical lines. This is approximate hidden-line removal, not a z-buffer. Garage and game use the same geometry. An offline actual mesh projection is included at [docs/vehicle_preview.png](docs/vehicle_preview.png).

The renderer culls terrain cells outside the camera-local range and approximate frustum, caches projected grid vertices per frame, sorts triangles, and uses the existing terrain, road, ordinary prop and vehicle painter passes, with a shared depth-sorted landmark queue for ramp, loop and structure faces. HIGH terrain radius 13 cells (~208 m), LOW 8 (~128 m), with road/prop visibility 460/280 m respectively. Distant hills are still a stylized horizon. HIGH samples at most 20 deterministic wheel-spray particles per frame, blitting cached alpha sprites. Stunt meshes are cached, with a cheaper distant loop and approximate frustum culling. No unbounded particle list. F10 reports measured CPU time per current frame (event handling, physics/audio and drawing, excluding flip/wait) and submitted terrain/road counts, not GPU metrics or guaranteed FPS. F9 allows measuring uncapped headroom. Menu backgrounds are generated on demand and cached by stage and resolution.

![CPU rendering pipeline and three render modes](docs/images/diagrams/render_pipeline.svg)

*Concept diagram: painter sorting remains layered, not a full Z-buffer. The displayed shapes are illustrative.*

### Racing and surfaces

`race.py` defines directional checkpoint planes and segment crossing tests. The default circuit has a single centerline, 20 gates and a finish gate. Ranked Speedway runs require jump landing and loop completion; Morača has 22 directional gates but no mandatory stunts; a sustained deviation outside the course corridor invalidates the record. All seven main single-road competitive routes use directional gates; legacy proximity checks remain on alternate routes. The Stunt Park is a separate free-drive location. Mud polygons are clipped against the same terrain triangles used by height sampling and cached once; physics tests the same 24-sided polygon. Road segment surface colors and grip use the same per-segment data (approximate road-edge geometry at mitered bends).

![Race timing and validation](docs/images/diagrams/race_finish.svg)

*Current flow: later gates can register after a miss, and a forward finish plus sufficient signed progress may end an unranked run. See v0.10.1 race stabilization below.*

### Simulation and replay

Fixed-step budget 60 Hz, maximum six catch-up ticks per frame. Single-player state still lives mostly in main; input and longitudinal helpers are separated. E changes target speed/tune without resetting state. Above the new target, speed decays rather than snapping. Ctrl + Up (legacy B) adds limited acceleration and energy use. Replay includes tune and an immutable tuple of independent opponent or ghost poses in each telemetry frame; live state is retained while replay pauses simulation. Scores, boost HUD and audio effects are not fully historical replay channels.

### Multi-vehicle architecture

```mermaid
flowchart LR
    A[Fixed 60 Hz tick] --> P[Existing player state]
    A --> F[RaceField]
    F --> R1[Rival 1]
    F --> R2[Rival 2]
    F --> R3[Rival 3]
    P --> D[Shared longitudinal drivetrain]
    R1 --> D
    R2 --> D
    R3 --> D
    P --> S[Snapshot]
    F --> S
    G[Persistent ghost frames] --> S
    S --> Q[Vehicle painter queue]
    S --> V[Replay ring]
```

`Course` builds cumulative arc lengths for the cached main road segments. `Rival` stores distance, speed, gear, lane, steering, wheel angle, stunt/airborne state and finish timestamp; `RaceField` steps each car at 60 Hz with a common clock, taking traffic snapshots first. Target speed depends on lookahead curvature, grip, stock top speed and pace factor. Rivals use the shared longitudinal force and automatic gearbox functions, but follow a constrained road path rather than independently solving lateral slip/contact; simple following and lane changes are approximations. Loop/ramp poses use the existing helpers. Ranking uses road progress capped by the next checkpoint and exact finish timestamps. A bounded local contact response pushes/damps the player against a nearby rival ellipse; AI remains path-constrained.

Vehicle meshes share a depth-sorted queue; per-car distance/frustum rejection, lower body/wheel LOD at range, and max three rivals bound added cost. Ghost is a cyan feature-edge outline, never a physical collider. The queue is not integrated into the global terrain/landmark painter. Replay stores player and other-car poses at the same fixed ticks and freezes live AI during playback. The existing five-minute ring limits ghost recording length. Ghost file names hash the full configuration key, compressed JSON stores only the player telemetry. Record namespace `0101` preserves older records separately.

`terrain.validate_scenery` checks passive scenery footprints against all road segments at load time (conservative bounding circle plus margin). Intentional gates, cones, rails and driveable structures are excluded. Invalid props are removed before grounding and solid generation. This is not a comprehensive mesh-intersection audit.

### Limitations

Painter sorting is per layer, so complex occlusion and terrain/road overlap can be wrong. Collision is approximate circular overlap against selected props, not swept or mesh collision; cones do not move. Ramp and loop geometry remain northbound, and loops use an assisted path. Water is visual/terrain treatment, not buoyancy or a true water simulation. No independent wheel suspension, fully unified player/AI state abstraction, symmetric rigid-body car-to-car collision, overlapping road/deck layers, network or track editor. Tunnel/bridge car occlusion remains approximate and bridge rail contact is approximate. Actual SDL performance must be measured locally.

### Scenic additions

`terrain.py` provides a winding canyon river distance and piecewise coastal shoreline, used both to shape terrain and select its rendered water/rock color. `scenery.py` adds oriented roadside rails and gabled houses; the new canyon bridge uses deeper piers. `stunts.py` supplies common left-to-right guided geometry and optional repeat branch. LOD loop meshes are cached. Landmark sorting is only partial scene occlusion; cars and other objects still render separately.

### v0.10.1 race stabilization

`race.FinishProgress` accumulates signed local arc-length deltas, rejecting projection discontinuities and suspending during guided loops/off-corridor travel. `next_crossed_gate` recognizes later gates and counts skipped gates as unranked. A forward finish crossing is required, plus all gates in order or 65% of the intended lap length. First lap measures from spawn; later laps measure a complete circuit. The finish timestamp and result validity are latched; the AI field continues while other cars finish. Quick Race uses a three-second fixed-tick countdown, excludes countdown frames from replay and starts player/AI clocks simultaneously. `RaceField.results` lists finished and still-racing rivals.

`stunts.loop_wrong_entry` is a swept approach-plane test, not a complete mesh collider. It excludes valid left entries and airborne overflight. `scenery.fit_bridge` derives top/sides/underside from the cached road edges and generates approximate rail solids. Road pass renders the opaque top; supports and culled lower shell are painted before the road when viewed from above. Rail rendering remains in the landmark pass. Debug Mesh intentionally exposes geometry.

Player-to-rival contact uses a height-gated ellipse; removes inward relative velocity and damps player velocity. It does not impart momentum to AI. Player projection is included in the AI traffic snapshot. Finished rivals decelerate toward staggered runoff positions; open routes extrapolate a short distance past the endpoint with terrain height. No new dependencies or player handling changes.

### v0.10.2 visual feedback layer

`cockpit.py` builds one cached alpha overlay keyed by resolution and vehicle, with reusable text surfaces and live gauge/wheel primitives. The seven themes use original geometry and generic period-inspired design, not licensed photographs or exact manufacturer interiors. The F1 overlay is drawn after weather and collision FX, before HUD. No full 3D cabin or functional rearview render. `impact_fx.py` records at most one event per fixed tick in optional replay field 15, preserving fields 0–14 and ghost serialization. The renderer scans at most 48 ticks and two events; up to five smoke sprites and six sparks per event, with short damped camera shake for F1/F2 outside loop rotations. Existing collision/audio behavior is unchanged. Haze blends distant terrain, road and spruce/mountain colors toward the sky; no volumetric pass. HIGH/Solid enables impact particles, LOW and wire modes omit them. The 0101 record namespace remains compatible.

![Contact and replay feedback](docs/images/diagrams/impact_feedback.svg)

*Conceptual flow for the implemented cosmetic feedback; no structural damage simulation.*

### v0.10.3 cockpit animation

`cockpit.gear_position` maps the current five/six-speed gearbox to a stylized H-pattern. `gear_motion` scans at most nine previous 60 Hz telemetry frames for a gear transition and reconstructs release, neutral cross-gate, and engagement phases. The fractional replay cursor controls phase, so pausing or reversing does not advance a render-clock animation. No additional replay fields or persistent state are needed. Very rapid consecutive changes restart from the previous discrete gear position rather than solving a continuous mechanical linkage. Static fascia and console are cached; boot, shaft, knob and live low-range lever use a bounded number of primitives. Low-range replay history is not recorded; its lever reflects the live setting, as the previous LOW indicator did. In the original layout F1 replay controls moved into the upper HUD area; v0.13.3 anchors them near the lower windshield edge.

### 0.10.4 render hotfix

Box edge rendering uses the same camera-space vertices (`q_c`) as near-plane polygon clipping. Static non-quad polygons use their actual edge count; quads retain selective edges. Structure LOD selects by `prop_d2`, not an unrelated loop variable. No changes to simulation, audio, input or replay format.

### 0.10.5 documentation edition

No runtime architecture changes. New SVG diagrams are editable documentation assets, not loaded by the game. Historical source/preview files remain at their existing paths to preserve overlay upgrades. See the [illustration index](docs/images/README.md).

### 0.10.6 mountain content revision

Only mountain/canyon centerlines and their derived data change. `world.py` rebuilds gates, road edges, surface indexing, terrain buckets, scenery, bridge fitting and TV placements. The first canyon portal corridor is held flat and centered before blending into the climb; both portals and the bridge retain their original positions. Roadside rail face edges are sampled against the road corridor at load time; unsafe beams are omitted. The revised stages set `route_revision=0106`, used in the record and ghost key; other stages retain `0101`. Existing dynamics, AI and collision algorithms, audio and replay formats are unchanged. The cockpit pitch follows a clamped fraction of pitch on these two stages; chase and TV view clearance uses existing terrain height queries. No new per-frame scenery pass.

![Road geometry revision](docs/images/diagrams/mountain_redesign.svg)


### 0.10.7 — Trail subsystem

`world._extreme_trail` defines a separate stage, explicit ford-bed profile, bank angles, road surfaces and directional gates. `terrain.road_info` interpolates the bank and crossfall contact height; the renderer uses the same road edges and bank angles. `trail.py` contains the pure-Python depth, gearing, traction, retard and horizontal polygon-clipping functions. The main loop selects the new rules only when `stage['trail']` is true. The ford draws a flat opaque water deck and clips submerged portions of car polygons in Solid/Retro Wire; Debug Mesh intentionally exposes geometry. Water spray uses the existing replay telemetry surface key and bounded sprite budget; synthesized splash audio is cached at initialization. RaceField is not instantiated; the existing FinishProgress and records code handle solo timing, with new `0107` keys. No format changes for existing replay/ghost files. Intentional rock slalom props are exempt from passive-scenery clearance and use the existing approximate circle collision; all other passive scenery is still checked.

![Implemented trail geometry](docs/images/diagrams/trail_geometry.svg)

### 0.10.8 presentation and CPU budget

![Interpolation, visibility and LOD](docs/images/diagrams/presentation_budget.svg)

`render_perf.py` stores only presentation snapshots; the main loop retains the previous fixed tick and restores authoritative state after drawing. Render alpha is the accumulator fraction; replay interpolates between stored frames with shortest-arc orientation and a discontinuity guard. At most one physics tick of presentation latency is introduced. Chase-camera smoothing uses the interpolated target; TV cuts remain intentional. Race ranking, contacts and recordings use authoritative state.

Road segment bounds and passive scenery bounds are prepared at load time. A conservative camera-space sphere test rejects outside geometry; complex landmarks retain their prior rendering path. `vehicle_lod.py` builds 20-face simplified bodies from the existing authored profiles; screen-size LOD selection has hysteresis. Player body detail is retained, rivals use smaller meshes and 6-sided wheels at medium/far range. Shared body vertices are transformed once per actor/frame. Far wheels omit hubs and spin animation. Static overview minimaps, bounded HUD text surfaces and terrain cell colors are cached; moving free-drive radar remains dynamic. No GPU depth buffer or general painter-order rewrite.

F10 monitors start-to-start frame time (180 samples, refreshed every 15 frames), P95 and reciprocal mean of the slowest 1% of frames; previous-frame CPU timings cover simulation/audio, camera, ground, road, scenery/early FX, cars, remaining FX/HUD and display flip. Cap wait is included in frame time, not component timings. Timing output is diagnostic, not a hardware benchmark.

### 0.10.9 Performance II

![Static road vertices, shared camera projection and palette cache](docs/images/diagrams/performance_geometry.svg)

Road deck vertices (including bank and ford variants) are immutable load-time data; projection is cached per frame and camera. Shared landmark vertices are similarly transformed once per draw batch. Road segments sort by camera-space center depth rather than radial distance; the ordering is still approximate, and separate terrain/road/scenery/car queues remain. Near clipping retains original geometry and uses a shorter all-front path. The bounded 4,096-entry fog palette cache quantizes distance in 2 m bands, with at most one RGB level deviation at the currently used strengths. No Z-buffer or VSync change.

![Audio stream and timing instrumentation](docs/images/diagrams/performance_audio.svg)

The existing phase-accumulating PCM engine retains the same chunk size and mixer scheduling. Frequency scale, phase scale, grit coefficients and gain move outside the sample loop. Audio service time excludes event effects dispatched during simulation. F10 reports cumulative unexpected engine-channel restarts (excluding first startup and intentional mute/pause), CPU component sum and current-frame road projection cache hits. Component timings are from the previous frame, and start-to-start metrics include cap wait. No thread or new runtime dependency.

### v0.11.1 — Racing Intelligence & Spatial Audio

`spatial_audio.py` prebuilds 84 short stereo loops at startup (seven vehicles × 12 RPM bands). Three reserved rival channels use distance attenuation, equal-power panning, bounded radial Doppler and hysteretic pitch bands; no additional continuous per-sample opponent synthesis. Player mono PCM is duplicated into stereo; mixer 22,050 Hz, signed 16-bit, two channels. The replay stores rival speed and gear in optional field 16, preserving earlier pose indices. Ghosts do not produce opponent sound; paused/reverse replay mutes rivals. Listener is the active camera; player/chase velocity is approximated from player motion. F10 includes rival audio service. `RaceField` adjusts pace and lookahead, commits passing lanes for a short interval, checks traffic behind/ahead and adds a bounded longitudinal speed response to player contact. AI still follows constrained paths: no full rigid-body solver, AI-to-AI contact, random mistakes or new grid layout. Quick Race records include difficulty and revision 0111; solo keys unchanged.

![Rival decision and spatial sound pipeline (schematic).](docs/images/diagrams/racing_spatial_audio.svg)

*Rival decision and spatial sound pipeline (schematic). Not a screenshot.*

### v0.11.2 — Cinematic Replay & Racing Atmosphere

`broadcast.py` selects one camera per frame. Live F3 uses trackside shots with hysteresis; replay uses replay time to hold a shot for about three seconds and chooses a stunt, battle, aerial or trackside composition from the recorded player and rival poses. Battle targets a nearby rival and the player, not a computed race leader. Camera cuts are intentional; within a shot pan and zoom are filtered. Terrain clearance is checked on shot selection and for moving aerial/stunt cameras. Pause freezes the director, rewind uses the recorded cursor and resets the shot on discontinuity. F1/F2/F4 remain manual. F12 captures the completed single frame via SDL PNG saving (including HUD); menu capture saves the last drawn menu frame. Capture is synchronous and may cause one frame-time spike. No new simulation or replay storage format.

![Single-view broadcast director and capture pipeline (schematic).](docs/images/diagrams/broadcast_cameras.svg)

*Single-view broadcast director and capture pipeline (schematic). Not a screenshot.*

### v0.11.3 — Presentation assets and visual polish

`visual_design.py` provides resolution-dependent panel geometry, route projection and load-time advisory sign selection. `menu_art.py` generates stage-themed original landscapes and thumbnails. The menu caches background surfaces (bounded), route thumbnails (18 entries), text (256 entries), and translucent garage panels by dimensions. A route thumbnail uses all authored roads and the main route's start/finish; its displayed length is the primary road's horizontal centerline length, not a race timing distance. No extra 3D pass is introduced.

Mountain signs are placed only after the existing clearance and ground preparation passes. Candidate bends use a signed heading difference over sampled centerline points; the sign is placed on the approach side, outside every road corridor, with clearance from existing scenery and terrain height checks. A sign is three polygons, one-sided and distance-limited to 140 m in the existing scenery pass; no new collision primitives. The painter renderer remains approximate.

![Menu landscape and route art generated from code](docs/images/previews/menu_landscapes.png)

![Broadcast design storyboard](docs/images/concepts/broadcast_storyboard.svg)

![Listener-relative audio concept](docs/images/concepts/spatial_audio_concept.svg)

The last two are conceptual illustrations. The engineering figures are available as SVG and PNG: [broadcast](docs/images/previews/broadcast_cameras.png), [audio](docs/images/previews/racing_spatial_audio.png).

### v0.11.4 — HUD, visibility and stability

![Road top-face visibility and terrain frustum rejection](docs/images/diagrams/road_visibility.svg)

`stability.py` provides per-vertex camera-space outcodes, upward road plane equations, and a bounded CSV capture. Each shared terrain vertex is projected and assigned an outcode once per frame. A triangle is omitted before color lookup, sorting and rasterization only when all three vertices share an outside frustum plane. Crossing triangles remain. Terrain sampling and collision surfaces are unchanged; this is not a new terrain LOD or occlusion buffer.

Ordinary road segments are rejected from below when the camera lies below both upward-facing triangle planes (5 cm tolerance). Bridge decks, water surfaces and Debug Mesh are exempt. Mountain/trail cockpit, chase and helicopter cameras receive local road/terrain clearance; broadcast retains its existing terrain-aware camera logic. This addresses double-sided road decks, but cannot guarantee correct occlusion behind hills with the painter renderer. A future depth-aware solution may be needed.

![HUD and frame timing](docs/images/diagrams/hud_stability.svg)

Engine streaming uses 1,323 samples (60 ms at 22,050 Hz) and primes a second queued block at startup and unexpected restart. The synthesizer formula and opponent audio are unchanged; increased buffering trades latency for tolerance of frame stalls. Actual mixer continuity must be checked locally. F11 records per-frame measurements in memory, flushing on explicit stop, menu return, limit or exit. Capture has no new dependency.

### v0.11.5 — World integrity and reusable stunt coordinates

![Road / terrain and collider architecture](docs/images/diagrams/world_integrity.svg)

`world_integrity.py` provides cached shoulder construction, conservative ordinary road coverage and terrain occlusion, collision outline iteration and recovery state. `terrain.collide` resolves circular authored solids and building AABBs. Recovery is evaluated before the physics/gate step; no teleport segment is passed to the gate crossing logic. Stunt local coordinates rotate mesh and contact queries about the entry pivot, retaining the original zero-yaw values. See [World integrity](WORLD_INTEGRITY.md) for details and known painter limitations. [LAN design](MULTIPLAYER.md) describes the future shared simulation boundary, not present functionality.

### v0.11.6 — Expanded stage content

![Speedway II, Stunt Park II and Extreme Trail II — actual authored routes and programmed pace](docs/images/diagrams/expansion_layouts.svg)

`world.py` adds southbound ramps/loop using the same local-world transform from v0.11.5. `race.circuit_gates` accepts an optional placement predicate to avoid ramp/loop footprints and nominal landing zones. `stunts.mesh_bound` caches a conservative bound for each stunt mesh; the renderer rejects out-of-frustum structures before processing their faces. `approaching_loop` uses local position and heading for either direction. `trail.sector_pacing` is confined to the technical trial; ordinary vehicle dynamics are unchanged. Existing Painter ordering and physical terrain limitations remain.

### v0.11.7 — Reusable authored rally stages

`rally_redesign.py` supplies three stage dictionaries using the shared spline, prepared road, native surface and scenery systems. It reuses the oriented ramp geometry/contact/launch path; gravel material only changes face colors. Directional gates and static collision lists use the existing initialization path. Coast and lake shore definitions keep roads dry and filter water-side prop centers at load time. The coastal route now uses the established mountain shoulder, visibility and camera treatment; no per-frame new world subsystem or dependency. `physics.py`, `vehicles.py`, `rivals.py` and audio modules are unchanged.

![Historical Rallycross and Skadar routes and elevations (retired coastal panel omitted)](docs/images/diagrams/rally_redesign_0117.svg)


### v0.11.8 — Mountain static-scene composition

`mountain_world.py` builds a local corridor mesh once at world load. The existing 16 m grid is clipped against the deck/3 m shoulder footprints, with area-preserving convex merging of coplanar pieces; the outer ribbon samples all grid triangle boundaries. Bridge decks are excluded. `terrain.py` retains `coarse_height_at` and blends the physical roadside height locally using the road projection. `ScenePainter` queues projected ground faces, grouped road markings, and scenery/structure faces for stable far-to-near ordering only on the three mountain stages. Other stages use immediate drawing. Fixed four-face spruce geometry replaces crossed flat silhouettes on these stages. This is approximate painter ordering, not a depth buffer; car/effect passes are still separate. The F10 Scenery time includes the shared raster flush.

![Actual clipped Lovcen road corridor](docs/images/diagrams/mountain_corridor_0118.svg)

![Mountain route and elevation comparison](docs/images/diagrams/mountain_refinement_0118.svg)

See [World integrity](WORLD_INTEGRITY.md) and [Testing](TESTING.md).

### v0.11.9 — Presentation work reduction

![Cached geometry, frustum rejection and static painter with measured CPU timings](docs/images/diagrams/performance_polish_0119.svg)

Static structural mesh bounds enclose both detailed and distant faces plus bridge shell/piers. Fixed mountain spruces cache their original four triangles and plane coefficients; facing decisions use the same oriented face normals. Static face transformation caches outcodes as well as camera coordinates; bitwise AND discards only polygons fully outside a common conservative plane. Terrain points cache the projected screen position within the frame; near-clipped faces use the original clipping path. The mountain `ScenePainter` performs the single global static depth sort, avoiding an earlier redundant landmark sort. No terrain simplification or distance cut was added. Rock faces and mud overlays receive camera-depth keys instead of a shared object or stale key. These are still centroid-based depth approximations, not a per-pixel depth test; dynamic vehicles retain a separate pass.

F11 metadata is collected only during capture. Rows retain old fields and append version/session/route/car/profile, resolution/render mode, cap, replay flag, position and speed. The analyzer groups contiguous configurations, excludes tagged F12 frames by default and reports average FPS, P95/P99, 1% low and long-frame counts. See [Testing](TESTING.md).
