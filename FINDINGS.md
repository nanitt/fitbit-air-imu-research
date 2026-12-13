# Findings — 12 December 2026

## Outcome

The hardware contains motion sensors according to Google, but **no verified path to their raw samples was found**. AirLab's offline research and preparation are complete enough to begin controlled device testing. Raw motion feasibility remains open; neither availability nor impossibility is established.

## Verified in this investigation

1. All four requested references exist. Their actual source, repository history and GitHub issue/PR metadata were retrieved. Exact commits are recorded in `research/repositories.json`.
2. Google's current Air specification explicitly lists “3-axis accelerometer + gyroscope” and Bluetooth 5.0. Google's regulatory guide identifies model GW9C8 / FCC ID SZGGW9C8. Manufacturer/model of the sensor IC and processor are not established.
3. The macOS scanner's committed `build_wordlist()` generates **624 unique GET routes**. Its README/findings claim 869 total including a second round. The repository has a single initial-release commit, no issues at retrieval, and does not include the full second-round list or per-request raw results. The 869-run claim cannot be independently reconstructed from those artifacts. The published code also probes haptic setting types 1–10 through PUT `/settings`.
4. The five requested paths appear in the macOS source/notes. They are community-reported endpoints, not freshly queried against the owner's band. Active-exercise raw-motion responses are not demonstrated by the inspected material.
5. `dj-thank/fitbit` explicitly leaves its IMU decoder unimplemented. Its posture mathematics consumes a `MotionSample` abstraction; it does not produce that abstraction from Air packets. Its haptic implementation is phone-side.
6. The Flutter package's current published version is 0.4.0, Android-only. Its GitHub HEAD includes later changes through December 9; package release and application release numbers must not be conflated. It supports haptics, battery, HR and wrist presence, not raw IMU.
7. `/md/606` is a particularly useful source-traced alias: Android protocol ID 1542/0x606 → DeviceInfo. It is absent from the 624-route guessed wordlist. This does not mean it is an IMU route; it demonstrates why tracing protocol IDs can outperform path guessing.
8. The original native library and AirLab's extension compile on this Mac. Software-only tests and UI checks are recorded in `VALIDATION.md`. No physical BLE operation was performed in this investigation.

## Community-reported behavior, not independently measured here

| Observation | Evidence | Boundary |
|---|---|---|
| Golden Gate BOOTSTRAP connection works on macOS | Hauser source + findings, FW 67.20001.253.2 | User's firmware, bond and session coexistence untested |
| `/exercise/capabilities` returns large protobuf body | Hauser findings; Block2 reported | Full schema and metric-ID meaning not published |
| `/exercise/sessions` empty while idle | Hauser findings | Active session still needs testing |
| `/exercise/metrics` gives 5.00 while idle | Hauser findings | Does not prove raw metrics or why the handler failed |
| `/exercise` gives 4.05 to GET | Hauser findings | No undocumented POST/PUT is authorized or implemented |
| `/device/info` and `/md/606` expose battery | Independent macOS and Android implementations | Field mappings may change by firmware |
| `/liveactivity` returns 4.01 under BOOTSTRAP | Multiple implementations | Source-traced fields are activity summaries, not raw IMU |
| Standard HR notifications ~1 Hz | Community physical tests | Not IMU sample frequency |
| WRS_ON/WRS_OFF events received | Android controlled presence trial and macOS findings | No anatomical angle or tap classification |
| No motion-correlated traffic on unclassified service in earlier trials | macOS/Android reports | Different ack policy, firmware, mode and gesture positive controls matter |

## Strongest next work

1. Compare idle vs officially started exercise, retrieve complete Block2 capability data, preserve metrics/session responses and trace metric IDs.
2. Trace official-app exercise translators, `/md/<hex>` mappings, subscription options and diagnostic dispatch tables using an owner-supplied app artifact. A class name or enum alone is not proof of Air support.
3. Capture the normal official-phone session during the same controlled trial. Compare direction, packet timing and sizes before attempting semantic interpretation. The transport's encryption and the sync dump's inner encryption are separate barriers.
4. Inspect actual FCC internal photos and a provenance-verified Air firmware package if available. Do not infer chip models from other Fitbit generations.

## Approaches not repeated

No 624/869-path sweep, private-key brute force, pairing reset, cloud credential interception, firmware modification or speculative write was run. The historical blog's unsuccessful 16-byte-window key search and factory-reset capture are not recommended next steps. Broad claims that raw samples “never leave the band” exceed the demonstrated evidence.
