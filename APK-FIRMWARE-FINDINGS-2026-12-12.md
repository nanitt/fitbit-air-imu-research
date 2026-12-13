# AirLab: Android APK firmware path

**Analyzed:** user-provided `AirLab-GoogleHealth-APK-20261213T031303Z.zip` on December 12, 2026. All four APK hashes match `SHA256.txt`. REA artifact manifest: `agm_0089bd8ef501699901f0ac1f0d23bcf7047d406b26d9587b7da2c2c1394d84ad`; inventory Evidence: `ev_e8f1da9ed174e3fd5c2a96268b5a8c4eeac965210f9a1319273dd8f082e3cfcc`. Base APK SHA-256: `142791a06d738d0e71fa799a1e5ab646d258a7f7424b01051ad56a9ce9819ac7`.

## Confirmed static observations

- The base APK manifest identifies package `com.fitbit.FitbitMobile`, version `5.14.1.health-mobile-1104154608-1038138226`, version code `1104154608`.
- The direct caller of `Lpol` constructs it while setting `PeripheralDeviceState.FirmwareUpdateState.DownloadingFirmwareFiles`. The endpoint below belongs to the **firmware download stage**. The APK does not show that calling it checks update availability or bypasses server rollout eligibility.
- In `classes3.dex`, method `Lpol;->call` directly references `devices/client/tracker/data/`, `/firmware`, `optimize`, `BLE`, response fields `targetVersions` and `images`, image fields `deviceMode`, `data`, `isV2Data`, `v2Data`, and filename pieces `fwup-%s` and `.bin`. The same method invokes Android `Context.getCacheDir` and Java `File.createTempFile`. This is static evidence that the app can parse a firmware response and cache image bytes locally.
- A follow-up DEX instruction trace shows how the request is assembled. `Lpol;->call` appends its integer `d` field between `devices/client/tracker/data/` and `/firmware`; it adds query pair `optimize=BLE` only when its boolean `c` field is true. The `Lsfg.b` URL helper uses Fitbit's `baseClientUrl`, formats an encoded path with `%s/%s.json`, and appends query pairs. Thus the client request path has the form `devices/client/tracker/data/<numeric-id>/firmware.json`, with an optional `optimize=BLE` query. The exact base URL and meaning of that numeric ID for the Air were not established.
- The method obtains its request bytes from field `b`, applies the app's encoding helper (`Lsff.a`, which references Base64), supplies `TEXT_PLAIN` to the HTTP body helper, and adds headers `Device-Data-Encoding` and `X-Fitbit-CompanionAPIVersion`. The shared HTTP client contains both `GET` and `POST` branches; this pass has not fully resolved the request's runtime verb or the provenance of the bytes.
- For an `images` entry's `data` field, the parser calls `JsonParser.readBinaryValue(OutputStream)` into a `fwup-<UUID>*.bin` temporary file under `Context.getCacheDir`, then constructs a `FirmwareImage` containing the resulting file URI. This is an inline response image path, rather than proof of a separately downloadable image URL.
- `CoapFileInboxResource.send` directly references `app/inbox`; `CoapFileInboxResource.status` directly references `app/inbox/status`. This confirms those routes are in the shipped app. It does not establish that the Air uses them for a particular update without a runtime capture.
- The separate `devices/firmware/update/-/checkfwup.json` string is in a Retrofit `POST` annotation on `BowieApi.reportFirmwareDetails(BowieScaleDetails)`, returning `BowieFWUPResponse`. This is a **Bowie scale** API, not evidence of an Air availability check.

## What this changes

The earlier related-device report of a firmware **download** endpoint and an `app/inbox` transfer now has corroboration in this official Android APK. The Air availability-check path remains unidentified; the apparent `checkfwup.json` path is for a scale. We still have no authentic Air firmware image, no server response for the user's Air, and no evidence that an Android emulator can pair with the band. An update card has not appeared on the user's iPhone as of the last check.

## Next experiment

When the iPhone app offers the update, preserve the opportunity before installation. First inspect whether the official app has already cached an image or whether an authorized request yields one. Capture the phone-to-band transfer as secondary evidence of timing and route; the BLE trace will likely contain encrypted Golden Gate payload. If the rollout still has no update card, continue static analysis of the APK's exact request construction and image parsing; do not infer a downloadable Air image from the code alone.

**Method limit:** The DEX inspection used a local parser for instruction references and method ownership, not a full Java decompilation. It did not execute the app or observe a network request. The APK's signing certificate was not independently checked.
