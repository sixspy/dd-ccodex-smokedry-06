"""并发双请求脚本：两袋坯同时送上 R3C3，后到的那袋不能叠上去。

用法（先起服务）：
    python grab_sm_f06_rod.py                     # 缺省打 127.0.0.1:14111
    python grab_sm_f06_rod.py --base http://127.0.0.1:14116
    python grab_sm_f06_rod.py --route 乙

脚本不碰库，只把两路请求同时发出去，按回包判定谁挂上、谁被整笔撤销，
再把挂杆热力读回来核对 R3C3 上只有一批生坯。
"""

import argparse
import json
import sys
import threading

import httpx

RUN = "R-2401"
ROD = "R3C3"
LOTS = ("坯-抢甲", "坯-抢乙")


def enter(base: str) -> dict:
    with httpx.Client(base_url=base, timeout=10) as client:
        response = client.post(
            "/api/smoke/session/enter",
            json={"username": "smoke01", "password": "smoke01"},
        )
        response.raise_for_status()
        token = response.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def grab(base: str, headers: dict, lot: str, route: str | None) -> dict:
    body = {
        "run_code": RUN,
        "rod_no": ROD,
        "blank_lot": lot,
        "origin_room": "DH-1",
        "wet_kg": 4,
        "pieces": 2,
        "species": "腊肉",
    }
    if route:
        body["route"] = route
    with httpx.Client(base_url=base, timeout=10) as client:
        response = client.post("/api/smoke/contention/dual-hang", json=body, headers=headers)
        response.raise_for_status()
        return response.json()


def read_cell(base: str, headers: dict) -> dict:
    with httpx.Client(base_url=base, timeout=10) as client:
        grid = client.get(f"/api/smoke/kiln-runs/{RUN}/hang-rods", headers=headers)
        grid.raise_for_status()
        grid = grid.json()
    cell = next((item for item in grid["cells"] if item["rod_no"] == ROD), None)
    if cell is None:
        raise SystemExit(f"挂杆热力里没有 {ROD}")
    return cell


def main() -> int:
    parser = argparse.ArgumentParser(description="两路同时抢挂 R3C3")
    parser.add_argument("--base", default="http://127.0.0.1:14111")
    parser.add_argument("--route", default=None, help="甲 或 乙；缺省按甲路")
    parser.add_argument("--lot-a", default=LOTS[0])
    parser.add_argument("--lot-b", default=LOTS[1])
    args = parser.parse_args()

    headers = enter(args.base)
    start = threading.Barrier(2)
    results: list[dict] = []

    def one(lot: str) -> None:
        start.wait(timeout=10)
        results.append(grab(args.base, headers, lot, args.route))

    threads = [threading.Thread(target=one, args=(lot,)) for lot in (args.lot_a, args.lot_b)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    winners = [body for body in results if body["wrote"]]
    losers = [body for body in results if not body["wrote"]]
    print(json.dumps({"results": results, "cell": read_cell(args.base, headers)}, ensure_ascii=False, indent=2))

    print()
    if not winners:
        route_text = losers[0]["observation"].get("picked_route")
        if route_text:
            print(f"当日路线已锁在{route_text}路，两路都按这一条排队，没有一路能混用另一条")
            return 0
        if all(item["observation"].get("existing_lots") for item in losers):
            print(f"{ROD} 上已经有生坯，两路都没叠第二笔")
            return 0
        print("争用失败：两路都没挂上，互斥牌把空杆也拦了")
        return 1
    if len(winners) > 1:
        print(f"争用失败：两路同时抢挂，成功 {len(winners)} 笔，互斥牌没拦住")
        return 1
    win_lot = winners[0]["observation"]["blank_lot"]
    cell = read_cell(args.base, headers)
    if cell["lots"] != [win_lot]:
        print(f"失败：{ROD} 上留了 {cell['lots']}，不是单一批次 {win_lot}")
        return 1
    if losers:
        print(f"后到的一袋 {losers[0]['observation']['blank_lot']} 已整笔撤销，{ROD} 只留 {win_lot}")
    else:
        print(f"只有一路送到 {ROD}，只留 {win_lot}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
