"""协议原语（密钥、承诺、响应、验证）的单元测试。"""

from __future__ import annotations

from zk_auth import params


def test_generate_keypair():
    x, y = params.generate_keypair()
    assert 1 <= x < params.Q
    assert y == params.mod_exp(params.G, x, params.P)
    assert params.is_valid_group_element(y)


def test_roundtrip_success():
    x, y = params.generate_keypair()
    for _ in range(50):
        r = params.random_scalar_nonzero()
        R = params.commit(r)
        c = params.random_challenge()
        s = params.compute_response(r, c, x)
        assert params.verify(R, c, s, y)


def test_wrong_response_fails():
    x, y = params.generate_keypair()
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    c = params.random_challenge()
    s = params.compute_response(r, c, x)
    wrong = (s + 1) % params.Q
    assert params.verify(R, c, wrong, y) is False


def test_wrong_challenge_fails():
    x, y = params.generate_keypair()
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    c = params.random_challenge()
    s = params.compute_response(r, c, x)
    other_c = (c + 1) % params.Q
    assert params.verify(R, other_c, s, y) is False


def test_wrong_public_key_fails():
    x, y = params.generate_keypair()
    other_x, other_y = params.generate_keypair()
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    c = params.random_challenge()
    s = params.compute_response(r, c, x)
    assert params.verify(R, c, s, other_y) is False


def test_verify_rejects_invalid_inputs():
    x, y = params.generate_keypair()
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    c = params.random_challenge()
    s = params.compute_response(r, c, x)

    # 非法承诺/标量应判失败
    assert params.verify(1, c, s, y) is False
    assert params.verify(params.P - 1, c, s, y) is False
    assert params.verify(R, c, params.Q, y) is False  # s 越界
    assert params.verify(R, c, s, 1) is False  # y 非法
