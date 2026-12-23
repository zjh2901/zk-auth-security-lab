"""运行全部攻击实验与正常认证对照，并把原始/汇总数据写入证据目录。

用法：
    python -m scripts.attacks.run_all [--n 100] [--seed 20261223]
"""

from __future__ import annotations

import argparse

from . import a01_replay, a02_parallel, a03_predictable, normal


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="运行全部三类攻击实验与正常认证对照")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261223)
    args = parser.parse_args(argv)

    a01_replay.main(["--n", str(args.n), "--seed", str(args.seed)])
    a02_parallel.main(["--n", str(args.n), "--seed", str(args.seed)])
    a03_predictable.main(["--n", str(args.n), "--seed", str(args.seed)])
    normal.main(["--n", str(args.n), "--seed", str(args.seed)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
