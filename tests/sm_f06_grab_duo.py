"""切6·争用：互斥牌上同一根 R3C3 只能有一路占杆成功。

两路同时把不同生坯送上 R3C3：
- 只能有一笔 wrote=True；
- 挂杆册正式区只有一袋；
- 热力页只画这一袋；
- 输的那袋不在影子匣里留第二笔。
"""

import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
import uvicorn

RUN = "R-2401"
ROD = "R3C3"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture()
def live_server(tmp_path, monkeypatch):
    monkeypatch.setenv("SMOKE_DB", str(tmp_path / "duo.sqlite"))
    from backend.smokehouse.app import create_app

    port = _free_port()
    application = create_app()
    server = uvicorn.Server(
        uvicorn.Config(application, host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            with httpx.Client(base_url=base, timeout=2) as probe:
                if probe.get("/api/smoke/health").status_code == 200:
                    break
        except httpx.HTTPError:
            pass
        time.sleep(0.05)
    else:
        raise AssertionError("本地服务没能起来")
    yield base
    server.should_exit = True
    thread.join(timeout=5)


def _enter(base: str) -> dict:
    with httpx.Client(base_url=base) as client:
        response = client.post(
            "/api/smoke/session/enter",
            json={"username": "smoke01", "password": "smoke01"},
        )
        assert response.status_code == 200, response.text
        token = response.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _grab(base, headers, lot):
    with httpx.Client(base_url=base, timeout=10) as client:
        response = client.post(
            "/api/smoke/contention/dual-hang",
            json={
                "run_code": RUN,
                "rod_no": ROD,
                "blank_lot": lot,
                "origin_room": "DH-1",
                "wet_kg": 4,
                "pieces": 2,
                "species": "腊肉",
            },
            headers=headers,
        )
        assert response.status_code == 200, response.text
        return response.json()


def _ledger(base, headers):
    with httpx.Client(base_url=base) as client:
        grid = client.get(f"/api/smoke/kiln-runs/{RUN}/hang-rods", headers=headers).json()
    cell = next(item for item in grid["cells"] if item["rod_no"] == ROD)
    return cell


def test_duo_grab_one_winner(live_server):
    base = live_server
    headers = _enter(base)
    lots = ["坯-抢甲", "坯-抢乙"]

    start = threading.Barrier(2)

    def one(lot):
        start.wait(timeout=5)
        return _grab(base, headers, lot)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [future.result() for future in [pool.submit(one, lot) for lot in lots]]

    winners = [body for body in results if body["wrote"] is True]
    losers = [body for body in results if body["wrote"] is False]
    assert len(winners) == 1, results
    assert len(losers) == 1, results

    win_lot = winners[0]["observation"]["blank_lot"]
    lose_lot = losers[0]["observation"]["blank_lot"]
    assert win_lot != lose_lot
    assert "整笔撤销" in losers[0]["observation"]["text"]

    cell = _ledger(base, headers)
    assert cell["occupied"] is True
    assert cell["lots"] == [win_lot]
    assert len(cell["lots"]) == 1
    assert lose_lot not in cell["lots"]


def test_duo_grab_has_no_second_hang_row(live_server):
    base = live_server
    headers = _enter(base)
    _grab(base, headers, "坯-抢甲")
    _grab(base, headers, "坯-抢乙")
    cell = _ledger(base, headers)
    assert cell["lots"] == ["坯-抢甲"]
    # 同杆号正式区不可能出现两笔不同生坯
    assert len(cell["lots"]) == 1
