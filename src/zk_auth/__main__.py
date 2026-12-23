"""允许 ``python -m zk_auth`` 作为 CLI Prover 入口。"""

from .prover import main

if __name__ == "__main__":
    raise SystemExit(main())
