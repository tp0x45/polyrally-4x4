# Vehicles — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Current vehicles

Seven stylized cars are selectable in solo and LAN: Duster, Panda, Niva, Defender, Yugo, Golf II and Samurai. Vehicle-specific meshes, gameplay parameters, stock/rally tuning and cached cockpit overlays are defined in the code. Solo opponents use constrained path-following; LAN opponents share full player dynamics. FWD vehicles do not support the 4WD lock/low-range controls. See [Cockpit design](COCKPIT_DESIGN.md) for the current interiors.

## Historical design and implementation notes

### v0.13.0 status

All seven vehicle models, physical parameters and cockpit graphics retained. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

### v0.12.7 status

All seven vehicle models, handling and cockpit art are unchanged; each may be selected independently in the LAN setup and lobby. CPU and human share the same full physical step. Recovery preserves boost and earned stunt flags/score.

### v0.12.6 status

All seven models, cockpit artwork, base vehicle dynamics, traction, tuning and bank response are unchanged. Coastal GP is available to every car; the existing solo AI uses its route normally.

### v0.12.5 status

Seven vehicles and their drivetrain, cockpit and flat-road handling parameters are unchanged. Opt-in Speedway banking adds an approximate surface force and orientation adjustment; no new car or suspension model. See [Physics](PHYSICS.md).

### v0.12.4 cabin presentation

All seven cars retain their previous mechanical parameters. See [Cockpit 2.0](COCKPIT_DESIGN.md) for new cabin art.

### v0.12.3 status

All seven models and physics parameters remain unchanged. LAN CPU drivers choose unused stock models where possible, with the same full vehicle dynamics as humans. Humans continue to choose their own car/tuning/assist.

### Historical v0.12.2 status

All seven definitions unchanged. Host restart preserves each participant’s selected vehicle/tuning/assist. Tab in instant/offline replay follows the selected vehicle and its own cockpit and mesh. See [LAN guide](MULTIPLAYER.md).

### v0.12.1 status

All seven vehicle definitions are unchanged. Each LAN participant can select their own model in the lobby (1–7) and set tuning and assist flags locally; automatic transmission only for this prototype. See [LAN guide](MULTIPLAYER.md).

### Historical v0.12.0 status

The existing driving step is extracted into `vehicle_dynamics.py` and used by single player. A separate headless four-slot simulator and symmetric planar contact model prepare LAN. Stage geometry, normal single-player controls, legacy AI, records and audio remain unchanged. No playable multiplayer yet. See [Architecture](ARCHITECTURE.md) and [Multiplayer](MULTIPLAYER.md). Earlier release notes below are historical.


The same procedural mesh is drawn in garage, chase, TV and helicopter views. Models are original stylized approximations, not manufacturer CAD or exact replicas. Parameters are gameplay estimates rather than homologated vehicle specifications.

| Key | Vehicle | Drive |
|---|---|---|
| 1 | Dacia Duster II | 4WD |
| 2 | Fiat Panda 4x4 | 4WD |
| 3 | Lada Niva | 4WD |
| 4 | Defender 90 | 4WD |
| 5 | Zastava Yugo 55 Rally | FWD |
| 6 | Volkswagen Golf II Rally | FWD |
| 7 | Suzuki Samurai SJ413 | 4WD |

`vehicles.py` defines `VEHICLES`, `VEHICLE_ORDER`, palette/material tags and wheels. `bodywork.py` contains seven independently authored body station and cabin profiles. The common construction helpers create broad upper surfaces, actual side arch openings and glass panels with body-colored pillars. Distinct fascia, roof, wheelbase, lights and spare tyres differentiate models. The Duster defaults to glacier white with dark bumpers and arches, with reduced rear lamp area. Yugo and Golf roof/pillar profiles are refined without increasing polygon count. LOW suppresses detail overlays. `mesh_edges.py` caches feature edge masks to suppress shared coplanar edges; Retro Wire uses approximate hidden-line removal. Wheels use 8 or 12 segments. FWD disables traction lock/low-range controls; detailed front/rear torque distribution is not simulated yet.

![Actual model projections](docs/vehicle_preview.png)

The preview uses the same mesh, transform, projection and shading functions as the game with an offline drawing backend. It is not a screenshot. The silhouettes remain intentionally angular and approximate; the Duster is not an exact production model. Further model-specific refinement depends on player feedback. Regenerate the preview using `python tools/preview_meshes.py` (optional Pillow dependency, not required to run the game).

No vehicle mesh or physical parameter changes in 0.9.9 or 0.10.0; previous silhouettes, white Duster and engine character are intentionally retained.

In v0.10.0, AI rivals reused the seven model meshes, stock drivetrains and palettes, with distance-based LOD. Only player engine audio was synthesized at that time; opponent spatial audio was added in v0.11.1.

No changes to vehicle meshes, engine synthesis or drivetrain parameters in v0.10.1. New approximate player-to-AI contact uses the existing vehicle track dimensions; opponent engines remain stock and player engine audio remains the only engine audio.

