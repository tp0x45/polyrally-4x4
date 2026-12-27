# Multiplayer — v0.13.3

Install the current source on each computer using the [Manual](MANUAL.md). Commands below use an activated POSIX virtual environment; on Windows PowerShell use `.\.venv\Scripts\python.exe` instead of `python3` unless activated. This is a trusted-LAN prototype, not an internet game server.

## Current implementation — v0.13.3

All live peers require v0.13.3. Compatible previous replay archives (including v0.13.2 and v0.13.1) remain readable when track hashes match. The host still controls the session; a client's car request now has a monotonic sequence, and the host roster has its own serial. Late packets cannot restore an earlier selection. Wait until the client's lobby no longer says `Waiting for car selection confirmation...` before the host starts; this is not a ready-lock. Handled setup failures and live timeouts/disconnects display a persistent error screen; Enter or Esc closes the game. No automatic reconnect, host migration or live replay broadcasting. The race venues, AI policy, recovery and host controls are unchanged. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

## Setup and supported modes

**Start from the initial garage:** select LAN MULTIPLAYER, Enter. UP/DOWN chooses a field, LEFT/RIGHT changes it; choose HOST or JOIN. HOST sets mode, stage, humans, AI, laps/difficulty (race only), physics and boost. JOIN edits host IPv4 using digits, dots and Backspace. Both select their own car, tune and assist; resolution and detail inherit the initial garage settings. Select START and Enter. The graphical setup uses default UDP 45621; CLI allows a custom port. Host presses Enter after the configured human slots connect. ESC in the setup goes back; in a live LAN session it leaves. A session ends on a live peer disconnect; no hot join/migration. All live peers require v0.13.3; older compatible replay files can still be opened. A single keyboard controls only the focused window. MINIMAL shows the focused racer’s position, lap and checkpoint; switch H to FULL for the complete standings and host shortcuts.

![LAN setup, recovery and diagnostics](docs/images/diagrams/lan_completion_0127.svg)

| Stage ID | Free Drive | Quick Race + CPU |
|---|---|---|
| stunt_circuit | Yes | No |
| stunts_arena | Yes | No |
| polygon | Yes | Yes |
| adriatic_gp | Yes | Yes |

Quick Race requires 2–4 total vehicles, 1/3/5 laps; AI uses the existing full-physics solver, with bounded passing targets on suitable straight asphalt and automatic recovery after prolonged stalls. Passing remains preliminary, not robust racing strategy. Free Drive remains AI-free. No change to the single-player AI. Host decides shared settings; clients choose their own vehicles. No stunt score competition, loop-course LAN CPU racing, ready flag or client prediction yet.

### Local acceptance: Coastal GP

```bash
cd /path/to/polyrally-4x4  # replace with your local project directory
source .venv/bin/activate
# One PC, one human and three CPU
python3 polyrally.py --host --mode race --stage adriatic_gp --players 1 --ai 3 --laps 1 --car golf --res 0 --low
# Alternatively, host with two humans and two CPU
python3 polyrally.py --host --mode race --stage adriatic_gp --players 2 --ai 2 --laps 3 --car duster --res 0 --low
# Second terminal or second PC (replace loopback by displayed host IP on second PC)
python3 polyrally.py --join 127.0.0.1 --car niva --res 0 --low
```

Use one host command at a time. Enter on host to start. Drive the bridge/tunnel; test U independently on both players, compare the recovery counter and race penalty, verify checkpoints must still be crossed in order. F5 pauses/resumes; I host instant replay, Tab changes focus, I returns; R archives and resets the grid, recovery counts and results, then waits paused for F5. P saves the shared archive. Offline replay: `python3 polyrally.py --lan-replay FILE`. Recorded final results include penalties and recovery counts; no time-indexed recovery event track or replay streaming to clients.

### Recovery and network diagnostics

