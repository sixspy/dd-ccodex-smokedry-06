"""切6·乙路：房次册（热力页）只认已升正的挂载。

夹具：R-2401 的 R3C3 是空杆，两路抢挂后热力格必须仍是一格一色一批：
- 抢挂没落定之前，R3C3 不能画成已经挂上肉；
- 只有整笔挂上的那一袋才在热力页出现，且该格只有一批生坯、一个热力色；
- 来源侧格（R2C1，坯-C 来自 XH-2）保持原样。
"""

import pytest

from backend.smokehouse.db import connect

RUN = "R-2401"
ROD = "R3C3"


def _grid(client, headers, run_code=RUN):
    response = client.get(f"/api/smoke/kiln-runs/{run_code}/hang-rods", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _cell(grid, rod_no):
    for cell in grid["cells"]:
        if cell["rod_no"] == rod_no:
            return cell
    raise AssertionError(f"挂杆热力里没有{rod_no}")


def _grab(client, headers, blank_lot, rod_no=ROD, origin_room="DH-1"):
    response = client.post(
        "/api/smoke/contention/dual-hang",
        json={
            "run_code": RUN,
            "rod_no": rod_no,
            "blank_lot": blank_lot,
            "origin_room": origin_room,
            "wet_kg": 4,
            "pieces": 2,
            "species": "腊肉",
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def _hang_rows(run_code=RUN, rod_no=ROD):
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT blank_lot FROM rod_hangs WHERE run_code = ? AND rod_no = ?",
            (run_code, rod_no),
        ).fetchall()
        return [row["blank_lot"] for row in rows]
    finally:
        conn.close()


def _shadow_rows(run_code=RUN):
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT blank_lot FROM shadow_isolates WHERE run_code = ?",
            (run_code,),
        ).fetchall()
        return [row["blank_lot"] for row in rows]
    finally:
        conn.close()


def test_empty_rod_stays_dim_and_unpainted(authed):
    client, headers = authed
    grid = _grid(client, headers)
    cell = _cell(grid, ROD)
    assert cell["occupied"] is False
    assert cell["lots"] == []
    assert cell["heat"] == 6.0
    assert cell["caption"] == "空杆"
    assert _hang_rows(rod_no=ROD) == []


def test_winning_grab_paints_exactly_one_lot(authed):
    client, headers = authed
    before = _grid(client, headers)
    occupied_before = before["occupied_count"]
    body = _grab(client, headers, "坯-抢甲")
    assert body["wrote"] is True

    after = _grid(client, headers)
    cell = _cell(after, ROD)
    assert cell["occupied"] is True
    assert cell["lots"] == ["坯-抢甲"]
    assert len(cell["lots"]) == 1
    assert cell["pieces"] == 2
    assert cell["wet_kg"] == 4.0
    assert cell["heat"] > 6.0
    assert cell["caption"].endswith("热")
    assert after["occupied_count"] == occupied_before + 1
    assert _hang_rows() == ["坯-抢甲"]


def test_losing_grab_does_not_paint_second_lot(authed):
    client, headers = authed
    _grab(client, headers, "坯-抢甲")
    losing = _grab(client, headers, "坯-抢乙")
    assert losing["wrote"] is False

    grid = _grid(client, headers)
    cell = _cell(grid, ROD)
    assert cell["occupied"] is True
    assert cell["lots"] == ["坯-抢甲"]
    assert cell["pieces"] == 2
    # 后到的那袋既不在热力格，也不在影子匣里留第二笔
    assert _hang_rows() == ["坯-抢甲"]
    assert _shadow_rows() == []


def test_source_side_cell_unchanged(authed):
    """来源侧格 R2C1 挂着来自 XH-2 的坯-C，抢挂不改它。"""
    client, headers = authed
    _grab(client, headers, "坯-抢甲")
    grid = _grid(client, headers)
    source_cell = _cell(grid, "R2C1")
    assert source_cell["occupied"] is True
    assert source_cell["lots"] == ["坯-C"]
    assert source_cell["origin_rooms"] == ["XH-2"]
    assert source_cell["mis_origin"] is True
    target = _cell(grid, ROD)
    assert target["origin_rooms"] == ["DH-1"]
    assert target["mis_origin"] is False


def test_run_detail_counts_one_hung_lot(authed):
    client, headers = authed
    _grab(client, headers, "坯-抢甲")
    detail = client.get(f"/api/smoke/kiln-runs/{RUN}", headers=headers)
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert body["run_code"] == RUN
    assert body["room_code"] == "DH-1"
    assert body["phase"] == "一段熏"
