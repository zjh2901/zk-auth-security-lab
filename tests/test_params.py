"""群参数正确性与基础运算/校验的单元测试。"""

from __future__ import annotations

import random

from zk_auth import params


def _miller_rabin(n: int, rounds: int = 20) -> bool:
    if n < 2:
        return False
    for small in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % small == 0:
            return n == small
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(rounds):
        a = random.randrange(2, n - 1)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def test_bit_lengths():
    assert params.P.bit_length() == params.MODULUS_BITS == 2048
    assert params.Q.bit_length() == params.SUBGROUP_BITS == 256


def test_primality():
    assert _miller_rabin(params.Q)
    assert _miller_rabin(params.P, rounds=8)


def test_subgroup_structure():
    # q 整除 p-1，且 g 的阶为 q
    assert (params.P - 1) % params.Q == 0
    assert params.mod_exp(params.G, params.Q, params.P) == 1
    assert params.mod_exp(params.G, 2, params.P) != 1


def test_is_valid_scalar():
    assert params.is_valid_scalar(0)
    assert params.is_valid_scalar(1)
    assert params.is_valid_scalar(params.Q - 1)
    assert not params.is_valid_scalar(params.Q)
    assert not params.is_valid_scalar(-1)
    assert not params.is_valid_scalar(params.Q + 1)
    assert not params.is_valid_scalar("1")  # 非整数


def test_is_valid_group_element_accepts_generator_and_pubkey():
    assert params.is_valid_group_element(params.G)
    _, y = params.generate_keypair()
    assert params.is_valid_group_element(y)


def test_is_valid_group_element_rejects_degenerate_and_out_of_subgroup():
    assert not params.is_valid_group_element(0)
    assert not params.is_valid_group_element(1)
    assert not params.is_valid_group_element(params.P)  # 越界
    assert not params.is_valid_group_element(params.P + 1)
    # p-1 是阶为 2 的元素，q 为奇数，故 (p-1)^q = p-1 != 1，不在 q 阶子群
    assert not params.is_valid_group_element(params.P - 1)
    assert not params.is_valid_group_element(-1)
    assert not params.is_valid_group_element("deadbeef")  # 非整数


def test_random_scalars_in_range():
    for _ in range(200):
        assert 1 <= params.random_scalar_nonzero() < params.Q
        assert 0 <= params.random_challenge() < params.Q


def test_hex_roundtrip():
    for value in (0, 1, 12345, params.Q - 1, params.G, params.P - 1):
        assert params.hex_to_int(params.int_to_hex(value)) == value
    assert params.hex_to_int("0x1f") == 31
    assert params.hex_to_int("FF") == 255


def test_hex_rejects_invalid():
    import pytest

    for bad in ("", "0x", "zz", "1 2", "0xg"):
        with pytest.raises(ValueError):
            params.hex_to_int(bad)
