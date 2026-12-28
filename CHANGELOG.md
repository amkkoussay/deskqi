# Changelog

## 2026-12-28 — big leap to ~80% (design + software + simulation)
- Published the PC processing unit code + 16 host tests (`pc/`):
  OXY affine calibration, detector interface (model not built),
  decision brain, ESP32 serial link, demo/stdin/serial entry points.
- Simulator host tests added (`simulation/test_simulate.py`, 5 tests):
  camera hybrid convergence, all strategies find the phone, paired
  trials. Measured (500 paired trials, seed 7): camera + light align
  500/500, mean 13.2 s, mean align error 6.4 mm, ~17 probes vs zone
  search 43.8 s / ~66 probes. Simulation only, assumptions in README.
- Firmware host syntax-checked with an Arduino stub (g++ -fsyntax-only);
  not compiled for ESP32 and not hardware-tested.
- `docs/pc-unit.md`: calibration, detector interface, privacy, power.
- Progress reframed honestly to ~80%: design, firmware, PC software and
  simulation complete and host-tested; remaining ~20% is the physical
  build + hardware validation — not done, no budget, no bench test.

## Earlier rounds
- Concept, mechanical design, BOM, wiring, safety notes.
- ESP32 firmware draft: homing, camera centre, light align, scan
  fallback, thermal cutoff, serial commands.
- Simulator v3: camera + sensor hybrid vs sensor-only search.
- PC unit design (code published in the 2026-12-28 round above).
