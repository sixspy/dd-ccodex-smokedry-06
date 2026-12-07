"""风味抽检条。评语按品类和分数档拼出来，未回样不编分数。"""

from backend.smokehouse.db import all_rows, num
from backend.smokehouse.lookup import require_run

PHRASES = {
    "腊肉": {
        "aroma": ((8, "樟木甜香明显"), (6, "樟木香偏淡"), (0, "香气发闷")),
        "color_score": ((8, "切面琥珀"), (6, "色泽偏浅"), (0, "发灰")),
        "salt": ((7, "盐霜细"), (5, "咸味中等"), (0, "咸味发闷")),
        "smoke_note": ((8, "烟香沉得住"), (6, "烟香薄"), (0, "有生烟味")),
    },
    "熏鱼": {
        "aroma": ((8, "果木焦香清楚"), (6, "果木香刚起来"), (0, "腥气还在")),
        "color_score": ((8, "皮面栗壳"), (6, "皮色偏浅"), (0, "发白")),
        "salt": ((7, "咸香收得住"), (5, "咸味平"), (0, "发苦咸")),
        "smoke_note": ((8, "烟油光亮"), (6, "烟味浅"), (0, "烟味刺")),
    },
    "豆干": {
        "aroma": ((8, "卤香还在"), (6, "卤香变淡"), (0, "有闷罐味")),
        "color_score": ((8, "表面栗黄"), (6, "色泽尚匀"), (0, "发暗")),
        "salt": ((7, "咸鲜清楚"), (5, "咸味偏轻"), (0, "几乎没味")),
        "smoke_note": ((8, "烟丝入里"), (6, "烟味只在皮"), (0, "烟味发苦")),
    },
}

DIMS = (
    ("aroma", "香气"),
    ("color_score", "色泽"),
    ("salt", "咸味"),
    ("smoke_note", "烟味"),
)


def _phrase(species: str, dim: str, score: float) -> str:
    table = PHRASES.get(species, PHRASES["腊肉"])[dim]
    for threshold, text in table:
        if score >= threshold:
            return text
    return table[-1][1]


def _lines(draw: dict, species: str) -> list[str]:
    if draw["returned_at"] is None:
        return ["样未回，先不评语"]
    lines = []
    for key, label in DIMS:
        score = draw[key]
        if score is None:
            lines.append(f"{label}没有记下")
            continue
        lines.append(f"{label}{score}，{_phrase(species, key, float(score))}")
    if draw["outbound_score"] is None:
        lines.append("出库风味分还空着")
    else:
        lines.append(f"出库风味分{draw['outbound_score']}")
    return lines


def _cast_draw(row, species: str) -> dict:
    item = {
        "run_code": row["run_code"],
        "rod_no": row["rod_no"],
        "sample_code": row["sample_code"],
        "drawn_at": row["drawn_at"],
        "returned_at": row["returned_at"],
        "aroma": num(row["aroma"], 1),
        "color_score": num(row["color_score"], 1),
        "salt": num(row["salt"], 1),
        "smoke_note": num(row["smoke_note"], 1),
        "verdict": row["verdict"],
        "outbound_score": num(row["outbound_score"], 1),
        "returned": row["returned_at"] is not None,
    }
    item["lines"] = _lines(item, species)
    return item


def list_draws(conn, run_code: str) -> dict:
    run = require_run(conn, run_code)
    rows = all_rows(
        conn,
        """
        SELECT run_code, rod_no, sample_code, drawn_at, returned_at,
               aroma, color_score, salt, smoke_note, verdict, outbound_score
        FROM flavor_draws
        WHERE run_code = ?
        ORDER BY drawn_at, sample_code
        """,
        (run_code,),
    )
    draws = [_cast_draw(row, run["species"]) for row in rows]
    rollup: dict[str, int] = {}
    for draw in draws:
        rollup[draw["verdict"]] = rollup.get(draw["verdict"], 0) + 1
    pending_return = sum(1 for draw in draws if not draw["returned"])
    return {
        "run_code": run["run_code"],
        "species": run["species"],
        "room_name": run["room_name"],
        "vent_position": run["vent_position"],
        "draws": draws,
        "rollup": rollup,
        "pending_return": pending_return,
        "count": len(draws),
    }


def pending_return_count(conn, run_code: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM flavor_draws WHERE run_code = ? AND returned_at IS NULL",
        (run_code,),
    ).fetchone()
    return int(row["c"])
