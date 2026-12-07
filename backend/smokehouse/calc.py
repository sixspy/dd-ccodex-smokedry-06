"""挂杆热力、烟密度带和干湿得率。读接口和空桩预览都走这里。"""

from backend.smokehouse.vocab import DENSITY_AXIS, DRIFT_LIMIT


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def position_band(value: float, lo: float, hi: float) -> str:
    if value < lo:
        return "欠带"
    if value > hi:
        return "越带"
    return "带内"


def band_report(values: list[float], lo: float, hi: float) -> dict:
    counts = {"欠带": 0, "带内": 0, "越带": 0}
    for value in values:
        counts[position_band(value, lo, hi)] += 1
    total = len(values)
    in_ratio = round(counts["带内"] / total, 3) if total else None
    return {
        "欠带": counts["欠带"],
        "带内": counts["带内"],
        "越带": counts["越带"],
        "samples": total,
        "in_ratio": in_ratio,
    }


def pearson(xs: list[float], ys: list[float]) -> float | None:
    count = len(xs)
    if count < 3 or count != len(ys):
        return None
    mean_x = sum(xs) / count
    mean_y = sum(ys) / count
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    spread_x = sum((x - mean_x) ** 2 for x in xs) ** 0.5
    spread_y = sum((y - mean_y) ** 2 for y in ys) ** 0.5
    if spread_x == 0 or spread_y == 0:
        return None
    return round(numerator / (spread_x * spread_y), 3)


def yield_ratio(wet_kg: float | None, dry_kg: float | None) -> float | None:
    if wet_kg is None or dry_kg is None or wet_kg <= 0:
        return None
    return round(dry_kg / wet_kg, 3)


def drift_over(pct: float | None, limit: float = DRIFT_LIMIT) -> bool:
    return pct is not None and float(pct) > limit


def heat_score(
    wet_kg: float,
    rated_kg: float,
    dwell_minutes: int,
    density_avg: float,
    humidity_now: float,
) -> float:
    """空杆固定暗底。有生坯时，载重、停留、烟密度和偏干一起抬热力。"""
    if wet_kg <= 0:
        return 6.0
    rated = rated_kg if rated_kg and rated_kg > 0 else 1.0
    occupancy = min(max(wet_kg, 0.0) / rated, 1.5)
    dwell = min(max(dwell_minutes, 0) / 480.0, 1.0)
    dense = min(max(density_avg, 0.0) / DENSITY_AXIS, 1.2)
    dry_boost = max(0.0, (70.0 - float(humidity_now)) / 70.0) * 0.15
    raw = (occupancy * 0.50 + dwell * 0.22 + dense * 0.28 + dry_boost) * 100.0
    return round(clamp(raw, 0.0, 100.0), 1)


def shift_mean(points: list[dict]) -> dict | None:
    if not points:
        return None
    count = len(points)
    return {
        "density": round(sum(float(p["density"]) for p in points) / count, 2),
        "humidity": round(sum(float(p["humidity"]) for p in points) / count, 2),
        "samples": count,
    }
