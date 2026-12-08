"""同一挂杆号两路抢挂生坯：占杆和挂坯同笔，后到整笔撤销。

正确性口径把占杆收成单选：
- 甲路：占杆牌、挂坯行和当日路线锁进同一笔事务；杆上已有坯或另一路先到，
  整笔撤销，挂杆册不叠第二笔。
- 乙路：抢挂草案先进影子匣，同笔里再确认杆真的空着，确认后才升正；
  升正前正式挂载不加行。
同一房同一天先挂上的那一路定义当日路线，之后另一路不得混用，也不许两笔并存。
被拦下的请求整笔回滚，不记路线、不留影子草案。
"""

import sqlite3

from backend.smokehouse.clock import now_text
from backend.smokehouse.lookup import hangs_for, require_rod, require_run
from backend.smokehouse.pending import pack
from backend.smokehouse.vocab import SPECIES

CUT_NO = 6
TITLE = "同挂杆号双路抢挂生坯"
PATH = "/api/smoke/contention/dual-hang"

ROUTE_JIA = "甲"
ROUTE_YI = "乙"

ROUTE_NAMES = {ROUTE_JIA: "甲路", ROUTE_YI: "乙路"}

_ALIASES = {
    "甲": ROUTE_JIA,
    "甲路": ROUTE_JIA,
    "整笔": ROUTE_JIA,
    "整笔甲路": ROUTE_JIA,
    "乙": ROUTE_YI,
    "乙路": ROUTE_YI,
    "影子": ROUTE_YI,
    "影子匣": ROUTE_YI,
    "乙路影子": ROUTE_YI,
}


def normalize_route(raw: str | None) -> str | None:
    if raw is None or not str(raw).strip():
        return ROUTE_JIA
    return _ALIASES.get(str(raw).strip())


def _route_scope(run: dict) -> str:
    """当日占杆的路线按房和房次起始日固定。"""
    return f"{run['room_code']}@{run['started_at'][:10]}"


def _hang_rows(conn, run_code: str, rod_no: str) -> list[dict]:
    return [hang for hang in hangs_for(conn, run_code) if hang["rod_no"] == rod_no]


