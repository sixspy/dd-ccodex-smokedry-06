"""烟密度越带要在整房停熏和单杆摘除里择一，两条都不落写。"""

from backend.smokehouse.calc import position_band
from backend.smokehouse.curves import official_points
from backend.smokehouse.lookup import require_rod, require_run
from backend.smokehouse.pending import pack
from backend.smokehouse.vocab import CHOICE_BAND

CUT_NO = 10
TITLE = "烟密度越带须整房停熏或单杆摘除择一"
PATH = "/api/smoke/choices/density-band"


def _over_points(points, lo, hi):
    found = []
    for point in points:
        band = position_band(float(point["density"]), lo, hi)
        if band == "越带":
            found.append({"sampled_at": point["sampled_at"], "density": point["density"]})
    return found


def choose_density_band(conn, run_code: str, choice: str, rod_no: str | None, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    points = official_points(conn, run_code)
    overs = _over_points(points, run["target_density_lo"], run["target_density_hi"])
    accepted = choice in CHOICE_BAND
    rod_ok = True
    if choice == "单杆摘除":
        if not rod_no:
            rod_ok = False
        else:
            require_rod(conn, run["room_code"], rod_no)
    if not accepted:
        text = f"越带只能在{'或'.join(CHOICE_BAND)}里择一，{choice}不是这两条"
    elif choice == "单杆摘除" and not rod_ok:
        text = f"房次{run_code}烟密度越带{len(overs)}点，单杆摘除没有指定挂杆"
    elif not overs:
        text = f"房次{run_code}烟密度没有越带点，{choice}没有对象可写"
    else:
        aimed = f"，摘除杆{rod_no}" if choice == "单杆摘除" else ""
        text = f"房次{run_code}烟密度越带{len(overs)}点，选择{choice}{aimed}仍未落写"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "choice": choice,
            "accepted_choice": accepted,
            "choices": list(CHOICE_BAND),
            "over_count": len(overs),
            "over_points": overs,
            "rod_no": rod_no,
            "target_density_hi": run["target_density_hi"],
        },
        {"choice": choice, "applied": False, "phase": run["phase"]},
    )
