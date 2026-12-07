"""抽湿机位占用牌。这里只读谁拿着牌，抢牌写入在空桩里。"""

from backend.smokehouse.db import all_rows
from backend.smokehouse.lookup import require_room


def describe(slot: dict) -> str:
    if slot["holder_run"]:
        until = slot["held_until"] or "未写归还点"
        return f"{slot['slot_code']}被房次{slot['holder_run']}占用，记到{until}"
    return f"{slot['slot_code']}空闲"


def slots_for_room(conn, room_code: str) -> list[dict]:
    require_room(conn, room_code)
    rows = all_rows(
        conn,
        """
        SELECT room_code, slot_code, holder_run, held_until
        FROM dehumidifier_slots
        WHERE room_code = ?
        ORDER BY slot_code
        """,
        (room_code,),
    )
    found = []
    for row in rows:
        item = dict(row)
        item["busy"] = item["holder_run"] is not None
        item["text"] = describe(item)
        found.append(item)
    return found
