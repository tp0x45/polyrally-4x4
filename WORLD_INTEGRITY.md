# World Integrity & Recovery — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Current world model

Road and terrain queries, sampled stunt surfaces and approximate colliders drive physical contact. Cached scenery and terrain clipping reduce visual/physical mismatches; the painter renderer is approximate and does not guarantee perfect occlusion. Solo and LAN support recovery, with host authority and time penalties in LAN races. See [Manual](MANUAL.md) and [Multiplayer](MULTIPLAYER.md) for controls and rules.

## Historical design and implementation notes

### v0.13.0 status

Lazy road-occluder preparation preserves the conservative visibility predicate; no terrain or collider changes. Repeated static audit matches v0.12.6; approximate painter and remaining terrain discrepancies need real SDL review. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

### v0.12.7 — multiplayer recovery

`SlotRecovery` uses the existing `safe_pose` checks at 4 Hz. Anchors carry authoritative lap/gate/distance markers and the original spawn is a fallback. Restore checks traffic clearance (5.5 m horizontal, 2.5 m vertical), two-second cooldown, live state and unfinished driver; no gate sweep on teleport tick. Grounded lost detection uses existing 45 m race / 85 m free thresholds for two seconds; CPU stalled under 0.7 m/s for five seconds can also request restore. Recovery may roll checkpoint or lap progress back; adds five seconds in Quick Race, none in Free Drive. If no safe unoccupied anchor exists, recovery fails without teleporting. Nonfinite or unbounded state that cannot recover ends the session. No changes to geometry or solo recovery.

### v0.12.6 — coast and roadside landmarks

Coastal GP uses the same clipped terrain corridor as the mountain stages, with structural bridge segments exempt from ordinary terrain blending. Tunnel walls have approximate circle contacts, spaced at 2 m; no collision across the opening. New landmark footprints have at least 7 m additional road clearance, are checked against existing props and water areas, and ground to the cached heightfield. The 723 audited props have zero unexpected road-corridor overlaps; intentional structural and trail obstacles are excluded from this count. The new road has zero sampled physical terrain intrusion. This does not prove perfect visual occlusion: painter sorting remains approximate. Existing world integrity and recovery behavior is unchanged.

### v0.12.5 — bank-aware deck and ground

The Speedway uses the existing corridor clipping pipeline with bank-aware deck edges and matching precomputed shoulder ribbons. The physical local road bed follows signed crossfall, not a flat centerline. Bridge segments remain excluded from corridor cuts. The Park has no crossing roads and a flat road deck. Static audit sampled zero Speedway terrain intrusion and 0.005 m maximum Park intrusion; not proof of perfect visibility. Painter ordering is approximate, and CPU cost of the expanded corridor needs real driving measurements. [Audit data](docs/data/world_audit_v0_12_5.json).

### v0.12.4 — distant scenery

Small grounded props outside the rendered ground envelope are hidden (LOD only; colliders unchanged). A solid road quad can hide an entire distant bound if every projected corner is inside and the entire bound is farther than every quad vertex. Partial intersections, near-plane cases and structural/navigation props are retained. Cached terrain occlusion extends to ordinary stages. Debug mesh bypasses these new prop checks. This reduces a class of apparent floating/under-road objects; not a guaranteed fix for the reported view.

![Visibility schematic](docs/images/diagrams/road_visibility_0124.svg)

### v0.12.3 status

LAN Quick Race observes gates after the authoritative physical step and contact resolution. No geometry changes, no LAN recovery yet. If a vehicle gets stuck, use host R and F5; the old race is archived and restarted. AI navigation is preliminary.

### Historical v0.12.2 status

No changes to world geometry or collision/recovery algorithms. LAN R now restarts every vehicle at its original spawn and holds the session paused until host F5; individual U recovery is not supported yet. See [LAN guide](MULTIPLAYER.md).

### Historical v0.12.1 status

No world geometry, single-player collision or recovery changes. The LAN prototype uses shared static collision checks and symmetric vehicle contacts, but not recovery. An off-track LAN player must leave/rehost if stranded. See [LAN guide](MULTIPLAYER.md).

### Historical v0.12.0 status

