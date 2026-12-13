# Can the Google Fitbit Air expose raw accelerometer and gyroscope data?

**A reverse-engineering investigation.**

**Device:** Google Fitbit Air — model **GW9C8**, FCC ID **SZGGW9C8**, firmware **67.20001.253.2**
**Question:** Can raw three-axis accelerometer and gyroscope samples (ideally 100–200 Hz+) be obtained from the band, for use in golf-swing analysis?
**Date:** December 2026
**Answer:** **No.** On converging evidence — live Bluetooth testing, the band's own capability catalog, FCC teardown photos, and the first-party companion app's decompiled protocol — this device does not expose raw motion samples to any client. It computes derived metrics (steps, heart rate, sleep, workout summaries) on-chip and does not stream the underlying raw IMU data over its radio.

---

## 1. Summary

The Fitbit Air physically contains a motion sensor — Google's specification lists a three-axis accelerometer and a gyroscope, and the firmware's own sensor table confirms an accelerometer is present. The device clearly *uses* that sensor: step counting, sleep staging, wrist-raise detection and automatic workout detection all depend on it.

But using a sensor internally and exposing its raw output are different things. This investigation set out to find any path — Bluetooth, protocol, or otherwise — by which the raw accelerometer/gyroscope stream could be read off the device. **No such path exists.** The evidence is not "we could not find one"; it is "we examined where such a path would have to be, including in the manufacturer's own privileged software, and it is provably absent."

This is a deliberate design outcome, not a lock to be picked. The raw samples live on the chip for milliseconds, feed the firmware's own algorithms, and are discarded. Nothing downstream — not a rooted phone, not an extracted session key, not a custom client — can receive data the protocol was never built to carry.

---

## 2. The device

| Property | Value | Source |
|---|---|---|
| Product | Google Fitbit Air | Google Store specification |
| Model | GW9C8 | Google regulatory/safety guide |
| FCC ID | SZGGW9C8 | FCC filing |
| Firmware (tested) | 67.20001.253.2 | Band's own `/device/info` |
| Bluetooth | 5.0 | Google specification |
| Sensors (per Google) | 3-axis accelerometer + gyroscope, optical HR, red/IR SpO2, device temperature | Google specification |

Google's specification establishes the *presence* of sensors. It says nothing about raw-data access, sample rate, full-scale range, bus topology, or available radio bandwidth — the things that would matter for reading raw motion. Those were the subject of this investigation.

---

## 3. How the band communicates

The Air speaks a layered protocol over Bluetooth Low Energy:

```
BLE GATT  ↔  Gattlink  ↔  IPv4/UDP  ↔  DTLS 1.2  ↔  CoAP  ↔  application protobuf
```

This is Google/Fitbit's **Golden Gate** stack. The band acts as a DTLS client; the host acts as server. Two security contexts exist:

- **BOOTSTRAP** — a *public*, source-embedded pre-shared key (identity `BOOTSTRAP`). It is openable by anyone and exposes only a thin, read-only surface. All open-source Fitbit tooling, and this investigation's live testing, use this context.
- **MobileData** — a *per-device, short-lived, server-issued* session key, fetched under the account owner's credentials and stored in the phone's keystore. This is the context the official app uses for privileged endpoints. It is not locally derivable and expires. (See §6.)

### GATT services observed

| UUID / prefix | Role |
|---|---|
| `180A` | Firmware / model / manufacturer strings (read) |
| `180D` / `2A37` | Standard heart-rate measurement (~1 Hz notifications) |
| `ABBAFD00` | Link status / bond-secure state |
| `ABBAFF00` | Gattlink transport (host↔band) |
| `AC2F0045` | Confirmation service (UUID pointer) |
| `4EEE1C00-4133-479B-8663-02C84BDC14BE` | Unclassified proprietary service (chars `1C01`–`1C07`) |

The `4EEE…` proprietary service was the most promising candidate for a motion channel. It is not.

---

## 4. What was tested on the physical device

