# Third-party attribution

AirLab's original Python/UI/research tooling is MIT-licensed (see LICENSE). This does not relicense reference repositories or any supplied firmware/data.

- **Raphael Hauser, fitbit-air-mac**, MIT, commit `6f17660a7a09a44f75ca97c383c8753fb0de68b8`. `native/core/gg_explorer.c/.h` derive from this project; its license and notices are retained in `native/LICENSE.upstream`. The original `gg_explore.py` library loader is imported from the local pinned clone. AirLab additions: Block2 option setter, serialized response accessor, bounded Python reassembly, local research transport/controller.
- **Google/Fitbit Golden Gate**, Apache-2.0, commit `b8a6f2552e12aaf92c1549dc88a41c9b7e73f1aa`; built under the upstream client's `vendor/golden-gate`. Retain its LICENSE/NOTICE and dependency notices when redistributing native libraries.
- **Mbed TLS** and **lwIP**, upstream licenses retained in their fetched directories. Mbed TLS is Apache-2.0 at this snapshot; lwIP carries its BSD-style notice. Record exact submodule commits in `research/evidence/native-dependencies.json`.
- **medpar/pebble**, MIT: research reference only; no app code copied.
- **ThoreKoritzius/fitbit-air**: research reference, its repository LICENSE and third-party notices remain in the clone; no Android code incorporated.
- **octavi42/airbuzz-app**: research reference/native fake-band tests only; retain its COPYRIGHT.md and vendored notices. No app source incorporated into the AirLab UI.
- **dj-thank/fitbit**: no selected software license. Local review clone only; no source incorporated or relicensed.
- **jotx19/fitbit-air-ble-protocol**, **benallard/galileo** and **bechirBOUALI historical Fitbit security project**: local research references; original license terms remain applicable. No firmware copied into AirLab runtime or executed.

Installed Python packages retain their individual licenses in `.venv` metadata. Full environment versions are in `requirements-lock.txt`. Reference clones and captures are excluded from AirLab Git tracking. Do not assume local cloning grants general redistribution rights. No public repository or external publication was created.
