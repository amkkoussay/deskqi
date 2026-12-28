"""DeskQi PC processing unit.

The desk is an OXY plane. A camera above it sees the phone; a weak PC
(8 GB RAM is plenty) does all the processing and decision-making like a
small server, then commands the ESP32 over serial: drive the small Qi
coil under the phone centre, confirm with the Qi sensor, light-align.

Design + simulation only: not built, not tested on hardware, and no
hardware test is planned. Frames are processed locally on the PC and
never stored or uploaded; only centre coordinates cross to the ESP32.
"""

from .brain import BrainConfig, DeskBrain
from .detector import Detection, pick_phone
from .geometry import AffineCalibration
from .link import FakeLink, format_centre_command

__all__ = [
    "AffineCalibration",
    "BrainConfig",
    "DeskBrain",
    "Detection",
    "FakeLink",
    "format_centre_command",
    "pick_phone",
]
