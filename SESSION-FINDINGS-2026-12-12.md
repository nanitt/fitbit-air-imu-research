# AirLab — Session Findings, 2026-12-12

Research record for repurposing a **Google Fitbit Air** as a source of raw motion
data for golf swing analysis. This file captures what was physically established,
the wall we hit, and the furthest-forward position for a future attempt. It
supersedes earlier docs only where it says so; it does not fabricate any result.

Author context: device owner is a PGA of Canada Apprentice Professional with
TrackMan 4 / 3D access. Primary objective: obtain raw three-axis accelerometer
and gyroscope data (ideally 100–200 Hz+) from the Fitbit Air.

---

## 1. Hardware under test

- Google Fitbit Air, model **GW9C8**, internal model ID **67**
- Firmware **67.20001.253.2**, FCC ID **SZGGW9C8**
- Google-confirmed sensors: 3-axis accelerometer, gyroscope, optical HR, SpO2,
  temperature, vibration motor, BLE 5.0
- Actual IMU chip, ranges and sampling rates: **unknown** (not exposed)

---

## 2. What is physically confirmed to work (on the real device)

Established with the owner's actual band, not synthetic transport:

- Direct CoreBluetooth GATT connection from the Mac
- Six services discovered; eight notify/indicate subscriptions accepted
- **Golden Gate secure channel via DTLS** (see §4 for how it authenticates)
- CoAP requests over the secure channel

Idle (stationary) CoAP results:

| Endpoint | Code | Payload | Notes |
|---|---|---|---|
| `GET /device/info` | 2.05 | 79 B | Battery 68%, 3972 mV, firmware/model decoded |
| `GET /exercise/capabilities` | 2.05 | 1270 B | Assembled over Block2 (1024 + 246) |
| `GET /exercise/sessions` | 2.05 | 0 B | Empty while idle |
| `GET /exercise/metrics` | 5.00 | 0 B | Internal Server Error while idle |
| `GET /exercise` | 4.05 | 0 B | Method Not Allowed |
| `GET /liveactivity` | 4.01 | — | Unauthorized (requires MD- key identity) |

Capabilities response parsed into **41 top-level protobuf wire fields**. Their
semantics are **unverified** — do **not** assume 41 fields means 41 exercise
types. Structurally it reads as a settings/capability list; **no motion samples
are present in it**.

Saved physical capture: `captures/20261212T233304-7c50b698/`
Exported idle session: `~/Downloads/airlab-20261212T233304-7c50b698.json`

---

## 3. The wall: a single-host BLE bond (key finding this session)

The secure channel worked earlier in the day and then became unreachable. The
cause is now understood and evidence-backed:

- The band enforces **one secure host (bond) at a time**. Your iPhone (Google
  Health) holds it.
- The Mac got in earlier only because it was holding a **valid BLE encryption
  key (LTK) from a pairing done at an earlier point**, when the band accepted it.
  Link status was observed going `01` (bonded, not encrypted) → `03` (encrypted).
- When a "lost Bluetooth pairing" scare led to **forgetting and re-pairing the
  band to the phone**, the band **rotated its keys** and re-asserted the phone
  bond. This permanently invalidated the Mac's stored key.
- Since then, every Mac attempt dies at the **BLE link-encryption (SMP) step**,
  before Golden Gate/DTLS is ever reached. Fitbit uses **"Just Works" pairing,
  which is silent** — there is no OS pairing prompt to accept; its absence is
  expected, not a symptom.
- Forgetting the device on the Mac, and even forgetting it on the phone, did
  **not** free the band to pair the Mac fresh: it continued to report
  `bonded = true` and refused to encrypt a second host. A charger power-cycle
  (fresh BLE state + open bond slot) also did not let the Mac re-bond; the final
  attempt would not even hold a plain connection.

**Conclusion:** this is a *bonding* wall, not a credentials or protocol wall. The
band will not grant an encrypted link to a second host while it is bonded to the
phone, and nothing non-destructive observed here reopens that window. The one
state that would (an unprovisioned / setup-mode band) requires a **factory
reset**, which is out of scope (irreversible, risky) **and would only return us
to the same read-only surface below — with no new path to IMU data.**

---

## 4. Credentials are NOT the blocker (bootstrap PSK already works)

Checked directly in this project's native stack:

