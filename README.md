# AirLab

Local macOS workstation for investigating raw motion access on the Google Fitbit Air. **Raw accelerometer and gyroscope access has not been established.** This application records and compares protocol evidence; it does not manufacture golf measurements.

## Start now

Clone the repo, then build and launch:

```bash
./setup.sh
./launch.command
```

Open **http://127.0.0.1:8766**. Double-clicking `launch.command` in Finder is also supported. If the port is occupied by the already running AirLab process, use that page rather than launching another instance. Stop with Ctrl+C in its terminal. Do not force-quit during haptic restoration.

Fresh installation on macOS with Python 3.11+, Git and Xcode Command Line Tools:

```bash
./setup.sh
./launch.command
```

`setup.sh` installs into `.venv`, fetches the pinned MIT macOS client if missing, builds its Golden Gate dependencies and AirLab's native extension, then runs AirLab's tests. Internet access is needed for setup, not for normal research sessions. The full pinned environment is in `requirements-lock.txt`; `requirements.txt` lists direct dependencies.

## First offline session

1. Select **Synthetic fixtures · no device data**.
2. Discover devices → select the synthetic device → Connect.
3. Subscribe to `synthetic-channel`. Open Golden Gate to enable fixture protocol responses.
4. Run A or C from Experiments. A is a real 30-second host timeline, generating explicitly synthetic packets.
5. Inspect the report, protocol records and Motion research analysis; export JSON, CSV or binary.
6. Disconnect before selecting Hardware. Each mode switch creates a separate capture directory.

Synthetic transport checks software behavior. Its packet rate, battery fields, responses and haptic timings are **not Fitbit measurements**.

## When your Fitbit is charged

1. Charge it, confirm ordinary operation and synchronize in Google Health. Record the current firmware. Do not reset, unpair, or install an update for this experiment.
2. In Google Health, enable **Share heart rate**. Release the phone's Bluetooth connection while the Mac owns the Golden Gate session; turning Bluetooth off in iPhone Settings is the community-tested approach. Control Center alone may not fully turn it off.
3. Launch AirLab from Terminal. If prompted, allow Bluetooth for Terminal/the responsible host in **System Settings → Privacy & Security → Bluetooth**. Relaunch if permission changes do not take effect.
4. Select **Hardware · CoreBluetooth**, Discover devices, select your band, Connect. Inspect firmware, model and services. Battery initially remains unavailable.
5. Subscribe to Heart Rate and the desired discovered notify/indicate characteristics. `abbaff02` is reserved for the managed Golden Gate transport. Run A before opening Golden Gate to establish the passive GATT baseline.
6. Choose **Open Golden Gate**. This performs the source-traced encrypted-link read, GATT database confirmation, and BOOTSTRAP handshake. In Protocol explorer, GET `/device/info` for battery and `/exercise/capabilities`, `/exercise/sessions`, `/exercise/metrics`, `/exercise` for the targeted idle baseline. Unsupported/unauthorized replies are evidence, not instructions to bypass them.
7. Run B, C and D with at least three repeats. Follow physical phase prompts. Save manual observations and an independent video timeline. Start gently; leave space for full swings.
8. For E, disconnect AirLab, restore phone Bluetooth, start a supported exercise through the official app, confirm it is active, then hand the connection back to the Mac. Check `/exercise/sessions`; confirm the E checkbox and repeat C's movements. Whether the session survives the handoff is itself unverified. If it does not, capture the normal phone session using the PacketLogger workflow in `EXPERIMENTS.md`.
9. F is optional and changes/restores the haptic setting. Enable that operation explicitly, leave haptics OFF if you prefer no device writes, and use an external recording to measure physical pulse onset. No metronome suitability is claimed.
10. Export and retain the raw capture. Disconnect cleanly, restore phone Bluetooth and verify Google Health sync and the original haptic strength. If restoration was not verified, inspect the setting before another haptic test.

## Implemented

