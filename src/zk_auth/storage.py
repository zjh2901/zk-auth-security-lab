"""SQLite 会话/终端状态存储。

表结构：
- terminals：终端公钥（服务端只保存公钥，不接触私钥）；
- sessions：认证会话，含承诺 R、挑战 c、状态与过期时间。

关键不变量：
- ``sessions.commitment`` 加 UNIQUE 约束，保证同一承诺 R 全局唯一（拒绝重放/复用）；
- ``consume_session`` 在单个 ``BEGIN IMMEDIATE`` 事务内完成「检查未使用 →
  验证 → 标记已使用」，并用 ``UPDATE ... WHERE status='pending'`` 的
  rowcount 兜底，保证并发下同一会话只可能成功消费一次。
"""

from __future__ import annotations

import os
import sqlite3
import time
from collections.abc import Callable
from typing import Any

from . import params
from .errors import AppError

_SCHEMA = """
CREATE TABLE IF NOT EXISTS terminals (
    terminal_id TEXT PRIMARY KEY,
    public_key  TEXT NOT NULL,
    created_at  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id  TEXT PRIMARY KEY,
    terminal_id TEXT NOT NULL,
    {commitment_col},
    challenge   TEXT NOT NULL,
    response    TEXT,
    status      TEXT NOT NULL CHECK (status IN ('pending', 'used')),
    created_at  REAL NOT NULL,
    expires_at  REAL NOT NULL,
    used_at     REAL,
    FOREIGN KEY (terminal_id) REFERENCES terminals(terminal_id)
);

CREATE INDEX IF NOT EXISTS idx_sessions_terminal ON sessions(terminal_id);
"""

# verify_fn(R: int, c: int, y: int, s: int) -> bool
VerifyFn = Callable[[int, int, int, int], bool]


