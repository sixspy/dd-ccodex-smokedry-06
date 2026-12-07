"""门磁扣未合时，不把采样落成正式烟密度曲线点。"""

from backend.smokehouse.lookup import require_run
from backend.smokehouse.pending import pack

CUT_NO = 1
TITLE = "熏房门磁扣未合禁落正式烟密度曲线点"
PATH = "/api/smoke/gates/door-latch/official-point"


def _reading_fault(density: float, humidity: float) -> str | None:
    if density < 0 or density > 80:
        return "烟密度越出熏房量程"
    if humidity < 0 or humidity > 100:
        return "湿度越出熏房量程"
    return None


def commit_official_point(conn, run_code: str, density: float, humidity: float, sampled_at: str | None, *, operator: str) -> dict:
    run = require_run(conn, run_code)
    fault = _reading_fault(density, humidity)
    if fault:
        text = f"{run['room_name']}{fault}，正式曲线点不落库"
    elif not run["door_latched"]:
        text = f"房次{run_code}所在{run['room_name']}门磁扣未合，不能把烟密度{density}落成正式曲线点"
    else:
        text = f"房次{run_code}门磁扣已合，正式曲线点写入仍未实现"
    preview = {
        "run_code": run_code,
        "sampled_at": sampled_at or "未指定时刻",
        "density": density,
        "humidity": humidity,
        "official": True,
        "operator": operator,
    }
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "room_code": run["room_code"],
            "door_latched": run["door_latched"],
            "reading_fault": fault,
        },
        preview,
    )
