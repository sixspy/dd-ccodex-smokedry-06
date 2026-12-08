"""切6·甲路：挂杆册正式区同一杆号只能留一笔生坯。

夹具：房次R-2401（东厢DH-1）的R1C1已经挂着坯-A，R3C3是空杆，
两路各拿一袋生坯同时来抢R3C3。甲路把占杆和挂坯锁进同一笔事务；
杆上已有坯或另一路先到，整笔撤销，挂杆册不叠第二笔。
"""

import pytest

from backend.smokehouse.db import connect

RUN = "R-2401"
ROD = "R3C3"


def _grid(client, headers):
    response = client.get(f"/api/smoke/kiln-runs/{RUN}/hang-rods", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _cell(client, headers, rod_no):
    for cell in _grid(client, headers)["cells"]:
        if cell["rod_no"] == rod_no:
            return cell
    raise AssertionError(f"挂杆热力里没有{rod_no}")


def _ledger(run_code, rod_no):
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT blank_lot FROM rod_hangs
            WHERE run_code = ? AND rod_no = ?
            ORDER BY blank_lot
            """,
            (run_code, rod_no),
        ).fetchall()
        return [row["blank_lot"] for row in rows]
    finally:
        conn.close()


def _grab(client, headers, blank_lot, rod_no=ROD, origin_room="DH-1", route=None):
    body = {
        "run_code": RUN,
        "rod_no": rod_no,
        "blank_lot": blank_lot,
        "origin_room": origin_room,
        "wet_kg": 4,
        "pieces": 2,
        "species": "腊肉",
    }
    if route is not None:
        body["route"] = route
    response = client.post(
        "/api/smoke/contention/dual-hang",
        json=body,
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_fixture_r1c1_hung_blank_a_and_r3c3_empty(authed):
    client, headers = authed
    assert _ledger(RUN, "R1C1") == ["坯-A"]
    assert _cell(client, headers, "R1C1")["occupied"] is True
    assert _cell(client, headers, ROD)["occupied"] is False
    assert _cell(client, headers, ROD)["lots"] == []
    assert _ledger(RUN, ROD) == []


def test_first_grab_writes_one_formal_row(authed):
    client, headers = authed
    body = _grab(client, headers, "坯-抢甲")
    assert body["wrote"] is True
    assert body["preview"]["inserted"] is True
    assert body["observation"]["rod_no"] == ROD
    assert body["observation"]["blank_lot"] == "坯-抢甲"
    assert _ledger(RUN, ROD) == ["坯-抢甲"]


def test_second_path_rolls_back_whole_block(authed):
    client, headers = authed
    _grab(client, headers, "坯-抢甲")
    late = _grab(client, headers, "坯-抢乙")
    assert late["wrote"] is False
    assert "坯-抢甲" in late["observation"]["text"]
    assert "坯-抢乙" in late["observation"]["text"]
    assert "整笔撤销" in late["observation"]["text"]
    assert "不叠第二笔" in late["observation"]["text"]
    # 正式区只有先到的那一笔，后到的两袋没有叠上去
    assert _ledger(RUN, ROD) == ["坯-抢甲"]
    assert _ledger(RUN, "R1C1") == ["坯-A"]


def test_occupied_rod_rejects_without_second_entry(authed):
    client, headers = authed
    body = _grab(client, headers, "坯-抢丙", rod_no="R1C1")
    assert body["wrote"] is False
    assert "坯-A" in body["observation"]["text"]
    assert _ledger(RUN, "R1C1") == ["坯-A"]


def test_unknown_rod_is_404(authed):
    client, headers = authed
    response = client.post(
        "/api/smoke/contention/dual-hang",
        json={
            "run_code": RUN,
            "rod_no": "R9C9",
            "blank_lot": "坯-抢",
            "origin_room": "DH-1",
            "wet_kg": 4,
            "pieces": 2,
        },
        headers=headers,
    )
    assert response.status_code == 404


@pytest.mark.parametrize("lot", ["坯-抢", "坯-抢甲"])
def test_repeat_grab_never_stacks(authed, lot):
    """同一房次里同一杆号无论重复几次，正式区都只有一笔。"""
    client, headers = authed
    _grab(client, headers, "坯-抢甲")
    again = _grab(client, headers, lot)
    assert again["wrote"] is False
    assert len(_ledger(RUN, ROD)) == 1


def test_rejected_grab_does_not_pick_day_route(authed):
    """被拦下的抢挂整笔回滚，不记当日路线；第一次真挂上才定路线。"""
    client, headers = authed
    blocked = _grab(client, headers, "坯-抢丙", rod_no="R1C1")
    assert blocked["wrote"] is False

    conn = connect()
    try:
        picks = conn.execute("SELECT COUNT(*) AS c FROM claim_route_picks").fetchone()["c"]
    finally:
        conn.close()
    assert picks == 0

    won = _grab(client, headers, "坯-抢甲")
    assert won["wrote"] is True
    assert won["observation"]["route"] == "甲"


def test_day_route_is_single_pick(authed):
    """当日先挂了甲路，另一条杆再想按乙路走就不许混用。"""
    client, headers = authed
    assert _grab(client, headers, "坯-抢甲")["wrote"] is True
    mixed = _grab(client, headers, "坯-抢乙", rod_no="R3C4", route="乙")
    assert mixed["wrote"] is False
    assert mixed["observation"]["route_locked"] is True
    assert mixed["observation"]["picked_route"] == "甲"
    assert "不得混用" in mixed["observation"]["text"]
    assert _ledger(RUN, "R3C4") == []


def test_shadow_route_promotes_without_second_copy(authed):
    """乙路：草案进影子匣，升正后只留正式挂载行，匣里不留同一袋。"""
    client, headers = authed
    body = _grab(client, headers, "坯-抢乙", route="乙")
    assert body["wrote"] is True
    assert body["preview"]["promoted_from_shadow"] is True
    assert body["observation"]["route"] == "乙"
    assert _ledger(RUN, ROD) == ["坯-抢乙"]

    conn = connect()
    try:
        shadows = conn.execute(
            "SELECT blank_lot FROM shadow_isolates WHERE run_code = ? AND blank_lot = ?",
            (RUN, "坯-抢乙"),
        ).fetchall()
    finally:
        conn.close()
    assert [row["blank_lot"] for row in shadows] == []


def test_shadow_route_still_rolls_back_second_bag(authed):
    client, headers = authed
    assert _grab(client, headers, "坯-抢乙", route="乙")["wrote"] is True
    late = _grab(client, headers, "坯-抢甲")
    assert late["wrote"] is False
    assert late["observation"]["route"] == "甲"
    assert _ledger(RUN, ROD) == ["坯-抢乙"]