- `native/core/gg_explorer.c` runs as a **DTLS server** with a PSK key resolver.
- It carries a hardcoded 16-byte **`BOOTSTRAP_KEY`**, used when the band presents
  the PSK identity literally `"BOOTSTRAP"`.
- `gg_explorer_set_custom_psk()` exists but is **never called** — nothing in
  AirLab loads a `primaryKey`/`secondaryKey`. (DTLS PSK identities are redacted
  from logs by design in `airlab/transport.py`.)

Because device info was retrieved earlier with no custom key ever set, the band
**accepted the public bootstrap PSK**. So the encrypted Golden Gate layer works
*without any account credentials*. Device keys (the `MD-<keyId>-<expiry>`
identity / `primaryKey`/`secondaryKey`) live at the DTLS layer, which already
succeeds via bootstrap — and that layer is never even reached now, because the
BLE link below it won't encrypt.

**On the cloud-key route:** the `medpar--pebble` research (in `research/upstream/`)
is the most serious prior attempt to pull the Air's account keys. It installed a
temporary CA on the iPhone, ran a MITM proxy, and intercepted the app's gRPC
traffic specifically to capture the key response. It **never obtained the keys**:
the modern Google health gRPC API's auth was not reproducible, and the legacy
Fitbit Web API key endpoint (`/1/user/-/devices/device/{id}/keys`) is on the API
**announced for shutdown 2026-10-30** (already past). Pursuing creds would mean
MITM-ing your own phone for something you do not need and that prior work could
not get.

---

## 5. Tooling built this session (ready for a future window)

If secure access is ever regained, a bounded, read-only numeric endpoint scan is
ready:

- `transport.md_scan(start, count)` GETs `/md/<n>` across a dense numeric range
  (GET only, count capped at 256/call, floored at 0).
- Rationale: the published scanner only probed a **sparse** sample of `/md/`
  numbers (`0–5, 10, 100, 1000, 2000…`). Android research found **`/md/606`** —
  a DeviceInfo alias the English-name wordlist **missed** — proving the numeric
  space has gaps worth a dense sweep. `/md/606` is wired in as a positive control
  (`GET_PATHS` and the `/device/info` decoder both accept it).
- Server op `md_scan` + a dashboard control ("Scan /md/") were added.
- Full suite: **34 tests pass** (including `tests/test_md_scan.py`, whose
  positive-control test confirms the scan would catch `/md/606`).

This scan has **not** been run against hardware — it needs the secure session we
can no longer open.

---

## 6. Honest bottom line

Across this device's own behavior and every prior project (notably
`raphaelhauser--fitbit-air-mac`, which tested the same firmware and found no
accel/gyro/motion CoAP route among ~850 probes), **this Fitbit Air does not
expose a raw accelerometer or gyroscope stream.** The only live signals anyone
has pulled are ~1 Hz heart rate and RSSI — neither usable for swing mechanics.
The one secure channel that briefly existed is now closed by the phone bond.

This is not a conclusion from a single negative test; it is the sum of the
investigation. It is also **not proof of impossibility for all time** — a future
firmware, an official API change, or a community breakthrough could reopen it,
and the furthest-forward position is documented here.

### Do NOT interpret as IMU data
Encrypted payload variability, heart rate, RSSI, packet frequency/timing, or
wrist-presence events are **not** raw motion measurements.

### Device preservation (respected throughout)
No factory reset, no firmware changes, no bootloader changes, no speculative
proprietary writes, no credential extraction / auth bypass, no haptic
experiments during motion investigation. The only unpairing performed was the
owner's own phone re-pair, done knowingly.

---

## 7. If revisiting later

1. Watch for firmware/app changes that expose an exercise/live-activity metrics
   stream; re-run the idle-vs-active comparison (`/exercise/metrics`,
   `/exercise/sessions`) during a running workout.
2. If a secure session is regained, run `md_scan` across the dense numeric space
   first (new ground), then analyze any non-404 hit's schema for motion content.
3. For actual golf swing capture in the meantime, an open BLE IMU (accelerometer
   + gyroscope ≥200 Hz, gyro range ≥2000°/s, documented raw-data access) worn on
   glove/wrist/club is the reliable path; AirLab's recording/analysis scaffolding
   could be partly reused.
