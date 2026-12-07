"""湿度探头漂移超阈时，不启动干制计时。"""

from backend.smokehouse.calc import drift_over
from backend.smokehouse.curves import live_humidity_drift
from backend.smokehouse.lookup import require_run
from backend.smokehouse.pending import pack
from backend.smokehouse.vocab import DRIFT_LIMIT

CUT_NO = 2
TITLE = "湿度探头漂移超阈禁启动干制计时"
PATH = "/api/smoke/gates/probe-drift/start-dry-clock"


def start_dry_clock(conn, run_code: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    stored = run["probe_drift_pct"]
    live = live_humidity_drift(conn, run_code)
    over = drift_over(stored, DRIFT_LIMIT)
    live_over = drift_over(live, DRIFT_LIMIT)
    if over:
        text = f"{run['room_name']}湿度探头漂移{stored}超过{DRIFT_LIMIT}，干制计时不能启动"
    else:
        text = f"{run['room_name']}校准漂移{stored}未超阈，干制计时写入仍未实现"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "room_code": run["room_code"],
            "probe_drift_pct": stored,
            "drift_limit": DRIFT_LIMIT,
            "drift_over": over,
            "live_humidity_drift": live,
            "live_over": live_over,
        },
        {"run_code": run_code, "clock_started": False},
    )
