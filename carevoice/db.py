"""SQLite persistence for appointment and repeat-prescription requests."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, Optional
import uuid


class ClinicStore:
    def __init__(self, db_path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS requests ("
            "request_id TEXT PRIMARY KEY, session_id TEXT, req_type TEXT, details TEXT, status TEXT)"
        )

    def create_request(self, session_id: str, req_type: str, details: str) -> Dict[str, Any]:
        existing = self.conn.execute(
            "SELECT request_id, status FROM requests WHERE session_id = ? AND req_type = ? AND details = ?",
            (session_id, req_type, details),
        ).fetchone()
        if existing:
            return {"request_id": existing[0], "status": existing[1], "duplicate": True}

        rid = f"REQ-{uuid.uuid4().hex[:6].upper()}"
        self.conn.execute(
            "INSERT INTO requests(request_id, session_id, req_type, details, status) VALUES (?, ?, ?, ?, ?)",
            (rid, session_id, req_type, details, "pending_reception_review"),
        )
        self.conn.commit()
        return {"request_id": rid, "status": "pending_reception_review", "duplicate": False}

    def check_status(self, request_id: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            "SELECT request_id, req_type, details, status FROM requests WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if not row:
            return None
        return {"request_id": row[0], "req_type": row[1], "details": row[2], "status": row[3]}
