"""A-03 挑战可预测（伪造证明）。

脆弱服务（``LAB_VULN_PREDICTABLE=1``）使用固定种子的弱随机源产生挑战，攻击者
可在收到挑战前推断 c，任取 s 并伪造 R = g^s · y^(-c) mod p；服务端返回预测的
c 后提交 s，即可通过认证。修复服务使用 CSPRNG，攻击者的预测与真实挑战几乎
必然不同，伪造证明被拒绝。

用法：
    python -m scripts.attacks.a03_predictable [--n 100] [--seed 20261223]
"""

from __future__ import annotations

import argparse

from . import common
from zk_auth import config, lab, params, vuln


def run(n: int, seed: int, mode: str) -> common.ExperimentResult:
    vuln_predictable = mode == "vuln"
    settings = config.Settings(
        db_path=common.temp_db_path(),
        session_ttl_seconds=120,
        vuln_predictable=vuln_predictable,
    )
    result = common.ExperimentResult(
        "a03_predictable", mode, n, seed, {"LAB_VULN_PREDICTABLE": int(vuln_predictable)}
    )

    # 攻击者只知道受害者公钥 y，不知道私钥 x。
    x, y = params.generate_keypair()
    # 攻击者复刻同一可预测挑战源，与服务端按调用顺序保持同步。
    predictor = vuln.PredictableChallenge()

    with common.make_client(settings) as client:
        assert common.register_terminal(client, "VICTIM", y)

        for i in range(n):
            c_pred = predictor.next()  # 攻击者提前推断的挑战
            s = params.random_scalar_nonzero()  # 攻击者任意选择响应
            R = lab.forge_commitment(s, c_pred, y)

            start = common.auth_start(client, "VICTIM", R)
            if start["status_code"] != 200:
                result.add(
                    trial=i,
                    success=False,
                    phase="start",
                    error=start["body"].get("error"),
                    status_code=start["status_code"],
                    c_pred=params.int_to_hex(c_pred),
                    c_actual=None,
                )
                continue

            c_actual = int(start["body"]["c"], 16)
            verify = common.auth_verify(
                client, start["body"]["session_id"], "VICTIM", s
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
                c_pred=params.int_to_hex(c_pred),
                c_actual=params.int_to_hex(c_actual),
                predicted_match=(c_actual == c_pred),
            )

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="A-03 挑战可预测验证")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument(
        "--evidence-dir",
        type=str,
        default=str(common.DEFAULT_EVIDENCE_DIR / "predictable"),
    )
    args = parser.parse_args(argv)

    out = common.Path(args.evidence_dir)
    for mode in ("vuln", "fixed"):
        res = run(args.n, args.seed, mode)
        files = res.write(out)
        print(
            f"[A-03 predictable] mode={mode} n={res.n} successes={res.successes} "
            f"rate={res.success_rate:.4f}"
        )
        for name, path in files.items():
            print(f"    {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
