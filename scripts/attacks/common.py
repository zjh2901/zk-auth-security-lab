"""攻击实验公共脚手架。

职责：
- 让 ``scripts/attacks/*.py`` 可被直接运行（把仓库 ``src`` 加入 ``sys.path``）；
- 解析证据目录（默认 WSL 下的 ``evidence/attacks/``）；
- 采集环境信息（Python、平台、uname、Git commit）；
- 记录每次实验的配置、样本量、成功数、种子/环境/commit，并写出原始 CSV/JSON
  与汇总 CSV/JSON。

所有实验都通过真实协议流程（FastAPI TestClient + SQLite + 协议数学）调用，
不硬编码成功结果。
"""

from __future__ import annotations

import csv
import datetime as _dt
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC_DIR = _REPO_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from zk_auth import config, params  # noqa: E402
from zk_auth.api import create_app  # noqa: E402

DEFAULT_EVIDENCE_DIR = Path(
    os.environ.get(
        "ZK_AUTH_EVIDENCE_DIR",
        "/mnt/d/信息安全实践课设代码及报告/evidence/attacks",
    )
)


def repo_root() -> Path:
    return _REPO_ROOT


def git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(_REPO_ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def environment_info() -> dict[str, Any]:
    uname = ""
    try:
        uname = subprocess.run(
            ["uname", "-a"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except Exception:
        pass
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "uname": uname,
        "commit": git_commit(),
    }


def timestamp() -> str:
    return _dt.datetime.now().strftime("%Y%m%d_%H%M%S")


class ExperimentResult:
    """一次实验（一个攻击类型 x 一个模式）的逐样本记录与汇总。"""

    def __init__(
        self, attack: str, mode: str, n: int, seed: int, flags: dict[str, bool]
    ) -> None:
        self.attack = attack
        self.mode = mode
        self.n = n
        self.seed = seed
        self.flags = flags
        self.trials: list[dict[str, Any]] = []
        self.started_at = timestamp()

    def add(self, **fields: Any) -> None:
        self.trials.append(fields)

    @property
    def successes(self) -> int:
        return sum(1 for t in self.trials if t.get("success"))

    @property
    def success_rate(self) -> float:
        return self.successes / self.n if self.n else 0.0

    def summary(self) -> dict[str, Any]:
        return {
            "attack": self.attack,
            "mode": self.mode,
            "n": self.n,
            "successes": self.successes,
            "success_rate": round(self.success_rate, 6),
            "seed": self.seed,
            "flags": self.flags,
            "started_at": self.started_at,
            "environment": environment_info(),
        }

    def write(self, out_dir: Path) -> dict[str, Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        prefix = f"{self.attack}_{self.mode}_{self.started_at}"

        raw_json = out_dir / f"{prefix}_raw.json"
        with open(raw_json, "w", encoding="utf-8") as fh:
            json.dump(self.trials, fh, indent=2, ensure_ascii=False)

        raw_csv = out_dir / f"{prefix}_raw.csv"
        if self.trials:
            fieldnames = sorted({k for t in self.trials for k in t})
            with open(raw_csv, "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=fieldnames)
                writer.writeheader()
                for t in self.trials:
                    writer.writerow({k: t.get(k, "") for k in fieldnames})

        summary = self.summary()
        summary_json = out_dir / f"{prefix}_summary.json"
        with open(summary_json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, ensure_ascii=False)

        summary_csv = out_dir / f"{prefix}_summary.csv"
        flat = dict(summary)
        flat["flags"] = ";".join(f"{k}={int(v)}" for k, v in self.flags.items())
        flat["environment"] = json.dumps(flat["environment"], ensure_ascii=False)
        with open(summary_csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=sorted(flat))
            writer.writeheader()
            writer.writerow(flat)

        return {
            "raw_csv": raw_csv,
            "raw_json": raw_json,
            "summary_csv": summary_csv,
            "summary_json": summary_json,
        }


# ---------------------------------------------------------------------------
# 协议流程辅助（真实调用 create_app + TestClient，走完整状态机）
# ---------------------------------------------------------------------------


def temp_db_path() -> str:
    """返回一个独立临时 SQLite 文件路径（每模式一个，避免状态串扰）。"""
    return os.path.join(tempfile.mkdtemp(prefix="zk_auth_lab_"), "db.sqlite3")


def make_client(settings: config.Settings) -> TestClient:
    return TestClient(create_app(settings))


def register_terminal(client: TestClient, terminal_id: str, y: int) -> bool:
    resp = client.post(
        "/api/register",
        json={"terminal_id": terminal_id, "public_key": params.int_to_hex(y)},
    )
    return resp.status_code == 201


def auth_start(client: TestClient, terminal_id: str, R: int) -> dict:
    resp = client.post(
        "/api/auth/start",
        json={"terminal_id": terminal_id, "R": params.int_to_hex(R)},
    )
    body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
    return {"status_code": resp.status_code, "body": body}


def auth_verify(client: TestClient, session_id: str, terminal_id: str, s: int) -> dict:
    resp = client.post(
        "/api/auth/verify",
        json={
            "session_id": session_id,
            "terminal_id": terminal_id,
            "s": params.int_to_hex(s),
        },
    )
    body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
    return {"status_code": resp.status_code, "body": body}


def authenticate(client: TestClient, terminal_id: str, x: int) -> dict:
    """使用私钥 x 完成一次完整认证，返回结果详情。"""
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    start = auth_start(client, terminal_id, R)
    if start["status_code"] != 200:
        return {
            "success": False,
            "phase": "start",
            "status_code": start["status_code"],
            "error": start["body"].get("error"),
        }
    c = int(start["body"]["c"], 16)
    s = params.compute_response(r, c, x)
    verify = auth_verify(client, start["body"]["session_id"], terminal_id, s)
    authenticated = (
        verify["status_code"] == 200 and verify["body"].get("authenticated") is True
    )
    return {
        "success": authenticated,
        "phase": "verify",
        "status_code": verify["status_code"],
        "error": verify["body"].get("error") if not authenticated else None,
    }
