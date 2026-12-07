"""错挂生坯要在整杆回退和影子隔离里择一，两条都不落写。"""

from backend.smokehouse.pending import pack
from backend.smokehouse.shadow import mismatches, wet_on_mismatches
from backend.smokehouse.vocab import CHOICE_MIS

CUT_NO = 9
TITLE = "错挂生坯须整杆回退或影子隔离择一"
PATH = "/api/smoke/choices/mis-hang"


def choose_mis_hang(conn, run_code: str, choice: str, rod_no: str | None, *, operator: str) -> dict:
    run, found = mismatches(conn, run_code)
    accepted = choice in CHOICE_MIS
    wet = wet_on_mismatches(conn, run_code)
    if not accepted:
        text = f"错挂只能在{'或'.join(CHOICE_MIS)}里择一，{choice}不是这两条"
    elif not found:
        text = f"房次{run_code}没有来源不符的生坯，{choice}没有对象可写"
    else:
        lots = "、".join(item["blank_lot"] for item in found)
        aimed = rod_no or found[0]["rod_no"]
        text = f"房次{run_code}错挂{lots}，选择{choice}（杆{aimed}）仍未落写"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "choice": choice,
            "accepted_choice": accepted,
            "choices": list(CHOICE_MIS),
            "mismatches": found,
            "mismatch_wet_kg": wet,
            "hung_room": run["room_code"],
        },
        {"choice": choice, "applied": False},
    )
