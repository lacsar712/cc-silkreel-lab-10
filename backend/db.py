# -*- coding: utf-8 -*-
from __future__ import annotations
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(os.environ.get("SILKREEL_DATA") or "/data")
DB_PATH = DATA / "silkreel.sqlite3"

SCHEMA = """
CREATE TABLE IF NOT EXISTS cocoon_intake(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  intake_no TEXT NOT NULL,
  yard TEXT NOT NULL,
  kg REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS cook_batch(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cook_no TEXT NOT NULL,
  intake_no TEXT NOT NULL,
  pot_c REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS brushing_desk(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  brush_no TEXT NOT NULL,
  cook_no TEXT NOT NULL,
  ends_n REAL NOT NULL,
  target_denier REAL NOT NULL DEFAULT 0,
  target_version INTEGER NOT NULL DEFAULT 1,
  last_conflict_reason TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS denier_test(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  denier_no TEXT NOT NULL,
  brush_no TEXT NOT NULL,
  denier REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS drop_end(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  drop_no TEXT NOT NULL,
  brush_no TEXT NOT NULL,
  breaks_n REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS splice_desk(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  splice_no TEXT NOT NULL,
  brush_no TEXT NOT NULL,
  joints REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS small_reel(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  reel_no TEXT NOT NULL,
  brush_no TEXT NOT NULL,
  hank_m REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS qc_tag(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tag_no TEXT NOT NULL,
  reel_no TEXT NOT NULL,
  tag_code TEXT NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS target_conflict_ledger(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  table_name TEXT NOT NULL,
  row_id INTEGER NOT NULL,
  brush_no TEXT NOT NULL,
  route TEXT NOT NULL,
  submitted_target REAL,
  submitted_version INTEGER,
  current_target REAL,
  current_version INTEGER,
  shadow_official_target REAL,
  shadow_intended_target REAL,
  shadow_intended_version INTEGER,
  reason TEXT,
  actor TEXT,
  created_at TEXT,
  resolved_version INTEGER
);
CREATE TABLE IF NOT EXISTS target_snapshot(
  brush_no TEXT PRIMARY KEY,
  row_id INTEGER NOT NULL,
  target_denier REAL NOT NULL,
  target_version INTEGER NOT NULL,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL,
  role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  table_name TEXT, row_id INTEGER, action TEXT, detail TEXT, actor TEXT, created_at TEXT
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    DATA.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def ensure_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        _migrate(conn)
        conn.commit()


def _migrate(conn: sqlite3.Connection) -> None:
    """幂等迁移：给已存在的旧库补齐目标纤度版本列（旧行默认版本 1、目标为当前值）。"""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(brushing_desk)").fetchall()}
    if "target_denier" not in cols:
        conn.execute("ALTER TABLE brushing_desk ADD COLUMN target_denier REAL NOT NULL DEFAULT 0")
    if "target_version" not in cols:
        conn.execute("ALTER TABLE brushing_desk ADD COLUMN target_version INTEGER NOT NULL DEFAULT 1")
    if "last_conflict_reason" not in cols:
        conn.execute("ALTER TABLE brushing_desk ADD COLUMN last_conflict_reason TEXT NOT NULL DEFAULT ''")
    ledger_cols = {r["name"] for r in conn.execute("PRAGMA table_info(target_conflict_ledger)").fetchall()}
    if "resolved_version" not in ledger_cols:
        conn.execute("ALTER TABLE target_conflict_ledger ADD COLUMN resolved_version INTEGER")


def audit(table: str, row_id: int, action: str, detail: str, actor: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO audit_log(table_name, row_id, action, detail, actor, created_at) VALUES (?,?,?,?,?,?)",
            (table, row_id, action, detail, actor, now_iso()),
        )
