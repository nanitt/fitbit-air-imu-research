# Protocol implementation and evidence

## Stack

```text
Local dashboard → FastAPI controller → Python transport
                                     ↓ Bleak / native CoreBluetooth
BLE GATT ↔ Gattlink ↔ IPv4 ↔ UDP ↔ DTLS 1.2 ↔ CoAP ↔ application protobuf
                 native Google/Fitbit Golden Gate + attributed C bridge
```

The native library is built from Google-Health-API/golden-gate commit `b8a6f2552e12aaf92c1549dc88a41c9b7e73f1aa`, via Hauser's MIT bridge at `6f17660a7a09a44f75ca97c383c8753fb0de68b8`. It uses Mbed TLS and lwIP. Their transport reference source is not the Air firmware.

Band acts as DTLS client, host as server. Community captures identify TLS_PSK_WITH_AES_128_CCM, link-local 169.254.0.3/169.254.0.2, UDP 5684. BOOTSTRAP is a public, source-embedded PSK role. It is different from private MD-* account/device identities. AirLab uses the existing BOOTSTRAP implementation; it neither extracts nor accepts private keys through the UI.

## GATT

| UUID / prefix | Role | AirLab action |
|---|---|---|
| 180A / 2A26, 2A24, 2A29 | Firmware/model/manufacturer | Read |
| 180D / 2A37 | Standard HR measurement | User-selected notification subscription; bounded flags-aware parser |
| ABBAFD00 / ABBAFD03 | Link status / BondSecure | Read when Golden Gate explicitly opened |
| ABBAFF00 / ABBAFF01 | Gattlink host→band | Only native stack-generated packets |
| ABBAFF00 / ABBAFF02 | Gattlink band→host | Managed subscription |
| AC2F0045 / AC2F0145 | Confirmation service / UUID pointer | Validate 16-byte pointer, discovered writable target and service membership, then write 00 with response |
| 4EEE1C00-4133-479B-8663-02C84BDC14BE | Unclassified proprietary service | Inventory/read/subscribe by properties; no guessed writes |

ABBA* suffix is `-e56a-484c-b832-8b17cf6cbfe8`. AC2F* suffix is `-8182-4be5-91e0-2992e6b40ebb`. Service counts vary across platform/bond/discovery state: macOS reports six; Android notes eight. Discover each time; never hardcode ATT handles from someone else's capture.

## Requested endpoint audit

| Path | Reported idle BOOTSTRAP GET | Implemented |
|---|---|---|
| `/exercise/capabilities` | 2.05, 1024 B+ Block2, 33+ types | Targeted GET + bounded reassembly; wire decode, no invented metric names |
| `/exercise/sessions` | 2.05, empty | GET, raw preservation |
| `/exercise/metrics` | 5.00 | GET; retain error as result |
| `/exercise` | 4.05 | GET only; no start/stop exercise mutation |
| `/device/info` | 2.05, ~79 bytes | GET; selected community field mapping |

Additional source-backed allowlist: `/md/606`, `/settings/capabilities`, `/liveactivity`, `/device/state`, `/sync/status`, `/sync/config`, `/helloworld`. `/sync/dump` is deliberately not fetched by the app: large, sensitive, reportedly independently encrypted and no demonstrated raw-motion semantics. No path scanner runs automatically.

A 4.01, 4.04, 4.05 or 5.00 is an observed status for a particular role/state/request. It does not prove all claimed route semantics. In particular a server error is not evidence of raw IMU support.

## AirLab native changes

`native/core/gg_explorer.c` retains the attributed upstream implementation and adds:

- Per-request Block2 option selection (`airlab_set_block2`). Python serializes operations.
- Serialized response CoAP datagrams (`airlab_response_wire`) so response MID, token and Block2 options are inspectable.
- Bounded assembly in Python checks sequential offsets, supported block size, body lengths, unchanged ETag when present, 1 MiB total and 1024-block cap. Missing ETag means cross-block consistency cannot be cryptographically established; record and repeat.

Assembly uses separate requests for blocks through the existing native request API. This behavior is tested against a synthetic native-interface double, not an Air firmware. If firmware requires token continuity across blocks, this path may need adaptation. Raw blocks are retained even when assembly fails.

Incoming device requests use the original default 4.04 reply policy. It avoids implementing sync acknowledgments/deletions, but is still an active protocol response and may influence retries/event delivery. It is not a passive tap of the official app. Observe-normal-session experiments complement it.

## Haptics

Known query: PUT `/settings`, bytes `0a 01 01`. Although the method is PUT, source and community behavior identify this particular body as a query. No arbitrary PUT is exposed.

Known value response: `0a 04 0a 02 08 XX`, XX=1 OFF, 2 LOW, 3 HIGH. POSTing `[alternate, original]` encoded as two setting entries reportedly produces one pulse at original strength. AirLab reads first, refuses OFF/unknown/errors, sends the fixed sequence, verifies and if necessary restores in a `finally` path. Disconnect/power loss can make restoration impossible; a fault latch blocks further pulses. A restore can itself cause a vibration. Double/triple patterns repeat these known operations; they are not native named pattern IDs.

Reported timing is host dispatch offset and CoAP round-trip. Physical onset, perceived pulse count, minimum reliable spacing and metronome usefulness require external measurement. UI cadence is not a real-time scheduler.

## Decoding and logs

- Protobuf parser validates field numbers, uint64 varints, fixed-width fields, lengths and count/size limits. Unknown length-delimited content stays raw. Wire validity is not semantic validity.
- DeviceInfo selected mapping: field 4/5 firmware components, 10 charger, 12 voltage, 13 battery %, 17 model. Raw serial/MAC fields remain in private capture bytes; not in device overview.
- HR decoder supports uint8/uint16, contact flags, energy and RR fields; no RR inference if absent.
- CoAP parser covers version/type/token/MID/options/path/Block2/payload. CBOR is an explicitly selected generic syntax tool; no Air CBOR schema was identified.
- JSONL event IDs are AirLab-local. `request_id` correlates requests and responses. Wire response MID/token are actual CoAP fields. Outgoing application records lack native pre-encryption MID; do not confuse the IDs.
- UTC ISO and `monotonic_ns` are host recording times, not sample-clock timestamps. Native callback scheduling introduces latency. Independent video/TrackMan clocks require synchronization.
- ALB1 binary: magic `ALB1`, repeated big-endian uint64 time + uint32 JSON-header size + uint32 payload size + UTF-8 metadata + raw bytes. `tools/capture.py binary` round-trips it.
