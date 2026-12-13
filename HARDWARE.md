# Hardware evidence

## Vendor-confirmed specifications

Source: [Google Air technical specifications](https://store.google.com/product/google_fitbit_air_specs?hl=en-US), retrieved December 12, 2026. Extract retained in `research/evidence/air-specs-correct.txt`.

- Optical heart-rate monitor.
- Three-axis accelerometer plus gyroscope.
- Red and infrared sensors for SpO2.
- Device temperature sensor.
- Vibration motor and status-light user interface.
- Bluetooth 5.0.

These establish presence/functions, not raw-data access, sensor full-scale range, sample rate, clock quality, bus topology or available bandwidth.

## Identity and regulatory evidence

[Google safety/regulatory guide](https://support.google.com/product-documentation/answer/17050752?hl=en) confirms **GW9C8**, product Google Fitbit Air, **FCC ID SZGGW9C8**. The FCC mirror lists applicant Weifang Goertek Electronics Co., Ltd., 2402–2480 MHz, March 30, 2026 grant. An FCC applicant is not the IMU or processor manufacturer.

Internal-photo exhibits discovered:

- [Part 1, document 9148325](https://fccid.io/SZGGW9C8/Internal-Photos/SZGGW9C8-InPho-Part1-2-r2-9148325), listed 4.7 MB.
- [Part 2, document 9148326](https://fccid.io/SZGGW9C8/Internal-Photos/SZGGW9C8-InPho-Part2-2-r2-9148326), listed 1.6 MB.

The exhibits are available. On December 12, 2026, the user downloaded both PDFs through a browser, and we inspected all 23 photograph pages. Verified copies and extracted original JPEGs are in `research/evidence/fcc/`. Part 1 page 11 and Part 2 page 4 show the populated board most clearly. The photos are too low resolution to identify the IMU or main processor confidently. A small package on Part 2 page 4 appears marked `14586 / N30ACJ / 2427`, possibly a Dialog/Renesas DA14586 BLE SoC, but this is unconfirmed. Package size and top marking have not been matched to an authoritative reference. The prior claim that these exact photo exhibits were confidential is disproven by the PDFs. See `FCC-PHOTO-FINDINGS-2026-12-12.md`.

## Unknowns

| Property | Status |
|---|---|
| IMU manufacturer / part number | Unknown |
| Separate accelerometer and gyro vs combined IC | Unknown |
| Main processor / BLE SoC | Unknown |
| RTOS / internal firmware architecture | Unknown; Golden Gate transport source is not the device firmware |
| Accelerometer / gyro range, saturation | Unknown |
| Sensor output rate / FIFO / decimation | Unknown |
| Raw-data storage and retention | Unknown |
| Owner's firmware and hardware revision | Unread until device testing |
| Debug-port accessibility and protection | Unknown; no physical probing proposed initially |

Community observations identify model 67 and firmware 67.20001.253.2. A separate earlier report mentions APP67.1.245.19 / RADIANCE. These are source-specific observations, not the owner's firmware.

Historical STM32L / nRF8001 reverse-engineering notes and firmware dumps in the archived Fitbit-security project concern an older platform. They do not identify Air components. Never load that firmware onto the Air.
