"""试熏批不能在库页上被标成可售成品。"""

from backend.smokehouse.lookup import require_run
from backend.smokehouse.pending import pack

CUT_NO = 7
TITLE = "试熏批被库页标成可售成品"
PATH = "/api/smoke/contention/trial-sale-mark"


def mark_trial_sale(conn, run_code: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    if run["trial_only"]:
        text = f"房次{run_code}是试熏批{run['batch_label']}，不能标成可售成品"
    elif run["sale_marked"]:
        text = f"房次{run_code}库页已经有可售戳，不会再写一笔"
    else:
        text = f"房次{run_code}不是试熏，可售戳写入仍未实现"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "trial_only": run["trial_only"],
            "sale_marked": run["sale_marked"],
            "batch_label": run["batch_label"],
        },
        {"run_code": run_code, "sale_marked": True, "applied": False},
    )
