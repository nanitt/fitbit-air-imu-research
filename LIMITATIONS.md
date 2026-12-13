# Limitations and acceptance boundary

## Not established

- No connection, notification, endpoint response, haptic actuation or sensor measurement from the owner's Fitbit was obtained. Hardware was unavailable.
- No raw IMU decoder, sample rate, gyro/accel scale, axis map, quaternion output, swing score, wrist-angle calculation, tempo detector or impact detector is implemented. Those features would imply unsupported data access.
- No Air processor/IMU part number, public authentic firmware image, validated firmware update parser or complete official-app schema was established.
- Published claims of 869 negative routes are not independently reproducible from the committed 624-route generator and missing raw result logs.
- Official companion-app decompilation was not reproduced; published recovered/static findings are attributed as such. No official app binary was supplied. No private keys, credentials or health exports were requested or extracted.

## Hardware-facing implementation

- Bleak/CoreBluetooth and the compiled Golden Gate bridge are real, but hardware connection, bonding prompts, GATT confirmation UUID byte order, service membership, BOOTSTRAP fallback, sustained notification throughput and clean phone handoff need physical acceptance. A failed confirmation is refused rather than guessed.
- The stack has a single session and serializes requests. It has no automatic reconnect/retry storm. Disconnect/reconnect is the deliberate recovery path.
- Block2 assembly is software-tested; token continuity, server timeout/ETag behavior and full capability delivery on an Air are unverified. Per-block records survive assembly errors. No CoAP Observe API or Block1 upload is offered because no motion-specific subscription/upload semantics were established.
- Incoming requests receive the upstream 4.04 response. This can affect retries/event delivery. Results do not equal passive observation of the official companion app.
- Haptics change persistent strength briefly. Restoration is verified when communication succeeds, but cannot be guaranteed across link/power failure or forced process termination. Further pulses latch off after restoration failure. Check Google Health in that case.
- Actual pulse patterns, ON/OFF semantics across firmware, onset latency, minimum reliable spacing and tempo-feedback usefulness require physical validation. Software deadlines are not real-time motor scheduling.
- Connected RSSI uses a feature-checked Bleak CoreBluetooth backend method. It may vary by future backend version and is not biomechanics.
- Pinned upstream cryptographic dependencies are research reference code. The macOS library has not been updated to mirror every newer Android dependency patch; build success is not a security audit or a production-device certification.

## Analysis and capture

- Packet rate measures host delivery events, not sensor sample rate. Batching, retransmission, link scheduling, duplicates and multiple representations matter. Charts exclude decoded CoAP copies; tables group layers separately.
- Byte-level variability and Mann–Whitney/BH comparisons are exploratory. Encryption, counters, HR, elapsed time, orientation-dependent radio propagation and temporal autocorrelation confound interpretation. P/q values are not confirmatory evidence of motion channels.
- Repeated trials should be compared with consistent firmware, source, protocol mode and movement method. The convenience repeatability summary aggregates same-source stream labels and does not automatically control all these factors. Review underlying reports before drawing conclusions.
- UI retains 10,000 events and shows the latest 300 matching packets. Complete session events remain on disk. Analysis/export loads the current file into memory; very long/high-rate sessions may need chunked processing. Disk-full failure is not a validated recovery case.
- Nanosecond fields represent host clock resolution, not physical timing accuracy. Manual markers include human reaction delay. External clocks require alignment.
- Imported PacketLogger extraction is a CLI workflow, not a full replay/DTLS-decryption feature in the dashboard. It covers classic ATT over L2CAP CID 4; capture-format and enhanced ATT variations may need Wireshark.
- No public physical Air capture was available in the inspected sources for independent parser validation. Fixtures use documented hex examples or explicitly constructed wire messages; native loopback uses a fake band.

## Privacy and deployment

Bind only to localhost. Raw BLE/protobuf bytes may contain device IDs, host metadata or health information even though discovery identifiers are pseudonymized and key identities are redacted from native text logs. Captures are private files, excluded from Git, never uploaded by AirLab. Do not publish them without review. No authentication against other local OS users is claimed; the app is for the owner's local workstation.

The working server was checked at desktop and 390 px narrow layout. No iPhone-hosted native build, App Store distribution, background service, code signing, full assistive-technology audit or multi-user deployment was performed.
