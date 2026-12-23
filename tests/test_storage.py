"""SQLite 会话状态机的单元测试（含并发原子消费）。"""

from __future__ import annotations

import sqlite3
import threading
import time

import pytest

from zk_auth import params
from zk_auth.errors import AppError


def _verify(R: int, c: int, y: int, s: int) -> bool:
    return params.verify(R, c, s, y)


def _register(store, tid: str = "T001") -> tuple[int, int]:
    x, y = params.generate_keypair()
    store.register_terminal(tid, params.int_to_hex(y))
    return x, y


def _start(store, tid: str = "T001"):
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    session = store.start_session(
        tid, params.int_to_hex(R), params.int_to_hex(params.random_challenge()), 120
    )
    return r, R, session


def test_register_and_get(store):
    x, y = _register(store)
    rec = store.get_terminal("T001")
    assert rec is not None
    assert rec["terminal_id"] == "T001"
    assert rec["public_key"] == params.int_to_hex(y)
    assert [t["terminal_id"] for t in store.list_terminals()] == ["T001"]


def test_duplicate_terminal(store):
    _register(store)
    _, y = params.generate_keypair()
    with pytest.raises(AppError) as exc:
        store.register_terminal("T001", params.int_to_hex(y))
    assert exc.value.code == "DUPLICATE_TERMINAL"


def test_start_unknown_terminal(store):
    R = params.commit(params.random_scalar_nonzero())
    with pytest.raises(AppError) as exc:
        store.start_session("NOPE", params.int_to_hex(R), params.int_to_hex(params.random_challenge()), 120)
    assert exc.value.code == "UNKNOWN_TERMINAL"


def test_start_session_fields(store):
    _register(store)
    r, R, session = _start(store)
    assert session["status"] == "pending"
    assert session["terminal_id"] == "T001"
    assert session["commitment"] == params.int_to_hex(R)
    assert session["expires_at"] > session["created_at"]


def test_duplicate_commitment_rejected(store):
    _register(store)
    r, R, session = _start(store)
    # 同一 R 再次提交（即使首个会话仍 pending）应被拒绝
    with pytest.raises(AppError) as exc:
        store.start_session("T001", params.int_to_hex(R), params.int_to_hex(params.random_challenge()), 120)
    assert exc.value.code == "DUPLICATE_COMMITMENT"


def test_duplicate_commitment_after_consume(store):
    x, y = _register(store)
    r, R, session = _start(store)
    c = params.hex_to_int(session["challenge"])
    s = params.compute_response(r, c, x)
    store.consume_session(session["session_id"], "T001", params.int_to_hex(s), _verify)
    # 已消费会话的 R 也不能复用
    with pytest.raises(AppError) as exc:
        store.start_session("T001", params.int_to_hex(R), params.int_to_hex(params.random_challenge()), 120)
    assert exc.value.code == "DUPLICATE_COMMITMENT"


def test_consume_success(store):
    x, y = _register(store)
    r, R, session = _start(store)
    c = params.hex_to_int(session["challenge"])
    s = params.compute_response(r, c, x)
    rec = store.consume_session(session["session_id"], "T001", params.int_to_hex(s), _verify)
    assert rec["status"] == "used"
    assert rec["response"] == params.int_to_hex(s)
    assert store.get_session(session["session_id"])["status"] == "used"


def test_consume_twice_is_used(store):
    x, y = _register(store)
    r, R, session = _start(store)
    c = params.hex_to_int(session["challenge"])
    s = params.compute_response(r, c, x)
    store.consume_session(session["session_id"], "T001", params.int_to_hex(s), _verify)
    with pytest.raises(AppError) as exc:
        store.consume_session(session["session_id"], "T001", params.int_to_hex(s), _verify)
    assert exc.value.code == "SESSION_USED"


def test_terminal_mismatch(store):
    _register(store, "A")
    _register(store, "B")
    r, R, session = _start(store, "A")
    c = params.hex_to_int(session["challenge"])
    s = params.compute_response(r, c, params.generate_keypair()[0])
    with pytest.raises(AppError) as exc:
        store.consume_session(session["session_id"], "B", params.int_to_hex(s), _verify)
    assert exc.value.code == "TERMINAL_MISMATCH"


def test_unknown_session(store):
    x, y = _register(store)
    with pytest.raises(AppError) as exc:
        store.consume_session("does-not-exist", "T001", params.int_to_hex(1), _verify)
    assert exc.value.code == "UNKNOWN_SESSION"


def test_expired_session(store):
    x, y = _register(store)
    r, R, session = _start(store)
    # 直接把过期时间改到过去，模拟 TTL 到期
    conn = sqlite3.connect(store.db_path)
    conn.execute(
        "UPDATE sessions SET expires_at = ? WHERE session_id = ?",
        (time.time() - 1, session["session_id"]),
    )
    conn.commit()
    conn.close()

    c = params.hex_to_int(session["challenge"])
    s = params.compute_response(r, c, x)
    with pytest.raises(AppError) as exc:
        store.consume_session(session["session_id"], "T001", params.int_to_hex(s), _verify)
    assert exc.value.code == "SESSION_EXPIRED"


def test_invalid_proof_leaves_session_pending(store):
    x, y = _register(store)
    r, R, session = _start(store)
    c = params.hex_to_int(session["challenge"])
    wrong_s = (params.compute_response(r, c, x) + 1) % params.Q
    with pytest.raises(AppError) as exc:
        store.consume_session(session["session_id"], "T001", params.int_to_hex(wrong_s), _verify)
    assert exc.value.code == "INVALID_PROOF"
    # 失败不应消费会话：状态仍为 pending，可用正确 s 重试
    assert store.get_session(session["session_id"])["status"] == "pending"
    s = params.compute_response(r, c, x)
    rec = store.consume_session(session["session_id"], "T001", params.int_to_hex(s), _verify)
    assert rec["status"] == "used"


def test_concurrent_consume_single_success(store):
    x, y = _register(store)
    r, R, session = _start(store)
    c = params.hex_to_int(session["challenge"])
    s_hex = params.int_to_hex(params.compute_response(r, c, x))
    sid = session["session_id"]

    results: list[str] = []
    barrier = threading.Barrier(2)

    def worker():
        barrier.wait()
        try:
            store.consume_session(sid, "T001", s_hex, _verify)
            results.append("ok")
        except AppError as exc:
            results.append(exc.code)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results.count("ok") == 1
    assert results.count("SESSION_USED") == 1
