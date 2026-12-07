"""清灰没做完，就不能开下一房次。"""

from backend.smokehouse.db import one
from backend.smokehouse.lookup import require_room
from backend.smokehouse.pending import pack

CUT_NO = 15
TITLE = "清灰未完成禁开下一房次"
PATH = "/api/smoke/weigh/ash-next-run"


def open_next_after_ash(conn, room_code: str, proposed_run_code: str, *, operator: str) -> dict:
    room = require_room(conn, room_code)
    taken = one(conn, "SELECT run_code FROM kiln_runs WHERE run_code = ?", (proposed_run_code,))
    if not proposed_run_code.strip():
        text = f"{room['name']}没有给出下一房次号"
        reason = "缺号"
    elif taken is not None:
        text = f"房次号{proposed_run_code}已经存在，不能当作{room['name']}的下一房"
        reason = "重号"
    elif not room["ash_cleared"]:
        text = f"{room['name']}清灰未完成，不能开下一房次{proposed_run_code}"
        reason = "未清灰"
    else:
        text = f"{room['name']}清灰已完成，下一房次{proposed_run_code}写入仍未实现"
        reason = "未实现"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "room_code": room_code,
            "room_name": room["name"],
            "ash_cleared": room["ash_cleared"],
            "proposed_run_code": proposed_run_code,
            "reason": reason,
        },
        {"room_code": room_code, "run_code": proposed_run_code, "applied": False},
    )
