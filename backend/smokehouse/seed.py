"""把 fixtures 灌进空库。曲线按节拍展开，挂杆按熏房行列生成。"""

import json
from pathlib import Path

from backend.smokehouse.auth import hash_password
from backend.smokehouse.clock import add_minutes
from backend.smokehouse.lookup import parse_rod
from backend.smokehouse.vocab import PHASES, PROBE_MAIN, PROBE_SIDE, SPECIES, VENTS, VERDICTS

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def load_json(name: str):
    path = FIXTURES / name
    return json.loads(path.read_text(encoding="utf-8"))


def require(cond: bool, message: str) -> None:
    if not cond:
        raise RuntimeError(message)


def seed_all(conn) -> None:
    users = load_json("users.json")
    rooms = load_json("rooms.json")
    runs = load_json("kiln_runs.json")
    unreviewed = load_json("unreviewed_rods.json")
    hangs = load_json("hangs.json")
    recipes = load_json("curve_recipes.json")
    pairs = load_json("probe_pairs.json")
    draws = load_json("flavor_draws.json")
    slots = load_json("dehumidifier.json")
    shadows = load_json("shadow_isolates.json")

    room_codes = _insert_users_and_rooms(conn, users, rooms)
    run_by_code = _insert_runs(conn, runs, room_codes)
    rod_keys = _insert_rods(conn, rooms, unreviewed)
    _insert_hangs(conn, hangs, run_by_code, rod_keys)
    recipe_start = _insert_curves(conn, recipes, run_by_code)
    _insert_pairs(conn, pairs, recipe_start)
    _insert_draws(conn, draws, run_by_code, rod_keys)
    _insert_slots(conn, slots, room_codes, run_by_code)
    _insert_shadows(conn, shadows, run_by_code, rod_keys)


def _insert_users_and_rooms(conn, users, rooms) -> set[str]:
    require(users, "用户种子是空的")
    names = [item["username"] for item in users]
    require(len(names) == len(set(names)), "用户名重复")
    for item in users:
        conn.execute(
            """
            INSERT INTO users (username, password_hash, display_name, role_name, home_room)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                item["username"],
                hash_password(item["password"]),
                item["display_name"],
                item["role_name"],
                item["home_room"],
            ),
        )
    codes = []
    for room in rooms:
        require(room["vent_position"] in VENTS, f"出烟阀不认识：{room['code']}")
        require(room["rows_n"] >= 1 and room["cols_n"] >= 1, f"挂杆行列不对：{room['code']}")
        codes.append(room["code"])
        conn.execute(
            """
            INSERT INTO rooms (
              code, name, wood, door_latched, vent_position, ash_cleared,
              probe_drift_pct, rows_n, cols_n, rated_kg
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                room["code"],
                room["name"],
                room["wood"],
                int(room["door_latched"]),
                room["vent_position"],
                int(room["ash_cleared"]),
                float(room["probe_drift_pct"]),
                int(room["rows_n"]),
                int(room["cols_n"]),
                float(room["rated_kg"]),
            ),
        )
    require(len(codes) == len(set(codes)), "熏房编号重复")
    homes = {item["home_room"] for item in users}
    require(homes <= set(codes), "用户的当班房不在熏房种子里")
    return set(codes)


