def test_heat_empty_rod_stays_dim():
    from backend.smokehouse.calc import heat_score

    assert heat_score(0, 18, 400, 30, 40) == 6.0


def test_heat_rises_with_load_and_smoke():
    from backend.smokehouse.calc import heat_score

    light = heat_score(6, 18, 200, 10, 70)
    heavy = heat_score(16, 18, 200, 10, 70)
    smoky = heat_score(16, 18, 200, 30, 40)
    assert heavy > light
    assert smoky > heavy
    assert 0 < smoky <= 100


def test_band_and_yield_and_drift():
    from backend.smokehouse.calc import band_report, drift_over, position_band, yield_ratio

    assert position_band(15, 16, 26) == "欠带"
    assert position_band(20, 16, 26) == "带内"
    assert position_band(28, 16, 26) == "越带"
    report = band_report([15, 20, 28], 16, 26)
    assert report["欠带"] == 1
    assert report["带内"] == 1
    assert report["越带"] == 1
    assert yield_ratio(86, 52.4) == 0.609
    assert drift_over(2.8) is True
    assert drift_over(0.4) is False


def test_gap_minutes():
    from backend.smokehouse.clock import minutes_between
    from backend.smokehouse.curves import find_gaps

    points = [
        {"sampled_at": "2026-04-11T07:20:00"},
        {"sampled_at": "2026-04-11T08:00:00"},
    ]
    gaps = find_gaps(points, 25)
    assert gaps[0]["minutes"] == 40
    assert minutes_between(points[0]["sampled_at"], points[1]["sampled_at"]) == 40
