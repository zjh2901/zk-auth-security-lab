"""Docker 部署产物的静态校验 + 可选的镜像冒烟测试。

静态校验始终运行；镜像冒烟测试需要本机 Docker daemon 可用，否则自动跳过。
干净环境的完整部署演练（含耗时）见 ``docs/INSTALL.md`` 的盲测步骤。
"""

from __future__ import annotations

import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# 静态校验（始终运行）
# ---------------------------------------------------------------------------


def test_dockerfile_exists():
    assert (REPO_ROOT / "Dockerfile").is_file()


def test_dockerfile_healthcheck_and_nonroot():
    text = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "HEALTHCHECK" in text
    assert "USER appuser" in text
    assert "ZK_AUTH_DB_PATH" in text


def test_compose_volume_port_env_healthcheck():
    text = (REPO_ROOT / "compose.yaml").read_text(encoding="utf-8")
    assert "zk-auth-data" in text          # SQLite 数据卷
    assert "ZK_AUTH_PORT" in text          # 端口由环境变量配置
    assert "ZK_AUTH_DB_PATH" in text
    assert "healthcheck" in text
    # 实验脆弱开关默认关闭，不作为默认部署配置
    assert "LAB_VULN_REPLAY: ${LAB_VULN_REPLAY:-0}" in text


def test_env_example_documents_port_and_flags():
    text = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    assert "ZK_AUTH_PORT" in text
    assert "LAB_VULN_REPLAY=0" in text
    assert "LAB_VULN_PREDICTABLE=0" in text
    assert "LAB_VULN_CLIENT_REUSE=0" in text


# ---------------------------------------------------------------------------
# 镜像冒烟测试（需 Docker daemon）
# ---------------------------------------------------------------------------


def _docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        subprocess.run(["docker", "info"], capture_output=True, timeout=15, check=True)
        return True
    except Exception:
        return False


DOCKER_AVAILABLE = _docker_available()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.mark.skipif(not DOCKER_AVAILABLE, reason="docker daemon unavailable")
def test_docker_image_smoke():
    image = "zk-auth:smoke"
    port = _free_port()
    name = f"zk-auth-smoke-{port}"

    subprocess.run(
        ["docker", "build", "-t", image, str(REPO_ROOT)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [
            "docker", "run", "-d",
            "--name", name,
            "-p", f"{port}:8000",
            "-e", "ZK_AUTH_PORT=8000",
            image,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        healthy = False
        for _ in range(60):
            try:
                urllib.request.urlopen(f"{base}/api/health", timeout=2)
                healthy = True
                break
            except Exception:
                time.sleep(1)
        assert healthy, "container did not become healthy"

        index = urllib.request.urlopen(base + "/", timeout=2).read().decode("utf-8")
        assert "演示控制台" in index

        import json

        report = json.loads(urllib.request.urlopen(base + "/api/report", timeout=2).read())
        assert report["mode"] == "fixed"
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