def _insert_hang(conn, run, rod_no, blank_lot, origin_room, wet_kg, pieces, species) -> None:
    conn.execute(
        """
        INSERT INTO rod_hangs (
          run_code, rod_no, blank_lot, origin_room, species, wet_kg, pieces, hung_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (run["run_code"], rod_no, blank_lot, origin_room, species,
         float(wet_kg), int(pieces), now_text()),
    )


def _insert_claim(conn, run_code, rod_no, blank_lot, route) -> None:
    conn.execute(
        """
        INSERT INTO rod_claims (run_code, rod_no, blank_lot, claim_route, claimed_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (run_code, rod_no, blank_lot, route, now_text()),
    )


def _claim(conn, run, rod_no, blank_lot, origin_room, wet_kg, pieces, species, route) -> dict:
    """占杆和挂坯同笔。被拦下时整笔回滚，路线和影子草案都不留。"""
    scope = _route_scope(run)
    conn.execute("BEGIN IMMEDIATE")
    try:
        locked = conn.execute(
            "SELECT route FROM claim_route_picks WHERE scope = ?", (scope,)
        ).fetchone()
        if locked is not None and locked["route"] != route:
            conn.rollback()
            return {"ok": False, "reason": "route_locked", "picked_route": locked["route"],
                    "existing": _hang_rows(conn, run["run_code"], rod_no)}

        existing = _hang_rows(conn, run["run_code"], rod_no)
        if existing:
            conn.rollback()
            return {"ok": False, "reason": "occupied", "existing": existing}

        if locked is None:
            conn.execute(
                "INSERT INTO claim_route_picks (scope, route, chosen_at) VALUES (?, ?, ?)",
                (scope, route, now_text()),
            )

        if route == ROUTE_YI:
            draft = conn.execute(
                """
                INSERT INTO shadow_isolates (run_code, rod_no, blank_lot, reason, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (run["run_code"], rod_no, blank_lot,
                 "乙路抢挂草案，待确认杆空后升正", now_text()),
            ).lastrowid
            # 同一笔里再确认一次；只有杆真的空着才把草案换成正式挂载行。
            if _hang_rows(conn, run["run_code"], rod_no):
                conn.rollback()
                return {"ok": False, "reason": "occupied", "existing": existing}
            conn.execute("DELETE FROM shadow_isolates WHERE id = ?", (draft,))

        _insert_claim(conn, run["run_code"], rod_no, blank_lot, route)
        _insert_hang(conn, run, rod_no, blank_lot, origin_room, wet_kg, pieces, species)
    except sqlite3.IntegrityError:
        conn.rollback()
        return {"ok": False, "reason": "occupied", "existing": _hang_rows(conn, run["run_code"], rod_no)}
    conn.commit()
    return {"ok": True}


def claim_dual_hang(
    conn,
    run_code: str,
    rod_no: str,
    blank_lot: str,
    origin_room: str,
    wet_kg: float,
    pieces: int,
    species: str,
    route: str | None = None,
    *,
    operator: str,
) -> dict:
    run = require_run(conn, run_code)
    rod = require_rod(conn, run["room_code"], rod_no)
    chosen = normalize_route(route)
    if chosen is None:
        text = f"占杆路线{route}不在{ROUTE_JIA}/{ROUTE_YI}两条里，{rod_no}不接受抢挂"
        return pack(
            CUT_NO, TITLE, text,
            {"operator": operator, "rod_no": rod_no, "arrival_lot": blank_lot, "route": route},
            {"inserted": False, "rod_no": rod_no, "blank_lot": blank_lot, "route": None},
        )
    if species not in SPECIES:
        text = f"生坯品类{species}不在熏房名录，{rod_no}不接受抢挂"
        return pack(
            CUT_NO, TITLE, text,
            {"operator": operator, "rod_no": rod_no, "arrival_lot": blank_lot, "blank_lot": blank_lot},
            {"inserted": False, "rod_no": rod_no, "blank_lot": blank_lot},
        )
    if wet_kg <= 0 or pieces <= 0:
        text = f"{blank_lot}湿重或件数无效，{rod_no}不接受抢挂"
        return pack(
            CUT_NO, TITLE, text,
            {"operator": operator, "rod_no": rod_no, "arrival_lot": blank_lot, "blank_lot": blank_lot},
            {"inserted": False, "rod_no": rod_no, "blank_lot": blank_lot},
        )

    outcome = _claim(conn, run, rod_no, blank_lot, origin_room, wet_kg, pieces, species, chosen)
    if not outcome["ok"]:
        if outcome["reason"] == "route_locked":
            picked = outcome["picked_route"]
            text = (
                f"当日{run['room_code']}占杆路线已经选定{ROUTE_NAMES[picked]}，"
                f"{ROUTE_NAMES[chosen]}不得混用，{rod_no}不叠第二笔"
            )
            return pack(
                CUT_NO, TITLE, text,
                {"operator": operator, "rod_no": rod_no, "arrival_lot": blank_lot,
                 "blank_lot": blank_lot, "route": chosen, "picked_route": picked,
                 "route_locked": True},
                {"inserted": False, "rod_no": rod_no, "blank_lot": blank_lot, "route": chosen},
            )
        existing = outcome["existing"]
        lots = "、".join(item["blank_lot"] for item in existing) or "尚未升正的抢挂"
        text = f"{rod_no}已经挂着{lots}，{ROUTE_NAMES[chosen]}整笔撤销，{blank_lot}不叠第二笔"
        return pack(
            CUT_NO, TITLE, text,
            {"operator": operator, "rod_no": rod_no,
             "existing_lots": [item["blank_lot"] for item in existing],
             "arrival_lot": blank_lot, "blank_lot": blank_lot, "route": chosen, "blocked": True},
            {"inserted": False, "rod_no": rod_no, "blank_lot": blank_lot, "route": chosen},
        )

    text = (
        f"{rod['rod_no']}挂上{blank_lot}，{ROUTE_NAMES[chosen]}整笔落定，"
        f"占杆牌与挂杆册同笔，后到的一袋不叠第二笔"
    )
    return pack(
        CUT_NO, TITLE, text,
        {"operator": operator, "rod_no": rod["rod_no"], "existing_lots": [],
         "arrival_lot": blank_lot, "blank_lot": blank_lot, "origin_room": origin_room,
         "wet_kg": wet_kg, "route": chosen},
        {"inserted": True, "rod_no": rod_no, "blank_lot": blank_lot, "route": chosen,
         "promoted_from_shadow": chosen == ROUTE_YI},
        wrote=True,
    )
