"""Phone detection interface for the PC unit.

DeskQi does not ship a detector model. The PC runs whatever lightweight
detector the builder chooses (a small object-detection model is fine on
a weak PC at a few frames per second — the phone is not moving fast),
and hands this layer bounding boxes. This module only decides which
box, if any, is plausibly the phone: right label, confident enough,
phone-shaped, phone-sized in desk millimetres.

That split is deliberate: the decision logic is testable without a
camera, and no frame is stored anywhere in this code.
"""

from __future__ import annotations

from dataclasses import dataclass

from .geometry import AffineCalibration


@dataclass(frozen=True)
class Detection:
    """One detector bounding box, in camera pixels."""

    x_min: float
    y_min: float
    x_max: float
    y_max: float
    confidence: float
    label: str = "phone"

    @property
    def centre_px(self) -> tuple[float, float]:
        return ((self.x_min + self.x_max) / 2.0,
                (self.y_min + self.y_max) / 2.0)

    @property
    def width_px(self) -> float:
        return abs(self.x_max - self.x_min)

    @property
    def height_px(self) -> float:
        return abs(self.y_max - self.y_min)

    @classmethod
    def from_dict(cls, data: dict) -> "Detection":
        """Parse one JSON detection, e.g. piped from a detector process.

        Accepts {"x_min":..,"y_min":..,"x_max":..,"y_max":..,
        "confidence":..,"label":..} or a centre form
        {"cx":..,"cy":..,"w":..,"h":..,...}.
        """
        if "cx" in data:
            cx, cy = float(data["cx"]), float(data["cy"])
            w, h = float(data["w"]), float(data["h"])
            return cls(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2,
                       float(data.get("confidence", 1.0)),
                       str(data.get("label", "phone")))
        return cls(float(data["x_min"]), float(data["y_min"]),
                   float(data["x_max"]), float(data["y_max"]),
                   float(data.get("confidence", 1.0)),
                   str(data.get("label", "phone")))


@dataclass(frozen=True)
class PhoneFix:
    """A phone centre in desk OXY millimetres, ready for the brain."""

    x_mm: float
    y_mm: float
    confidence: float
    long_side_mm: float
    short_side_mm: float


# A phone outline seen from above: roughly 130-175 mm long, 60-85 mm
# wide. Bounds are generous; the Qi sensor still confirms for real.
MIN_LONG_MM, MAX_LONG_MM = 110.0, 200.0
MIN_SHORT_MM, MAX_SHORT_MM = 45.0, 110.0
PHONE_LABELS = {"phone", "cell phone", "smartphone", "mobile phone"}


def pick_phone(detections: list[Detection],
               calibration: AffineCalibration,
               min_confidence: float = 0.55) -> PhoneFix | None:
    """Best plausible phone in this frame, or None.

    Rejects low-confidence boxes, non-phone labels, and boxes whose
    desk-plane size cannot be a phone (a hand, a laptop, a book).
    Among the survivors the most confident wins.
    """
    best: PhoneFix | None = None
    for det in detections:
        if det.confidence < min_confidence:
            continue
        if det.label.strip().lower() not in PHONE_LABELS:
            continue
        cx, cy = det.centre_px
        # Size in mm: map both box axes through the calibration.
        x0, y0 = calibration.to_mm(det.x_min, det.y_min)
        x1, y1 = calibration.to_mm(det.x_max, det.y_max)
        side_a = abs(x1 - x0)
        side_b = abs(y1 - y0)
        long_side, short_side = max(side_a, side_b), min(side_a, side_b)
        if not (MIN_LONG_MM <= long_side <= MAX_LONG_MM):
            continue
        if not (MIN_SHORT_MM <= short_side <= MAX_SHORT_MM):
            continue
        x_mm, y_mm = calibration.to_mm(cx, cy)
        fix = PhoneFix(x_mm, y_mm, det.confidence, long_side, short_side)
        if best is None or fix.confidence > best.confidence:
            best = fix
    return best
