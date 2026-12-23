"""T-004 Web 控制台与 /api/report 的 API 测试，以及「导入无副作用」回归测试。"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from zk_auth import config, report
from zk_auth.api import create_app

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# 静态资源与首页
# ---------------------------------------------------------------------------


def test_index_served(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "演示控制台" in resp.text


def test_static_assets_served(client):
    for asset in ("/static/app.js", "/static/style.css", "/static/data/t003_summary.json"):
        resp = client.get(asset)
        assert resp.status_code == 200, asset


# ---------------------------------------------------------------------------
# /api/report
# ---------------------------------------------------------------------------


def test_report_fixed_mode(client):
    resp = client.get("/api/report")
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "fixed"
    assert body["vulnerable_flags"] == {
        "LAB_VULN_REPLAY": False,
        "LAB_VULN_PREDICTABLE": False,
        "LAB_VULN_CLIENT_REUSE": False,
    }
    # 报文示例必须存在；攻击结果来自已提交的只读快照（非空）。
    assert len(body["message_examples"]) == 4
    assert body["attack_results"]
    assert body["snapshot_source"] is not None


def test_report_experiment_mode(tmp_path):
    app = create_app(
        config.Settings(
            db_path=str(tmp_path / "vuln.db"),
            session_ttl_seconds=120,
            vuln_replay=True,
        )
    )
    with TestClient(app) as client:
        body = client.get("/api/report").json()
        assert body["mode"] == "experiment"
        assert body["vulnerable_flags"]["LAB_VULN_REPLAY"] is True


def test_report_empty_snapshot_shows_pending(client, monkeypatch):
    """快照缺失时 attack_results 为空、source 为 None（前端显示“待测”，不硬编码）。"""
    monkeypatch.setattr(report, "SNAPSHOT_PATH", Path("/nonexistent/t003_summary.json"))
    body = client.get("/api/report").json()
    assert body["attack_results"] == []
    assert body["snapshot_source"] is None


def test_snapshot_has_commit_per_result():
    data = report.load_snapshot()
    assert data is not None
    results = data["results"]
    assert results, "committed snapshot must contain results"
    for r in results:
        assert r.get("commit"), "each snapshot result must carry a commit"


def test_empty_db_lists_return_empty(client):
    """空数据库时终端/会话列表为空，驱动前端渲染“待测”而非“加载中…”。"""
    assert client.get("/api/terminals").json()["terminals"] == []
    assert client.get("/api/sessions").json()["sessions"] == []


def test_frontend_empty_state_renders_pending_not_loading():
    """index.html 里的“加载中…”占位符会被 renderAttacks 清空，空数据渲染“待测”。"""
    app_js = (report.STATIC_DIR / "app.js").read_text(encoding="utf-8")
    index_html = (report.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    # 唯一的“加载中…”占位符位于 #attack-cards 网格内
    assert index_html.count("加载中…") == 1
    assert 'id="attack-cards"' in index_html
    # renderAttacks 首先清空该容器，再以“待测”填充空分支
    assert 'const PENDING = "待测";' in app_js
    assert 'grid.innerHTML = ""' in app_js
    # 终端/会话/报文示例的空数据分支同样落到“待测”
    for empty_marker in (
        'body.innerHTML = \'<tr><td colspan="3" class="empty">\' + PENDING',
        'body.innerHTML = \'<tr><td colspan="4" class="empty">\' + PENDING',
        'wrap.innerHTML = \'<div class="empty">\' + PENDING',
    ):
        assert empty_marker in app_js, empty_marker


# ---------------------------------------------------------------------------
# 导入副作用回归（T-004 修复：import 不应在仓库内默认创建 data/zk_auth.db）
# ---------------------------------------------------------------------------


def test_import_does_not_create_default_db(tmp_path):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    env.pop("ZK_AUTH_DB_PATH", None)
    code = "import zk_auth.api; print('ok')"
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / "data" / "zk_auth.db").exists()
