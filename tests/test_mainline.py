def test_health_and_page(client):
    health = client.get("/api/smoke/health")
    assert health.status_code == 200
    assert health.json()["service"] == "烟熏干制房"
    page = client.get("/")
    assert page.status_code == 200
    assert "烟熏干制房" in page.text
    assert client.get("/css/smoke.css").status_code == 200
    assert client.get("/js/shell.js").status_code == 200


def test_login_and_reject(client):
    bad = client.post("/api/smoke/session/enter", json={"username": "smoke01", "password": "nope"})
    assert bad.status_code == 401
    blocked = client.get("/api/smoke/kiln-runs")
    assert blocked.status_code == 401


def test_password_is_hashed(client):
    from backend.smokehouse.db import connect

    conn = connect()
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            ("smoke01",),
        ).fetchone()
    finally:
        conn.close()
    assert row["password_hash"] != "smoke01"
    assert len(row["password_hash"]) == 64


def test_seeded_runs_rods_curves_flavor(authed):
    client, headers = authed
    runs = client.get("/api/smoke/kiln-runs", headers=headers)
    assert runs.status_code == 200
    body = runs.json()
    assert [item["run_code"] for item in body] == ["R-2401", "R-2402", "R-2398", "R-2400"]
    assert body[0]["room_name"] == "东厢樟木房"
    assert body[0]["phase"] == "一段熏"
    assert body[0]["latest_density"] == 19
    assert body[0]["latest_humidity"] == 43
    assert body[1]["trial_only"] is True
    assert body[2]["door_latched"] is False
    assert body[2]["phase"] == "冷藏静置"
    assert body[3]["yield_ratio"] == 0.609

    detail = client.get("/api/smoke/kiln-runs/R-2401", headers=headers).json()
    assert any(step["state"] == "当段" and step["name"] == "一段熏" for step in detail["phase_rail"])
    assert "门磁扣已合" in detail["kiln_note"]
    assert detail["dehumidifier"][0]["holder_run"] == "R-2401"

    rods = client.get("/api/smoke/kiln-runs/R-2401/hang-rods", headers=headers).json()
    assert rods["rod_count"] == 24
    assert rods["occupied_count"] == 11
    assert rods["mis_origin_count"] == 1
    assert rods["unreviewed_count"] == 1
    by_no = {cell["rod_no"]: cell for cell in rods["cells"]}
    assert by_no["R2C1"]["mis_origin"] is True
    assert by_no["R2C1"]["lots"] == ["坯-C"]
    assert by_no["R3C2"]["load_reviewed"] is False
    assert by_no["R1C1"]["occupied"] is True
    assert by_no["R1C3"]["heat"] == 6.0

    cold = client.get("/api/smoke/kiln-runs/R-2398/hang-rods", headers=headers).json()
    assert cold["rod_count"] == 15

    curves = client.get("/api/smoke/kiln-runs/R-2401/curves", headers=headers).json()
    assert curves["points"][0]["sampled_at"] == "2026-04-11T05:00:00"
    assert curves["points"][-1]["sampled_at"] == "2026-04-11T09:40:00"
    assert curves["points"][-1]["density"] == 19
    assert len(curves["gaps"]) == 1
    assert curves["gaps"][0]["minutes"] == 40
    assert curves["density_band"]["越带"] == 2
    assert curves["shift_mean_note"] == "只读均值，断点没有被填进库"

    quiet = client.get("/api/smoke/kiln-runs/R-2400/curves", headers=headers).json()
    assert quiet["gaps"] == []

    fish = client.get("/api/smoke/kiln-runs/R-2402/curves", headers=headers).json()
    assert fish["live_humidity_drift"] == 3.6

    flavor = client.get("/api/smoke/kiln-runs/R-2401/flavor-draws", headers=headers).json()
    assert flavor["pending_return"] == 1
    waiting = next(item for item in flavor["draws"] if item["sample_code"] == "F-2401-2")
    assert waiting["lines"] == ["样未回，先不评语"]
    tasted = next(item for item in flavor["draws"] if item["sample_code"] == "F-2401-1")
    assert any("樟木甜香" in line for line in tasted["lines"])

    bean = client.get("/api/smoke/kiln-runs/R-2398/flavor-draws", headers=headers).json()
    assert any("闷罐" in line or "烟味发苦" in line for line in bean["draws"][0]["lines"])

    shadow = client.get("/api/smoke/shadow-isolates", params={"run_code": "R-2400"}, headers=headers)
    assert shadow.status_code == 200
    assert shadow.json()[0]["blank_lot"] == "肋-影"

    missing = client.get("/api/smoke/kiln-runs/R-NOPE", headers=headers)
    assert missing.status_code == 404


def test_leave(authed):
    client, headers = authed
    gone = client.post("/api/smoke/session/leave", headers=headers)
    assert gone.status_code == 200
    again = client.get("/api/smoke/kiln-runs", headers=headers)
    assert again.status_code == 401
