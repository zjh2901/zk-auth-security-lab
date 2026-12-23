"""正常认证成功率对照。

在修复模式与三类脆弱模式下各执行 N 次真实合法认证，确认脆弱开关不会破坏
正常认证（修复模式必须 100% 成功）。

用法：
    python -m scripts.attacks.normal [--n 100] [--seed 20261223]
"""

from __future__ import annotations

import argparse

from . import common
from zk_auth import config, params


def run(n: int, seed: int, mode: str) -> common.ExperimentResult:
    mode_settings = {
        "fixed": {},
        "replay": {"vuln_replay": True},
        "predictable": {"vuln_predictable": True},
        "client_reuse": {"vuln_client_reuse": True},
    }
    settings = config.Settings(
        db_path=common.temp_db_path(),
        session_ttl_seconds=120,
        **mode_settings[mode],
    )
    result = common.ExperimentResult(
        "normal", mode, n, seed, {k: int(v) for k, v in mode_settings[mode].items()}
    )

    with common.make_client(settings) as client:
        x, y = params.generate_keypair()
        assert common.register_terminal(client, "T-NORMAL", y)

        for i in range(n):
            outcome = common.authenticate(client, "T-NORMAL", x)
            result.add(trial=i, success=outcome["success"], error=outcome.get("error"))

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="正常认证成功率对照")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument(
        "--evidence-dir", type=str, default=str(common.DEFAULT_EVIDENCE_DIR / "normal")
    )
    args = parser.parse_args(argv)

    out = common.Path(args.evidence_dir)
    for mode in ("fixed", "replay", "predictable", "client_reuse"):
        res = run(args.n, args.seed, mode)
        files = res.write(out)
        print(
            f"[normal] mode={mode} n={res.n} successes={res.successes} "
            f"rate={res.success_rate:.4f}"
        )
        for name, path in files.items():
            print(f"    {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