def _insert_runs(conn, runs, room_codes: set[str]) -> dict:
    found = {}
    for run in runs:
        require(run["room_code"] in room_codes, f"房次挂到了不存在的熏房：{run['run_code']}")
        require(run["phase"] in PHASES, f"阶段不认识：{run['run_code']} {run['phase']}")
        require(run["species"] in SPECIES, f"品类不认识：{run['run_code']}")
        require(run["vent_at_draw"] in VENTS, f"抽检时阀门不认识：{run['run_code']}")
        require(run["target_density_lo"] < run["target_density_hi"], f"烟密度带颠倒：{run['run_code']}")
        require(run["target_rh_lo"] < run["target_rh_hi"], f"湿度带颠倒：{run['run_code']}")
        require(run["run_code"] not in found, f"房次号重复：{run['run_code']}")
        found[run["run_code"]] = run
        conn.execute(
            """
            INSERT INTO kiln_runs (
              room_code, run_code, batch_label, species, phase, started_at, ended_at,
              target_density_lo, target_density_hi, target_rh_lo, target_rh_hi,
              chill_hold_until, trial_only, sale_marked, wet_kg, dry_kg, vent_at_draw
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run["room_code"],
                run["run_code"],
                run["batch_label"],
                run["species"],
                run["phase"],
                run["started_at"],
                run["ended_at"],
                float(run["target_density_lo"]),
                float(run["target_density_hi"]),
                float(run["target_rh_lo"]),
                float(run["target_rh_hi"]),
                run["chill_hold_until"],
                int(run["trial_only"]),
                int(run["sale_marked"]),
                run["wet_kg"],
                run["dry_kg"],
                run["vent_at_draw"],
            ),
        )
    return found


def _insert_rods(conn, rooms, unreviewed) -> set[tuple]:
    pending = {(item["room_code"], item["rod_no"]) for item in unreviewed}
    keys = set()
    for room in rooms:
        for row_ix in range(1, int(room["rows_n"]) + 1):
            for col_ix in range(1, int(room["cols_n"]) + 1):
                rod_no = f"R{row_ix}C{col_ix}"
                key = (room["code"], rod_no)
                keys.add(key)
                conn.execute(
                    """
                    INSERT INTO hang_rods (
                      room_code, rod_no, row_ix, col_ix, rated_kg, load_reviewed, rack_level
                    ) VALUES (?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        room["code"],
                        rod_no,
                        row_ix,
                        col_ix,
                        float(room["rated_kg"]),
                        0 if key in pending else 1,
                    ),
                )
    missing = pending - keys
    require(not missing, f"未复核挂杆不在行列里：{sorted(missing)}")
    return keys