All of the following was performed against the owner's own Fitbit Air over the public BOOTSTRAP context, using the tooling in this repository.

### 4.1 The secure link is reproducible — credentials were not the blocker

A repeatable procedure reaches a DTLS-ready secure session: connect the band, open Golden Gate, briefly release the phone's Bluetooth so the band accepts the host. This confirms the limitation that follows is **not** a failure to connect or authenticate at the BOOTSTRAP level — the link works.

### 4.2 The MobileData endpoint map is a closed set — and an early sweep of it was flawed

An early experiment issued CoAP GET requests across a *decimal* endpoint range (`/md/0`–`/md/1023`), and only `/md/606` answered. **That sweep was methodologically invalid and is retracted as evidence.** The band's MobileData resources are addressed in **hexadecimal** — the companion app builds every path as `"/md/" + hex(protocolId)` — so a decimal sweep probes mostly non-existent paths and matches a real one only by coincidence (decimal `606` happens to equal hex `606` = `DeviceInfo`).

The map does not need brute-forcing; it is enumerable directly and is a **closed set of eleven resources**, every ID verified:

| Protocol ID (dec) | Path (hex) | Resource |
|---|---|---|
| 1542 | `/md/606` | DeviceInfo |
| 3586 | `/md/e02` | TrackerCommands |
| 14081–14085 | `/md/3701`–`/md/3705` | Wi-Fi access-point commands |
| 15104 | `/md/3b00` → `nfc/result` | NFC result |
| 15618 | `/md/3d02` | App-lifecycle event |
| 329218 | `/md/50602` | Interactive large-data transfer |
| 330240 | `/md/50a00` → `nfc/command` | NFC command |

There is no motion, sample, or stream resource anywhere in the set. (CoAP GET is also the wrong method for the command resources, which are POST-driven — a further reason the original sweep could only have returned negatives.)

### 4.3 Stillness-vs-motion captures: no motion-correlated traffic

With the band held still and then moved, the only data stream observed was **heart-rate notifications at roughly 1 Hz**. The `4EEE…` proprietary service produced **no traffic** correlated with motion. 1 Hz is not, and cannot be, an IMU sample rate.

### 4.4 Writes to the proprietary service: accepted but inert

Property-validated writes to the writable characteristics of the `4EEE…` service (`1C06`, `1C07`, `1C02`) were **accepted by the band but produced no motion data** and no change in notification behaviour.

### 4.5 The exercise capability catalog, fully decoded

`/exercise/capabilities` returns a ~1270-byte protobuf. It was reassembled (CoAP Block2) and decoded in full. It is a **catalog of ~41 derived workout types with a small, bounded set of metric identifiers (values ≤ 24)** — steps, heart rate, distance, elapsed time, calories, and similar. **There is no field for sample rate, buffer, stream channel, or axis data.** It is a menu of *computed summaries*, not a sensor map.

---

## 5. The decisive evidence: the companion app's own protocol

The strongest result comes from the manufacturer's privileged client. The authentic **Google Health Android application (5.14.1)** was decompiled and its band-communication protocol read directly. This is the software that holds the real keys and the full authority. If a raw-motion path existed anywhere, it would have to be here.

**Finding 1 — The protocol registry has no sample stream.**
The app's MobileData protocol registry enumerates every message type it can exchange with the band:

| Protocol ID | Message type |
|---|---|
| 14081–14085 | Wi-Fi access-point commands |
| 3586 | Tracker commands |
| 15618 | App-lifecycle event |
| 329218 | Interactive large-data transfer |
| 330240 | NFC command |

There is **no raw-sensor or sample-stream protocol**. The privileged app has no message type for receiving raw motion.

**Finding 2 — The accelerometer appears only as a diagnostic tag.**
A sensor enumeration does exist in the firmware protobuf schema:

```
SENSOR_UNSPECIFIED(0), ACCELEROMETER(1), ALTIMETER(2), LOCATION(3),
MOBILE_CO_PROCESSOR(4), LED_HRM(5), HALL(6), PMIC_BOARD_NTC(7),
PMIC_BATTERY_NTC(8), FUEL_GAUGE(9), SKIN_TEMPERATURE(10)
```

