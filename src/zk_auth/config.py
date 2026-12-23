"""运行时配置（环境变量覆盖，默认修复模式）。

实验脆弱模式只用于本地攻击验证，通过环境变量显式开启；默认值一律为关闭
（修复模式）。任何脆弱开关都只是本模块里的显式配置，绝不通过公开 API 打开。
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str
    session_ttl_seconds: int
    vuln_replay: bool = False
    vuln_predictable: bool = False
    vuln_client_reuse: bool = False

    @property
    def session_ttl(self) -> int:
        return self.session_ttl_seconds

    @property
    def vulnerable(self) -> bool:
        """是否处于实验脆弱模式（任一脆弱开关开启）。"""
        return self.vuln_replay or self.vuln_predictable or self.vuln_client_reuse

    @property
    def allow_duplicate_commitment(self) -> bool:
        """服务端是否放行重复承诺 R。

        A-01（重放）与 A-02（并发会话承诺复用）都依赖服务端不再拒绝重复 R。
        """
        return self.vuln_replay or self.vuln_client_reuse

    @property
    def allow_session_reuse(self) -> bool:
        """服务端是否缺少一次性会话消费检查（A-01 重放脆弱模式）。"""
        return self.vuln_replay


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from None
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


def _env_bool(name: str) -> bool:
    """读取布尔型环境变量；未设置或为空视为关闭。"""
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return False
    return raw.strip().lower() in ("1", "true", "yes", "on")


def get_settings() -> Settings:
    """从环境变量读取配置。

    - ``ZK_AUTH_DB_PATH``：SQLite 文件路径（默认 ``data/zk_auth.db``）；
    - ``ZK_AUTH_SESSION_TTL``：会话 TTL 秒数（默认 120）；
    - ``LAB_VULN_REPLAY``：A-01 重放脆弱模式（默认 0，关闭）；
    - ``LAB_VULN_PREDICTABLE``：A-03 挑战可预测脆弱模式（默认 0，关闭）；
    - ``LAB_VULN_CLIENT_REUSE``：A-02 并发承诺复用脆弱模式（默认 0，关闭）。
    """
    db_path = os.environ.get("ZK_AUTH_DB_PATH", "data/zk_auth.db")
    ttl = _env_int("ZK_AUTH_SESSION_TTL", 120)
    return Settings(
        db_path=db_path,
        session_ttl_seconds=ttl,
        vuln_replay=_env_bool("LAB_VULN_REPLAY"),
        vuln_predictable=_env_bool("LAB_VULN_PREDICTABLE"),
        vuln_client_reuse=_env_bool("LAB_VULN_CLIENT_REUSE"),
    )
