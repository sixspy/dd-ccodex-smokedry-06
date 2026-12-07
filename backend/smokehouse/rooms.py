"""房次台。把熏房状态、曲线末点、抽湿牌和风味未回样拼成当班能读的一条。"""

from backend.smokehouse.calc import drift_over, yield_ratio
from backend.smokehouse.curves import latest_pair
from backend.smokehouse.flavor_qc import pending_return_count
from backend.smokehouse.lookup import list_run_rows, require_run
from backend.smokehouse.mutex import slots_for_room
from backend.smokehouse.shadow import isolate_count
from backend.smokehouse.vocab import DRIFT_LIMIT, PHASES


def phase_rail(phase: str) -> list[dict]:
    if phase not in PHASES:
        return []
    current = PHASES.index(phase)
    rail = []
    for index, name in enumerate(PHASES):
        if index < current:
            state = "已过"
        elif index == current:
            state = "当段"
        else:
            state = "未到"
        rail.append({"name": name, "state": state})
    return rail


def kiln_note(run: dict) -> str:
    bits = []
    bits.append("门磁扣已合" if run["door_latched"] else "门磁扣未合")
    bits.append(f"出烟阀{run['vent_position']}")
    bits.append("清灰已完成" if run["ash_cleared"] else "清灰未完成")
    if run["trial_only"]:
        bits.append("试熏批")
    elif run["sale_marked"]:
        bits.append("已标可售")
    if drift_over(run["probe_drift_pct"]):
        bits.append(f"湿度探头漂移{run['probe_drift_pct']}超阈")
    if run["phase"] == "冷藏静置" and run["chill_hold_until"]:
        bits.append(f"静置截止{run['chill_hold_until']}")
    return " · ".join(bits)


def _sort_key(item: dict):
    phase = item["phase"]
    if phase == "一段熏" and not item["trial_only"]:
        rank = 0
    elif phase in ("一段熏", "二段熏", "预热"):
        rank = 1
    elif phase == "冷藏静置":
        rank = 2
    else:
        rank = 3
    return (rank, item["started_at"])


def enrich(conn, run: dict) -> dict:
    last = latest_pair(conn, run["run_code"])
    run = dict(run)
    run["latest_density"] = None if last is None else last["density"]
    run["latest_humidity"] = None if last is None else last["humidity"]
    run["yield_ratio"] = yield_ratio(run["wet_kg"], run["dry_kg"])
    run["drift_over"] = drift_over(run["probe_drift_pct"], DRIFT_LIMIT)
    run["drift_limit"] = DRIFT_LIMIT
    run["kiln_note"] = kiln_note(run)
    run["phase_rail"] = phase_rail(run["phase"])
    run["pending_return"] = pending_return_count(conn, run["run_code"])
    run["isolate_count"] = isolate_count(conn, run["run_code"])
    run["dehumidifier"] = slots_for_room(conn, run["room_code"])
    return run


def list_runs(conn) -> list[dict]:
    rows = [enrich(conn, item) for item in list_run_rows(conn)]
    rows.sort(key=_sort_key)
    return rows


def get_run(conn, run_code: str) -> dict:
    return enrich(conn, require_run(conn, run_code))
