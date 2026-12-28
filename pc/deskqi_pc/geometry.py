"""Pixel -> desk OXY (mm) calibration for the overhead camera.

The desk surface is a numbered OXY plane in millimetres (origin at the
coil home corner, same plane the firmware motion planner uses). The
camera sees pixels. An affine transform fitted from >=3 known point
pairs (mark the desk, click the marks) maps one to the other. Affine
covers a camera that is roughly overhead; a strongly tilted camera
would need a full homography, which is deliberately out of scope.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AffineCalibration:
    """x_mm = a*px + b*py + c ; y_mm = d*px + e*py + f"""

    a: float
    b: float
    c: float
    d: float
    e: float
    f: float

    def to_mm(self, px: float, py: float) -> tuple[float, float]:
        return (self.a * px + self.b * py + self.c,
                self.d * px + self.e * py + self.f)

    @classmethod
    def identity_scale(cls, mm_per_px: float,
                       origin_px: tuple[float, float] = (0.0, 0.0)
                       ) -> "AffineCalibration":
        """Simple top-down camera: uniform scale, no rotation/skew."""
        ox, oy = origin_px
        return cls(mm_per_px, 0.0, -mm_per_px * ox,
                   0.0, mm_per_px, -mm_per_px * oy)

    @classmethod
    def fit(cls, pairs: list[tuple[tuple[float, float],
                                   tuple[float, float]]]
            ) -> "AffineCalibration":
        """Least-squares affine fit from (pixel, mm) point pairs."""
        if len(pairs) < 3:
            raise ValueError("affine calibration needs >= 3 point pairs")
        # Normal equations for [a b c] and [d e f] share the same matrix.
        sxx = sxy = sx = syy = sy = 0.0
        n = float(len(pairs))
        for (px, py), _ in pairs:
            sxx += px * px
            sxy += px * py
            sx += px
            syy += py * py
            sy += py
        m = [[sxx, sxy, sx], [sxy, syy, sy], [sx, sy, n]]

        def solve(rhs: list[float]) -> list[float]:
            # Gaussian elimination with partial pivoting (3x3).
            aug = [row[:] + [rhs[i]] for i, row in enumerate(m)]
            for col in range(3):
                piv = max(range(col, 3), key=lambda r: abs(aug[r][col]))
                if abs(aug[piv][col]) < 1e-12:
                    raise ValueError("calibration points are degenerate "
                                     "(collinear or duplicated)")
                aug[col], aug[piv] = aug[piv], aug[col]
                for r in range(3):
                    if r != col:
                        factor = aug[r][col] / aug[col][col]
                        for k in range(col, 4):
                            aug[r][k] -= factor * aug[col][k]
            return [aug[i][3] / aug[i][i] for i in range(3)]

        rhs_x = [sum(px * mx for (px, _), (mx, _) in pairs),
                 sum(py * mx for (_, py), (mx, _) in pairs),
                 sum(mx for _, (mx, _) in pairs)]
        rhs_y = [sum(px * my for (px, _), (_, my) in pairs),
                 sum(py * my for (_, py), (_, my) in pairs),
                 sum(my for _, (_, my) in pairs)]
        a, b, c = solve(rhs_x)
        d, e, f = solve(rhs_y)
        return cls(a, b, c, d, e, f)

    def residual_mm(self, pairs) -> float:
        """Worst fit error over the calibration pairs, in mm."""
        worst = 0.0
        for (px, py), (mx, my) in pairs:
            gx, gy = self.to_mm(px, py)
            worst = max(worst, ((gx - mx) ** 2 + (gy - my) ** 2) ** 0.5)
        return worst
