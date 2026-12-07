"""入熏湿重和出熏干重要同一笔记上，这条账还不写。"""

from backend.smokehouse.calc import yield_ratio
from backend.smokehouse.lookup import require_run
from backend.smokehouse.pending import pack

CUT_NO = 14
TITLE = "入熏湿重与出熏干重须同笔对齐"
PATH = "/api/smoke/weigh/wet-dry-align"


def align_wet_dry(conn, run_code: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    ratio = yield_ratio(run["wet_kg"], run["dry_kg"])
    if run["wet_kg"] is None:
        text = f"房次{run_code}入熏湿重缺失，干重无法同笔对齐"
    elif run["dry_kg"] is None:
        text = f"房次{run_code}入熏湿重{run['wet_kg']}公斤，出熏干重未到，同笔对齐不写"
    else:
        text = f"房次{run_code}湿重{run['wet_kg']}公斤、干重{run['dry_kg']}公斤，同笔对齐账未落"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "wet_kg": run["wet_kg"],
            "dry_kg": run["dry_kg"],
            "yield_ratio": ratio,
        },
        {
            "run_code": run_code,
            "wet_kg": run["wet_kg"],
            "dry_kg": run["dry_kg"],
            "applied": False,
        },
    )
