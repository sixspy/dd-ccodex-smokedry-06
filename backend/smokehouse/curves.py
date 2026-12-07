"""烟密度和湿度曲线的读取：带内比例、断点、主副探漂移、班末均值只算不写。"""

from backend.smokehouse.calc import band_report, pearson, shift_mean
from backend.smokehouse.clock import minutes_between
from backend.smokehouse.db import all_rows, num
from backend.smokehouse.lookup import require_run
from backend.smokehouse.vocab import PROBE_MAIN, PROBE_SIDE


def official_points(conn, run_code: str) -> list[dict]:
    rows = all_rows(
        conn,
        """
        SELECT sampled_at, density, humidity, probe_id, official
        FROM curve_points
        WHERE run_code = ? AND probe_id = ? AND official = 1
        ORDER BY sampled_at
        """,
        (run_code, PROBE_MAIN),
    )
    points = []
    for row in rows:
        points.append(
            {
                "sampled_at": row["sampled_at"],
                "density": num(row["density"], 2),
                "humidity": num(row["humidity"], 2),
                "probe_id": row["probe_id"],
                "official": True,
            }
        )
    return points


def latest_pair(conn, run_code: str) -> dict | None:
    points = official_points(conn, run_code)
    if not points:
        return None
    return points[-1]


def as_of(conn, run_code: str, started_at: str) -> str:
    last = latest_pair(conn, run_code)
    if last is None:
        return started_at
    return last["sampled_at"]


def find_gaps(points: list[dict], limit_minutes: int | None = None) -> list[dict]:
    """不传阈值时，只把长于本房最短采样间隔的空档当成断点。"""
    spans = []
    for prev, nxt in zip(points, points[1:]):
        spans.append((prev, nxt, minutes_between(prev["sampled_at"], nxt["sampled_at"])))
    if not spans:
        return []
    limit = min(span for _, _, span in spans) if limit_minutes is None else limit_minutes
    gaps = []
    for prev, nxt, span in spans:
        if span > limit:
            gaps.append(
                {
                    "after": prev["sampled_at"],
                    "before": nxt["sampled_at"],
                    "minutes": span,
                }
            )
    return gaps


def cadence_minutes(points: list[dict]) -> int | None:
    if len(points) < 2:
        return None
    return min(
        minutes_between(prev["sampled_at"], nxt["sampled_at"])
        for prev, nxt in zip(points, points[1:])
    )


def live_humidity_drift(conn, run_code: str) -> float | None:
    rows = all_rows(
        conn,
        """
        SELECT sampled_at, humidity, probe_id
        FROM curve_points
        WHERE run_code = ? AND probe_id IN (?, ?)
        """,
        (run_code, PROBE_MAIN, PROBE_SIDE),
    )
    by_time: dict[str, dict] = {}
    for row in rows:
        by_time.setdefault(row["sampled_at"], {})[row["probe_id"]] = float(row["humidity"])
    diffs = []
    for probes in by_time.values():
        if PROBE_MAIN in probes and PROBE_SIDE in probes:
            diffs.append(abs(probes[PROBE_MAIN] - probes[PROBE_SIDE]))
    if not diffs:
        return None
    return round(max(diffs), 2)


def series(conn, run_code: str) -> dict:
    run = require_run(conn, run_code)
    points = official_points(conn, run_code)
    densities = [float(p["density"]) for p in points]
    humidities = [float(p["humidity"]) for p in points]
    gaps = find_gaps(points)
    mean = shift_mean(points)
    cadence = cadence_minutes(points)
    return {
        "run_code": run["run_code"],
        "room_code": run["room_code"],
        "phase": run["phase"],
        "target_density": {"lo": run["target_density_lo"], "hi": run["target_density_hi"]},
        "target_humidity": {"lo": run["target_rh_lo"], "hi": run["target_rh_hi"]},
        "points": points,
        "density_band": band_report(densities, run["target_density_lo"], run["target_density_hi"]),
        "humidity_band": band_report(humidities, run["target_rh_lo"], run["target_rh_hi"]),
        "gaps": gaps,
        "cadence_minutes": cadence,
        "pearson": pearson(densities, humidities),
        "shift_mean": mean,
        "shift_mean_note": "只读均值，断点没有被填进库",
        "live_humidity_drift": live_humidity_drift(conn, run_code),
        "as_of": points[-1]["sampled_at"] if points else run["started_at"],
        "chart": {"density_max": 40, "humidity_max": 100},
    }