- Real Bleak/CoreBluetooth discovery, selected-device connection, GATT inventory, reads and notification subscriptions; standard firmware/model/manufacturer reads and explicit connected RSSI reads.
- Native C Golden Gate, IPv4/UDP, DTLS 1.2 and CoAP reused from the inspected macOS project. Source-traced confirmation only; no arbitrary GATT writes.
- Fixed, evidence-based GET endpoint explorer and Block2 reassembly with offset, size and ETag checks. Incoming requests are logged and receive the upstream 4.04 policy; AirLab does not acknowledge/delete sync records.
- Local JSONL capture with UTC and monotonic nanoseconds, direction, protocol layers, endpoint, codes, sizes, hex, application request IDs and response CoAP message IDs/tokens. Wire response records and assembled payloads are distinct.
- Protobuf wire, CoAP and Bluetooth HR decoders; explicit CBOR syntax inspection; byte comparisons, packet-rate/jitter/entropy statistics and exploratory baseline-vs-phase tests with multiple-comparison adjustment.
- Guided A–F timelines, repeats, manual markers, partial-trial preservation and automatic JSON reports; local research notebook.
- Source-traced single/double/triple haptic sequences with read-before-write, OFF refusal, verification/restoration and fault latch.
- JSON/CSV/framed binary exports; offline PacketLogger ACL/L2CAP/ATT reassembly; read-only firmware string/hash inventory tool.
- Local-only server, request token and same-origin checks, no external scripts/fonts, no telemetry. Raw bytes are private local research data and may include identifiers or health information.

## Evidence and limits

Read `FINDINGS.md` for the result and `RESEARCH.md` for citations. All hardware behavior described from other repositories is labelled **community-reported**, not measured on your unit. `HARDWARE.md` separates vendor specifications from unknown chip identities. `HYPOTHESES.md` ranks the remaining motion-access paths. `LIMITATIONS.md` is the acceptance boundary.

## Files

| Path | Purpose |
|---|---|
| `airlab/` | Transport, protocol decoders, capture, analysis, API and experiments |
| `native/` | Attributed C bridge plus AirLab Block2/wire-response extension |
| `static/` | Local research dashboard |
| `tools/` | Offline packet and firmware inspection |
| `tests/`, `fixtures/` | Automated checks and labelled example payloads |
| `captures/<session>/` | Raw private JSONL, reports and notebook entries; ignored by Git |
| `research/upstream/` | Full local reference clones; never executed as device probes |
| `research/repositories.json` | Exact checked-out commits |
| `research/audited-wordlist.json` | 624 reproducible scanner routes, preserved without sending them |
| `research/evidence/` | Retrieved source records, hashes and build/test evidence |

## Research commands

```bash
.venv/bin/python -m pytest -q
.venv/bin/python tools/capture.py analyze captures/SESSION/events.jsonl --output captures/SESSION/analysis.json
.venv/bin/python tools/capture.py pklg /path/to/bluetoothd-hci-latest.pklg --output captures/phone-att.jsonl
.venv/bin/python tools/capture.py binary /path/to/export.bin --output captures/imported.jsonl
.venv/bin/python tools/firmware_inventory.py /path/to/owner-supplied-image.bin --output captures/firmware-inventory.json
```

PacketLogger import extracts ATT records; it does not decrypt arbitrary private DTLS sessions. No authentic Air firmware image or public raw Air motion capture was obtained. Historical Fitbit firmware in a reference clone is not compatible Air firmware.

## Compare idle and active exercise reports

After completed C and E trials, compare their recorded rates, payload sizes and endpoint results locally:

```bash
.venv/bin/python tools/compare_experiments.py captures/IDLE/experiment-ID.json captures/ACTIVE/experiment-ID.json --output captures/idle-active-comparison.json
```

The comparator flags incomplete trials and differences/missing values in source, firmware, subscriptions, protocol mode and timeline speed. `metadata_matched` does not prove equivalent mounting, exercise state, radio conditions or raw motion access. Reports created before these metadata fields were introduced correctly require review.

Interval statistics now exclude gaps between separate labelled phases. Endpoint preflight/postflight traffic has separate labels. Restart AirLab to load code updates if an older server is still running.
