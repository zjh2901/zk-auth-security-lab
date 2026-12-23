"""A-02 并发会话承诺复用（私钥恢复 + 冒充）。

脆弱 Prover 在两个会话中复用同一个随机数 r（因此承诺 R 相同），恶意验证者
分别得到挑战 c1、c2 与响应 s1、s2，恢复 x = (s1-s2)/(c1-c2) mod q，再用恢复
出的 x 冒充终端通过正常服务认证。

- 脆弱模式（``LAB_VULN_CLIENT_REUSE=1``）：服务端放行重复承诺 R，攻击可恢复 x；
- 修复模式：服务端拒绝重复承诺 R，恶意验证者只能拿到一个挑战，无法恢复 x。

用法：
    python -m scripts.attacks.a02_parallel [--n 100] [--seed 20261223]
"""

from __future__ import annotations

import argparse

from . import common
from zk_auth import config, lab, params


def _impersonate(client, terminal_id: str, x: int) -> dict:
    return common.authenticate(client, terminal_id, x)


def run(n: int, seed: int, mode: str) -> common.ExperimentResult:
    vuln_client_reuse = mode == "vuln"
    settings = config.Settings(
        db_path=common.temp_db_path(),
        session_ttl_seconds=120,
        vuln_client_reuse=vuln_client_reuse,
    )
    result = common.ExperimentResult(
        "a02_parallel", mode, n, seed, {"LAB_VULN_CLIENT_REUSE": int(vuln_client_reuse)}
    )

    # 每轮用独立受害者密钥对，保证样本独立。
    x, y = params.generate_keypair()

    with common.make_client(settings) as vuln_client, common.make_client(
        config.Settings(db_path=common.temp_db_path(), session_ttl_seconds=120)
    ) as normal_client:
        assert common.register_terminal(vuln_client, "VICTIM", y)
        assert common.register_terminal(normal_client, "VICTIM", y)

        for i in range(n):
            r = params.random_scalar_nonzero()  # 脆弱 Prover：两个会话复用 r
            R = params.commit(r)

            start1 = common.auth_start(vuln_client, "VICTIM", R)
            start2 = common.auth_start(vuln_client, "VICTIM", R)

            if start1["status_code"] != 200 or start2["status_code"] != 200:
                # 修复模式：第二个会话因重复承诺被拒绝，攻击被阻断
                result.add(
                    trial=i,
                    success=False,
                    recovered=False,
                    impersonated=False,
                    blocked=True,
                    error=start2["body"].get("error")
                    if start2["status_code"] != 200
                    else start1["body"].get("error"),
                    status_code=start2["status_code"],
                )
                continue

            c1 = int(start1["body"]["c"], 16)
            c2 = int(start2["body"]["c"], 16)
            if c1 == c2:
                # 概率约 2^-256，正常不会发生；跳过不计数
                result.add(
                    trial=i,
                    success=False,
                    recovered=False,
                    impersonated=False,
                    blocked=False,
                    error="c1 == c2",
                    status_code=None,
                )
                continue

            s1 = params.compute_response(r, c1, x)
            s2 = params.compute_response(r, c2, x)
            x_rec = lab.recover_private_key(s1, s2, c1, c2)
            recovered = x_rec == x

            imp = _impersonate(normal_client, "VICTIM", x_rec)
            impersonated = imp["success"]

            result.add(
                trial=i,
                success=recovered and impersonated,
                recovered=recovered,
                impersonated=impersonated,
                blocked=False,
                error=imp["error"] if not impersonated else None,
                status_code=imp["status_code"],
                recovered_x_matches=recovered,
            )

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="A-02 并发承诺复用验证")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument(
        "--evidence-dir", type=str, default=str(common.DEFAULT_EVIDENCE_DIR / "parallel")
    )
    args = parser.parse_args(argv)

    out = common.Path(args.evidence_dir)
    for mode in ("vuln", "fixed"):
        res = run(args.n, args.seed, mode)
        files = res.write(out)
        recovered = sum(1 for t in res.trials if t.get("recovered"))
        impersonated = sum(1 for t in res.trials if t.get("impersonated"))
        print(
            f"[A-02 parallel] mode={mode} n={res.n} recovered={recovered} "
            f"impersonated={impersonated} attack_success={res.successes} "
            f"rate={res.success_rate:.4f}"
        )
        for name, path in files.items():
            print(f"    {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
