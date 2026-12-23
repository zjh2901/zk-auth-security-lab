"""从 ``evidence/attacks/`` 的真实 T-003 summary JSON 生成仓库内只读快照。

把每个（攻击类型 × 模式）最新的 summary JSON 聚合为一个只读快照，供 Web 控制台
``/api/report`` 读取。快照逐条保留样本量、成功数、成功率、随机种子与 commit，
并写明数据来源目录与生成时间——因此页面能够“标明数据来源和 commit”，
而不是硬编码假结果。

用法：
    python -m scripts.build_snapshot \
        --evidence-dir /mnt/d/信息安全实践课设代码及报告/evidence/attacks \
        --output src/zk_auth/web/static/data/t003_summary.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_OUTPUT = _REPO_ROOT / "src" / "zk_auth" / "web" / "static" / "data" / "t003_summary.json"
_DEFAULT_EVIDENCE = Path(
    "/mnt/d/信息安全实践课设代码及报告/evidence/attacks"
)

# 攻击类型 -> 卡片标题（用于前端展示；不影响协议字段）。
ATTACK_LABELS = {
    "a01_replay": "A-01 重放（旧认证报文再次提交）",
    "a02_parallel": "A-02 并发会话承诺复用",
    "a03_predictable": "A-03 挑战可预测",
    "normal": "正常认证对照",
}


def collect(evidence_dir: Path) -> list[dict[str, Any]]:
    """扫描所有 ``*_summary.json``，每个 (attack, mode) 只保留最新一次。"""
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for path in sorted(evidence_dir.rglob("*_summary.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        attack = data.get("attack")
        mode = data.get("mode")
        if not attack or not mode:
            continue
        key = (attack, mode)
        started = data.get("started_at", "")
        current = latest.get(key)
        if current is None or started >= current.get("started_at", ""):
            latest[key] = data
    return [latest[key] for key in sorted(latest)]


def build_snapshot(evidence_dir: Path) -> dict[str, Any]:
    results = collect(evidence_dir)
    normalized = []
    for r in results:
        env = r.get("environment") or {}
        normalized.append(
            {
                "attack": r.get("attack"),
                "label": ATTACK_LABELS.get(r.get("attack", ""), r.get("attack")),
                "mode": r.get("mode"),
                "n": r.get("n"),
                "successes": r.get("successes"),
                "success_rate": r.get("success_rate"),
                "seed": r.get("seed"),
                "flags": r.get("flags") or {},
                "started_at": r.get("started_at"),
                "commit": env.get("commit"),
                "python": env.get("python"),
                "platform": env.get("platform"),
            }
        )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "evidence_dir": str(evidence_dir),
            "description": (
                "由 T-003 攻击实验的 summary JSON 聚合生成的只读快照，"
                "逐条保留 commit 与样本量；无快照时 Web 控制台显示“待测”。"
            ),
        },
        "results": normalized,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 T-003 证据只读快照")
    parser.add_argument("--evidence-dir", type=str, default=str(_DEFAULT_EVIDENCE))
    parser.add_argument("--output", type=str, default=str(_DEFAULT_OUTPUT))
    args = parser.parse_args(argv)

    evidence_dir = Path(args.evidence_dir)
    if not evidence_dir.is_dir():
        print(f"error: evidence dir not found: {evidence_dir}", file=sys.stderr)
        return 1

    snapshot = build_snapshot(evidence_dir)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(snapshot['results'])} results -> {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
