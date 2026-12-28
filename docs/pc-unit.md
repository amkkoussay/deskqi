# PC processing unit + camera calibration

Design + software only: not built, not hardware-tested, no bench test
planned (no budget). Code: [`pc/`](../pc/), 16 host tests.

## Architecture (adopted 2026-12-23)
Desk = OXY plane in millimetres. Camera above the desk sees the phone;
a weak PC (8 GB RAM is plenty) detects it, computes the phone centre in
OXY coordinates, and commands the ESP32 over serial
(`centre X Y CONF`, `scan`, `park`). Motors slide the small Qi coil
under the phone centre; the Qi receiver-detection signal confirms and a
light fine-tune settles the last millimetres (kept — the camera sees the
phone outline, not the receiver coil inside it). No big coil, no coil
matrix, no pressure surface, no camera-only replacement.

## Calibration
`pc/deskqi_pc/geometry.py`: affine pixel→OXY transform fitted from
marked desk points (least squares; rejects too-few/collinear points,
covered by tests). Re-calibrate if the camera moves.

## Detector interface (model NOT built)
DeskQi ships no trained detector. `pc/deskqi_pc/detector.py` consumes
JSON detections (label, confidence, box/centre) from a bring-your-own
detector and picks the plausible phone by label, confidence and size in
mm. Telling phone from hand/laptop is the detector's assumption, not
something this project demonstrates.

## Decisions (`brain.py`)
Stability debounce before driving, drive once, ignore jitter while
charging, re-drive only on a clear move, park after the phone is lifted.

## Privacy
Frames processed locally on the PC, never stored or uploaded; only
centre coordinates cross to the ESP32. See `docs/safety.md`.

## Power, honestly
Qi delivers ~5–15 W to the phone; a weak PC draws tens of watts
(~2–4× the energy reaching the phone), day and night if always
watching. Sleep/wake behaviour is still to be designed.
