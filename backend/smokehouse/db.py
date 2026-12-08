"""SQLite 连接和表。库文件由 SMOKE_DB 指定，缺省落在仓库 data 目录。"""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  display_name TEXT NOT NULL,
  role_name TEXT NOT NULL,
  home_room TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  username TEXT NOT NULL REFERENCES users(username),
  issued_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rooms (
  id INTEGER PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  wood TEXT NOT NULL,
  door_latched INTEGER NOT NULL,
  vent_position TEXT NOT NULL,
  ash_cleared INTEGER NOT NULL,
  probe_drift_pct REAL NOT NULL,
  rows_n INTEGER NOT NULL,
  cols_n INTEGER NOT NULL,
  rated_kg REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS kiln_runs (
  id INTEGER PRIMARY KEY,
  room_code TEXT NOT NULL REFERENCES rooms(code),
  run_code TEXT NOT NULL UNIQUE,
  batch_label TEXT NOT NULL,
  species TEXT NOT NULL,
  phase TEXT NOT NULL,
  started_at TEXT NOT NULL,
  ended_at TEXT,
  target_density_lo REAL NOT NULL,
  target_density_hi REAL NOT NULL,
  target_rh_lo REAL NOT NULL,
  target_rh_hi REAL NOT NULL,
  chill_hold_until TEXT,
  trial_only INTEGER NOT NULL,
  sale_marked INTEGER NOT NULL,
  wet_kg REAL,
  dry_kg REAL,
  vent_at_draw TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hang_rods (
  id INTEGER PRIMARY KEY,
  room_code TEXT NOT NULL REFERENCES rooms(code),
  rod_no TEXT NOT NULL,
  row_ix INTEGER NOT NULL,
  col_ix INTEGER NOT NULL,
  rated_kg REAL NOT NULL,
  load_reviewed INTEGER NOT NULL,
  rack_level INTEGER NOT NULL DEFAULT 0,
  UNIQUE (room_code, rod_no)
);

CREATE TABLE IF NOT EXISTS rod_hangs (
  id INTEGER PRIMARY KEY,
  run_code TEXT NOT NULL REFERENCES kiln_runs(run_code),
  rod_no TEXT NOT NULL,
  blank_lot TEXT NOT NULL,
  origin_room TEXT NOT NULL,
  species TEXT NOT NULL,
  wet_kg REAL NOT NULL,
  pieces INTEGER NOT NULL,
  hung_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rod_claims (
  id INTEGER PRIMARY KEY,
  run_code TEXT NOT NULL REFERENCES kiln_runs(run_code),
  rod_no TEXT NOT NULL,
  blank_lot TEXT NOT NULL,
  claim_route TEXT NOT NULL,
  claimed_at TEXT NOT NULL,
  UNIQUE (run_code, rod_no)
);

CREATE TABLE IF NOT EXISTS claim_route_picks (
  scope TEXT PRIMARY KEY,
  route TEXT NOT NULL,
  chosen_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS curve_points (
  id INTEGER PRIMARY KEY,
  run_code TEXT NOT NULL REFERENCES kiln_runs(run_code),
  sampled_at TEXT NOT NULL,
  density REAL NOT NULL,
  humidity REAL NOT NULL,
  probe_id TEXT NOT NULL,
  official INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS flavor_draws (
  id INTEGER PRIMARY KEY,
  run_code TEXT NOT NULL REFERENCES kiln_runs(run_code),
  rod_no TEXT NOT NULL,
  sample_code TEXT NOT NULL UNIQUE,
  drawn_at TEXT NOT NULL,
  returned_at TEXT,
  aroma REAL,
  color_score REAL,
  salt REAL,
  smoke_note REAL,
  verdict TEXT NOT NULL,
  outbound_score REAL
);

CREATE TABLE IF NOT EXISTS dehumidifier_slots (
  id INTEGER PRIMARY KEY,
  room_code TEXT NOT NULL REFERENCES rooms(code),
  slot_code TEXT NOT NULL UNIQUE,
  holder_run TEXT,
  held_until TEXT
);

CREATE TABLE IF NOT EXISTS shadow_isolates (
  id INTEGER PRIMARY KEY,
  run_code TEXT NOT NULL REFERENCES kiln_runs(run_code),
  rod_no TEXT NOT NULL,
  blank_lot TEXT NOT NULL,
  reason TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_curve_run_time ON curve_points (run_code, sampled_at);
CREATE INDEX IF NOT EXISTS idx_hang_run ON rod_hangs (run_code);
CREATE INDEX IF NOT EXISTS idx_flavor_run ON flavor_draws (run_code);
"""


def db_path() -> Path:
    raw = os.environ.get("SMOKE_DB")
    if raw:
        return Path(raw)
    return ROOT / "data" / "smokehouse.sqlite"


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def one(conn: sqlite3.Connection, sql: str, params: tuple = ()):
    return conn.execute(sql, params).fetchone()


def all_rows(conn: sqlite3.Connection, sql: str, params: tuple = ()):
    return conn.execute(sql, params).fetchall()


def as_bool(value) -> bool:
    return bool(value)


def num(value, places: int = 3):
    if value is None:
        return None
    return round(float(value), places)


@contextmanager
def session():
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
