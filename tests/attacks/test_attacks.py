"""三类脆弱模式的回归测试（脆弱模式可复现、修复模式阻断）。"""

from __future__ import annotations

import logging

from fastapi.testclient import TestClient

from zk_auth import config, lab, params, vuln
from zk_auth.api import create_app


def _client(tmp_path, name: str, **vuln_kwargs) -> TestClient:
    settings = config.Settings(
        db_path=str(tmp_path / f"{name}.db"),
        session_ttl_seconds=120,
        **vuln_kwargs,
    )
    return TestClient(create_app(settings))


def _register(client, tid: str, y: int) -> None:
    resp = client.post(
        "/api/register", json={"terminal_id": tid, "public_key": params.int_to_hex(y)}
    )
    assert resp.status_code == 201


def _legit_auth(client, tid: str, x: int) -> tuple[int, int, int]:
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    start = client.post(
        "/api/auth/start", json={"terminal_id": tid, "R": params.int_to_hex(R)}
    )
    assert start.status_code == 200
    c = int(start.json()["c"], 16)
    s = params.compute_response(r, c, x)
    verify = client.post(
        "/api/auth/verify",
        json={
            "session_id": start.json()["session_id"],
            "terminal_id": tid,
            "s": params.int_to_hex(s),
        },
    )
    assert verify.status_code == 200
    return R, c, s


# ---------------------------------------------------------------------------
# 配置与实验开关
# ---------------------------------------------------------------------------


def test_default_settings_not_vulnerable(tmp_path):
    s = config.Settings(db_path=str(tmp_path / "d.db"), session_ttl_seconds=120)
    assert s.vulnerable is False
    assert s.allow_duplicate_commitment is False
    assert s.allow_session_reuse is False


def test_get_settings_reads_vuln_env(monkeypatch):
    monkeypatch.setenv("LAB_VULN_REPLAY", "1")
    monkeypatch.setenv("ZK_AUTH_DB_PATH", "/tmp/x.db")
    monkeypatch.setenv("ZK_AUTH_SESSION_TTL", "120")
    s = config.get_settings()
    assert s.vuln_replay is True
    assert s.vulnerable is True


def test_vuln_mode_logs_warning(tmp_path, caplog):
    vuln._announced.clear()
    settings = config.Settings(
        db_path=str(tmp_path / "w.db"), session_ttl_seconds=120, vuln_replay=True
    )
    with caplog.at_level(logging.WARNING, logger="zk_auth.lab"):
        create_app(settings)
    assert any("EXPERIMENT MODE" in rec.message for rec in caplog.records)


# ---------------------------------------------------------------------------
# A-01 重放
# ---------------------------------------------------------------------------


def test_a01_replay_accepted_in_vuln_mode(tmp_path):
    client = _client(tmp_path, "a01v", vuln_replay=True)
    x, y = params.generate_keypair()
    _register(client, "V", y)

    R, c, s = _legit_auth(client, "V", x)
    # 以相同 R 重新开启会话（脆弱模式放行重复承诺、固定挑战）
    replay_start = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    assert replay_start.status_code == 200
    assert int(replay_start.json()["c"], 16) == c  # 固定挑战
    replay_verify = client.post(
        "/api/auth/verify",
        json={
            "session_id": replay_start.json()["session_id"],
            "terminal_id": "V",
            "s": params.int_to_hex(s),
        },
    )
    assert replay_verify.status_code == 200
    assert replay_verify.json()["authenticated"] is True


def test_a01_replay_rejected_in_fixed_mode(tmp_path):
    client = _client(tmp_path, "a01f")
    x, y = params.generate_keypair()
    _register(client, "V", y)

    R, c, s = _legit_auth(client, "V", x)
    replay_start = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    assert replay_start.status_code == 409
    assert replay_start.json()["error"] == "DUPLICATE_COMMITMENT"


# ---------------------------------------------------------------------------
# A-02 并发承诺复用（私钥恢复 + 冒充）
# ---------------------------------------------------------------------------


