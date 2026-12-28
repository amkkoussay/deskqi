"""The PC brain: camera fixes in, ESP32 commands out.

The weak PC is the server of the desk. It watches the camera feed,
decides when a phone is really sitting still on the OXY plane, and
commands the ESP32 (which only drives motors and reads the Qi sensor):

    centre X Y CONF   queue the phone centre, desk OXY mm
    scan              drive there, Qi-confirm, light-align, charge
    park              phone gone: park the carriage

Rules that keep it from chasing noise:
- a fix must be stable (N consecutive frames within a small radius)
  before anything moves — a hand passing over the desk is not a phone;
- once charging at a centre, small jitter is ignored; the coil only
  re-drives if the phone clearly moved;
- if the phone disappears for a while, park;
- if the camera never produces a usable fix, the brain stays quiet
  and the firmware's own sensor-search fallback remains available
  (BOOT button / `scan` with no queued centre). The PC never invents
  coordinates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .detector import PhoneFix
from .link import format_centre_command


@dataclass(frozen=True)
class BrainConfig:
    travel_x_mm: float = 340.0
    travel_y_mm: float = 240.0
    stable_frames: int = 3        # consecutive fixes before driving
    stable_radius_mm: float = 8.0
    moved_threshold_mm: float = 25.0  # re-drive only past this move
    lost_after_s: float = 5.0     # no fix this long -> park
    min_confidence: float = 0.55


@dataclass
class DeskBrain:
    config: BrainConfig = field(default_factory=BrainConfig)
    _pending: list[PhoneFix] = field(default_factory=list)
    _charging_at: tuple[float, float] | None = None
    _last_seen_s: float | None = None
    _parked: bool = True

    @property
    def charging_at(self) -> tuple[float, float] | None:
        return self._charging_at

    def _inside_travel(self, fix: PhoneFix) -> bool:
        c = self.config
        return 0.0 <= fix.x_mm <= c.travel_x_mm and \
            0.0 <= fix.y_mm <= c.travel_y_mm

    def observe(self, fix: PhoneFix | None, now_s: float) -> list[str]:
        """Feed one camera frame's verdict; get ESP32 commands to send."""
        commands: list[str] = []
        if fix is None or fix.confidence < self.config.min_confidence \
                or not self._inside_travel(fix):
            self._pending.clear()
            if self._charging_at is not None and self._last_seen_s is not None \
                    and now_s - self._last_seen_s >= self.config.lost_after_s:
                commands.append("park")
                self._charging_at = None
                self._parked = True
            return commands

        self._last_seen_s = now_s
        if self._pending:
            px = sum(f.x_mm for f in self._pending) / len(self._pending)
            py = sum(f.y_mm for f in self._pending) / len(self._pending)
            if math.hypot(fix.x_mm - px, fix.y_mm - py) \
                    > self.config.stable_radius_mm:
                self._pending.clear()  # jumped: restart stability count
        self._pending.append(fix)
        if len(self._pending) < self.config.stable_frames:
            return commands

        # Stable phone. Average the stable fixes: less jitter than one.
        n = len(self._pending)
        cx = sum(f.x_mm for f in self._pending) / n
        cy = sum(f.y_mm for f in self._pending) / n
        conf = sum(f.confidence for f in self._pending) / n
        self._pending.clear()

        if self._charging_at is not None:
            moved = math.hypot(cx - self._charging_at[0],
                               cy - self._charging_at[1])
            if moved <= self.config.moved_threshold_mm:
                return commands  # same phone, still charging: do nothing
        commands.append(format_centre_command(cx, cy, conf))
        commands.append("scan")
        self._charging_at = (cx, cy)
        self._parked = False
        return commands
