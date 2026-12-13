# Ranked hypotheses for raw motion access

Ranking is next-experiment value, not a probability of success. All raw-IMU hypotheses remain unverified.

| Rank | Hypothesis | Actual evidence | Next discriminating test | What would weaken it |
|---|---|---|---|---|
| 1 | Exercise state activates an additional resource/metric stream | Capabilities/session/metrics paths reported; metrics gives 5.00 while idle; official app requests sessions | A/C idle vs E with confirmed active workout, same firmware/mount/subscriptions; complete capabilities Block2 bodies; track codes, packets and size distributions | Repeated active sessions with identical summary-only schema and no additional notifications; not merely one empty trial |
| 2 | A numeric `/md/<hex>` translator or subscription exists outside guessed names | `/md/606` maps to DeviceInfo and works in Android reports; guessed wordlist omits it | Obtain legitimate current app artifact; trace exercise, sensor IDs, resource builders and Observe/registration options end-to-end to Air model gates; only then add reviewed requests | Traced schema contains summaries only, or producer/model gating excludes Air |
| 3 | Normal MD-role session exposes data BOOTSTRAP cannot read | `/liveactivity` and sync controls reportedly 4.01; Pebble reports authenticated normal-session capture | Passive official-app A–E capture, fresh handshake and independent markers; identify legitimate plaintext schema if available through owner-authorized artifacts | Only summary fields and encrypted bulk sync; changed ciphertext alone is insufficient |
| 4 | Diagnostic/production-test path can export sensor data | Unclassified 4eee service has notify/write/read characteristics; firmware/test transport mechanisms exist generically | Inspect actual FCC photos, authentic firmware strings and official-app call sites; identify command semantics and reversibility before any write | Service traces resolve solely to DFU or unrelated functions; no sensor command producer |
| 5 | Historical sync records include sufficiently dense motion samples | Large sync dump reported; device necessarily processes motion internally | First establish container/record schemas and key hierarchy from legitimate source/artifacts; inspect local copies only | Confirmed derived summaries/feature vectors, irrecoverable decimation, or separate encryption without legitimate keys |

## Low-value repetitions

- Broad guessed-name scans: 624 published candidates already enumerated; second-round claim not reproducible. Add a candidate only with a new source/schema/state reason.
- Reading ciphertext as signed 16-bit “axes”: random-looking bytes and time counters generate plausible plots.
- Repeating double-tap tests without confirmed recognition, stable connection and negative controls.
- Treating local permission-group changes as authorization changes on the device.
- Expecting public Fitbit/Google Health intraday data to contain raw IMU samples.
- Resetting or replacing firmware to seek keys. Not in the initial approved scope and not supported by evidence here.

## Promotion criteria for a candidate motion channel

Preserve raw bytes; reproduce across independent trials; identify framing, sequence/timestamp, samples per packet, byte order, signedness and range. Show static orientation/gravity consistency, controlled rate response, positive/negative directions, independent clock agreement and rejection of stationary/HR/RSSI/counter confounds. Confirm accelerometer versus gyro separately. Report dropouts, batching, aliases, effective sample rate and clipping before any golf interpretation.