def test_a02_recovers_x_in_vuln_mode(tmp_path):
    client = _client(tmp_path, "a02v", vuln_client_reuse=True)
    normal = _client(tmp_path, "a02v_normal")
    x, y = params.generate_keypair()
    _register(client, "V", y)
    _register(normal, "V", y)

    r = params.random_scalar_nonzero()
    R = params.commit(r)
    s1_start = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    s2_start = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    assert s1_start.status_code == 200
    assert s2_start.status_code == 200
    c1 = int(s1_start.json()["c"], 16)
    c2 = int(s2_start.json()["c"], 16)
    assert c1 != c2

    s1 = params.compute_response(r, c1, x)
    s2 = params.compute_response(r, c2, x)
    x_rec = lab.recover_private_key(s1, s2, c1, c2)
    assert x_rec == x

    # 用恢复出的 x 冒充通过正常服务认证
    rr = params.random_scalar_nonzero()
    RR = params.commit(rr)
    st = normal.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(RR)}
    )
    cc = int(st.json()["c"], 16)
    ss = params.compute_response(rr, cc, x_rec)
    v = normal.post(
        "/api/auth/verify",
        json={
            "session_id": st.json()["session_id"],
            "terminal_id": "V",
            "s": params.int_to_hex(ss),
        },
    )
    assert v.status_code == 200
    assert v.json()["authenticated"] is True


def test_a02_blocked_in_fixed_mode(tmp_path):
    client = _client(tmp_path, "a02f")
    x, y = params.generate_keypair()
    _register(client, "V", y)

    r = params.random_scalar_nonzero()
    R = params.commit(r)
    first = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    assert first.status_code == 200
    second = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    assert second.status_code == 409
    assert second.json()["error"] == "DUPLICATE_COMMITMENT"


# ---------------------------------------------------------------------------
# A-03 挑战可预测（伪造证明）
# ---------------------------------------------------------------------------


def test_a03_forge_accepted_in_vuln_mode(tmp_path):
    client = _client(tmp_path, "a03v", vuln_predictable=True)
    x, y = params.generate_keypair()
    _register(client, "V", y)

    predictor = vuln.PredictableChallenge()
    c_pred = predictor.next()
    s = params.random_scalar_nonzero()
    R = lab.forge_commitment(s, c_pred, y)

    start = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    assert start.status_code == 200
    assert int(start.json()["c"], 16) == c_pred
    verify = client.post(
        "/api/auth/verify",
        json={
            "session_id": start.json()["session_id"],
            "terminal_id": "V",
            "s": params.int_to_hex(s),
        },
    )
    assert verify.status_code == 200
    assert verify.json()["authenticated"] is True


def test_a03_forge_rejected_in_fixed_mode(tmp_path):
    client = _client(tmp_path, "a03f")
    x, y = params.generate_keypair()
    _register(client, "V", y)

    c_pred = vuln.PredictableChallenge().next()  # 攻击者的（无效）预测
    s = params.random_scalar_nonzero()
    R = lab.forge_commitment(s, c_pred, y)

    start = client.post(
        "/api/auth/start", json={"terminal_id": "V", "R": params.int_to_hex(R)}
    )
    assert start.status_code == 200
    verify = client.post(
        "/api/auth/verify",
        json={
            "session_id": start.json()["session_id"],
            "terminal_id": "V",
            "s": params.int_to_hex(s),
        },
    )
    assert verify.status_code == 401
    assert verify.json()["error"] == "INVALID_PROOF"


# ---------------------------------------------------------------------------
# 攻击数学原语
# ---------------------------------------------------------------------------


def test_lab_recover_private_key():
    x, y = params.generate_keypair()
    r = params.random_scalar_nonzero()
    c1 = params.random_challenge()
    c2 = params.random_challenge()
    if c1 == c2:
        c2 = (c2 + 1) % params.Q
    s1 = params.compute_response(r, c1, x)
    s2 = params.compute_response(r, c2, x)
    assert lab.recover_private_key(s1, s2, c1, c2) == x


def test_lab_forge_commitment_verifies():
    x, y = params.generate_keypair()
    c = params.random_challenge()
    s = params.random_scalar_nonzero()
    R = lab.forge_commitment(s, c, y)
    assert params.verify(R, c, s, y)
