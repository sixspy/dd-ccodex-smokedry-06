"""冷藏静置相对曲线末点还没到截止，就不开第二段熏程。"""

from backend.smokehouse.clock import earlier_than
from backend.smokehouse.curves import as_of
from backend.smokehouse.lookup import require_run
from backend.smokehouse.pending import pack

CUT_NO = 8
TITLE = "冷藏静置未满点禁开第二段熏程"
PATH = "/api/smoke/contention/second-smoke"


def open_second_smoke(conn, run_code: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    moment = as_of(conn, run_code, run["started_at"])
    hold = run["chill_hold_until"]
    if run["phase"] != "冷藏静置":
        text = f"房次{run_code}当前是{run['phase']}，不是冷藏静置，第二段熏程不从这里开"
        hold_open = False
    elif not hold:
        text = f"房次{run_code}没有静置截止点，第二段熏程写入仍未实现"
        hold_open = False
    elif earlier_than(moment, hold):
        text = f"房次{run_code}曲线走到{moment}，静置要到{hold}才满点，不能开第二段熏程"
        hold_open = True
    else:
        text = f"房次{run_code}静置点已过，第二段熏程写入仍未实现"
        hold_open = False
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "phase": run["phase"],
            "as_of": moment,
            "chill_hold_until": hold,
            "hold_open": hold_open,
        },
        {"run_code": run_code, "next_phase": "二段熏", "applied": False},
    )
