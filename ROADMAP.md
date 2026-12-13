# Roadmap

## Completed offline

Source verification and eight dedicated local clones; source/issue/history research; exact reproducible route audit; primary vendor/regulatory references; paper review; native Golden Gate builds; local workstation implementation; A–F runner; raw logs/export; protocol/analysis tools; software tests and rendered UI verification.

## First charged-device session

Establish firmware/identity, permission and passive GATT baseline. Verify subscriptions, first valid HR frame, native handshake, device info/battery and read-only exercise responses. Confirm clean reconnect to Google Health. Preserve failures and all raw packets; do not broaden writes to make a test pass.

## Motion access investigation

1. Repeated idle/active exercise comparisons with full capabilities payloads and independent markers.
2. Trace official-app protocol translators and subscriptions from a legitimate artifact; build a narrowly justified new request list.
3. Official iPhone PacketLogger captures with complete handshake and exercise transition; distinguish outer DTLS from inner sync record encryption.
4. FCC internal photos obtained and reviewed. The main processor and IMU remain unidentified from available resolution. Seek an authentic Air firmware package for read-only inspection, preferably from a future OTA capture. No flashing, debug-port writes or destructive disassembly without separate explicit approval.
5. Promote a candidate only after framed samples, timestamps/counts, signedness/units, static/moving controls, false-positive checks and independent validation.

## Golf features, only if motion access succeeds

Document real rate/range/clock/dropout limits. Assess 100–200 Hz feasibility, gyro bias, drift, dynamic acceleration rejection and clipping. Then evaluate coordinate alignment, quaternion sensor fusion, segmentation, backswing/downswing timing, transition/impact evidence and repeatability. Relative hand/forearm orientation requires adjacent-segment reference and anatomical calibration. Use TrackMan only through authorized outputs and within its measurement definitions.

## Fallbacks if evidence eventually rules out useful motion access

Source-traced haptic coaching with measured latency; camera or authorized TrackMan-triggered feedback; HR in pressure-practice sessions; external ESP32/IMU data with Fitbit as optional feedback. These are future alternatives, not evidence that the primary investigation is finished.
