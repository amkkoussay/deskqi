"""DeskQi PC unit entry point.

Modes:
  --demo            synthetic phone walks onto the desk, moves, leaves;
                    prints the ESP32 commands the brain would send.
  --stdin           read JSON detections, one frame per line, e.g.
                    {"detections": [{"cx": 640, "cy": 360, "w": 150,
                    "h": 75, "confidence": 0.9, "label": "phone"}]}
                    Any lightweight detector process can pipe into this.
  --serial PORT     send commands to the ESP32 on PORT (needs pyserial).
                    Without it, commands are printed (dry-run).

Calibration: --mm-per-px plus --origin-px X Y for a top-down camera,
or --calibration FILE with {"pairs": [[[px,py],[mmx,mmy]], ...]}.

Design + simulation only: not built, not tested on hardware, and no
hardware test is planned. Frames never leave the PC; nothing is stored.
"""

from __future__ import annotations

import argparse
import json
import sys
import time

from .brain import DeskBrain
from .detector import Detection, PhoneFix, pick_phone
from .geometry import AffineCalibration
from .link import FakeLink, SerialLink


def load_calibration(args) -> AffineCalibration:
    if args.calibration:
        with open(args.calibration, encoding="utf-8") as fh:
            data = json.load(fh)
        pairs = [((float(p[0][0]), float(p[0][1])),
                  (float(p[1][0]), float(p[1][1])))
                 for p in data["pairs"]]
        cal = AffineCalibration.fit(pairs)
        print(f"calibration fitted, worst residual "
              f"{cal.residual_mm(pairs):.1f} mm", file=sys.stderr)
        return cal
    return AffineCalibration.identity_scale(
        args.mm_per_px, (args.origin_px[0], args.origin_px[1]))


def run_demo(link) -> None:
    brain = DeskBrain()
    script: list[tuple[float, PhoneFix | None]] = []
    t = 0.0
    for _ in range(2):  # empty desk
        script.append((t, None)); t += 0.5
    for x, y in [(170, 120), (172, 119), (169, 121), (171, 120)]:
        script.append((t, PhoneFix(x, y, 0.9, 150, 75))); t += 0.5
    for _ in range(4):  # charging, jitter only
        script.append((t, PhoneFix(171, 120, 0.9, 150, 75))); t += 0.5
    for x, y in [(260, 60), (261, 61), (259, 59)]:  # phone moved
        script.append((t, PhoneFix(x, y, 0.88, 150, 75))); t += 0.5
    for _ in range(14):  # phone lifted away
        script.append((t, None)); t += 0.5
    for now, fix in script:
        for command in brain.observe(fix, now):
            print(f"[{now:5.1f}s] -> {command}")
            link.send(command)


def run_stdin(link, calibration: AffineCalibration) -> None:
    brain = DeskBrain()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        frame = json.loads(line)
        detections = [Detection.from_dict(d)
                      for d in frame.get("detections", [])]
        fix = pick_phone(detections, calibration)
        for command in brain.observe(fix, time.monotonic()):
            print(f"-> {command}", flush=True)
            link.send(command)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--stdin", action="store_true")
    parser.add_argument("--serial", metavar="PORT")
    parser.add_argument("--mm-per-px", type=float, default=0.5)
    parser.add_argument("--origin-px", type=float, nargs=2,
                        default=[0.0, 0.0], metavar=("X", "Y"))
    parser.add_argument("--calibration", metavar="FILE")
    args = parser.parse_args(argv)

    link = SerialLink(args.serial) if args.serial else FakeLink()
    try:
        if args.demo:
            run_demo(link)
        elif args.stdin:
            run_stdin(link, load_calibration(args))
        else:
            parser.print_help()
            return 2
    finally:
        if isinstance(link, SerialLink):
            link.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
