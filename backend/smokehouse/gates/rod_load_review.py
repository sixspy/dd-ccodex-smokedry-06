"""挂杆载重未复核时，不升降挂架。"""

from backend.smokehouse.lookup import require_rod, require_run
from backend.smokehouse.pending import pack
from backend.smokehouse.vocab import RACK_NAMES

CUT_NO = 3
TITLE = "挂杆载重未复核禁升降挂架"
PATH = "/api/smoke/gates/rod-load/raise-rack"


def raise_rack(conn, run_code: str, rod_no: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    rod = require_rod(conn, run["room_code"], rod_no)
    current = rod["rack_level"]
    rack_name = RACK_NAMES.get(current, "未知")
    nxt = min(current + 1, max(RACK_NAMES))
    if not rod["load_reviewed"]:
        text = f"{run['room_name']}{rod_no}载重未复核，挂架保持{rack_name}"
    elif nxt == current:
        text = f"{rod_no}已经是{rack_name}，再升一档的写入仍未实现"
    else:
        text = f"{rod_no}载重已复核，从{rack_name}升到{RACK_NAMES[nxt]}的写入仍未实现"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "room_code": run["room_code"],
            "rod_no": rod_no,
            "load_reviewed": rod["load_reviewed"],
            "rack_level": current,
            "rack_name": rack_name,
        },
        {"rod_no": rod_no, "from_level": current, "to_level": nxt, "applied": False},
    )