class Storage:
    """基于 SQLite 的持久化存储。每个操作使用独立连接以适配多线程服务。

    ``allow_duplicate_commitment`` 与 ``allow_session_reuse`` 仅用于脆弱实验
    模式（A-01/A-02），默认关闭；它们分别去掉承诺唯一约束与一次性消费检查。
    """

    def __init__(
        self,
        db_path: str,
        *,
        allow_duplicate_commitment: bool = False,
        allow_session_reuse: bool = False,
    ) -> None:
        self.db_path = db_path
        self.allow_duplicate_commitment = allow_duplicate_commitment
        self.allow_session_reuse = allow_session_reuse
        if db_path != ":memory:":
            directory = os.path.dirname(os.path.abspath(db_path))
            os.makedirs(directory, exist_ok=True)
        self._initialize()

    # -- 连接管理 ---------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _initialize(self) -> None:
        commitment_col = (
            "commitment  TEXT NOT NULL"
            if self.allow_duplicate_commitment
            else "commitment  TEXT NOT NULL UNIQUE"
        )
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(_SCHEMA.format(commitment_col=commitment_col))
        finally:
            conn.close()

    # -- 终端 -------------------------------------------------------------

    def register_terminal(self, terminal_id: str, public_key_hex: str) -> dict[str, Any]:
        if not terminal_id or not isinstance(terminal_id, str):
            raise AppError("INVALID_REQUEST", "terminal_id must be a non-empty string")
        now = time.time()
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT terminal_id FROM terminals WHERE terminal_id = ?", (terminal_id,)
            ).fetchone()
            if row is not None:
                raise AppError("DUPLICATE_TERMINAL", f"terminal already registered: {terminal_id}")
            conn.execute(
                "INSERT INTO terminals (terminal_id, public_key, created_at) VALUES (?, ?, ?)",
                (terminal_id, public_key_hex, now),
            )
            conn.execute("COMMIT")
        except AppError:
            conn.execute("ROLLBACK")
            raise
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()
        return {
            "terminal_id": terminal_id,
            "public_key": public_key_hex,
            "created_at": now,
        }

    def get_terminal(self, terminal_id: str) -> dict[str, Any] | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT terminal_id, public_key, created_at FROM terminals WHERE terminal_id = ?",
                (terminal_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return dict(row)

    def list_terminals(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT terminal_id, public_key, created_at FROM terminals ORDER BY created_at"
            ).fetchall()
        finally:
            conn.close()
        return [dict(r) for r in rows]

    # -- 会话 -------------------------------------------------------------

    def start_session(
        self, terminal_id: str, commitment_hex: str, challenge_hex: str, ttl_seconds: int
    ) -> dict[str, Any]:
        """开启认证会话：校验终端存在、承诺 R 未被使用，写入会话并返回记录。

        重复承诺由 ``sessions.commitment`` 的 UNIQUE 约束兜底，跨 pending/used
        全部状态拒绝。
        """
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            terminal = conn.execute(
                "SELECT terminal_id FROM terminals WHERE terminal_id = ?", (terminal_id,)
            ).fetchone()
            if terminal is None:
                raise AppError("UNKNOWN_TERMINAL", f"unknown terminal: {terminal_id}")

            if not self.allow_duplicate_commitment:
                existing = conn.execute(
                    "SELECT session_id FROM sessions WHERE commitment = ?", (commitment_hex,)
                ).fetchone()
                if existing is not None:
                    raise AppError("DUPLICATE_COMMITMENT", "commitment R has already been used")

            session_id = self._new_session_id()
            now = time.time()
            conn.execute(
                "INSERT INTO sessions (session_id, terminal_id, commitment, challenge, "
                "response, status, created_at, expires_at, used_at) "
                "VALUES (?, ?, ?, ?, NULL, 'pending', ?, ?, NULL)",
                (session_id, terminal_id, commitment_hex, challenge_hex, now, now + ttl_seconds),
            )
            conn.execute("COMMIT")
        except AppError:
            conn.execute("ROLLBACK")
            raise
        except sqlite3.IntegrityError as exc:
            conn.execute("ROLLBACK")
            # 并发窗口下唯一约束兜底：同一承诺被再次提交
            raise AppError("DUPLICATE_COMMITMENT", "commitment R has already been used") from exc
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()
        return {
            "session_id": session_id,
            "terminal_id": terminal_id,
            "commitment": commitment_hex,
            "challenge": challenge_hex,
            "response": None,
            "status": "pending",
            "created_at": now,
            "expires_at": now + ttl_seconds,
            "used_at": None,
        }

    def consume_session(
        self, session_id: str, terminal_id: str, response_hex: str, verify_fn: VerifyFn
    ) -> dict[str, Any]:
        """原子地「检查 → 验证 → 标记已使用」一个会话。

        - 会话不存在 → UNKNOWN_SESSION
        - 终端不匹配   → TERMINAL_MISMATCH
        - 已使用       → SESSION_USED
        - 已过期       → SESSION_EXPIRED
        - 验证失败     → INVALID_PROOF

        成功时把状态置为 used 并写入 response 与 used_at，返回会话记录。
        """
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT s.session_id, s.terminal_id, s.commitment, s.challenge, "
                "       s.status, s.created_at, s.expires_at, s.used_at, "
                "       t.public_key "
                "FROM sessions s JOIN terminals t ON s.terminal_id = t.terminal_id "
                "WHERE s.session_id = ?",
                (session_id,),
            ).fetchone()

            if row is None:
                raise AppError("UNKNOWN_SESSION", "unknown session id")
            if row["terminal_id"] != terminal_id:
                raise AppError("TERMINAL_MISMATCH", "terminal does not own this session")
            if not self.allow_session_reuse and row["status"] == "used":
                raise AppError("SESSION_USED", "session has already been used")
            if time.time() > row["expires_at"]:
                raise AppError("SESSION_EXPIRED", "session has expired")

            R = params.hex_to_int(row["commitment"])
            c = params.hex_to_int(row["challenge"])
            y = params.hex_to_int(row["public_key"])
            s = params.hex_to_int(response_hex)
            if not verify_fn(R, c, y, s):
                raise AppError("INVALID_PROOF", "invalid proof")

            used_at = time.time()
            if self.allow_session_reuse:
                # 脆弱模式：缺少一次性消费，允许同一会话被重复消费。
                conn.execute(
                    "UPDATE sessions SET status = 'used', response = ?, used_at = ? "
                    "WHERE session_id = ?",
                    (response_hex, used_at, session_id),
                )
            else:
                cur = conn.execute(
                    "UPDATE sessions SET status = 'used', response = ?, used_at = ? "
                    "WHERE session_id = ? AND status = 'pending'",
                    (response_hex, used_at, session_id),
                )
                if cur.rowcount != 1:
                    raise AppError("SESSION_USED", "session has already been used")
            conn.execute("COMMIT")
        except AppError:
            conn.execute("ROLLBACK")
            raise
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

        record = dict(row)
        record["response"] = response_hex
        record["status"] = "used"
        record["used_at"] = used_at
        record.pop("public_key", None)
        return record

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT session_id, terminal_id, commitment, challenge, response, "
                "status, created_at, expires_at, used_at FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        finally:
            conn.close()
        return dict(row) if row is not None else None

    def list_sessions(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT session_id, terminal_id, commitment, challenge, response, "
                "status, created_at, expires_at, used_at FROM sessions ORDER BY created_at"
            ).fetchall()
        finally:
            conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def _new_session_id() -> str:
        from .params import random_session_id

        return random_session_id()
