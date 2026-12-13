# Fitbit Air — Firmware Reverse-Engineering Scope & Feasibility

**Device:** Google Fitbit Air, model GW9C8 (internal model `67`), firmware `67.20001.253.2`, FCC ID `SZGGW9C8`, mfr Goertek.
**Goal of this track:** find a way to obtain raw 3-axis accelerometer + gyroscope samples (ideally 100–200 Hz+) for golf-swing analysis, after confirming no *existing* BLE/CoAP interface exposes them.
**Status:** SCOPING ONLY. No firmware has been obtained, read, modified, or flashed. No destructive or irreversible device operation has been performed or is authorized yet.

---

## 0. Why we are here (established by evidence, not assumption)

On this exact device + firmware we independently confirmed, and the only other public investigation (`raphaelhauser/fitbit-air-mac`, same firmware) also found:

- No raw accel/gyro stream over **CoAP** (named routes + our new dense `/md/` 0–1023 sweep → only `606`=DeviceInfo).
- No raw stream over **BLE**; the proprietary `4eee1c00` service emits **zero** traffic during motion and ignores plausible enable-writes (`1c06/1c07/1c02`). Flagged as likely **OTA/DFU or diagnostic**.
- Only heart rate (1 Hz) and derived events (`wrs-`/`wrs+`, RSSI) are live.

The IMU physically exists but the shipping firmware exposes **no off-device path to raw samples**. RE is the only remaining route to change that.

---

## 1. The reframe that decides everything

There are two possible end-states. They are wildly different in effort and risk:

- **Outcome A — find a command the STOCK firmware already honors.**
  Static analysis of the firmware reveals an existing (undocumented/diagnostic) code path — a CoAP route, or the real `4eee` command framing — that makes the *unmodified* band emit raw or high-rate motion data.
  *If it exists, using it is non-destructive and needs no keys.* **This is the only realistic win.**

