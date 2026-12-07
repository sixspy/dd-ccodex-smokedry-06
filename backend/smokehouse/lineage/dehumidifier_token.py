"""两路请求抢同一张抽湿机位占用牌时，不改持有人。"""

from backend.smokehouse.lookup import require_run, require_slot
from backend.smokehouse.pending import pack

CUT_NO = 13
TITLE = "双请求抢抽湿机位占用牌"
PATH = "/api/smoke/lineage/dehumidifier-token"


def claim_dehumidifier(conn, slot_code: str, run_code: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    slot = require_slot(conn, slot_code)
    holder = slot["holder_run"]
    if slot["room_code"] != run["room_code"]:
        text = f"抽湿牌{slot_code}在{slot['room_code']}，不在房次{run_code}的{run['room_code']}"
        state = "跨房"
    elif holder and holder != run_code:
        text = f"抽湿牌{slot_code}已被房次{holder}占用，{run_code}抢不到"
        state = "被占"
    elif holder == run_code:
        text = f"房次{run_code}已经持有{slot_code}，重复占用不再写"
        state = "已持有"
    else:
        text = f"抽湿牌{slot_code}空闲，占用写入仍未实现"
        state = "空闲"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "slot_code": slot_code,
            "slot_room": slot["room_code"],
            "holder_run": holder,
            "held_until": slot["held_until"],
            "state": state,
        },
        {"slot_code": slot_code, "holder_run": run_code, "applied": False},
    )
