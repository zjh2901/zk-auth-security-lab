"""从 ``evidence/bench/`` 的真实 T-006 汇总 JSON 生成仓库内只读性能快照。

把每个（操作 × 模式）的 3 轮统计聚合为均值，输出只读快照，供 Web 控制台
``/api/report`` 读取。快照逐条保留样本量、轮次、时延分位数、吞吐、CPU/内存与
commit，并写明数据来源目录与生成时间——因此页面能够“标明数据来源和 commit”，
而不是硬编码假结果。

用法：
    python -m scripts.bench.make_snapshot \
        --evidence-dir /mnt/d/信息安全实践课设代码及报告/evidence/bench \
        --output src/zk_auth/web/static/data/performance_summary.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_OUTPUT = _REPO_ROOT / "src" / "zk_auth" / "web" / "static" / "data" / "performance_summary.json"
_DEFAULT_EVIDENCE = Path("/mnt/d/信息安全实践课设代码及报告/evidence/bench")

# (字段名, 来源) —— 来源为 round summary 的 stats / resource 子字典。
_AGG_FIELDS: list[tuple[str, str]] = [
    ("mean_ms", "stats"),
    ("median_ms", "stats"),
    ("p95_ms", "stats"),
    ("p99_ms", "stats"),
    ("throughput_rps", "stats"),
    ("cpu_time_s", "resource"),
    ("rss_peak_kb", "resource"),
]


def _latest_overall(evidence_dir: Path) -> dict[str, Any] | None:
    files = sorted(evidence_dir.glob("bench_summary_*.json"))
    if not files:
        return None
    try:
        return json.loads(files[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 4)


def _agg(rounds: list[dict[str, Any]], field: str, source: str) -> float | None:
    values = [r.get(source, {}).get(field) for r in rounds]
    values = [v for v in values if v is not None]
    return _mean(values)


def build_snapshot(overall: dict[str, Any], evidence_dir: str) -> dict[str, Any]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in overall.get("results", []):
        op = r.get("operation")
        mode = r.get("mode")
        if op is None or mode is None:
            continue
        groups.setdefault((op, mode), []).append(r)

    results: list[dict[str, Any]] = []
    for (op, mode) in sorted(groups):
        rounds = groups[(op, mode)]
        entry: dict[str, Any] = {
            "operation": op,
            "mode": mode,
            "n": rounds[0].get("n"),
            "rounds": len(rounds),
        }
        for field, source in _AGG_FIELDS:
            entry[field] = _agg(rounds, field, source)
        results.append(entry)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "evidence_dir": evidence_dir,
            "description": (
                "由 T-006 性能基准的 bench_summary JSON 聚合生成的只读快照，"
                "逐条保留 commit 与样本量/轮次；无快照时 Web 控制台显示“待测”。"
            ),
        },
        "environment": overall.get("environment", {}),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 T-006 性能只读快照")
    parser.add_argument("--evidence-dir", type=str, default=str(_DEFAULT_EVIDENCE))
    parser.add_argument("--output", type=str, default=str(_DEFAULT_OUTPUT))
    args = parser.parse_args(argv)

    evidence_dir = Path(args.evidence_dir)
    overall = _latest_overall(evidence_dir)
    if overall is None:
        print(f"error: no bench_summary_*.json found in {evidence_dir}", file=sys.stderr)
        return 1

    snapshot = build_snapshot(overall, str(evidence_dir))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(snapshot['results'])} results -> {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
