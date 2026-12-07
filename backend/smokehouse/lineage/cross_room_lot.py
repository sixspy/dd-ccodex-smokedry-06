"""生坯跨房错挂时只点出错源，不改来源房。"""

from backend.smokehouse.pending import pack
from backend.smokehouse.shadow import mismatches

CUT_NO = 12
TITLE = "生坯批次跨房错挂致错源检定"
PATH = "/api/smoke/lineage/cross-room"


def judge_cross_room(conn, run_code: str, *, operator: str) -> dict:
    run, found = mismatches(conn, run_code)
    if not found:
        text = f"房次{run_code}的生坯来源房都是{run['room_code']}，错源检定没有要改的批次"
    else:
        bits = [f"{item['blank_lot']}来自{item['origin_room']}" for item in found]
        text = f"房次{run_code}挂在{run['room_name']}，{'、'.join(bits)}，错源检定未改写来源房"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "hung_room": run["room_code"],
            "room_name": run["room_name"],
            "mismatches": found,
        },
        {"rewritten": False, "count": len(found)},
    )
