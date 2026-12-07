"""挂杆占用热力。热力按本房次曲线末点截止，空杆保持暗底。"""

from backend.smokehouse.calc import heat_score
from backend.smokehouse.clock import minutes_between
from backend.smokehouse.curves import as_of, official_points
from backend.smokehouse.db import all_rows, num
from backend.smokehouse.lookup import hangs_for, require_run
from backend.smokehouse.vocab import RACK_NAMES, ROW_NAMES


def _caption(occupied: bool, heat: float, mis_origin: bool, load_reviewed: bool) -> str:
    if not occupied:
        return "空杆"
    if heat >= 75:
        heat_word = "高热"
    elif heat >= 45:
        heat_word = "中热"
    else:
        heat_word = "低热"
    bits = [heat_word]
    if mis_origin:
        bits.append("来源房不符")
    if not load_reviewed:
        bits.append("载重未复核")
    return "，".join(bits)


def _room_climate(conn, run) -> tuple[int, float, float]:
    points = official_points(conn, run["run_code"])
    moment = as_of(conn, run["run_code"], run["started_at"])
    dwell = max(minutes_between(run["started_at"], moment), 0)
    if not points:
        return dwell, 0.0, 70.0
    density_avg = sum(float(p["density"]) for p in points) / len(points)
    humidity_now = float(points[-1]["humidity"])
    return dwell, density_avg, humidity_now


def grid(conn, run_code: str) -> dict:
    run = require_run(conn, run_code)
    rods = all_rows(
        conn,
        """
        SELECT rod_no, row_ix, col_ix, rated_kg, load_reviewed, rack_level
        FROM hang_rods
        WHERE room_code = ?
        ORDER BY row_ix, col_ix
        """,
        (run["room_code"],),
    )
    grouped: dict[str, list] = {}
    for hang in hangs_for(conn, run_code):
        grouped.setdefault(hang["rod_no"], []).append(hang)
    dwell, density_avg, humidity_now = _room_climate(conn, run)
    cells = []
    for rod in rods:
        hangs = grouped.get(rod["rod_no"], [])
        wet = round(sum(float(item["wet_kg"]) for item in hangs), 3)
        pieces = sum(int(item["pieces"]) for item in hangs)
        origins = [item["origin_room"] for item in hangs]
        mis_origin = any(origin != run["room_code"] for origin in origins)
        reviewed = bool(rod["load_reviewed"])
        heat = heat_score(wet, float(rod["rated_kg"]), dwell, density_avg, humidity_now)
        occupied = bool(hangs)
        cells.append(
            {
                "rod_no": rod["rod_no"],
                "row_ix": int(rod["row_ix"]),
                "col_ix": int(rod["col_ix"]),
                "row_name": ROW_NAMES.get(int(rod["row_ix"]), f"第{rod['row_ix']}排"),
                "rated_kg": num(rod["rated_kg"], 2),
                "load_reviewed": reviewed,
                "rack_level": int(rod["rack_level"]),
                "rack_name": RACK_NAMES.get(int(rod["rack_level"]), "未知"),
                "wet_kg": wet,
                "pieces": pieces,
                "lots": [item["blank_lot"] for item in hangs],
                "origin_rooms": origins,
                "species": [item["species"] for item in hangs],
                "mis_origin": mis_origin,
                "occupied": occupied,
                "heat": heat,
                "caption": _caption(occupied, heat, mis_origin, reviewed),
            }
        )
    occupied_cells = [cell for cell in cells if cell["occupied"]]
    heats = [cell["heat"] for cell in occupied_cells]
    return {
        "run_code": run["run_code"],
        "room_code": run["room_code"],
        "room_name": run["room_name"],
        "rows": run["rows_n"],
        "cols": run["cols_n"],
        "dwell_minutes": dwell,
        "density_avg": round(density_avg, 2),
        "humidity_now": round(humidity_now, 2),
        "cells": cells,
        "occupied_count": len(occupied_cells),
        "rod_count": len(cells),
        "mean_heat": round(sum(heats) / len(heats), 1) if heats else 0,
        "mis_origin_count": sum(1 for cell in cells if cell["mis_origin"]),
        "unreviewed_count": sum(1 for cell in cells if not cell["load_reviewed"]),
    }
