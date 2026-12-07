"""曲线有断点时，不用班末均值把缺口填平入库。"""

from backend.smokehouse.calc import shift_mean
from backend.smokehouse.curves import cadence_minutes, find_gaps, official_points
from backend.smokehouse.lookup import require_run
from backend.smokehouse.pending import pack
CUT_NO = 5
TITLE = "曲线断点禁用班末均值填平入库"
PATH = "/api/smoke/curveshift/gap-fill/shift-mean"


def fill_shift_mean(conn, run_code: str, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    points = official_points(conn, run_code)
    gaps = find_gaps(points)
    mean = shift_mean(points)
    if not points:
        text = f"房次{run_code}没有正式曲线点，班末均值无处可填"
    elif gaps:
        text = f"房次{run_code}有{len(gaps)}处断点，禁用班末均值填平入库"
    else:
        text = f"房次{run_code}曲线连续，班末均值填平写入仍未实现"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "gap_count": len(gaps),
            "gaps": gaps,
            "cadence_minutes": cadence_minutes(points),
            "shift_mean": mean,
        },
        {
            "would_insert": bool(gaps and mean),
            "density": None if mean is None else mean["density"],
            "humidity": None if mean is None else mean["humidity"],
            "applied": False,
        },
    )
