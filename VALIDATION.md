# Validation record

December 12, 2026. Host: macOS 26.6.2, build 25G83, Xcode installed, Python 3.11.1. Dependency versions are pinned in `requirements-lock.txt`.

## Passed

- Original Hauser `libgg_explorer.dylib` native build from pinned Golden Gate.
- AirLab attributed native library build with Block2 option and serialized-response extension.
- **25 AirLab pytest tests**: bounded malformed/truncated protobuf rejection; known haptic response/query semantics; HR flags, width and RR parsing; CoAP token/options/Block2 error paths; fragmented PKLG ACL/L2CAP reassembly and truncation; ALB1 binary round-trip; known packet-rate/entropy statistics; synthetic experiment provenance/report; allowlist rejection; OFF refusal; haptic restoration and failure latch; native create/destroy; local API token/origin restrictions; two-block assembly and inconsistent-offset refusal.
- AirBuzz upstream fake-band native loopback compiled and ran with AddressSanitizer/UBSan enabled: **all assertions passed**. This is a separate upstream core, not a physical test of AirLab's BLE connection or its Block2 extension. Logs retained.
- Chromium interaction check: synthetic transport selection, discovery, connection, subscription, protocol opening, endpoint request, payload decoding, experiment start/marker/partial stop/report, analysis, notebook save, disconnect and mode separation.
- Browser reported **zero JavaScript page errors** and **no page-level horizontal overflow** at 390 px. Desktop and narrow screenshots inspected. Runtime CSP stays enabled; browser test harness bypassed it for its own wait predicates, not for application scripts. UI source uses same-origin external scripts and no inline/eval code.
- JavaScript syntax check. Initial pytest broad discovery mistakenly collected two vendored Mbed TLS test trees; fixed with `pytest.ini` scoped to AirLab `tests/`. No vendor test failure was hidden as an AirLab pass.

- All six A–F runner plans completed through `tools/offline_acceptance.py` in explicitly synthetic mode with accelerated phase timers. This exercised report generation for every plan without connecting to Bluetooth. Results are saved in `research/evidence/offline-plans.json`.

## Warnings and untested behavior

One installed Starlette TestClient deprecation warning recommends a future `httpx2` migration; current API tests pass. Native vendor compilation emits existing upstream warnings. No Air firmware behavior was inferred from those builds.

A mechanical design detector flagged table wrappers as lacking inset padding despite cell padding, and square tab underlines as rounded-border accents; rendered checks showed those are intentional compact table/tab treatments. Copy was clarified. These warnings do not constitute a full accessibility audit.

Live Bluetooth permission, scan/connect, pairing/session handoff, real multi-block responses, haptic actuation and sensor signals remain untested. Real-device acceptance is the next work, not a passed check.

## Reproduce

```bash
.venv/bin/python -m pytest -q
node --check static/app.js
```

`research/evidence/tests.txt` contains the test result. Native logs and source-retrieval manifests are alongside it. UI test source is `tests/ui_acceptance.py` (run against a running localhost app with `.venv/bin/python tests/ui_acceptance.py`); it explicitly uses only synthetic mode and leaves the app disconnected in Hardware mode. Screenshots live under `research/evidence/ui/`.

## Additional offline hardening

The suite now passes **28 tests**. Added regression coverage for gaps between repeated stationary periods, missing labelled-window duration, and comparison of mixed-provenance/incomplete C/E trials. Phase preflight/postflight records are separated from movement windows. Reports record protocol mode, initial subscriptions and timeline speed. An offline C/E comparator flags incompatible metadata. All A–F synthetic plans were rerun with these changes; `synthetic-idle-active-comparison.json` records the comparison, without claiming any device behavior.