The existing driving step is extracted into `vehicle_dynamics.py` and used by single player. A separate headless four-slot simulator and symmetric planar contact model prepare LAN. Stage geometry, normal single-player controls, legacy AI, records and audio remain unchanged. No playable multiplayer yet. See [Architecture](ARCHITECTURE.md) and [Multiplayer](MULTIPLAYER.md). Earlier release notes below are historical.


### Purpose and evidence

Playtesting identified occasional occlusion artifacts, exposed road undersides and recovery difficulties. The v0.11.5 changes addressed world presentation and recovery without changing drivetrain, steering, lateral slip, gearing or road coordinates.

![Road, terrain, collider and conservative occlusion concepts](docs/images/diagrams/world_integrity.svg)

### Implemented in this release

- Durmitor, Lovćen and Morača: precomputed two-sided shoulder ribbons join the cached road deck edges to the sampled coarse terrain beyond the road. Structural bridge spans are exempt. Both HIGH and LOW Solid modes use them; wire modes remain diagnostic. Ordinary mountain roads are clipped conservatively to the ground coverage envelope, so distant unsupported road polygons are no longer deliberately drawn hundreds of metres beyond the terrain mesh. This shortens the visible road range. Previous top-face rejection remains active.
- Mountain camera clearance now also includes Lovćen. Small bounded scenery can be skipped when the existing cached heightfield proves that a complete conservative bounding volume is obscured by terrain; uncertain cases stay visible. Props are sorted by camera depth rather than radial distance. No new per-pixel depth buffer or general polygon intersection solver is included.
- Building colliders match their rendered axis-aligned width and depth. Rock/cone contacts and authored bridge solids retain their existing circular approximation; trees and advisory signs remain decorative. Roadside rails are still generally decorative, not a complete containment barrier. Clearance checks still use the conservative enclosing circle plus margin. J toggles pink debug footprints within 120 m (including deliberate obstacles); this is an overlay, not a new collision mode.
- The physical 16 m grid, road heights, routes, gate positions and stunt placements are unchanged. The static audit intentionally reports remaining terrain/road mismatch; shoulder ribbons are visual transitions and do not eliminate every physical discontinuity. Tight crests, intersections and partial object occlusion still require local testing. A true integrated mesh or depth buffer is a possible subsequent experiment only if needed.

### Recovery

![Recovery and safe anchor flow](docs/images/diagrams/vehicle_recovery.svg)

At 4 Hz, `Recovery` checks proximity and remembers up to 32 recent grounded interior poses at least 3 m apart. It excludes ford surfaces, jump/loop zones, and positions too close to colliders. U requests a return to the most recent clear anchor or the original spawn; a blocked anchor is skipped. If every candidate is occupied, recovery waits for space (invalid numeric state can fall back to an anchor to prevent a crash). The chosen anchor clears newer history, zeroes motion and resets assist, loop and camera state. Small excursions remain possible. In timed routes a sustained lost condition (roughly 45 m from the road, or outside the road index) triggers recovery after about 2 s once grounded. Free Drive allows a wider area, up to roughly 85 m where the index has coverage. Extreme bounds or invalid state force a recovery request. These are gameplay thresholds, not real-world boundaries.

Timed recovery adds 5 seconds to player stage time and marks the run UNRANKED: no new best record or ghost. The AI clock is not advanced artificially; race placing remains provisional for an invalid run. Free Drive has no timing penalty. Recovery preserves the current lap and gate count, bypasses the movement/gate step for the teleport and clears the projected progress anchor. R still restarts the entire session. An anchor is a safe road location, not a checkpoint restore or perfect rescue from every obstacle. In particular, a player stuck near the course can request U manually rather than triggering an unsolicited reset.

### Orientation foundation

![Reusable ramp orientations](docs/images/diagrams/oriented_stunts.svg)

`stunts.py` retains legacy local fields and adds optional `yaw` in radians. A positive angle rotates +Z towards +X about the ramp start or loop entry pivot. Meshes, local ramp sampling, exit crossing, longitudinal launch velocity, loop entry/pose and player guided heading use the same transform. Route-following rivals use the local ramp sampling and loop heading. Replay stores the resulting world pose. Existing elements retain yaw zero. Synthetic tests cover 0°, oblique, 90° and 180° placements; actual new rotated placements, gates, AI approach alignment and runway design are reserved for Speedway II. The current circuit gate authoring and preview scripts still assume the original layout; update them for new layouts before release.