def _insert_hangs(conn, hangs, run_by_code, rod_keys) -> None:
    seen = set()
    for hang in hangs:
        run = run_by_code.get(hang["run_code"])
        require(run is not None, f"生坯挂到了不存在的房次：{hang['blank_lot']}")
        require(hang["species"] in SPECIES, f"生坯品类不认识：{hang['blank_lot']}")
        require(parse_rod(hang["rod_no"]) is not None, f"生坯挂杆号不对：{hang['blank_lot']}")
        key = (run["room_code"], hang["rod_no"])
        require(key in rod_keys, f"生坯挂杆不在该房：{hang['blank_lot']} {hang['rod_no']}")
        slot = (hang["run_code"], hang["rod_no"])
        require(slot not in seen, f"种子里同一挂杆挂了两批：{slot}")
        seen.add(slot)
        conn.execute(
            """
            INSERT INTO rod_hangs (
              run_code, rod_no, blank_lot, origin_room, species, wet_kg, pieces, hung_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                hang["run_code"],
                hang["rod_no"],
                hang["blank_lot"],
                hang["origin_room"],
                hang["species"],
                float(hang["wet_kg"]),
                int(hang["pieces"]),
                hang["hung_at"],
            ),
        )


def _insert_curves(conn, recipes, run_by_code) -> dict:
    starts = {}
    for recipe in recipes:
        require(recipe["run_code"] in run_by_code, f"曲线配方没有房次：{recipe['run_code']}")
        densities = recipe["density"]
        humidities = recipe["humidity"]
        require(len(densities) == len(humidities), f"曲线烟密度和湿度长度不一致：{recipe['run_code']}")
        require(len(densities) >= 3, f"曲线点太少：{recipe['run_code']}")
        starts[recipe["run_code"]] = recipe["start"]
        cursor = recipe["start"]
        step = int(recipe["step_minutes"])
        for density, humidity in zip(densities, humidities):
            if density is None or humidity is None:
                require(density is None and humidity is None, f"曲线断点必须两边一起空：{recipe['run_code']}")
                cursor = add_minutes(cursor, step)
                continue
            conn.execute(
                """
                INSERT INTO curve_points (
                  run_code, sampled_at, density, humidity, probe_id, official
                ) VALUES (?, ?, ?, ?, ?, 1)
                """,
                (recipe["run_code"], cursor, float(density), float(humidity), PROBE_MAIN),
            )
            cursor = add_minutes(cursor, step)
    require(set(starts) == set(run_by_code), "有房次没有曲线配方")
    return starts


def _insert_pairs(conn, pairs, recipe_start) -> None:
    for pair in pairs:
        start = recipe_start.get(pair["run_code"])
        require(start is not None, f"副探没有对应房次：{pair['run_code']}")
        sampled_at = add_minutes(start, int(pair["offset_minutes"]))
        main = conn.execute(
            """
            SELECT 1 FROM curve_points
            WHERE run_code = ? AND sampled_at = ? AND probe_id = ?
            """,
            (pair["run_code"], sampled_at, PROBE_MAIN),
        ).fetchone()
        require(main is not None, f"副探对不上主探时刻：{pair['run_code']} {sampled_at}")
        conn.execute(
            """
            INSERT INTO curve_points (
              run_code, sampled_at, density, humidity, probe_id, official
            ) VALUES (?, ?, ?, ?, ?, 0)
            """,
            (
                pair["run_code"],
                sampled_at,
                float(pair["density"]),
                float(pair["humidity"]),
                PROBE_SIDE,
            ),
        )


def _insert_draws(conn, draws, run_by_code, rod_keys) -> None:
    codes = set()
    for draw in draws:
        run = run_by_code.get(draw["run_code"])
        require(run is not None, f"风味样没有房次：{draw['sample_code']}")
        require((run["room_code"], draw["rod_no"]) in rod_keys, f"风味样挂杆不在该房：{draw['sample_code']}")
        require(draw["verdict"] in VERDICTS, f"风味结论不认识：{draw['sample_code']}")
        require(draw["sample_code"] not in codes, f"风味样号重复：{draw['sample_code']}")
        codes.add(draw["sample_code"])
        returned = draw["returned_at"]
        if returned is None:
            require(draw["verdict"] == "待回样", f"未回样却写了别的结论：{draw['sample_code']}")
            require(draw["outbound_score"] is None, f"未回样却有出库分：{draw['sample_code']}")
        conn.execute(
            """
            INSERT INTO flavor_draws (
              run_code, rod_no, sample_code, drawn_at, returned_at,
              aroma, color_score, salt, smoke_note, verdict, outbound_score
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                draw["run_code"],
                draw["rod_no"],
                draw["sample_code"],
                draw["drawn_at"],
                returned,
                draw["aroma"],
                draw["color_score"],
                draw["salt"],
                draw["smoke_note"],
                draw["verdict"],
                draw["outbound_score"],
            ),
        )


def _insert_slots(conn, slots, room_codes, run_by_code) -> None:
    seen = set()
    for slot in slots:
        require(slot["room_code"] in room_codes, f"抽湿牌不在熏房：{slot['slot_code']}")
        holder = slot["holder_run"]
        if holder is not None:
            require(holder in run_by_code, f"抽湿牌持有人不存在：{slot['slot_code']}")
        require(slot["slot_code"] not in seen, f"抽湿牌重复：{slot['slot_code']}")
        seen.add(slot["slot_code"])
        conn.execute(
            """
            INSERT INTO dehumidifier_slots (room_code, slot_code, holder_run, held_until)
            VALUES (?, ?, ?, ?)
            """,
            (slot["room_code"], slot["slot_code"], holder, slot["held_until"]),
        )


def _insert_shadows(conn, shadows, run_by_code, rod_keys) -> None:
    for item in shadows:
        run = run_by_code.get(item["run_code"])
        require(run is not None, f"影子隔离没有房次：{item['blank_lot']}")
        require((run["room_code"], item["rod_no"]) in rod_keys, f"影子隔离挂杆不在该房：{item['blank_lot']}")
        conn.execute(
            """
            INSERT INTO shadow_isolates (run_code, rod_no, blank_lot, reason, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (item["run_code"], item["rod_no"], item["blank_lot"], item["reason"], item["created_at"]),
        )
