"""错挂来源和已经搁置的影子记录。选择整杆回退还是影子隔离不在这里落写。"""

from backend.smokehouse.db import all_rows
from backend.smokehouse.lookup import hangs_for, require_run


def mismatches(conn, run_code: str) -> tuple[dict, list[dict]]:
    run = require_run(conn, run_code)
    found = []
    for hang in hangs_for(conn, run_code):
        if hang["origin_room"] == run["room_code"]:
            continue
        found.append(
            {
                "rod_no": hang["rod_no"],
                "blank_lot": hang["blank_lot"],
                "origin_room": hang["origin_room"],
                "hung_room": run["room_code"],
                "species": hang["species"],
                "wet_kg": hang["wet_kg"],
            }
        )
    return run, found


def list_isolates(conn, run_code: str | None = None) -> list[dict]:
    if run_code:
        require_run(conn, run_code)
        rows = all_rows(
            conn,
            """
            SELECT run_code, rod_no, blank_lot, reason, created_at
            FROM shadow_isolates
            WHERE run_code = ?
            ORDER BY created_at
            """,
            (run_code,),
        )
    else:
        rows = all_rows(
            conn,
            """
            SELECT run_code, rod_no, blank_lot, reason, created_at
            FROM shadow_isolates
            ORDER BY created_at
            """,
        )
    found = []
    for row in rows:
        found.append(dict(row))
    return found


def isolate_count(conn, run_code: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM shadow_isolates WHERE run_code = ?",
        (run_code,),
    ).fetchone()
    return int(row["c"])


def wet_on_mismatches(conn, run_code: str) -> float:
    _run, found = mismatches(conn, run_code)
    return round(sum(float(item["wet_kg"] or 0) for item in found), 3)
