from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .contracts import DeliveryError, encode


class WorkerBusy(DeliveryError):
    pass


class Store:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = self.root / "delivery.sqlite3"
        with closing(self.connect()) as db:
            db.executescript("""
                PRAGMA journal_mode = WAL;
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY, body TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    seq INTEGER PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    at TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    detail TEXT NOT NULL
                );
            """)

    def connect(self):
        return sqlite3.connect(self.db, timeout=10)

    def get(self, run_id: str) -> dict:
        with closing(self.connect()) as db:
            return self.read(db, run_id)

    @staticmethod
    def read(db, run_id: str) -> dict:
        row = db.execute("SELECT body FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise DeliveryError("Unknown iteration")
        return json.loads(row[0])

    def view(self, run_id: str) -> tuple[dict, list[dict]]:
        with closing(self.connect()) as db:
            db.execute("BEGIN")
            state = self.read(db, run_id)
            db.row_factory = sqlite3.Row
            rows = db.execute(
                "SELECT seq, at, kind, detail FROM events WHERE run_id = ? ORDER BY seq",
                (run_id,),
            )
            return state, [dict(row) for row in rows]

    def create(self, state: dict) -> None:
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO runs VALUES (?, ?)", (state["id"], encode(state)))
            self.event(db, state["id"], "iteration.created", "The plan and configuration are frozen")

    def record(self, run_id: str, kind: str, detail: str, change) -> dict:
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            state = self.read(db, run_id)
            change(state)
            db.execute("UPDATE runs SET body = ? WHERE id = ?", (encode(state), run_id))
            self.event(db, run_id, kind, detail)
            return state

    @staticmethod
    def event(db, run_id: str, kind: str, detail: str) -> None:
        db.execute(
            "INSERT INTO events (run_id, at, kind, detail) VALUES (?, ?, ?, ?)",
            (run_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), kind, detail),
        )

    @contextmanager
    def worker(self, run_id: str):
        # The OS releases this lock when the process dies. SQLite owns durable state.
        self.get(run_id)
        lock = self.root / f"{run_id}.lock"
        with lock.open("a+b") as handle:
            if handle.seek(0, os.SEEK_END) == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            if os.name == "nt":
                from msvcrt import LK_NBLCK, LK_UNLCK, locking

                def acquire():
                    locking(handle.fileno(), LK_NBLCK, 1)

                def release():
                    handle.seek(0)
                    locking(handle.fileno(), LK_UNLCK, 1)
            else:
                from fcntl import LOCK_EX, LOCK_NB, LOCK_UN, flock

                def acquire():
                    flock(handle.fileno(), LOCK_EX | LOCK_NB)

                def release():
                    flock(handle.fileno(), LOCK_UN)

            try:
                acquire()
            except OSError as exc:
                raise WorkerBusy("This iteration already has an active worker") from exc
            try:
                yield
            finally:
                release()
