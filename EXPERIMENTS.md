# Physical experiment protocol

## Common preparation

Read the charged-device checklist in README. Keep device mount, strap tension, host distance, firmware, subscriptions and exercise state constant within comparisons. Log side/placement, handedness, club, workload, phone connection state and whether the experiment is passive GATT or active BOOTSTRAP. Keep all raw packets locally. No background path sweep runs.

Before A: confirm at least one subscription is accepted. A zero-packet session may mean wrong subscription or disconnected transport, not an absent motion sensor. Record HR and RSSI as potential confounds, not motion measurements. Identify case axes using physical reference marks; sensor-axis mapping is unknown.

## Runner plans

| Plan | Automated timeline | Required physical action |
|---|---|---|
| A Baseline | 30 s stationary | Band resting still; log whether worn/on charger |
| B Orientation | 10 s each: stationary, case X+/X−, stationary, Y+/Y−, stationary, Z+/Z−, stationary | Hold multiple static orientations and controlled rotations. Record which faces/edges and approximate angles; no claimed sensor-axis identification |
| C Intensity | 15 s each: stationary, slow, stationary, rapid, stationary, oscillation, stationary | Keep radio geometry comparable; repeat matched motion cycles |
| D Golf | 10 s each: stationary, address, slow backswing, top, slow downswing, impact position, practice swings, putting, wrist flex/extend, stationary | Controlled movement windows, not a computed swing classifier. Use video and manual event markers |
| E Exercise | Same motion timeline as C, after explicit workout confirmation | Start workout using official app, hand over connection, verify session endpoint. Compare to idle C. If handoff ends workout, mark invalid and use phone capture |
| F Haptics | 5 s baseline; single pulse; doubles at 1 s, .5 s, .25 s requested spacing; rest | Explicitly enable known setting operation. Record actual physical vibration with an independent sensor/video/audio reference |

Runner supports 1–5 repeats, records phase starts/ends, actual duration, errors, observed firmware, source, subscriptions, raw event-ID boundaries and structured report. A stop saves a partial report; disconnect is a failed/incomplete trial. It never marks synthetic data as hardware. If endpoint preflight takes time, follow the actual displayed phase rather than a stopwatch started at the button click.

Repeat A/C and E three or more times. In additional sessions reverse or randomize movement order using explicit manual markers and record that method; the built-in named plans intentionally use the same repeatable order. Adjacent packets are autocorrelated; exploratory Mann–Whitney/BH results are screening aids, not inferential proof. Use separate trials and effect repeatability as the primary filter.

## Haptic measurements

Reported software latency is request dispatch → response, including protocol/host scheduling. It does not establish command → motor-onset delay. Record at least 20 isolated pulses in repeated F/manual trials with an external contact microphone/accelerometer or suitably timed video. Compare median and 95th percentile onset delay, jitter, requested versus delivered count, minimum distinguishable/reliable spacing, restoration outcome and reconnect behavior. Host dispatch scheduling may exceed the requested interval if a request takes longer; the actual offset is logged. Short requested spacing can merge pulses. No putting-metronome claim until those observations exist.

## PacketLogger workflow (prepared, not captured here)

Apple [Bluetooth developer page](https://developer.apple.com/bluetooth/) lists **PacketLogger in Additional Tools for Xcode**. Spotlight found no installed PacketLogger.app in this session. Xcode alone does not guarantee that separate download exists. Download from Apple's developer tools page with your normal account if needed; no login or device-profile installation was performed here.

For Mac↔band: use PacketLogger's supported local controller capture on the actual macOS/tool version. Verify it records your connection before interpreting a negative capture. CoreBluetooth does not expose raw over-the-air RF traffic.

For iPhone↔band: install Apple's current Bluetooth logging profile from [Profiles and Logs](https://developer.apple.com/bug-reporting/profiles-and-logs/) following Apple's version-specific instructions, connect/trust the iPhone as required, and select the phone capture if supported. Alternatively collect a sysdiagnose using Apple's current instructions and locate `logs/Bluetooth/bluetoothd-hci-latest.pklg`. Do not publish the whole sysdiagnose: it can contain unrelated personal information. Extract only the relevant log locally.

Start capture before the normal connection/handshake. Record quiet baseline, movement, active workout and matched quiet periods while the official app remains in control. Avoid running AirLab's active Golden Gate session simultaneously. Mark the beginning/end with a visible/audible event for external video alignment; reaction markers alone are not exact sensor timing.

```bash
.venv/bin/python tools/capture.py pklg /path/to/bluetoothd-hci-latest.pklg --output captures/phone-att.jsonl
```

The parser validates PKLG record sizes and ACL/L2CAP lengths, reassembles continuation fragments per connection/direction and extracts ATT. It does not assume fixed handles or scan arbitrary directories. Resolve handles from the captured service discovery. Capture timestamps are preserved as capture wall-clock, not relabelled as live monotonic time. Missing initial fragments are skipped; truncated final streams fail explicitly. Unsupported enhanced ATT channels and other PKLG variants may require Wireshark. Link-layer decrypted ATT can still contain encrypted Gattlink/DTLS application data. Raw traffic volume cannot establish raw IMU access.

## TrackMan and biomechanics validation, gated on sensor access

Use authorized exports only; no API scraping or account access is configured. Record shot IDs and common visible/audible timing events across AirLab, video and TrackMan. TrackMan 4 can help associate club delivery/ball outcomes with a candidate swing segment; it does not by itself validate anatomical wrist angles. TrackMan 3D's segment outputs and sampling/timebase need their own documented definitions and accuracy limits.

Only after a verified IMU stream: static bias tests, six-position acceleration checks, controlled angular-rate tests, range/saturation evaluation and clock-drift/dropout measurements. Then evaluate quaternion filters (Madgwick/Mahony or alternatives), dynamics-sensitive fusion, coordinate calibration and swing segmentation against references. Treat 100–200 Hz as a research target, not an Air feature. A single wrist device cannot independently resolve hand relative to forearm; use adjacent-segment reference and anatomical calibration for wrist flexion/extension.
