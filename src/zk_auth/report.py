"""Web 控制台报告聚合：读取 T-003 证据快照、暴露模式与交互报文示例。

本模块是纯只读聚合层，不持有私钥、不改变协议数学，也不修改任何已冻结的
API 字段或错误码。它把三类攻击实验的修复前后结果（来自仓库内只读快照
``web/static/data/t003_summary.json``）与当前运行模式、报文示例组合成
``GET /api/report`` 的响应。

关键约束：
- 快照缺失或为空时 ``attack_results`` 返回空列表，前端显示“待测”，
  绝不硬编码假结果；
- 快照由 ``scripts/build_snapshot.py`` 从 ``evidence/attacks/`` 的真实
  summary JSON 聚合生成，逐条保留 commit 与样本量。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_WEB_DIR = Path(__file__).resolve().parent / "web"
STATIC_DIR = _WEB_DIR / "static"
INDEX_PATH = STATIC_DIR / "index.html"
SNAPSHOT_PATH = STATIC_DIR / "data" / "t003_summary.json"
PERF_SNAPSHOT_PATH = STATIC_DIR / "data" / "performance_summary.json"

# 正常认证流程的交互报文示例与可重放字段说明（静态说明，用于现场机考讲解）。
MESSAGE_EXAMPLES: list[dict[str, Any]] = [
    {
        "step": 1,
        "title": "注册：提交终端公钥 y",
        "direction": "终端 → 服务端",
        "method": "POST",
        "path": "/api/register",
        "request": {"terminal_id": "T001", "public_key": "<y 的十六进制编码>"},
        "response": {"status": "registered", "terminal_id": "T001", "registered_at": "<unix 秒>"},
        "fields": [
            {
                "name": "public_key",
                "replayable": False,
                "note": "公钥可公开；重复提交同一 terminal_id 会触发 DUPLICATE_TERMINAL，"
                "无法借此顶替已注册终端。服务端只保存公钥，不接触私钥。",
            },
            {
                "name": "terminal_id",
                "replayable": False,
                "note": "终端唯一标识，用于会话绑定与归属校验；不属于可重放的认证凭证。",
            },
        ],
    },
    {
        "step": 2,
        "title": "发起认证：提交承诺 R",
        "direction": "终端 → 服务端",
        "method": "POST",
        "path": "/api/auth/start",
        "request": {"terminal_id": "T001", "R": "<R = g^r mod p 的十六进制编码>"},
        "response": {
            "session_id": "<64 位十六进制>",
            "c": "<服务端生成的一次性挑战 c 的十六进制>",
            "expires_in": 120,
        },
        "fields": [
            {
                "name": "R",
                "replayable": False,
                "note": "承诺 R 是一次性的：修复模式对同一 R 全局唯一（UNIQUE 约束），"
                "旧报文里的 R 再次提交会被 DUPLICATE_COMMITMENT 拒绝，"
                "这是阻断 A-01 重放与 A-02 承诺复用的关键。",
            },
            {
                "name": "terminal_id",
                "replayable": False,
                "note": "服务端校验终端存在后才签发会话；未知终端返回 UNKNOWN_TERMINAL。",
            },
        ],
    },
    {
        "step": 3,
        "title": "本地计算响应 s（不发送私钥）",
        "direction": "仅在终端本地",
        "method": "本地计算",
        "path": "s = (r + c·x) mod q",
        "request": "（不经过网络）",
        "response": "（不经过网络）",
        "fields": [
            {
                "name": "x（私钥）",
                "replayable": False,
                "note": "私钥只在终端本地参与计算，任何报文都不携带 x。",
            },
            {
                "name": "r（承诺随机数）",
                "replayable": False,
                "note": "修复模式每次会话重新生成新的 r；复用一个 r 会让同一 R 出现在"
                "两个不同挑战的会话中，从而被 A-02 从 s1、s2 恢复出 x。",
            },
        ],
    },
    {
        "step": 4,
        "title": "提交响应 s 并验证",
        "direction": "终端 → 服务端",
        "method": "POST",
        "path": "/api/auth/verify",
        "request": {"session_id": "<会话 ID>", "terminal_id": "T001", "s": "<s 的十六进制编码>"},
        "response": {"status": "success", "authenticated": True, "session_id": "...", "terminal_id": "T001"},
        "fields": [
            {
                "name": "s",
                "replayable": False,
                "note": "响应 s 绑定特定的 (R, c)：服务端用会话中保存的 R、c 重算验证式 "
                "g^s ≡ R·y^c (mod p)。换一个挑战 c 后旧 s 不再成立，重放旧 s 会返回 INVALID_PROOF。",
            },
            {
                "name": "session_id",
                "replayable": False,
                "note": "会话一次性消费：验证成功后原子标记 used，重放同一 session 返回 SESSION_USED。",
            },
            {
                "name": "terminal_id",
                "replayable": False,
                "note": "与会话保存的终端绑定校验，不符返回 TERMINAL_MISMATCH。",
            },
        ],
    },
]


def load_snapshot() -> dict[str, Any] | None:
    """读取仓库内只读快照；不存在或损坏时返回 ``None``（前端显示“待测”）。"""
    try:
        data = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def load_perf_snapshot() -> dict[str, Any] | None:
    """读取仓库内只读性能快照；不存在或损坏时返回 ``None``（前端显示“待测”）。

    快照由 ``scripts/bench/make_snapshot.py`` 从 ``evidence/bench/`` 的真实汇总
    JSON 聚合生成，逐条保留 commit、样本量与轮次，绝不硬编码假结果。
    """
    try:
        data = json.loads(PERF_SNAPSHOT_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def build_report(store: Any, settings: Any) -> dict[str, Any]:
    """聚合 ``GET /api/report`` 的响应体。

    仅包含只读信息：运行模式、脆弱开关状态、攻击结果快照、报文示例与生成时间。
    终端的实时列表与会话列表由前端直接调用既有 ``/api/terminals``、``/api/sessions``。
    """
    snapshot = load_snapshot()
    attack_results = (snapshot or {}).get("results", []) if snapshot else []
    if not isinstance(attack_results, list):
        attack_results = []

    return {
        "mode": "experiment" if settings.vulnerable else "fixed",
        "vulnerable_flags": {
            "LAB_VULN_REPLAY": bool(settings.vuln_replay),
            "LAB_VULN_PREDICTABLE": bool(settings.vuln_predictable),
            "LAB_VULN_CLIENT_REUSE": bool(settings.vuln_client_reuse),
        },
        "attack_results": attack_results,
        "snapshot_source": (snapshot or {}).get("source") if snapshot else None,
        "performance": load_perf_snapshot(),
        "message_examples": MESSAGE_EXAMPLES,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
