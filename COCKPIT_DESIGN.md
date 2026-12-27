# Cockpit 2.0 — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Current cockpit

All seven cars use original procedural Cockpit 2.0 overlays with cached static artwork and telemetry-driven instruments. F1 selects the cockpit in solo, LAN and replay. The previews below are offline renderings, not gameplay captures.

## Historical design and implementation notes

### v0.13.0 status

Cockpit 2.0 retained byte-for-byte. Actual readability, view clearance and driving feel for all seven interiors remain RC acceptance tasks. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

### v0.12.7 status

Cockpit art unchanged. F1 remains available in solo, LAN Coastal GP Quick Race and all replay views. LAN diagnostic overlay uses F10; actual SDL cockpit acceptance remains pending.

### v0.12.6 status

Cockpit 2.0 art and dynamic instruments are unchanged; F1 can be used for coastal Free Drive, solo driving and replay. Local visual acceptance remains pending.

### v0.12.5 status

Cockpit 2.0 implementation is unchanged. F1 remains available on both revised stunt venues and LAN. Real display and performance acceptance remain pending.

Original procedural 2.5D art, not exact factory replicas. The design improves first-person readability while preserving the driving dynamics. All seven models use new beveled fascia, hood contours, tapered pillars, layered gauge rings, larger analog faces, trim accents, instrument housings, center console, and a larger cropped steering wheel. Model identity is expressed through shape, color, wheel spokes, hood and trim; future art can further distinguish layouts. The analog speed/RPM, instantaneous gear, shift motion, AWD/LOW and weather wipers remain telemetry-driven. Decorative radio/HVAC controls are not interactive. No functional rear-view mirror or external photos.

![Seven new cabin overlays](docs/images/previews/cockpit_0124.png)

![New shifter poses](docs/images/previews/cockpit_shifter_0124.png)

The preview uses actual draw calls through a Pillow adapter and a mock road; it is not an SDL screenshot. `tools/preview_cockpits_0124.py` regenerates the PNGs (optional Pillow only). Static art is built once per active car and resolution; one alpha blit per frame, no new second-camera rendering or runtime packages. Cache invalidates on focus or resolution change. Dynamic needles, wheel, gear and indicators are drawn separately. Historical previews are retained for comparison.

### Acceptance

F1 in solo, LAN and replay; check all seven cars and all five offered display sizes. Drive through rain/snow and inspect wipers, speed/RPM, steering rotation and gear transitions. Check HUD modes H and F10/F11; compare actual frame tails in a matched scene. Inspect cockpit focus changes via Tab in LAN replay. Capture real F12 screenshots before calling the visual redesign complete. The preview is stylized and not photorealistic.
