"""FastAPI 服务的 API 测试（正常闭环 + 非法输入 + 异常状态）。"""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from zk_auth import config, params
from zk_auth.api import create_app


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------


def _register(client, tid: str = "T001"):
    x, y = params.generate_keypair()
    resp = client.post("/api/register", json={"terminal_id": tid, "public_key": params.int_to_hex(y)})
    return x, y, resp


def _start(client, tid: str):
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    resp = client.post("/api/auth/start", json={"terminal_id": tid, "R": params.int_to_hex(R)})
    return r, R, resp


def _full_auth(client, tid, x):
    r, R, start = _start(client, tid)
    assert start.status_code == 200
    c = int(start.json()["c"], 16)
    s = params.compute_response(r, c, x)
    verify = client.post(
        "/api/auth/verify",
        json={"session_id": start.json()["session_id"], "terminal_id": tid, "s": params.int_to_hex(s)},
    )
    return start, verify


# ---------------------------------------------------------------------------
# 健康检查与注册
# ---------------------------------------------------------------------------


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_success_and_list(client):
    x, y, resp = _register(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "registered"
    assert body["terminal_id"] == "T001"
    assert body["public_key"] == params.int_to_hex(y)

    listing = client.get("/api/terminals")
    assert listing.status_code == 200
    assert [t["terminal_id"] for t in listing.json()["terminals"]] == ["T001"]


def test_register_duplicate(client):
    _register(client)
    _, y, resp = _register(client)
    assert resp.status_code == 409
    assert resp.json()["error"] == "DUPLICATE_TERMINAL"


def test_register_invalid_public_key_not_member(client):
    resp = client.post("/api/register", json={"terminal_id": "T1", "public_key": "1"})
    assert resp.status_code == 400
    assert resp.json()["error"] == "INVALID_REQUEST"


def test_register_invalid_public_key_bad_hex(client):
    resp = client.post("/api/register", json={"terminal_id": "T1", "public_key": "xyz"})
    assert resp.status_code == 400
    assert resp.json()["error"] == "INVALID_REQUEST"


def test_register_missing_fields(client):
    resp = client.post("/api/register", json={"terminal_id": "T1"})
    assert resp.status_code == 400
    assert resp.json()["error"] == "INVALID_REQUEST"


# ---------------------------------------------------------------------------
# 认证开始
# ---------------------------------------------------------------------------


def test_auth_start_success(client):
    x, y, _ = _register(client)
    r, R, resp = _start(client, "T001")
    assert resp.status_code == 200
    body = resp.json()
    assert "session_id" in body
    assert len(body["session_id"]) == 64
    assert int(body["c"], 16) < params.Q
    assert body["expires_in"] == 120


def test_auth_start_unknown_terminal(client):
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    resp = client.post("/api/auth/start", json={"terminal_id": "NOPE", "R": params.int_to_hex(R)})
    assert resp.status_code == 404
    assert resp.json()["error"] == "UNKNOWN_TERMINAL"


def test_auth_start_invalid_R_bad_hex(client):
    _register(client)
    resp = client.post("/api/auth/start", json={"terminal_id": "T001", "R": "zzz"})
    assert resp.status_code == 400
    assert resp.json()["error"] == "INVALID_REQUEST"


def test_auth_start_invalid_R_not_member(client):
    _register(client)
    resp = client.post("/api/auth/start", json={"terminal_id": "T001", "R": "1"})
    assert resp.status_code == 400
    assert resp.json()["error"] == "INVALID_REQUEST"


def test_auth_start_duplicate_commitment(client):
    x, y, _ = _register(client)
    r, R, first = _start(client, "T001")
    assert first.status_code == 200
    second = client.post("/api/auth/start", json={"terminal_id": "T001", "R": params.int_to_hex(R)})
    assert second.status_code == 409
    assert second.json()["error"] == "DUPLICATE_COMMITMENT"


# ---------------------------------------------------------------------------
# 认证验证
# ---------------------------------------------------------------------------


def test_auth_verify_success(client):
    x, y, _ = _register(client)
    start, verify = _full_auth(client, "T001", x)
    assert verify.status_code == 200
    body = verify.json()
    assert body["status"] == "success"
    assert body["authenticated"] is True


def test_auth_verify_wrong_s(client):
    x, y, _ = _register(client)
    r, R, start = _start(client, "T001")
    c = int(start.json()["c"], 16)
    s = params.compute_response(r, c, x)
    wrong = params.int_to_hex((s + 1) % params.Q)
    resp = client.post(
        "/api/auth/verify",
        json={"session_id": start.json()["session_id"], "terminal_id": "T001", "s": wrong},
    )
    assert resp.status_code == 401
    assert resp.json()["error"] == "INVALID_PROOF"


def test_auth_verify_s_out_of_range(client):
    x, y, _ = _register(client)
    r, R, start = _start(client, "T001")
    resp = client.post(
        "/api/auth/verify",
        json={"session_id": start.json()["session_id"], "terminal_id": "T001", "s": params.int_to_hex(params.Q)},
    )
    assert resp.status_code == 400
    assert resp.json()["error"] == "INVALID_REQUEST"


def test_auth_verify_s_bad_hex(client):
    x, y, _ = _register(client)
    r, R, start = _start(client, "T001")
    resp = client.post(
        "/api/auth/verify",
        json={"session_id": start.json()["session_id"], "terminal_id": "T001", "s": "not-hex"},
    )
    assert resp.status_code == 400
    assert resp.json()["error"] == "INVALID_REQUEST"


def test_auth_verify_wrong_terminal(client):
    x_a, y_a, _ = _register(client, "A")
    x_b, y_b, _ = _register(client, "B")
    r, R, start = _start(client, "A")
    c = int(start.json()["c"], 16)
    s = params.compute_response(r, c, x_a)
    resp = client.post(
        "/api/auth/verify",
        json={"session_id": start.json()["session_id"], "terminal_id": "B", "s": params.int_to_hex(s)},
    )
    assert resp.status_code == 403
    assert resp.json()["error"] == "TERMINAL_MISMATCH"


def test_auth_verify_used_session(client):
    x, y, _ = _register(client)
    r, R, start = _start(client, "T001")
    c = int(start.json()["c"], 16)
    s = params.compute_response(r, c, x)
    payload = {"session_id": start.json()["session_id"], "terminal_id": "T001", "s": params.int_to_hex(s)}
    first = client.post("/api/auth/verify", json=payload)
    assert first.status_code == 200
    second = client.post("/api/auth/verify", json=payload)
    assert second.status_code == 409
    assert second.json()["error"] == "SESSION_USED"


def test_auth_verify_unknown_session(client):
    x, y, _ = _register(client)
    resp = client.post(
        "/api/auth/verify",
        json={"session_id": "0" * 64, "terminal_id": "T001", "s": params.int_to_hex(1)},
    )
    assert resp.status_code == 404
    assert resp.json()["error"] == "UNKNOWN_SESSION"


def test_auth_verify_expired_session(tmp_path):
    app = create_app(config.Settings(db_path=str(tmp_path / "expired.db"), session_ttl_seconds=1))
    with TestClient(app) as client:
        x, y, _ = _register(client, "E1")
        r, R, start = _start(client, "E1")
        c = int(start.json()["c"], 16)
        s = params.compute_response(r, c, x)
        time.sleep(1.1)
        resp = client.post(
            "/api/auth/verify",
            json={"session_id": start.json()["session_id"], "terminal_id": "E1", "s": params.int_to_hex(s)},
        )
        assert resp.status_code == 410
        assert resp.json()["error"] == "SESSION_EXPIRED"


def test_sessions_listed_without_secrets(client):
    x, y, _ = _register(client)
    start, verify = _full_auth(client, "T001", x)
    assert verify.status_code == 200
    listing = client.get("/api/sessions")
    assert listing.status_code == 200
    sessions = listing.json()["sessions"]
    assert len(sessions) == 1
    assert sessions[0]["session_id"] == start.json()["session_id"]
    # 会话记录不应含任何私钥字段
    assert "private_key" not in sessions[0]
    assert "x" not in sessions[0]


def test_normal_auth_100_times(client):
    """正常认证 100 次均应成功（每次生成新的 r，无承诺复用）。"""
    x, y, _ = _register(client)
    for i in range(100):
        start, verify = _full_auth(client, "T001", x)
        assert start.status_code == 200
        assert verify.status_code == 200
        assert verify.json()["authenticated"] is True
