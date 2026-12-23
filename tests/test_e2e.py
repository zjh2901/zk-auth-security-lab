"""真实启动 uvicorn 服务，通过 CLI Prover 客户端完成注册/认证闭环的端到端测试。"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import requests

from zk_auth import params, prover

REPO_ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def live_server(tmp_path):
    port = _free_port()
    env = os.environ.copy()
    env["ZK_AUTH_DB_PATH"] = str(tmp_path / "e2e.db")
    env["ZK_AUTH_SESSION_TTL"] = "120"

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "zk_auth.api:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                requests.get(f"{base}/api/health", timeout=1)
                break
            except requests.RequestException:
                time.sleep(0.1)
        else:
            raise RuntimeError("uvicorn server did not become healthy")
        yield base
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_prover_client_full_flow(live_server, tmp_path):
    key_dir = str(tmp_path / "keys")
    x, y = params.generate_keypair()
    prover.save_key(key_dir, "E2E-001", x, y)

    loaded = prover.load_key(key_dir, "E2E-001")
    assert params.hex_to_int(loaded["private_key"]) == x
    assert loaded["public_key"] == params.int_to_hex(y)

    reg = prover.register(live_server, "E2E-001", loaded["public_key"])
    assert reg["status"] == "registered"

    # 重复注册应抛 ClientError（服务端 DUPLICATE_TERMINAL）
    with pytest.raises(prover.ClientError):
        prover.register(live_server, "E2E-001", loaded["public_key"])

    # 连续两次认证（每次生成新的 r）都应成功
    for _ in range(2):
        result = prover.run_auth(live_server, "E2E-001", x)
        assert result["status"] == "success"
        assert result["authenticated"] is True


def test_prover_cli_main_flow(live_server, tmp_path):
    key_dir = str(tmp_path / "cli-keys")

    assert prover.main(["keygen", "--terminal-id", "CLI-001", "--key-dir", key_dir]) == 0
    data = prover.load_key(key_dir, "CLI-001")
    assert data["terminal_id"] == "CLI-001"
    assert params.hex_to_int(data["private_key"]) in range(1, params.Q)

    assert prover.main(["register", "--terminal-id", "CLI-001", "--key-dir", key_dir, "--url", live_server]) == 0
    assert prover.main(["auth", "--terminal-id", "CLI-001", "--key-dir", key_dir, "--url", live_server]) == 0
    assert prover.main(["auth", "--terminal-id", "CLI-001", "--key-dir", key_dir, "--url", live_server]) == 0
