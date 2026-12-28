"""PC -> ESP32 command link.

The wire protocol is the firmware's existing serial CLI, one command
per line: `centre X Y CONF`, `scan`, `park`. No new firmware protocol
was needed for the PC unit — the PC is just a smarter sender of the
same commands a human can type.
"""

from __future__ import annotations


def format_centre_command(x_mm: float, y_mm: float,
                          confidence: float) -> str:
    conf = min(1.0, max(0.0, confidence))
    return f"centre {x_mm:.1f} {y_mm:.1f} {conf:.2f}"


class FakeLink:
    """Records commands instead of sending them (tests, dry-run)."""

    def __init__(self) -> None:
        self.sent: list[str] = []

    def send(self, command: str) -> None:
        self.sent.append(command)

    def send_all(self, commands: list[str]) -> None:
        for command in commands:
            self.send(command)


class SerialLink:
    """Real serial link to the ESP32. pyserial is imported lazily so
    the pure logic and tests run on a bare Python install."""

    def __init__(self, port: str, baud: int = 115200) -> None:
        try:
            import serial  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "pyserial is required for --serial (pip install pyserial); "
                "use --dry-run to test without hardware") from exc
        self._serial = serial.Serial(port, baud, timeout=1)

    def send(self, command: str) -> None:
        self._serial.write((command + "\n").encode("ascii"))

    def send_all(self, commands: list[str]) -> None:
        for command in commands:
            self.send(command)

    def close(self) -> None:
        self._serial.close()
