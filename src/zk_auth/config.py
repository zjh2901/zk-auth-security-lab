"""运行时配置（环境变量覆盖，默认修复模式）。"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str
    session_ttl_seconds: int

    @property
    def session_ttl(self) -> int:
        return self.session_ttl_seconds


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be an integer, got {raw!r}")
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


def get_settings() -> Settings:
    """从环境变量读取配置。

    - ``ZK_AUTH_DB_PATH``：SQLite 文件路径（默认 ``data/zk_auth.db``）；
    - ``ZK_AUTH_SESSION_TTL``：会话 TTL 秒数（默认 120，与设计冻结一致）。
    """
    db_path = os.environ.get("ZK_AUTH_DB_PATH", "data/zk_auth.db")
    ttl = _env_int("ZK_AUTH_SESSION_TTL", 120)
    return Settings(db_path=db_path, session_ttl_seconds=ttl)
