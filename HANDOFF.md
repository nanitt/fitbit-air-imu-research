# AirLab — Handoff / Pickup Note

**As of:** 2026-12-12. Project moved to `~/projects/AirLab` .

## Objective (unchanged)
Get raw 3-axis accel + gyro (100–200 Hz+) off a **Google Fitbit Air GW9C8, fw 67.20001.253.2** for golf-swing analysis. User is on iPhone; has TrackMan 4/3D.

## Where things stand
- **Secure link is reproducible.** Working recipe: Fitbit connected to phone → AirLab Hardware mode → Discover → Connect → turn phone Bluetooth **OFF** → immediately **Open Golden Gate** → reaches DTLS-ready. Uses the public BOOTSTRAP PSK; **credentials are not the blocker.**
- **Raw IMU is not exposed by this firmware** (convergent evidence): our `/md/` 0–1023 sweep (only `606` responds), stillness-vs-motion captures (only 1 Hz HR streams; `4eee` service silent), enable-writes to `4eee1c06/1c07/1c02` accepted-but-inert, AND the independent `raphaelhauser/fitbit-air-mac` project's matching verdict.
- **`/exercise/capabilities`** fully decoded = a 41-entry derived-metric catalog (bounded IDs ≤24, no rate/buffer/channel field). Not a sensor map. See `OFFLINE-RESEARCH-2026-12-12.md` Track 4.

## New FCC photo finding
Both internal-photo PDFs were obtained and reviewed on December 12, 2026. See `FCC-PHOTO-FINDINGS-2026-12-12.md`. The boards are visible, but the IMU and main processor cannot be identified confidently from the photo resolution. A smaller package possibly reads `14586`, which may indicate a Dialog/Renesas DA14586 BLE SoC. This is unconfirmed. The previous claim that these photos were confidential was incorrect.

## December update and authenticated-session lead
Google announced a new Air update on December 10, 2026. As of December 12, the user's app shows firmware `20001.253.2` and no update card. See `AIRLAB-NEXT-2026-12-12.md` before installing an update. Gadgetbridge issue #504 contains a November 2026 method to retrieve mobile-data DTLS keys from a Fitbit web session. The user's `fitbit.com` and direct-login flows now redirect to Google pages, so that method is unverified for this account and is paused. AirLab has a private local key fetch tool and optional MD-key launcher, with 36 passing tests. No account key has been fetched and no MD session has been tested on the band. The current independent step is collecting the official Google Health Android app package in an emulator for static firmware-path analysis. See `AIRLAB-NEXT-2026-12-12.md`.

## Open leverage (untested)
1. **Per-device key** → could open the `4.01`-gated endpoints (`/liveactivity`, `/device/state`). Gadgetbridge extracts this from a paired **Android** phone via adb (issue #504). User is on iPhone. Precedent (Charge 6) says this channel yields derived HR, not raw motion.
2. **Firmware static analysis (read-only)** — hunt for an "Outcome-A" command the stock firmware already honors. Needs a firmware image; only non-destructive source is capturing an OTA in transit. See `FIRMWARE-RE-SCOPE.md`.
3. **External raw-IMU sensor** — the fast path to actual golf data if the Air is abandoned for motion.

## Hard constraints (still in force)
No factory reset / unpair-without-reason / flashing / bootloader / disassembly without explicit per-step approval. Firmware work read-only. Never fabricate sensor data.

## Key files
`OFFLINE-RESEARCH-2026-12-12.md`, `FIRMWARE-RE-SCOPE.md`, `SESSION-FINDINGS-2026-12-12.md`, `airlab/transport.py` (+ generic `write` op), `airlab/server.py`, `research/upstream/raphaelhauser--fitbit-air-mac/` (prior art + `pklg_analyze.py`).

## Housekeeping
If a secure session is still live, click **Disconnect** in AirLab and re-enable phone Bluetooth so the band's single Golden Gate slot is freed for normal phone use.