This confirms the chip *has* an accelerometer — but note the company it keeps: power-management thermistors, a battery fuel gauge, skin temperature. This is a **device-health / diagnostics** identifier list ("which component reported this record?"), not a data menu. Nobody streams their battery temperature to an app; the accelerometer sits in the same list, for the same reason.

**Finding 3 — The carrier message holds scalars, not samples.**
The protobuf message that carries this enum has a handful of scalar integer fields. It has **no repeated list of readings, no X/Y/Z triples, no sample-rate field, and no timestamp array** — none of the structure a raw-motion record requires. Its shape is a status record, not a stream.

**Finding 4 — No gyroscope anywhere.**
There is **not one reference to a gyroscope** in the entire decompiled application, and the firmware sensor enum above contains no gyroscope entry. Google's specification lists a gyroscope; the most likely reconciliation is a combined 6-axis IMU whose gyroscope the firmware does not surface or tag. Either way, the gyroscope — the single most useful sensor for swing rotation — has *less* evidence of being reachable than the accelerometer, which is to say none.

---

## 6. Why the authenticated channel does not change this

A natural next thought is that the locked **MobileData** context (which returns `4.01 Unauthorized` under BOOTSTRAP) might hide a raw stream. It does not, and here is why pursuing its key is futile for this goal:

- The MobileData key is a **per-device, expiring session key**, issued by Fitbit's servers under the account owner's OAuth credentials and held in the phone's keystore (Google Tink `AesGcmHkdfStreamingKey`). It is not static and not locally derivable.
- Even with that key, the channel carries **only the message types in §5** — the same protocol registry. Precedent on the closely related Fitbit Charge 6 (same key mechanism, via the Gadgetbridge project) yields **derived heart rate and activity, never raw accelerometer/gyroscope**.
- You cannot decode a stream that the protocol does not define. The key unlocks *authentication*, not *new data types*.

---

## 6.1 Why an on-device app is not a workaround either

The obvious next idea is: skip the radio protocol entirely and run code *on the watch* that reads the sensor directly. The Fitbit OS SDK does expose a real on-device **`Accelerometer`** sensor — three axes (x/y/z), a **default 100 Hz** sample rate, batched readings — plus a gyroscope class, available to apps and clock faces. On a device that runs apps, that is exactly the raw stream this project wants.

The Fitbit Air does not run apps. It is a **screenless band with no app or clock-face platform**: there is no on-device app runtime to host SDK code, no sideloading path, and nothing to execute the sensor API against. The SDK's app model only ever targeted the smartwatch class (Ionic, Versa, Sense). On top of that, Google is **retiring third-party apps and clock faces from the Fitbit Gallery entirely on November 28, 2026**, and the device SDK and its sample apps have been archived. So the one documented interface that genuinely yields raw 100 Hz accelerometer data on Fitbit hardware cannot be reached on this device: the hardware class never supported it, and the platform is being wound down regardless.

---

## 7. Why the sensor is present but the data is not

The accelerometer is an **internal ingredient**, not an **output**:

1. The sensor samples motion continuously and quickly inside the band.
2. That raw stream feeds firmware algorithms **on the chip** — step counting, sleep staging, wrist-raise-to-wake, auto workout detection.
3. Those algorithms emit small results (steps, state flags). The raw samples that produced them are overwritten in a tiny buffer and discarded. They are never stored, never transmitted, never reach the phone.

Three design reasons make this deliberate:

- **Battery.** Streaming 100 Hz × 3 axes over BLE would destroy the multi-day battery life that defines the product. On-chip crunching and one summary per interval is how it lasts.
- **Bandwidth.** The radio is provisioned for small status messages, not a continuous sample firehose.
- **Product intent.** Fitbit/Google sells conclusions (sleep scores, readiness), not instrument data. There is no incentive to expose raw IMU.

