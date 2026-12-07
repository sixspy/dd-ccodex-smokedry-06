"""同一挂杆号两路同时抢挂生坯时，不写入第二批。"""

from backend.smokehouse.lookup import hangs_for, require_rod, require_run
from backend.smokehouse.pending import pack
from backend.smokehouse.vocab import SPECIES

CUT_NO = 6
TITLE = "同挂杆号双路抢挂生坯"
PATH = "/api/smoke/contention/dual-hang"


def claim_dual_hang(
    conn,
    run_code: str,
    rod_no: str,
    blank_lot: str,
    origin_room: str,
    wet_kg: float,
    pieces: int,
    species: str,
    *,
    operator: str,
) -> dict:
    run = require_run(conn, run_code)
    rod = require_rod(conn, run["room_code"], rod_no)
    existing = [hang for hang in hangs_for(conn, run_code) if hang["rod_no"] == rod_no]
    if species not in SPECIES:
        text = f"生坯品类{species}不在熏房名录，{rod_no}不接受抢挂"
    elif wet_kg <= 0 or pieces <= 0:
        text = f"{blank_lot}湿重或件数无效，{rod_no}不接受抢挂"
    elif existing:
        lots = "、".join(item["blank_lot"] for item in existing)
        text = f"{rod_no}已经挂着{lots}，双路抢挂{blank_lot}不落第二批"
    else:
        text = f"{rod_no}目前是空杆，双路抢挂{blank_lot}的写入仍未实现"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "rod_no": rod["rod_no"],
            "existing_lots": [item["blank_lot"] for item in existing],
            "arrival_lot": blank_lot,
            "origin_room": origin_room,
            "wet_kg": wet_kg,
        },
        {"inserted": False, "rod_no": rod_no, "blank_lot": blank_lot},
    )