![Vehicle silhouette design intent](docs/images/concepts/vehicle_silhouettes.svg)

*Original reconstructed concept sketch. It explains the art direction, not the actual mesh or measured factory proportions. Compare the actual mesh preview above.*

### Cockpit themes (0.10.2)

Duster uses rounded vents and binnacle; Panda and Yugo have simple shelf-style trim and two-spoke wheels; Niva has separated round pods; Golf has a dark rectangular green-ink cluster and four-spoke wheel; Defender and Samurai use utility fascia and respective wheel designs. They share functional instruments and are original stylized interpretations, not exact replicas of individual model years. External meshes, engine sounds and vehicle performance are unchanged.

### Animated controls (0.10.3)

All seven interiors now have a shaded fascia, center console and moving H-pattern gear lever. Duster uses a six-speed pattern with a separate reverse position; the remaining cars use a five-speed layout with reverse. Patterns are illustrative rather than exact real-world manufacturer lockouts. The low-range lever on eligible cars follows the live low-range switch. [Offline gear position preview](docs/shifter_preview.png). No external models, logos or photographs.

**0.10.4:** renderer-only maintenance; no changes to vehicle models or cockpit behavior.

### Historical visual reference (v0.10.5)

![Cockpit themes with animated shifters](docs/cockpit_preview.png)

*Offline draw-call render of existing overlays on a mock background. No vehicle or cockpit code changes in 0.10.5.*

### 0.10.6

No changes to meshes, cockpit, engine or transmission configuration. The new mountain grades are intended to make drivetrain and grip differences more apparent.


### 0.10.7 trail behavior

Niva, Panda, Defender and Samurai start with low range enabled on the new technical trail. Other models retain their supported drivetrain controls. All seven vehicles are selectable; only the trial stage limits forward gearing to first/second, and its gear display and engine RPM use the new local calibration. No real-world wading or grade limits are inferred. Existing vehicle mesh and cockpit assets are unchanged.

### Opponent rendering LOD (0.10.8)

Original full body meshes are unchanged. Medium and distant opponents use a 20-face shell derived from the same vehicle-specific stations, including cabin and lamps. Four six-sided wheels add 40 faces at medium range (36 far, without hubs). Screen-space thresholds with hysteresis reduce popping. Player detail remains as before. LOD affects rendering only, not handling or collisions.

### 0.10.9

Vehicle meshes, cockpit, LOD thresholds and drivetrain are unchanged from 0.10.8. PCM arithmetic is streamlined without altering waveform tables or engine configuration. See [Architecture](ARCHITECTURE.md#0109-performance-ii).

### v0.11.1 — Racing Intelligence & Spatial Audio

No changes to vehicle meshes or player drivetrain. Opponent audio uses vehicle-specific pitch/timbre bands.

### v0.11.2 — Cinematic Replay & Racing Atmosphere

No changes to vehicle meshes or player drivetrain. The camera director uses recorded vehicle poses.

### v0.11.3 — Garage presentation

All seven existing body meshes, palettes, gearboxes and cockpit overlays are retained. The rotating garage now has a separate route overview and a cleaner responsive layout. Further body silhouette changes are deferred until focused local vehicle feedback; no extra mesh faces are added to the driving renderer.

### v0.11.4

Vehicle models, handling, LOD thresholds and AI behavior are unchanged. Player engine streaming primes the playing and queued buffers using 60 ms blocks; this changes buffering and responsiveness, not the underlying engine waveform formula. Test audible response to shifts and throttle changes locally.

### v0.11.5

All seven vehicle definitions and drivetrain parameters are unchanged. Contact with buildings is now based on the visible box rather than a small circular proxy; U recovery zeros motion but does not change the normal handling model. New stunt orientations are an engineering foundation only; present routes retain the original placements.

### v0.11.6

No base vehicle definitions, masses, tire parameters, meshes, engine sound or ordinary drivetrain equations changed. All technical-trial vehicles may now use third gear on easier links; 4WD and low-range remain useful on technical sections. No hardware controllers or second player added.

### v0.11.7 — Vehicle regression scope

No new vehicles, handling parameters, models or engine audio. Try Yugo/Golf II on Rallycross, Niva/Samurai on Skadar and Duster/Defender on the coastal pass; these are playtest suggestions, not comparative measured rankings.


### v0.11.8 — Vehicle scope

All seven vehicle definitions, normal driving dynamics, AI driving model, engine/audio, stunt contact helpers, replay and trail model files are byte-identical to v0.11.7. New route grade, native grip and off-road shoulder heights can change the experience without changing the handling model. Local vehicle-by-vehicle acceptance remains pending.

### v0.11.9 — Vehicle scope

All seven models, tuning, drivetrain, audio and handling are unchanged. Vehicle rendering LOD is not reduced further. No new car or control hardware support.
