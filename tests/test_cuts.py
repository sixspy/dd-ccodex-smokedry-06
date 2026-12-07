from backend.smokehouse.db import connect

TITLES = [
    "熏房门磁扣未合禁落正式烟密度曲线点",
    "湿度探头漂移超阈禁启动干制计时",
    "挂杆载重未复核禁升降挂架",
    "出烟阀半开禁写风味抽检合格戳",
    "曲线断点禁用班末均值填平入库",
    "同挂杆号双路抢挂生坯",
    "试熏批被库页标成可售成品",
    "冷藏静置未满点禁开第二段熏程",
    "错挂生坯须整杆回退或影子隔离择一",
    "烟密度越带须整房停熏或单杆摘除择一",
    "风味样未回前禁预填出库风味分",
    "生坯批次跨房错挂致错源检定",
    "双请求抢抽湿机位占用牌",
    "入熏湿重与出熏干重须同笔对齐",
    "清灰未完成禁开下一房次",
]


def _snapshot():
    conn = connect()
    try:
        def count(sql, params=()):
            return conn.execute(sql, params).fetchone()[0]

        return {
            "runs": count("SELECT COUNT(*) FROM kiln_runs"),
            "hangs": count("SELECT COUNT(*) FROM rod_hangs"),
            "points": count("SELECT COUNT(*) FROM curve_points"),
            "draws": count("SELECT COUNT(*) FROM flavor_draws"),
            "slots": count("SELECT COUNT(*) FROM dehumidifier_slots"),
            "shadows": count("SELECT COUNT(*) FROM shadow_isolates"),
            "sale": count("SELECT sale_marked FROM kiln_runs WHERE run_code = 'R-2402'"),
            "phase": count("SELECT phase FROM kiln_runs WHERE run_code = 'R-2398'"),
            "rack": count("SELECT COALESCE(SUM(rack_level), 0) FROM hang_rods"),
            "outbound": count(
                "SELECT outbound_score IS NULL FROM flavor_draws WHERE sample_code = 'F-2401-2'"
            ),
            "holder": count("SELECT holder_run FROM dehumidifier_slots WHERE slot_code = 'DH-DEHU-1'"),
            "origin": count("SELECT origin_room FROM rod_hangs WHERE blank_lot = '坯-C'"),
            "verdict": count("SELECT verdict FROM flavor_draws WHERE sample_code = 'F-2402-1'"),
        }
    finally:
        conn.close()


def test_registry_and_paths(authed):
    client, headers = authed
    listed = client.get("/api/smoke/cuts", headers=headers).json()["cuts"]
    assert [item["cut"] for item in listed] == list(range(1, 16))
    assert [item["title"] for item in listed] == TITLES
    paths = client.app.openapi()["paths"]
    for item in listed:
        assert item["path"] in paths
        assert paths[item["path"]]["post"]


def test_cuts_stay_pending(authed):
    client, headers = authed
    before = _snapshot()
    calls = [
        ("/api/smoke/gates/door-latch/official-point", {"run_code": "R-2398", "density": 12, "humidity": 70}),
        ("/api/smoke/gates/probe-drift/start-dry-clock", {"run_code": "R-2402"}),
        ("/api/smoke/gates/rod-load/raise-rack", {"run_code": "R-2401", "rod_no": "R3C2"}),
        ("/api/smoke/gates/vent/flavor-pass-stamp", {"run_code": "R-2402", "sample_code": "F-2402-1"}),
        ("/api/smoke/curveshift/gap-fill/shift-mean", {"run_code": "R-2401"}),
        (
            "/api/smoke/contention/dual-hang",
            {
                "run_code": "R-2401",
                "rod_no": "R1C1",
                "blank_lot": "坯-抢",
                "origin_room": "DH-1",
                "wet_kg": 4,
                "pieces": 2,
            },
        ),
        ("/api/smoke/contention/trial-sale-mark", {"run_code": "R-2402"}),
        ("/api/smoke/contention/second-smoke", {"run_code": "R-2398"}),
        ("/api/smoke/choices/mis-hang", {"run_code": "R-2401", "choice": "整杆回退", "rod_no": "R2C1"}),
        ("/api/smoke/choices/density-band", {"run_code": "R-2401", "choice": "单杆摘除", "rod_no": "R1C1"}),
        ("/api/smoke/flavorhold/prefill-outbound", {"sample_code": "F-2401-2", "outbound_score": 8}),
        ("/api/smoke/lineage/cross-room", {"run_code": "R-2401"}),
        ("/api/smoke/lineage/dehumidifier-token", {"slot_code": "DH-DEHU-1", "run_code": "R-2400"}),
        ("/api/smoke/weigh/wet-dry-align", {"run_code": "R-2400"}),
        ("/api/smoke/weigh/ash-next-run", {"room_code": "DH-1", "proposed_run_code": "R-NEXT"}),
    ]
    texts = []
    for path, body in calls:
        response = client.post(path, json=body, headers=headers)
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["status"] == "pending"
        assert payload["wrote"] is False
        texts.append(payload["observation"]["text"])
    assert "门磁扣未合" in texts[0]
    assert "漂移" in texts[1]
    assert "载重未复核" in texts[2]
    assert "半开" in texts[3]
    assert "断点" in texts[4]
    assert "坯-A" in texts[5]
    assert "试熏" in texts[6]
    assert "未满点" in texts[7] or "静置" in texts[7]
    assert "坯-C" in texts[8]
    assert "越带" in texts[9]
    assert "没回" in texts[10]
    assert "来自XH-2" in texts[11]
    assert "占用" in texts[12]
    assert "同笔" in texts[13]
    assert "清灰未完成" in texts[14]
    assert _snapshot() == before


def test_illegal_choice_does_not_write(authed):
    client, headers = authed
    before = _snapshot()
    response = client.post(
        "/api/smoke/choices/mis-hang",
        json={"run_code": "R-2401", "choice": "第三路"},
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["wrote"] is False
    assert body["observation"]["accepted_choice"] is False
    assert _snapshot() == before


def test_unknown_run_is_404(authed):
    client, headers = authed
    response = client.post(
        "/api/smoke/gates/probe-drift/start-dry-clock",
        json={"run_code": "R-NOPE"},
        headers=headers,
    )
    assert response.status_code == 404
