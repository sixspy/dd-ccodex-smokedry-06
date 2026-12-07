"""房次、挂杆、风味样和抽湿牌的读取。找不到就抛 Missing，路由转成 404。"""

import re

from backend.smokehouse.db import all_rows, as_bool, num, one

ROD_RE = re.compile(r"^R(\d+)C(\d+)$")

RUN_SQL = """
SELECT
  k.run_code,
  k.room_code,
  k.batch_label,
  k.species,
  k.phase,
  k.started_at,
  k.ended_at,
  k.target_density_lo,
  k.target_density_hi,
  k.target_rh_lo,
  k.target_rh_hi,
  k.chill_hold_until,
  k.trial_only,
  k.sale_marked,
  k.wet_kg,
  k.dry_kg,
  k.vent_at_draw,
  r.name AS room_name,
  r.wood,
  r.door_latched,
  r.vent_position,
  r.ash_cleared,
  r.probe_drift_pct,
  r.rows_n,
  r.cols_n,
  r.rated_kg
FROM kiln_runs k
JOIN rooms r ON r.code = k.room_code
"""


class Missing(Exception):
    pass


def parse_rod(rod_no: str):
    matched = ROD_RE.fullmatch(rod_no or "")
    if not matched:
        return None
    return int(matched.group(1)), int(matched.group(2))


def cast_run(item: dict) -> dict:
    item["trial_only"] = as_bool(item["trial_only"])
    item["sale_marked"] = as_bool(item["sale_marked"])
    item["door_latched"] = as_bool(item["door_latched"])
    item["ash_cleared"] = as_bool(item["ash_cleared"])
    item["wet_kg"] = num(item["wet_kg"])
    item["dry_kg"] = num(item["dry_kg"])
    item["probe_drift_pct"] = num(item["probe_drift_pct"], 2)
    item["target_density_lo"] = num(item["target_density_lo"], 2)
    item["target_density_hi"] = num(item["target_density_hi"], 2)
    item["target_rh_lo"] = num(item["target_rh_lo"], 2)
    item["target_rh_hi"] = num(item["target_rh_hi"], 2)
    item["rated_kg"] = num(item["rated_kg"], 2)
    item["rows_n"] = int(item["rows_n"])
    item["cols_n"] = int(item["cols_n"])
    return item


def list_run_rows(conn) -> list[dict]:
    rows = all_rows(conn, RUN_SQL + " ORDER BY k.started_at ASC")
    return [cast_run(dict(row)) for row in rows]


def require_run(conn, run_code: str) -> dict:
    row = one(conn, RUN_SQL + " WHERE k.run_code = ?", (run_code,))
    if row is None:
        raise Missing(f"房次不存在：{run_code}")
    return cast_run(dict(row))


def require_room(conn, room_code: str) -> dict:
    row = one(conn, "SELECT * FROM rooms WHERE code = ?", (room_code,))
    if row is None:
        raise Missing(f"熏房不存在：{room_code}")
    item = dict(row)
    item["door_latched"] = as_bool(item["door_latched"])
    item["ash_cleared"] = as_bool(item["ash_cleared"])
    item["probe_drift_pct"] = num(item["probe_drift_pct"], 2)
    item["rated_kg"] = num(item["rated_kg"], 2)
    return item


def require_rod(conn, room_code: str, rod_no: str) -> dict:
    parsed = parse_rod(rod_no)
    if parsed is None:
        raise Missing(f"挂杆号无法识别：{rod_no}")
    row = one(
        conn,
        "SELECT * FROM hang_rods WHERE room_code = ? AND rod_no = ?",
        (room_code, rod_no),
    )
    if row is None:
        raise Missing(f"挂杆不存在：{room_code} {rod_no}")
    item = dict(row)
    item["load_reviewed"] = as_bool(item["load_reviewed"])
    item["rated_kg"] = num(item["rated_kg"], 2)
    item["row_ix"] = int(item["row_ix"])
    item["col_ix"] = int(item["col_ix"])
    item["rack_level"] = int(item["rack_level"])
    return item


def require_sample(conn, sample_code: str) -> dict:
    row = one(conn, "SELECT * FROM flavor_draws WHERE sample_code = ?", (sample_code,))
    if row is None:
        raise Missing(f"风味样不存在：{sample_code}")
    return dict(row)


def require_slot(conn, slot_code: str) -> dict:
    row = one(
        conn,
        "SELECT * FROM dehumidifier_slots WHERE slot_code = ?",
        (slot_code,),
    )
    if row is None:
        raise Missing(f"抽湿机位不存在：{slot_code}")
    return dict(row)


def hangs_for(conn, run_code: str) -> list[dict]:
    rows = all_rows(
        conn,
        """
        SELECT rod_no, blank_lot, origin_room, species, wet_kg, pieces, hung_at
        FROM rod_hangs
        WHERE run_code = ?
        ORDER BY rod_no, blank_lot
        """,
        (run_code,),
    )
    found = []
    for row in rows:
        item = dict(row)
        item["wet_kg"] = num(item["wet_kg"])
        item["pieces"] = int(item["pieces"])
        found.append(item)
    return found
