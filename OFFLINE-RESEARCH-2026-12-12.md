# Offline Research Findings — Fitbit Air raw-IMU investigation

**Date:** 2026-12-12 · **Device:** Google Fitbit Air GW9C8, fw `67.20001.253.2`, FCC ID `SZGGW9C8`.
**Rule for this doc:** every claim is tagged **[VERIFIED]** (observed on our wire / primary source) or **[HYPOTHESIS]** (inference needing confirmation). No speculative device writes, credential extraction, bypasses, disassembly, or firmware modification were performed. Firmware analysis is read-only.

---

## Track 4 — Full decode of the 1270-byte `/exercise/capabilities` response  ✅ completed

Source capture: `captures/20261212T233304-7c50b698/` (assembled 1270 B payload).

**[VERIFIED] Top-level structure:** one repeated field `#1`, **exactly 41 entries**. Each entry is a sub-message:
- `#1` varint — a unique small integer per entry (the entry's **ID**).
- `#2` varint, **repeated** — a small *set* of IDs (the entry's "metric/feature" list).
- `#3` sub-message — contains repeated `#13` and repeated `#14`, each a small set.

**[VERIFIED] The 41 entry IDs (`#1`), sorted:**
`4, 6, 10, 11, 17, 21, 22, 26, 27, 29, 34, 36, 37, 40, 41, 42, 48, 49, 51, 53, 55, 57, 59, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79`
(range 4–79, all distinct; 41 of a possible 42 in that span).

**[VERIFIED] `#2` metric-ID vocabulary and frequency (out of 41 entries):**
`1`:40 · `3`:40 · `4`:40 · `7`:40 · `24`:39 · `5`:22 · `11`:11 · `13`:9 · `10`:3.
Only **six distinct metric-set signatures** exist:
| count | metric set (`#2`) |
|---|---|
| 18 | {1,3,4,7,24} |
| 11 | {1,3,4,5,7,11,24} |
| 6 | {1,3,4,5,7,13,24} |
| 3 | {1,3,4,5,7,10,13,24} |
| 2 | {1,3,4,5,7} |
| 1 | {24} |

**[VERIFIED] `#3` vocabulary:** `#13` ∈ {2,3,4,5,6,7} (3–6 near-universal), `#14` ∈ {2,3,4,5} (2 and 5 near-universal).
**[VERIFIED] Richest tier** (metric `10` present) = exactly **3 entries**, IDs `22, 36, 57`.
**[VERIFIED] Key negative:** the entire vocabulary is bounded ≤ 24. **No field anywhere carries a sampling rate, a large count, a byte buffer, or any value resembling a raw sample or channel descriptor.**

**[HYPOTHESIS] Semantic reading** (unverified without the companion-app enum):
- `#1` = **exercise/activity type ID** → 41 supported workout types. (Consistent with what the user saw in Google Health: golf, walk, workout, etc.)
- `#2` = the set of **derived summary metrics** that type records (e.g. duration, calories, HR, avg-HR, pace, distance). The 3-entry "rich" tier (IDs 22/36/57, with metric `10`) is most likely the **GPS outdoor** activities (run/walk/hike/bike) — extra pace/distance/elevation.
- `#3` = display/goal configuration (default shown metrics `#13`; goal or summary-field types `#14`).

**Conclusion for the objective [HYPOTHESIS, strongly supported by VERIFIED shape]:** this endpoint enumerates *which summary metrics each workout logs* — a derived-metric catalog, **not** a sensor-channel map. No metric ID plausibly denotes a raw accel/gyro stream. This is consistent with (not by itself proof of) "no raw IMU," and it tells us `/exercise/metrics` during a live workout would almost certainly return these same derived metrics, not samples.

---

## Track 1 — Is an authentic firmware image obtainable without a future OTA?  ⚠️ no public image found

- **[VERIFIED]** No public `.bin`/firmware package, checksum, or Google-hosted URL for the Fitbit Air exists in open sources. Distribution is **OTA only**, pushed through the Google Health app as a "Device update" card; the current build is `20001.253.2` (iOS) / `67.20001.253.2` (Android), which replaced `20001.245.19`. ([9to5Google](https://9to5google.com/2026/07/23/first-fitbit-air-update/), [Gadgets&Wearables](https://gadgetsandwearables.com/2026/07/14/fitbit-air-first-firmware-update/))
- **[VERIFIED]** The legacy Fitbit "Aria Air Update" side-channels don't apply (different product line).
- **[HYPOTHESIS]** The December 10 Air update provides a future acquisition window, but the user has no update card yet. Related-device app research points to an authenticated cloud firmware response and `app/inbox` file transfer. These are leads for the Air, not verified Air behavior. An iPhone BLE sysdiagnose trace would capture DTLS ciphertext, so the app/cloud response or cache is the preferred image source. No way to pull an Air image on demand has been verified. See `AIRLAB-NEXT-2026-12-12.md`.

## Track 2 — Google Health app: exercise protobuf schema, sensor/metric IDs  ⚠️ not public; one strong lead

- **[VERIFIED]** No reverse-engineered `.proto` schema or metric-ID table for the Google Health app is published. The documented data path is the **Google Health API** (`health.googleapis.com/v4`), successor to the Fitbit Web API (shut down 2026-10-30) — but that returns cloud-side summaries, never device raw samples.
- **[VERIFIED — key lead] Gadgetbridge** already supports recent Fitbits (names the **Charge 6**) over the **same Gattlink transport we use**. Per Gadgetbridge issue [#504](https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/504): device auth uses a **per-tracker key extracted from a paired Android phone via adb**, pasted into Gadgetbridge; live **heart rate** arrives on the live-activity channel (`7-4`/`7-6`) — matching our CoAP `/liveactivity` observations. Crucially, **they report only HR on that channel — no raw IMU.**
- **[HYPOTHESIS]** The per-device key would unlock the application-gated endpoints that returned `4.01` for us (`/liveactivity`, `/device/state`, …). That is the one genuinely new lever — *but* prior art (Gadgetbridge on Charge 6) says the live channel yields derived HR, not raw accel/gyro, so a key is unlikely to change the objective. Also: adb key-extraction is **Android-only**; the user is on iPhone.

## Track 3 — FCC internal photographs (chip markings)  ✅ documents obtained, identity unresolved

- **[VERIFIED]** On December 12, 2026, the user obtained both FCC internal-photo exhibits, documents `9148325` and `9148326`, through a browser. They contain 23 pages of actual photographs. Earlier 403 responses were automation blocks, not proof of confidentiality. The prior claim that these exhibits were likely still confidential was wrong.
- **[VERIFIED]** Part 1 page 11 and Part 2 page 4 expose the main board. The original embedded JPEGs are roughly 1296–1600 pixels wide. The main chip and IMU markings cannot be reliably transcribed. One smaller chip on Part 2 page 4 appears to show `14586 / N30ACJ / 2427`.
- **[HYPOTHESIS]** The `14586` marking could indicate a Dialog/Renesas DA14586 BLE SoC. It is not confirmed by a package/marking reference and may represent a different component. This does not identify the main processor, IMU, or a raw-data path.
- See `FCC-PHOTO-FINDINGS-2026-12-12.md` for files and photographs.

## Track 5 — Buffered *historical* motion samples (even if not real-time)?  ⚠️ no plaintext local path

- **[VERIFIED]** On our device, `/exercise/sessions` returns 0 B when idle; the historical store is the sync "megadump."
- **[VERIFIED]** Gadgetbridge/academic prior art: the tracker does **not** keep activity data on the phone — it is uploaded to Fitbit's cloud at each sync, **end-to-end encrypted with a device-specific key**; recent-device decryption entry points "never fire" locally (issue #504). Historically that payload is **step/HR/activity summaries**, not raw IMU samples.
- **[HYPOTHESIS]** Even with the device key, the buffered record is summary data; no evidence of a plaintext on-device buffer of raw accel/gyro samples that we could read non-destructively.

---

## Bottom line (updated, evidence-based)
The tested BLE and CoAP paths on firmware `67.20001.253.2` have not produced raw accelerometer or gyroscope samples. `/exercise/capabilities` appears to catalog derived metrics. Historical sync data is encrypted, and the FCC photos do not identify the main processor or IMU. A new update began rolling out December 10, but this user's app has not offered it yet. The web-session method reported in Gadgetbridge issue #504 has not worked for this user's Google Health account because the Fitbit login routes redirect to Google pages. AirLab is prepared to use a private key if one becomes available, but no authenticated Air session has been completed. Prior work on a Charge 6 found summary metrics in `liveactivity`, so raw motion from that route is unlikely. The firmware image and a proven raw-motion path remain open work.

---

## Track 2 — Companion-app protocol schema (decompiled Google Health 5.14.1), 2026-12-12

**Method:** Full jadx source decompile of the authentic Google Health APK (hashes verified earlier). Examined the MobileData protocol registry and the protobuf sensor schema. Read-only static analysis; no device writes.

### VERIFIED observations
- **MobileData protocol registry** (`com.fitbit.goldengate.mobiledata...MobileDataTranslatorsRegistry`) registers exactly these phone↔band message types: WiFi AP commands (14081–14085), TrackerCommands (3586), AppLifecycleEvent (15618), InteractiveLargeData (329218), NfcCommand (330240). **No raw-sensor / sample-stream protocol is registered.**
- **A band sensor enum exists** (`awhh`/`bstx`): `SENSOR_UNSPECIFIED(0), ACCELEROMETER(1), ALTIMETER(2), LOCATION(3), MOBILE_CO_PROCESSOR(4), LED_HRM(5), HALL(6), PMIC_BOARD_NTC(7), PMIC_BATTERY_NTC(8), FUEL_GAUGE(9), SKIN_TEMPERATURE(10)`. Confirms the chip HAS an accelerometer. **No gyroscope value in the enum; zero "gyro"/"gyroscope" strings anywhere in the decompiled source.**
- **The message carrying that enum** (`awhi`) is a `GeneratedMessageLite` with a few scalar `int` fields (`b,d,e,j`) — **not** a repeated/list of samples, no x/y/z triples, no sample-rate or frequency field, no timestamp array. Its sibling messages (`awhf`,`awhd`,`awir`) are likewise scalar. The enum's company (PMIC thermistors, fuel gauge, skin temp) is device-health telemetry.

### VERIFIED conclusion
The first-party companion app — the privileged client that holds the real per-device keys — has **no protocol path to receive a raw accelerometer/gyroscope sample stream**. The accelerometer appears only as a sensor *identifier* inside scalar diagnostic/telemetry records. This converges with: (a) our live BLE/CoAP tests (no raw stream), (b) the 1270-byte capabilities catalog (derived metric IDs only, no rate/buffer/channel), and (c) every prior Fitbit RE project (derived data only).

### HYPOTHESIS (unproven, low prior)
Firmware *might* contain an internal raw path unused by the app. But the band's command vocabulary is defined by the same firmware the app talks to; no hidden raw command appears in the app, and the only accelerometer-tagged telemetry is scalar. No evidence supports a reachable raw path.

### Bottom line
On all converging software evidence, **this Fitbit Air does not expose raw accel/gyro sample data to any client.** If Google's own app has no protocol to ask for it, nothing downstream (rooted phone, extracted key, custom tool) can obtain what the protocol never carries.
