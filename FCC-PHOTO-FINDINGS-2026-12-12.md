# FCC internal photos reviewed

On December 12, 2026, the user downloaded FCC ID `SZGGW9C8` internal-photo exhibits `9148325` and `9148326` through a browser. Part 1 has 18 pages and Part 2 has 5. The footer across them identifies report `EP562701`, model `GW9C8`, pages 1 through 23. Both contain genuine photographs, which overturns our earlier inference that these exhibits were still confidential.

Unmodified copies, original embedded JPEGs and a short photo review are saved in `research/evidence/fcc/`.

## Board views

- Part 1 page 5 shows the optical sensor face.
- Part 1 page 11 shows the clearest component face, including the largest square chip. Its top mark is too faint to read reliably.
- Part 2 page 4 shows another component-face view. One smaller chip appears to read `14586`, `N30ACJ`, `2427` in three lines. This visual transcription is uncertain.

The `14586` text suggests Dialog/Renesas DA14586 Bluetooth 5.0 SoC as a candidate. [Renesas' product information](https://www.renesas.com/en/products/da14586) confirms that part exists and includes an ARM Cortex-M0, BLE radio and 2 Mbit flash. The image does **not** conclusively establish that the photographed chip is that part. There is no established package-marking match yet. The main processor and accelerometer/gyroscope remain unidentified.

The photos offer no evidence that the device exposes raw motion samples. Existing BLE and CoAP tests remain the evidence for that separate question.
