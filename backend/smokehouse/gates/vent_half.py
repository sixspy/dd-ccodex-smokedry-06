"""出烟阀半开时，不写风味抽检合格戳。"""

from backend.smokehouse.lookup import require_run, require_sample
from backend.smokehouse.pending import pack

CUT_NO = 4
TITLE = "出烟阀半开禁写风味抽检合格戳"
PATH = "/api/smoke/gates/vent/flavor-pass-stamp"


def stamp_flavor_pass(conn, run_code: str, sample_code: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    sample = require_sample(conn, sample_code)
    if sample["run_code"] != run_code:
        text = f"风味样{sample_code}不属于房次{run_code}，合格戳不写"
        blocked = "样房不符"
    elif run["vent_position"] == "半开":
        text = f"{run['room_name']}出烟阀半开，不能给{sample_code}写风味抽检合格戳"
        blocked = "半开"
    else:
        text = f"出烟阀是{run['vent_position']}，给{sample_code}写合格戳的路径仍未实现"
        blocked = None
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "vent_position": run["vent_position"],
            "sample_code": sample_code,
            "sample_run": sample["run_code"],
            "verdict": sample["verdict"],
            "blocked": blocked,
        },
        {"sample_code": sample_code, "verdict": "合格", "applied": False},
    )
