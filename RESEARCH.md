# Research dossier

Research date: December 12, 2026 (America/Toronto). Raw capture times use UTC. Scope: public source inspection, read-only web retrieval, local native builds and offline tests; device unavailable throughout.

## Evidence discipline

- **Vendor-confirmed:** direct specifications/regulatory documentation.
- **Source-verified:** code or metadata inspected at a recorded commit; not proof of hardware execution.
- **Community-reported:** authors' physical observations, not reproduced here.
- **Synthetic-tested:** AirLab behavior against generated fixtures/test doubles.
- **Unknown:** requires an actual artifact, complete capture or physical validation.

No returned endpoint or statistical correlation is promoted to raw IMU identification without a validated schema, timing, units, axes and repeatability.

## Requested repositories

### raphaelhauser/fitbit-air-mac

[Repository](https://github.com/raphaelhauser/fitbit-air-mac), pinned `6f17660a7a09a44f75ca97c383c8753fb0de68b8` (November 26). MIT code, fetched Golden Gate Apache-2.0 / Mbed TLS / lwIP dependencies. One commit, no issues at retrieval. Relevant inspected files: `core/gg_explorer.c/.h`, `gg_explore.py`, `fitbit_buzz.py`, `coap_deep_scan.py`, `pklg_analyze.py`, `README.md`, `docs/FINDINGS.md`, build script/CMake.

This is the most directly reusable macOS path: Bleak invokes CoreBluetooth; a native C library provides the proven reference protocol stack. Building a second Swift transport and fresh DTLS stack would duplicate work. AirLab imports only its library loader and retains an attributed native fork; it does not run the upstream scanner/controller/probe programs against hardware.

Independent code audit: the scanner yields **624** unique routes, saved in `research/audited-wordlist.json`. The 869 claim includes an unpublished second round. No per-route scan JSON or public physical `.pklg` was present in the inspected Air client trees. Consequently, neither the exact 869 requests nor all claimed negative responses can be independently replayed offline. An author calling 5.xx an “exists” oracle is a heuristic, not complete semantics or a proof of absence.

The original C bridge returns only one payload and discards CoAP options. That makes large capabilities misleading if interpreted as complete. AirLab preserves response datagrams and implements bounded sequential Block2 requests. Incoming default 4.04 responses can change event behavior; this is documented rather than described as fully passive observation.

### medpar/pebble

[Repository](https://github.com/medpar/pebble), pinned `ac1b90fc08f923efe0d5f2d3621119f7835fea35` (October 26), MIT. Inspected README, protocol/research/acceptance notes, app tree and history. Issue #1 reports connection timeout; a report is not proof of a known fix.

Important distinction in its research log: some Android-decompilation findings were recovered transcripts, with original APK no longer available. They are not independently repeated static analysis. Later authors report a normal MD-session capture with 65 band→phone and 66 phone→band application records, matching both DTLS Finished values and authenticated CCM decryption. Requests include `/alarms`, `/device/info`, `/liveactivity`, `/aspen/info`, `/app/outbox`, `/exercise/sessions`, `/sync/dump`. This is a strong lead for observing the official session, but raw keys/captures/decryptor were kept private. AirLab cannot validate that capture from the published repository alone.

### dj-thank/fitbit

[Repository](https://github.com/dj-thank/fitbit), pinned `d5933bc6129023d50cb7e4c4ea6ca9e4f8ad3953` (August 31). Inspected BLE manager/GATT probe, posture engine, diagnostic logging, tests, README and PR #1 session-isolation fix. **No software license selected.** Local reference clone only; no source incorporated into AirLab.

The project is a diagnostic Android collector. `PostureEngine` has calibration/filtering/hysteresis, but its expected `MotionSample` has no verified Air packet producer. Phone double-pulse haptics must not be mistaken for control of the Fitbit motor. It does not demonstrate raw acceleration or angular velocity access.

### pub.dev/packages/fitbit_air

[Package](https://pub.dev/packages/fitbit_air) → [ThoreKoritzius/fitbit-air](https://github.com/ThoreKoritzius/fitbit-air). Pub API reports **0.4.0**, published November 24; archive hash `234110a781e310b64776c359e99c09695091bd6d4a3d2ae72b691bfbfdd9b87d`. Metadata saved; the archive itself was not used as the source clone. GitHub inspected at `3615dc674da638352017c5995e545d7c8f39eb2a` (December 9). Later Air Relay app versions are not the package version.

Read `doc/research.md`, README/changelog, Android client/types/events and recent PR metadata. Important recent evidence: PRs #68/#70 fix concurrency, warm-link recovery and TX fallbacks; #11 upgrades the Android bundled Mbed TLS to 2.28.10; #15 keeps a session open for repeated pulses. These are implementation/coexistence improvements, not new IMU access.

Useful source tracing: `CoapRequestUtils` numeric protocol routing; DeviceInfo 1542 → `/md/606`; LiveActivity protobuf fields are calories/steps/distance/floors/active minutes/heart rate/confidence/zone minutes. Wrist-presence event names are not tap events. Some negative tap experiments lacked LED recognition, suffered ~60-second disconnects, or were confounded by natural alarm cessation. Those limitations matter.

## Additional sources inspected

- [Google-Health-API/golden-gate](https://github.com/Google-Health-API/golden-gate/tree/b8a6f2552e12aaf92c1549dc88a41c9b7e73f1aa): native transport implementation, CoAP option/block APIs, DTLS key resolver and Apple port. Reference architecture [security](https://github.com/Google-Health-API/golden-gate/blob/b8a6f2552e12aaf92c1549dc88a41c9b7e73f1aa/docs/src/architecture/security.md). A general remote-shell/test feature in a reference library does not establish that production Air exposes it.
- [octavi42/airbuzz-app](https://github.com/octavi42/airbuzz-app): native Swift/CoreBluetooth + C core, settings implementation and fake-band loopback tests. Locally cloned and compiled separately for software-only protocol validation. Its private/platform-specific surfaces were not substituted for AirLab's simpler macOS adapter.
- [jotx19/fitbit-air-ble-protocol](https://github.com/jotx19/fitbit-air-ble-protocol): PacketLogger workflow and DTLS handshake parsing. Its early conclusion that haptics require private keys is superseded by BOOTSTRAP-capable clients. Its simplified stack diagram places CoAP/DTLS in a misleading order; application CoAP is protected by DTLS, then carried in UDP/IP/Gattlink.
- [benallard/galileo](https://github.com/benallard/galileo): historical Linux sync for One/Zip/Flex/Force/Charge/Charge HR; newer devices experimental at that snapshot. Not an Air raw-sensor API.
- [bechirBOUALI historical Fitbit security project](https://github.com/bechirBOUALI/Analyzing-the-security-of-fitbit-wereable): includes an old firmware dump, SWD/STM32L notes, assembly and research-paper links. No evidence this is an Air image; excluded from any Air firmware interpretation or execution.
- [Saksham Bedi write-up](https://sakshambedi.com/blog/reverse-engineer-google-fitbit-air): reports API exports, BOOTSTRAP capture and unsuccessful normal-session key recovery. A factory reset and 2,861 window candidates were tried by that author, not here. Later Pebble reports different credential access results, so failure is scoped to an app/version/flow rather than a universal impossibility. Cloud HR/steps export is not raw IMU access.
- [Google community raw-IMU request](https://support.google.com/googlehealth/thread/472470737?hl=en&msgid=473110149): search surfaced a request, but fetched content was only a help shell. No answer or API availability inferred.

GitHub search also surfaced AirBridge, cuff, notification bridges, health dashboards and HR overlays. Their existence is recorded in `additional-repos.json`; no claim of exhaustive source audit is made for those additional hits.

## Firmware / diagnostics / storage

No authentic Air firmware update package, complete official APK/IPA, sensor schema or raw motion capture was acquired. Therefore no fresh official-app decompilation, Air firmware disassembly, sensor-bus identification or firmware-string discovery is claimed. `tools/firmware_inventory.py` is prepared for a legitimate supplied artifact; it hashes and inventories candidate strings without executing or flashing it.

Unclassified `4eee1c00` may be OTA/diagnostics, but silence is not classification. The public source findings report `/sync/dump` as high-entropy data after a 24-byte header; entropy does not prove either encryption or raw motion content. Normal DTLS decryption would not automatically decrypt an independently protected dump. No sync acknowledgement or deletion is implemented.

## Papers relevant to later validation

[Kim and Park, Scientific Reports (2024), “Enhancing accuracy and convenience of golf swing tracking with a wrist-worn single inertial sensor”](https://www.nature.com/articles/s41598-024-59949-w), DOI 10.1038/s41598-024-59949-w. Full article text inspected. Their inertial setup uses ±16 g, ±2000 dps, **200 Hz**; motion capture reference also 200 Hz. Their assumptions/model/calibration and validation do not transfer automatically to a Fitbit. This supports investigating range, clipping and timing before implementing golf metrics, not claiming those Air specifications.

Further literature leads are retained in `golf-papers.json`: Ghasemzadeh et al. (BodyNets 2009) body-sensor wrist-rotation work; van der Walt/Baron (2024) IMU placement pilot; later constraint-based drift-correction preprint. Search snippets alone were not used for numerical claims. For multiple segments, define anatomical coordinate systems and use relative orientations; single-device attitude does not independently measure wrist flexion/extension.

## Research retrieval caveats

Initial Python urllib requests failed local CA-chain verification; curl and later the installed certificate environment worked. An initial guessed Store path returned a generic storefront and was discarded; the correct `google_fitbit_air_specs` path supplied the specification. An initial assumed A4R FCC prefix was discarded after the official guide confirmed SZG. Google/Bing queries were unhelpful; Monid free search/fetch found the regulatory and academic sources. Actual FCC photo fetches remained blocked. No paid endpoints or user health uploads were used.
