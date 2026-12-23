"""A-01 重放攻击验证。

在脆弱服务（``LAB_VULN_REPLAY=1``：固定挑战、缺少一次性消费、放行重复承诺）
上完成一次合法认证并记录 R、c、s，再以相同 R 开启新会话并提交旧响应；
在修复服务上重复同样步骤，观察重放是否被拒绝。

用法：
    python -m scripts.attacks.a01_replay [--n 100] [--seed 20261223]
"""

from __future__ import annotations

import argparse

from . import common
from zk_auth import config, params


def run(n: int, seed: int, mode: str) -> common.ExperimentResult:
    vuln_replay = mode == "vuln"
    settings = config.Settings(
        db_path=common.temp_db_path(),
        session_ttl_seconds=120,
        vuln_replay=vuln_replay,
    )
    result = common.ExperimentResult(
        "a01_replay", mode, n, seed, {"LAB_VULN_REPLAY": int(vuln_replay)}
    )

    with common.make_client(settings) as client:
        x, y = params.generate_keypair()
        assert common.register_terminal(client, "VICTIM", y)

        for i in range(n):
            # 1) 合法认证：记录 R、c、s
            r = params.random_scalar_nonzero()
            R = params.commit(r)
            start = common.auth_start(client, "VICTIM", R)
            c = int(start["body"]["c"], 16)
            s = params.compute_response(r, c, x)
            legit = common.auth_verify(client, start["body"]["session_id"], "VICTIM", s)
            legit_ok = (
                legit["status_code"] == 200
                and legit["body"].get("authenticated") is True
            )

            # 2) 重放：以相同 R 开启新会话，提交旧响应 s
            replay = common.auth_start(client, "VICTIM", R)
            if replay["status_code"] != 200:
                # 修复模式：重复承诺被拒绝，重放失败
                result.add(
                    trial=i,
                    success=False,
                    phase="start",
                    error=replay["body"].get("error"),
                    status_code=replay["status_code"],
                    legit_ok=legit_ok,
                    c=params.int_to_hex(c),
                    replay_c=None,
                )
                continue

            replay_c = int(replay["body"]["c"], 16)
            verify = common.auth_verify(
                client, replay["body"]["session_id"], "VICTIM", s
            )
            authenticated = (
                verify["status_code"] == 200
                and verify["body"].get("authenticated") is True
            )
            result.add(
                trial=i,
                success=authenticated,
                phase="verify",
                error=verify["body"].get("error") if not authenticated else None,
                status_code=verify["status_code"],
                legit_ok=legit_ok,
                c=params.int_to_hex(c),
                replay_c=params.int_to_hex(replay_c),
            )

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="A-01 重放攻击验证")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--evidence-dir", type=str, default=str(common.DEFAULT_EVIDENCE_DIR / "replay"))
    args = parser.parse_args(argv)

    out = common.Path(args.evidence_dir)
    for mode in ("vuln", "fixed"):
        res = run(args.n, args.seed, mode)
        files = res.write(out)
        print(
            f"[A-01 replay] mode={mode} n={res.n} successes={res.successes} "
            f"rate={res.success_rate:.4f}"
        )
        for name, path in files.items():
            print(f"    {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