U sends a request for the local vehicle, not all cars. The host validates slot/epoch and deduplicates client request IDs; clients repeat a pending ID until acknowledged. An acknowledgement means the request was processed, not necessarily that a safe pose was available. Host samples safe poses four times per second; restores a recent grounded pose, excludes ramp/loop hazards and checks for nearby cars. No recovery during countdown, pause/replay or after finish. There is a two-second cooldown. If all anchors are occupied, no teleport occurs; try again after traffic clears. A lost grounded car beyond the course corridor for two seconds or a CPU stalled for five seconds can recover automatically. Race recovery rolls lap/checkpoint state back to the saved mark (spawn fallback rolls back to lap 1); each successful recovery adds five seconds to final elapsed time. Boost and earned stunt state are retained, not refilled. Free Drive has no time penalty. If invalid physical state cannot be restored, the host ends the session instead of serializing it. F10 shows client echo RTT (smoothed), age of last snapshot, and sequence gaps; host shows age of last peer packet and input sequence gaps. Gaps may reflect reordering as well as loss; RTT includes host/client poll scheduling, not one-way or end-to-end input latency. F11 CSV appends role, RTT/age, gaps and local recovery count. Host stores aggregated input gaps; client stores snapshot serial gaps. Blank metrics are unavailable/not applicable. No exact packet-loss measurement or latency compensation claimed.

### Validation commands

```bash
python3 -m unittest discover -s tests
python3 tools/demo_lan_race.py --stage polygon
python3 tools/demo_lan_race.py --stage adriatic_gp
python3 tools/smoke_lan.py coast-race-host
python3 tools/smoke_lan.py coast-race-client
python3 tools/smoke_lan.py menu-host
```

Run real two- and four-PC acceptance using the protocol below. The headless demo does not measure network latency or graphics; smoke tests use real loopback UDP and fake SDL. [Testing](TESTING.md) contains measured evidence.


## Host/client architecture

![Host-authoritative simulation and replay](docs/images/diagrams/lan_host_plan_0121.svg)

One host runs the authoritative physics, contacts, checkpoints, results, CPU drivers, recovery and recording at 60 Hz. Up to three clients send controls and receive snapshots nominally at 30 Hz, interpolating remote states. Client-side prediction is not implemented. Each computer renders one independent camera. Host defines stage, mode, physical profile, boost, laps, CPU count/difficulty and number of humans; each human independently chooses car, tune and assist. The host displays connection candidates and UDP port. The client must choose the IPv4 on the same subnet, not a VPN/virtual adapter or loopback (unless testing on one PC). Duplicate models are allowed. No external networking library is required.

![Session control and host-local replay](docs/images/diagrams/lan_session_control_0122.svg)

| Key | Behavior |
|---|---|
| Arrows / Space | Drive, brake, steer / handbrake; automatic gears |
| B + Up / Ctrl + Up | Boost if permitted |
| Shift + Up | Speed Hold |
| F1–F4 / C | Local camera |
| F8–F12 | Detail, cap, diagnostics, CSV, screenshot |
| V / S / H / J | Render mode, sound, HUD density, debug footprints |
| F5 / Pause | Host pauses/resumes live world |
| I | Host opens/exits instant replay (last 15 seconds) |
| R | Host archives, restarts and pauses; F5 resumes |
| P | Host archives up to five minutes; no pause |
| U | Request local recovery |
| Tab | Cycle replay focus |
| Esc | Leave session |

Host instant replay does not change the live simulation, and clients see the frozen live view rather than the host's playback. Network polling continues during pause. Replay controls: Space pause, Left/Right rewind/fast-forward, Up normal speed, Down half speed; F1–F4 cameras. Offline playback with `python3 polyrally.py --lan-replay PATH_TO_JSON`. A normal host exit also archives the buffered session. The saved directory on all platforms is `.local/share/polyrally-4x4/lan_replays` under the user's home. Do not share raw archives without checking their contents. Old replays require the matching track revision/hash.

## Practical acceptance protocol

### A. One-PC automated checks

From the repository root, with the environment ready:

```bash
python3 tools/release_check.py --full
python3 tools/demo_multivehicle.py
python3 tools/demo_lan_race.py --stage polygon
python3 tools/demo_lan_race.py --stage adriatic_gp
```

The first command runs local tests, simulated SDL control flow and the track audit; allow several minutes. The demonstrations measure CPU-only simulation steps and finish results, not frame rate or input latency. Earlier numeric comparisons and external playtester measurements are in [Testing](TESTING.md). Do not assert a fresh pass based on historical results.

### B. Two interactive windows on one PC

Use two terminals with the environment ready. Start host first:

```bash
python3 polyrally.py --host --players 2 --stage stunts_arena --car duster --res 0 --low
```

Then start client:

```bash
python3 polyrally.py --join 127.0.0.1 --car niva --res 0 --low
```

Verify roster and independent selection (1–7), wait for acknowledgment and press Enter on host. Focus each window alternately to drive its car. Observe the other window. Two renderers on one PC and keyboard focus mean this is not a representative FPS or simultaneous driving test. Test contacts, independent cameras, F5 pause for at least 15 seconds, resume, instant replay, Tab focus, I exit, U recovery, R restart then F5, P archive, offline replay and disconnect. Repeat the two-human/two-CPU Quick Race commands above on both supported race venues. Try 1 human + 3 CPU first if only one player is available.

### C. Two, three and four physical computers

Use the same release on each and connect to one trusted LAN. Replace loopback with the actual IPv4 displayed by the host. Use `--players 3 --ai 1` or `--players 4 --ai 0` for mixed/full human race grids (all cars total at most four). Clients use the same host address and port. Host waits for the configured human count; CPU count does not auto-replace absent humans. Verify mixed grid, checkpoints, lap count, finish order and consistent penalties, recovery safety, independent cameras, pushing and replay. Try different cars; inspect behavior through a complete race, not only connection success. Check disconnect reason and start a new session to reconnect. Record actual observations separately for 2 and 4 PCs.

### D. Performance and evidence

Use F10 on each computer, F11 to capture 30–60 seconds of a repeatable section, F11 again to stop, F12 to capture only game content. Compare resolution, detail, car, track, camera, audio and player count; don't conflate headless timings with real FPS. F11 files are saved in `.local/share/polyrally-4x4/performance` under the user's home. Analyze with `python3 tools/analyze_performance.py PATH_TO_CSV`. Report only sanitized results, not local addresses or private files.

| Acceptance field | Result |
|---|---|
| Version, OS, architecture, Python/Pygame, network type | |
| Stage, cars, human/CPU count, laps | |
| Lobby / selection / start / contacts | |
| Pause / instant replay / restart / offline replay | |
| Recovery and finish consistency | |
| FPS/P95/P99/1% low and RTT/snapshot age | |
| Disconnect reason / repeatability / evidence | |

### E. Troubleshooting

| Symptom | Check |
|---|---|
| Join timeout | Same version, matching IP/port, host running, same subnet, Wi-Fi isolation and firewall. |
| Host won't start | Required humans connected and car selections acknowledged. |
| Port in use | Close previous host or set `--port 45622` on host and all clients. |
| Client cannot drive | Focus its window on one-PC test. |
| Slow graphics | Try `--res 0 --low`; F9 changes cap; optional `--software-safe` for SDL startup issues. |
| Remote motion jerks | Compare loopback/wired LAN, F10 RTT/age/gaps, F11 frame statistics; no prediction yet. |

Linux: `ss -lunp | grep 45621` checks whether a listener is bound. Windows: `ipconfig`; macOS: network settings. Allow inbound UDP 45621 only on the trusted local network when necessary; never disable the firewall or port-forward to the internet. If UFW is active, inspect `sudo ufw status` and restrict any temporary rule to the actual local subnet. Remove test rules when done. No public internet service or strong peer authentication is claimed. See [Security](SECURITY.md).

## Technical and historical evidence

[Architecture](ARCHITECTURE.md), [Testing](TESTING.md), [Release review](RELEASE_REVIEW.md) and [Changelog](CHANGELOG.md) retain development evidence. These illustrations describe the design evolution; mockups are not actual screenshots.

![Four-slot architecture](docs/images/diagrams/multi_vehicle_0120.svg)

![Symmetric vehicle contact model](docs/images/diagrams/lan_contacts_0121.svg)

![Historical headless timing measurements](docs/images/diagrams/lan_timing_0121.svg)

![Historical lobby concept](docs/images/diagrams/lan_lobby_0121.svg)

![Mixed human/AI race architecture](docs/images/diagrams/lan_race_0123.svg)

Pending: physical two-/four-PC acceptance, real frame timing and client input responsiveness, more race venues, shared stunt challenges and stronger AI traffic behavior. See [Roadmap](ROADMAP.md).
