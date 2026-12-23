"""T-006 微基准：量化单次请求时延的主要成分（SQLite 事务 vs 模幂）。

用于支撑 ``evidence/bench/performance_comparison.md`` 第 4 节的瓶颈定位：在本机
WSL2 环境下，逐请求 SQLite 事务约 10ms、纯 Python 2048/256 模幂约 2.15ms。
结果打印到 stdout 并写入 ``evidence/bench/micro_bench_*.json``。

用法：
    python -m scripts.bench.micro_bench \
        --output-dir /mnt/d/信息安全实践课设代码及报告/evidence/bench
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC_DIR = _REPO_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from zk_auth import params  # noqa: E402

DEFAULT_OUTPUT_DIR = Path(
    os.environ.get(
        "ZK_AUTH_BENCH_DIR",
        "/mnt/d/信息安全实践课设代码及报告/evidence/bench",
    )
)


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(_REPO_ROOT), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def _bench(fn: Callable[[], Any], n: int) -> float:
    for _ in range(20):
        fn()
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - t0) / n * 1000.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-006 微基准")
    parser.add_argument("--n", type=int, default=500)
    parser.add_argument("--output-dir", type=str, default=str(DEFAULT_OUTPUT_DIR))
    args = parser.parse_args(argv)

    x = params.random_scalar_nonzero()
    y = params.mod_exp(params.G, x, params.P)
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    c = params.random_challenge()
    s = params.compute_response(r, c, x)

    # 独立临时 SQLite 库，WAL 模式（与 Storage._initialize 一致），预建表。
    db_dir = tempfile.mkdtemp(prefix="zk_auth_micro_")
    db_path = os.path.join(db_dir, "micro.db")
    init_conn = sqlite3.connect(db_path, timeout=5.0, isolation_level=None)
    init_conn.execute("PRAGMA journal_mode = WAL")
    init_conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    init_conn.close()

    def txn_request() -> None:
        """逐请求：新建连接 + BEGIN IMMEDIATE + INSERT + COMMIT + 关闭（接近 Storage）。"""
        conn = sqlite3.connect(db_path, timeout=5.0, isolation_level=None)
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT INTO t (v) VALUES (?)", ("x" * 512,))
        conn.execute("COMMIT")
        conn.close()

    persist = sqlite3.connect(db_path, timeout=5.0, isolation_level=None)

    def txn_only() -> None:
        """复用连接，仅事务本身（BEGIN IMMEDIATE + INSERT + COMMIT）。"""
        persist.execute("BEGIN IMMEDIATE")
        persist.execute("INSERT INTO t (v) VALUES (?)", ("x" * 512,))
        persist.execute("COMMIT")

    try:
        measurements = {
            "mod_exp_ms": round(_bench(lambda: params.mod_exp(params.G, x, params.P), args.n), 4),
            "is_valid_group_element_ms": round(
                _bench(lambda: params.is_valid_group_element(y), args.n), 4
            ),
            "verify_ms": round(_bench(lambda: params.verify(R, c, s, y), args.n), 4),
            "generate_keypair_ms": round(_bench(lambda: params.generate_keypair(), args.n), 4),
            "sqlite_request_ms": round(_bench(txn_request, args.n), 4),
            "sqlite_txn_only_ms": round(_bench(txn_only, args.n), 4),
        }
    finally:
        persist.close()
        shutil.rmtree(db_dir, ignore_errors=True)

    results: dict[str, Any] = {
        "generated_at": datetime.now().isoformat(),
        "n": args.n,
        "commit": _git_commit(),
        "environment": {"python": sys.version.split()[0], "platform": sys.platform},
        "measurements": measurements,
    }

    for name, value in measurements.items():
        print(f"{name}: {value} ms")

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"micro_bench_{ts}.json"
    out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