### Reproducible static audit

Run `python tools/track_audit.py --simulate --json docs/data/world_audit_v0_11_5.json`. The bundled [JSON result](docs/data/world_audit_v0_11_5.json) reports the main road length, slope, approximate tightest curvature, scenery clearance, ordinary road/ground discrepancy (bridge spans and water excluded), potential recovery anchors and ordered strict gates. Multi-road alternate routes require manual assessment. Counts are samples, not a guarantee of collision-free dynamic driving. Intentional obstacle courses, bridge/rail solids and gates need separate checks. All nine stages report zero unintended passive scenery intrusions under the existing clearance rule.

### Local acceptance

Drive Lovćen and Durmitor through crests in F1/F2/F3/F4. Inspect suspected houses with J and use F12 to document a problem. Test a gentle off-road excursion, a long departure, U in a safe straight, U during an uncompleted stunt, and U with traffic nearby. Check that no checkpoint advances on the teleport, the run is UNRANKED and no record is written. Toggle F8 and V, verify bridges/ford and use F10/F11 for frame-time comparisons. Full SDL rendering, collision feel and gameplay acceptance remain pending.

### v0.11.6

Recovery, building colliders, shoulder generation and conservative terrain occlusion are unchanged. Stunt meshes now carry cached world-space bounds; rotated stunt approach messages use local coordinates. Updated [audit](docs/data/world_audit_v0_11_6.json) covers all nine stages. Existing terrain limitations remain, notably the Lovćen physical heightfield mismatch. Additional stunt gates are deliberately outside nominal launch/loop zones; this is not a full dynamic swept-contact guarantee.

### v0.11.7 — New rally corridors

The three revised stages reuse scenery clearance, recovery anchors and collision footprints. Sampled road/shoulder positions remain outside authored lake and coast water boundaries. Coastal road uses the existing mountain presentation treatment, not a new depth buffer. The largest audited physical terrain intrusion on the unchanged Lovćen remains 1.15 m; it is a priority for the next mountain pass. See [audit](docs/data/world_audit_v0_11_7.json) and [Testing](TESTING.md).


### v0.11.8 — Road corridor and static-scene depth

![Actual clipped Lovcen road corridor](docs/images/diagrams/mountain_corridor_0118.svg)

Clip the coarse terrain in the deck/shoulder footprint at load time rather than increasing resolution everywhere. Ordinary mountain roadbed is blended locally to 0.12 m below the projected road; visual shoulder boundaries follow the coarse triangle intersections. Keep bridge/river terrain independent. The old raw coarse field is still available for sampling. All remaining cut-cell polygons stay in the original coarse triangle planes; merge only coplanar convex pieces without adding area. A static painter queue interleaves terrain, road segments and scenery by camera depth. Fixed world-space spruce shapes and a wider scenery clearance margin (3.2 m) reduce potential ambiguous overlaps. The painter remains approximate: intersecting projected surfaces, cars/effects and bridge transitions may still show anomalies. No claim of a complete visual fix without local SDL testing.

| Stage | Sampled intrusion v0.11.7 | v0.11.8 |
|---|---:|---:|
| Durmitor | 0.506 m | 0 m |
| Lovcen | 1.150 m | 0 m |
| Moraca | 0.433 m | 0 m |

This compares the physical ground query on ordinary sampled road points, not pixels. Moraca retains an audited 2.677 m ground gap around structural transitions; main bridge is intentionally elevated. See [new audit](docs/data/world_audit_v0_11_8.json), [Testing](TESTING.md).

### v0.11.9 — Preserve the conformed world

The v0.11.8 road cuts, physical terrain queries, shoulder geometry, static scenery positions and collision footprints are unchanged. Structural bounds and static vertex outcodes reject offscreen work; cached spruce planes do not move trees. Terrain screen coordinates are reused and the shared static painter is retained. Rocks now use individual face depth and mountain mud overlays their own depth rather than a stale queue key. These are targeted presentation changes, not complete terrain/vehicle occlusion. The previous numerical clearance audit remains applicable because the world modules are identical. See [Testing](TESTING.md) and the [presentation figure](docs/images/diagrams/performance_polish_0119.svg).