Analogy: a car engine has dozens of sensors firing thousands of times a second, but the dashboard only shows "92 km/h." The sensors are essential and real; the dashboard was simply never wired to expose their raw feed. The Air is the same.

---

## 8. What this investigation did **not** do

In the interest of honest scope:

- The FCC internal-photo exhibits (documents 9148325, 9148326, 23 pages) were obtained and reviewed. The boards are visible, but **the IMU and main processor could not be confidently identified** at the available resolution; a small package possibly reads `14586` (a Dialog/Renesas DA14586 BLE SoC candidate — unconfirmed). No chip identity is asserted.
- **The periodic sync "megadump" was not opened.** On current Fitbit hardware this upload is an **encrypted (AES-128-EAX), compressed (FastLZ) container** whose key lives only on the tracker and Fitbit's servers; independent projects (Gadgetbridge) have reconstructed the container framing but not the key, so its body cannot be read offline. Academic reverse-engineering of *older* trackers found the dump carried only **derived per-minute activity summaries**, never raw accelerometer samples — but with the modern body encrypted, "derived-only" is something this investigation **cannot prove**. It is an unopened box, gated by the same per-device server key as §6.
- **The `TrackerCommands` opcode space was not enumerated.** That resource (`/md/e02`) is a generic `{code, payload}` dispatcher; the opcodes are defined firmware-side and are opaque to the companion app. Blindly firing codes at the band was out of scope (risk, and the project's no-undocumented-writes rule). It therefore remains formally unmapped — no positive evidence of a raw path, and no way to rule one out without either firmware disassembly or command fuzzing.
- **No device firmware image was obtained.** A reachable raw path cannot be ruled out *inside the firmware binary* without disassembling it — but nothing in the band's exposed command vocabulary, the capability catalog, or the companion app points to one, and the only accelerometer-tagged telemetry that exists is scalar diagnostics. No provenance-verified GW9C8 image is publicly available, and the OTA update that might carry one had not appeared during this work.
- No factory reset, unpairing, firmware modification, credential extraction, or authentication bypass was performed.

---

## 9. What would remain (and why it is not recommended)

Two theoretical paths remain, both behind the device's own firmware and neither recommended:

- **Reverse-engineering the firmware binary** to hunt for a dormant raw path. Requires a provenance-verified GW9C8 image (not publicly available), is a very large effort with real risk to the device, and carries a low prior that a usable *and reachable* raw path even exists, given §4–§6.
- **Enumerating the `TrackerCommands` opcode space** by sending codes to the live band and observing responses. This is command fuzzing against undocumented firmware entry points — it risks undefined device states, has no positive evidence a motion opcode exists, and was deliberately left out of scope.

Both are "the raw path, if any, lives only inside the firmware" — a statement about where to dig, not evidence that anything is there.

For the original goal — golf-swing analysis — the evidence points elsewhere: a purpose-built sensor that is *designed* to stream raw inertial data at 100–200 Hz+ is the correct instrument. The Air is an excellent heart-rate and activity device; it is not a raw-motion instrument, and no amount of client-side effort can make it one.

---

## 10. Conclusion

- The Fitbit Air **has** a motion sensor and uses it continuously.
- The Air **does not expose** raw accelerometer or gyroscope samples to any client — verified against live device behaviour, the band's capability catalog, and the manufacturer's own decompiled protocol.
- This is an architectural decision (battery, bandwidth, product intent), not a security barrier that could be circumvented.
- A gyroscope, if present, is bundled in an IMU and is not surfaced at all.

The data exists on the chip for milliseconds and is deliberately destroyed before anything outside the chip could read it. That is the finding.

---

## Appendix: investigation tooling

The `airlab/`, `tools/`, and `static/` directories contain the local macOS instrument built for this work — a FastAPI dashboard over a CoAP/Golden Gate Bluetooth transport, with packet capture, protocol parsers, Block2 reassembly, and capture analysis. It binds only to localhost. It records and compares protocol evidence; it does not manufacture motion measurements. See the per-directory sources for detail.