- **Outcome B — flash MODIFIED firmware** that adds a raw-IMU streamer.
  Requires defeating secure boot and/or the firmware **code-signing** key (Google's private key — not obtainable). Effectively **infeasible** without a secure-boot vulnerability, and carries real brick risk.

**Therefore the whole track is really: acquire a firmware image and read it, hunting for an Outcome-A path.** Flashing is explicitly *not* the plan.

A sobering caveat: raphaelhauser observed (incl. a phone↔band PacketLogger/sysdiagnose capture) and saw nothing — but they did **not** disassemble the firmware. So an Outcome-A path is *unconfirmed, not disproven*. It is also entirely possible the IMU only feeds internal algorithms and no raw path exists in code at all. Odds of Outcome A existing: **low**. Worth checking only because the payoff is a non-destructive unlock.

---

## 2. Decision gates (cheap/safe → expensive/destructive). Stop at any failed gate.

| Gate | Question | Method | Cost | Risk | If it fails |
|---|---|---|---|---|---|
| **G0** | What SoC/MCU + BLE chip? | FCC internal photos now obtained, but markings are inconclusive; higher-resolution teardown or component list; opening this band requires separate approval | Low–med | Opening band = cosmetic/seal damage (not electrical) | Can't choose tooling; RE stalls |
| **G1** | Can we get a firmware image **without touching hardware**? | (a) Obtain the authenticated app/cloud firmware response when an update is offered; (b) inspect the official app or its cache; (c) use phone BLE sysdiagnose as secondary transport evidence; (d) community dumps | Low | None (passive) | Go to G2 (hardware) |
| **G2** | Is a debug port (SWD/JTAG) exposed and **unlocked**? | Open band, probe test pads, attempt SWD connect | Med (needs opening + probes) | Opening; usually RDP-locked | Go to G3 or stop |
| **G3** | Can memory be dumped despite lock? | Voltage glitching / known SoC exploits | High (lab gear, skill) | **Can destroy device** | Stop — effectively infeasible |
| **G4** | Is the FW image **encrypted at rest**? | Entropy analysis of image from G1/G2 | Low | None | Need key (G2/G3) → likely stop |
| **G5** | Does the plaintext contain a raw-IMU / debug path? (Outcome A) | Disassembly (Ghidra), string/xref hunt for IMU regs, `/md/` handlers, `4eee` opcode table | High (time) | None | **No Outcome-A path exists → track ends** |

**Everything through G1 and G4→G5 (given an image) is non-destructive.** G2/G3 are the hardware-attack wall and are where this realistically dies.

---

## 3. Prior art & what carries forward

- **Classen/Wegemer et al., 2017–2018** (Fitbit Flex/One; ReCon 2018; IMWUT'18 "Anatomy of a Vulnerable Fitness Tracking System"): extracted firmware via a **memory-readout flaw**, decrypted megadumps (XTEA / AES-EAX, 128-bit). **Patched Oct 2017.** Later firmware added device-specific E2E keys + signing. These were older STM32/nRF-class parts.
  → A 2026 Google-era device almost certainly has secure boot + signed FW + hardware crypto; the 2018 techniques are **presumed closed**. Value: methodology and tooling patterns, not a working exploit.
- **`raphaelhauser/fitbit-air-mac`** (same firmware): defined the Golden Gate bring-up, the 6-service GATT table, 869-route CoAP audit, and the `4eee` service description. Did **traffic observation**, not firmware disassembly. Their `pklg_analyze.py` already parses phone↔band PacketLogger/sysdiagnose captures and targets the `4eee` handles — a ready tool for Gate G1(a).

Sources:
- raphaelhauser/fitbit-air-mac: https://github.com/raphaelhauser/fitbit-air-mac
- IMWUT'18 paper (Edinburgh PDF): https://homepages.inf.ed.ac.uk/ppatras/pub/imwut18.pdf
- ReCon 2018 Fitbit Firmware Hacking slides: https://recon.cx/2018/montreal/schedule/system/event_attachments/attachments/000/000/045/original/RECON-MTL-2018-Fitbit_Firmware_Hacking.pdf
- Spoofing study (arXiv 1706.09165): https://arxiv.org/pdf/1706.09165
- Fitbit Air safety/reg guide: https://support.google.com/product-documentation/answer/17050752

---

## 4. Recommended first moves (non-destructive only)

1. **G1(a): capture a real OTA firmware update.** A new Air update began rolling out December 10, 2026. Wait for the Google Health “Update available” card. Before installation, prioritize the authenticated app/cloud firmware response or cached image. A phone↔band BLE sysdiagnose trace is secondary evidence of transfer timing and route. Its DTLS payload is encrypted. Related-device app research reports firmware transfer through `app/inbox`, so `4eee` is unconfirmed as DFU. See `AIRLAB-NEXT-2026-12-12.md`.
2. **G0 via teardown intel:** the FCC photos are now available but do not conclusively identify the IMU or main processor. Seek a higher-resolution teardown or authenticated component list. Decide separately whether opening *this* band is acceptable (cosmetic risk).
3. **Parallel paper research:** identify Goertek's likely SoC/BLE-chip family for this class of tracker; check whether that family has public RDP/glitch exploits (informs whether G2/G3 is even worth attempting).

## 5. Hard stops (require explicit, separate, informed approval each time)
- Opening the band's case.
- Any SWD/JTAG/glitch/hardware attack.
- Writing/flashing **any** firmware image to the device.
- We will **not** pursue obtaining or misusing Google's code-signing key.

## 6. Honest bottom line
The realistic best case is **Outcome A** (a stock-firmware raw path we can invoke non-destructively), and its prior probability is **low**. The path to even test for it runs through acquiring a firmware image; the non-destructive acquisition route (G1) is uncertain, and the hardware route (G2/G3) is where the effort/risk becomes prohibitive for a consumer device. This track is worth a bounded, non-destructive first pass (G1 + G0 intel) — not an open-ended hardware project — before deciding whether being "first" with the Air is reachable at acceptable cost.
