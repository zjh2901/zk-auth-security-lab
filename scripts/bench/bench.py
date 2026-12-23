"""T-006 性能基准：测量注册、认证开始、验证与完整认证的 HTTP 时延与吞吐。

方法说明（必须真实可复现）：
- 启动真实本地 uvicorn HTTP 服务（``python -m uvicorn zk_auth.api:app``），用
  ``requests.Session``（连接复用）以**顺序单客户端**发送请求，记录每次请求/响应
  的往返时延（``time.perf_counter`` 环绕单次 HTTP 调用）。
- 每项 N=1000、重复 3 轮；每轮使用独立临时 SQLite 数据库（``tempfile.mkdtemp``），
  并设置足够大的 TTL（``ZK_AUTH_SESSION_TTL=86400``）避免测量中会话过期；先预热
  ``warmup`` 次，预热样本不计入统计。
- 客户端侧的模幂（密钥生成 ``g^x``、承诺 ``g^r``）一律在**计时窗口之外**预计算，
  计时窗口只包含 HTTP 往返与必要的客户端标量运算（``s = (r + c·x) mod q``），
  从而使测得的时延聚焦于服务端处理 + 网络往返。
- 服务进程 CPU 时间：读取 ``/proc/<pid>/stat`` 的 ``utime``/``stime`` 增量，除以
  ``SC_CLK_TCK`` 得到秒数；内存占用：读取 ``/proc/<pid>/status`` 的 ``VmRSS``，
  计时窗口内每 100 个请求采样一次并取峰值。

修复模式（``fixed``）测量四类操作：register / auth_start / auth_verify / full_auth；
实验脆弱开关（replay / predictable / client_reuse）仅对完整认证 full_auth 做性能
基线对比。所有模式都会记录实际使用的 flags，脆弱模式只用于实验、不作为默认配置。

用法：
    python -m scripts.bench.bench [--n 1000] [--rounds 3] [--seed 20261223] \
        [--warmup 20] [--output-dir /mnt/d/信息安全实践课设代码及报告/evidence/bench]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import shutil
import socket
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

import requests  # noqa: E402

from zk_auth import params  # noqa: E402

DEFAULT_BENCH_DIR = Path(
    os.environ.get(
        "ZK_AUTH_BENCH_DIR",
        "/mnt/d/信息安全实践课设代码及报告/evidence/bench",
    )
)

DEFAULT_WARMUP = 20
SESSION_TTL_SECONDS = 86400  # 足够大，避免测量过程中会话过期

# 脆弱开关只通过环境变量显式开启，仅用于本地实验；fixed 为默认修复模式。
VULN_FLAGS: dict[str, dict[str, str]] = {
    "fixed": {"LAB_VULN_REPLAY": "0", "LAB_VULN_PREDICTABLE": "0", "LAB_VULN_CLIENT_REUSE": "0"},
    "replay": {"LAB_VULN_REPLAY": "1", "LAB_VULN_PREDICTABLE": "0", "LAB_VULN_CLIENT_REUSE": "0"},
    "predictable": {"LAB_VULN_REPLAY": "0", "LAB_VULN_PREDICTABLE": "1", "LAB_VULN_CLIENT_REUSE": "0"},
    "client_reuse": {"LAB_VULN_REPLAY": "0", "LAB_VULN_PREDICTABLE": "0", "LAB_VULN_CLIENT_REUSE": "1"},
}

_OPERATIONS = ("register", "auth_start", "auth_verify", "full_auth")
_VULN_MODES = ("replay", "predictable", "client_reuse")
_SC_CLK_TCK = os.sysconf("SC_CLK_TCK")


# ---------------------------------------------------------------------------
# 环境采集
# ---------------------------------------------------------------------------


def _git_commit() -> str:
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


def _cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return "unknown"


def _mem_total_kb() -> int:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1])
    except (OSError, ValueError):
        pass
    return -1


def _uname() -> str:
    try:
        return subprocess.run(
            ["uname", "-a"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except Exception:
        return ""


def environment_info() -> dict[str, Any]:
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "uname": _uname(),
        "cpu_model": _cpu_model(),
        "cpu_count": os.cpu_count(),
        "mem_total_kb": _mem_total_kb(),
        "commit": _git_commit(),
    }


# ---------------------------------------------------------------------------
# 统计
# ---------------------------------------------------------------------------


def _percentile(sorted_values: list[float], p: float) -> float:
    """线性插值分位数（NIST 推荐法，p 为 0~100）。"""
    n = len(sorted_values)
    if n == 0:
        return 0.0
    if n == 1:
        return sorted_values[0]
    rank = (p / 100.0) * (n - 1)
    lo = int(rank)
    hi = min(lo + 1, n - 1)
    frac = rank - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def _stats(latencies_ms: list[float], wall_s: float) -> dict[str, Any]:
    ordered = sorted(latencies_ms)
    n = len(ordered)
    return {
        "mean_ms": round(sum(ordered) / n, 4) if n else 0.0,
        "median_ms": round(_percentile(ordered, 50), 4),
        "p95_ms": round(_percentile(ordered, 95), 4),
        "p99_ms": round(_percentile(ordered, 99), 4),
        "min_ms": round(ordered[0], 4) if n else 0.0,
        "max_ms": round(ordered[-1], 4) if n else 0.0,
        "total_wall_s": round(wall_s, 4),
        "throughput_rps": round(n / wall_s, 2) if wall_s > 0 else 0.0,
    }


# ---------------------------------------------------------------------------
# 服务进程管理（真实 uvicorn 子进程）
# ---------------------------------------------------------------------------


class Server:
    """启动/停止一个真实 uvicorn 子进程，并暴露 PID 用于 /proc 资源采集。"""

    def __init__(self, db_path: str, flags: dict[str, str], port: int) -> None:
        self.db_path = db_path
        self.flags = flags
        self.port = port
        self.base = f"http://127.0.0.1:{port}"
        self.proc: Any = None

    def start(self) -> None:
        env = os.environ.copy()
        env["ZK_AUTH_DB_PATH"] = self.db_path
        env["ZK_AUTH_SESSION_TTL"] = str(SESSION_TTL_SECONDS)
        for key, value in self.flags.items():
            env[key] = value
        self.proc = subprocess.Popen(
            self.cmd,
            cwd=str(_REPO_ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(100):
            try:
                requests.get(f"{self.base}/api/health", timeout=1)
                return
            except requests.RequestException:
                time.sleep(0.1)
        raise RuntimeError("uvicorn server did not become healthy")

    def stop(self) -> None:
        if self.proc is None:
            return
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()

    @property
    def pid(self) -> int:
        return self.proc.pid

    @property
    def cmd(self) -> list[str]:
        return [
            sys.executable, "-m", "uvicorn", "zk_auth.api:app",
            "--host", "127.0.0.1", "--port", str(self.port),
        ]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


# ---------------------------------------------------------------------------
# /proc 资源采集（CPU 时间、内存 RSS）
# ---------------------------------------------------------------------------


def _proc_cpu_ticks(pid: int) -> tuple[int, int]:
    try:
        text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
        close = text.rfind(")")
        fields = text[close + 2:].split()
        return int(fields[11]), int(fields[12])  # utime, stime
    except (OSError, ValueError, IndexError):
        return -1, -1


def _proc_rss_kb(pid: int) -> int:
    try:
        for line in Path(f"/proc/{pid}/status").read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except (OSError, ValueError):
        pass
    return -1


# ---------------------------------------------------------------------------
# 协议流程辅助（客户端侧；模幂预计算在计时窗口之外）
# ---------------------------------------------------------------------------


def _post_register(
    sess: requests.Session, base: str, tid: str, pk: str
) -> tuple[float, int, bool]:
    t0 = time.perf_counter()
    resp = sess.post(f"{base}/api/register", json={"terminal_id": tid, "public_key": pk})
    dt = time.perf_counter() - t0
    return dt, resp.status_code, resp.status_code == 201


def _post_start(
    sess: requests.Session, base: str, tid: str, R_hex: str
) -> tuple[float, int, bool]:
    t0 = time.perf_counter()
    resp = sess.post(f"{base}/api/auth/start", json={"terminal_id": tid, "R": R_hex})
    dt = time.perf_counter() - t0
    return dt, resp.status_code, resp.status_code == 200


def _post_verify(
    sess: requests.Session, base: str, tid: str, sid: str, s_hex: str
) -> tuple[float, int, bool]:
    t0 = time.perf_counter()
    resp = sess.post(
        f"{base}/api/auth/verify",
        json={"session_id": sid, "terminal_id": tid, "s": s_hex},
    )
    dt = time.perf_counter() - t0
    ok = resp.status_code == 200 and resp.json().get("authenticated") is True
    return dt, resp.status_code, ok


def _post_full_auth(
    sess: requests.Session, base: str, tid: str, r_int: int, R_hex: str, x: int
) -> tuple[float, int, bool]:
    """完整认证：auth_start + 客户端计算 s + auth_verify（两个 HTTP 往返）。"""
    t0 = time.perf_counter()
    start = sess.post(f"{base}/api/auth/start", json={"terminal_id": tid, "R": R_hex})
    if start.status_code != 200:
        return time.perf_counter() - t0, start.status_code, False
    start_body = start.json()
    c = int(start_body["c"], 16)
    s = params.compute_response(r_int, c, x)
    verify = sess.post(
        f"{base}/api/auth/verify",
        json={"session_id": start_body["session_id"], "terminal_id": tid, "s": params.int_to_hex(s)},
    )
    dt = time.perf_counter() - t0
    ok = verify.status_code == 200 and verify.json().get("authenticated") is True
    return dt, verify.status_code, ok


def _register_terminal(sess: requests.Session, base: str, tid: str, y: int) -> None:
    _, status, ok = _post_register(sess, base, tid, params.int_to_hex(y))
    if not ok:
        raise RuntimeError(f"terminal registration failed during setup: HTTP {status}")


def _start_and_compute(
    sess: requests.Session, base: str, tid: str, x: int
) -> tuple[str, str]:
    """未计时的会话创建：生成 r、承诺 R、auth_start，并返回 (session_id, s_hex)。"""
    r = params.random_scalar_nonzero()
    R_hex = params.int_to_hex(params.commit(r))
    resp = sess.post(f"{base}/api/auth/start", json={"terminal_id": tid, "R": R_hex})
    if resp.status_code != 200:
        raise RuntimeError(f"auth_start failed during setup: HTTP {resp.status_code}")
    body = resp.json()
    c = int(body["c"], 16)
    s = params.compute_response(r, c, x)
    return body["session_id"], params.int_to_hex(s)


# ---------------------------------------------------------------------------
# 计时循环（预热 + 计时 + 资源采集）
# ---------------------------------------------------------------------------

_ExecuteFn = Callable[[int], tuple[float, int, bool]]


def _measure(
    execute: _ExecuteFn, warmup_execute: _ExecuteFn, n: int, warmup: int, pid: int
) -> dict[str, Any]:
    for i in range(warmup):
        warmup_execute(i)

    latencies_ms: list[float] = []
    statuses: list[int] = []
    successes: list[bool] = []
    rss_samples: list[int] = []
    cpu_start = _proc_cpu_ticks(pid)
    t0 = time.perf_counter()
    for i in range(n):
        if i % 100 == 0:
            rss_samples.append(_proc_rss_kb(pid))
        dt, status, ok = execute(i)
        latencies_ms.append(dt * 1000.0)
        statuses.append(status)
        successes.append(ok)
    t1 = time.perf_counter()
    cpu_end = _proc_cpu_ticks(pid)
    rss_samples.append(_proc_rss_kb(pid))

    wall_s = t1 - t0
    cpu_s = (cpu_end[0] - cpu_start[0] + cpu_end[1] - cpu_start[1]) / _SC_CLK_TCK
    raw = [
        {
            "index": i + 1,
            "latency_ms": round(latencies_ms[i], 6),
            "status_code": statuses[i],
            "success": successes[i],
        }
        for i in range(n)
    ]
    return {
        "raw": raw,
        "latencies_ms": latencies_ms,
        "successes": successes,
        "wall_s": wall_s,
        "cpu_time_s": cpu_s,
        "rss_peak_kb": max(rss_samples) if rss_samples else -1,
        "rss_end_kb": rss_samples[-1] if rss_samples else -1,
    }


# ---------------------------------------------------------------------------
# 单轮执行（按操作类型）
# ---------------------------------------------------------------------------


def _new_keypair_input(tid: str) -> tuple[str, str]:
    _, y = params.generate_keypair()
    return tid, params.int_to_hex(y)


def _run_operation(
    op: str,
    sess: requests.Session,
    base: str,
    n: int,
    warmup: int,
    round_idx: int,
    pid: int,
) -> dict[str, Any]:
    if op == "register":
        timed = [_new_keypair_input(f"REG{i:05d}") for i in range(n)]
        warm = [_new_keypair_input(f"WRM{i:05d}") for i in range(warmup)]
        return _measure(
            lambda i: _post_register(sess, base, timed[i][0], timed[i][1]),
            lambda i: _post_register(sess, base, warm[i][0], warm[i][1]),
            n,
            warmup,
            pid,
        )

    tid = f"B{round_idx:02d}MAIN"
    x, y = params.generate_keypair()
    _register_terminal(sess, base, tid, y)

    if op == "auth_start":
        r_vals = [params.random_scalar_nonzero() for _ in range(n)]
        R_hex = [params.int_to_hex(params.commit(r)) for r in r_vals]
        warm_r = [params.random_scalar_nonzero() for _ in range(warmup)]
        warm_R = [params.int_to_hex(params.commit(r)) for r in warm_r]
        return _measure(
            lambda i: _post_start(sess, base, tid, R_hex[i]),
            lambda i: _post_start(sess, base, tid, warm_R[i]),
            n,
            warmup,
            pid,
        )

    if op == "auth_verify":
        timed = [_start_and_compute(sess, base, tid, x) for _ in range(n)]
        warm = [_start_and_compute(sess, base, tid, x) for _ in range(warmup)]
        return _measure(
            lambda i: _post_verify(sess, base, tid, timed[i][0], timed[i][1]),
            lambda i: _post_verify(sess, base, tid, warm[i][0], warm[i][1]),
            n,
            warmup,
            pid,
        )

    if op == "full_auth":
        r_vals = [params.random_scalar_nonzero() for _ in range(n)]
        R_hex = [params.int_to_hex(params.commit(r)) for r in r_vals]
        warm_r = [params.random_scalar_nonzero() for _ in range(warmup)]
        warm_R = [params.int_to_hex(params.commit(r)) for r in warm_r]
        return _measure(
            lambda i: _post_full_auth(sess, base, tid, r_vals[i], R_hex[i], x),
            lambda i: _post_full_auth(sess, base, tid, warm_r[i], warm_R[i], x),
            n,
            warmup,
            pid,
        )

    raise ValueError(f"unknown operation: {op}")


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------


def _flatten(summary: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in summary.items():
        if key in ("stats", "resource"):
            for sub_key, sub_value in value.items():
                if isinstance(sub_value, list):
                    sub_value = json.dumps(sub_value)
                flat[f"{key}_{sub_key}"] = sub_value
        elif key == "flags":
            flat["flags"] = ";".join(f"{k}={v}" for k, v in value.items())
        elif key == "environment":
            flat["environment"] = json.dumps(value, ensure_ascii=False)
        else:
            flat[key] = value
    return flat


def _write_summary_csv(path: Path, summary: dict[str, Any]) -> None:
    flat = _flatten(summary)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=sorted(flat))
        writer.writeheader()
        writer.writerow(flat)


def _write_round(
    op_dir: Path, prefix: str, raw: list[dict[str, Any]], summary: dict[str, Any]
) -> None:
    op_dir.mkdir(parents=True, exist_ok=True)
    (op_dir / f"{prefix}_raw.json").write_text(
        json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    with open(op_dir / f"{prefix}_raw.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["index", "latency_ms", "status_code", "success"])
        writer.writeheader()
        writer.writerows(raw)
    (op_dir / f"{prefix}_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_summary_csv(op_dir / f"{prefix}_summary.csv", summary)


def _run_round(
    op: str,
    mode: str,
    round_idx: int,
    n: int,
    warmup: int,
    seed: int,
    run_ts: str,
    out_dir: Path,
) -> dict[str, Any]:
    flags = VULN_FLAGS[mode]
    db_dir = tempfile.mkdtemp(prefix="zk_auth_bench_")
    db_path = os.path.join(db_dir, "bench.db")
    server = Server(db_path, flags, _free_port())
    server.start()
    sess = requests.Session()
    try:
        measured = _run_operation(op, sess, server.base, n, warmup, round_idx, server.pid)
    finally:
        sess.close()
        server.stop()
        shutil.rmtree(db_dir, ignore_errors=True)

    summary = {
        "operation": op,
        "mode": mode,
        "round": round_idx + 1,
        "n": n,
        "successes": sum(measured["successes"]),
        "seed": seed,
        "started_at": run_ts,
        "flags": {k: int(v) for k, v in flags.items()},
        "stats": _stats(measured["latencies_ms"], measured["wall_s"]),
        "resource": {
            "cpu_time_s": round(measured["cpu_time_s"], 4),
            "cpu_collection": (
                "delta of utime+stime from /proc/<pid>/stat over the timed window, "
                f"divided by SC_CLK_TCK (={_SC_CLK_TCK})"
            ),
            "rss_peak_kb": measured["rss_peak_kb"],
            "rss_end_kb": measured["rss_end_kb"],
            "mem_collection": (
                "VmRSS from /proc/<pid>/status sampled every 100 requests during the "
                "timed window; peak reported"
            ),
            "pid": server.pid,
            "uvicorn_cmd": server.cmd,
        },
        "environment": {
            **environment_info(),
            "session_ttl_seconds": SESSION_TTL_SECONDS,
            "db": "independent temporary SQLite per round (tempfile.mkdtemp), removed after round",
            "warmup": warmup,
            "client": "requests.Session (keep-alive), sequential single client",
            "timing": (
                "time.perf_counter around each HTTP request; client-side modular "
                "exponentiation (keygen/commit) precomputed outside the timed window"
            ),
        },
    }

    prefix = f"{op}_{mode}_round{round_idx + 1}_{run_ts}"
    _write_round(out_dir / op, prefix, measured["raw"], summary)
    return summary


def _write_overall(
    out_dir: Path, run_ts: str, summaries: list[dict[str, Any]]
) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    overall = {
        "generated_at": datetime.now().isoformat(),
        "source": {
            "description": (
                "T-006 性能基准：真实 uvicorn HTTP 服务、顺序单客户端、N/轮次/种子与环境记录。"
            ),
            "evidence_dir": str(out_dir),
        },
        "environment": environment_info(),
        "results": summaries,
    }
    overall_json = out_dir / f"bench_summary_{run_ts}.json"
    overall_json.write_text(json.dumps(overall, indent=2, ensure_ascii=False), encoding="utf-8")

    rows = [_flatten(s) for s in summaries]
    fieldnames = sorted({k for row in rows for k in row})
    overall_csv = out_dir / f"bench_summary_{run_ts}.csv"
    with open(overall_csv, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    return overall_json, overall_csv


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def _plan(rounds: int) -> list[tuple[int, str, str]]:
    """返回 (round_idx, operation, mode) 列表；fixed 覆盖四类操作，脆弱模式仅 full_auth。"""
    base: list[tuple[str, str]] = [(op, "fixed") for op in _OPERATIONS]
    base += [("full_auth", mode) for mode in _VULN_MODES]
    plan: list[tuple[int, str, str]] = []
    for round_idx in range(rounds):
        for op, mode in base:
            plan.append((round_idx, op, mode))
    return plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-006 性能基准")
    parser.add_argument("--n", type=int, default=1000)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--warmup", type=int, default=DEFAULT_WARMUP)
    parser.add_argument("--output-dir", type=str, default=str(DEFAULT_BENCH_DIR))
    args = parser.parse_args(argv)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    plan = _plan(args.rounds)
    summaries: list[dict[str, Any]] = []
    for idx, (round_idx, op, mode) in enumerate(plan, start=1):
        print(
            f"[{idx}/{len(plan)}] {op} mode={mode} round={round_idx + 1} n={args.n} ...",
            flush=True,
        )
        summary = _run_round(
            op, mode, round_idx, args.n, args.warmup, args.seed, run_ts, out_dir
        )
        summaries.append(summary)
        stats = summary["stats"]
        resource = summary["resource"]
        print(
            f"    mean={stats['mean_ms']}ms median={stats['median_ms']}ms "
            f"p95={stats['p95_ms']}ms p99={stats['p99_ms']}ms "
            f"rps={stats['throughput_rps']} cpu={resource['cpu_time_s']}s "
            f"rss_peak={resource['rss_peak_kb']}kB"
        )

    overall_json, overall_csv = _write_overall(out_dir, run_ts, summaries)
    print(f"overall json: {overall_json}")
    print(f"overall csv : {overall_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
