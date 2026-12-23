"""实验攻击数学原语（仅用于本地安全实验与回归测试）。

这些函数只对公开参数/公开报文做模运算，不进入正常认证路径、不改变协议；
它们供 ``scripts/attacks/`` 与 ``tests/attacks/`` 复用，避免在多个脚本中重复
实现攻击数学。
"""

from __future__ import annotations

from . import params


def forge_commitment(s: int, c: int, y: int) -> int:
    """A-03 伪造承诺：给定预测挑战 c 与任意响应 s，计算 R = g^s · y^(-c) mod p。

    若服务端之后真的使用挑战 c，则验证式 ``g^s == R · y^c`` 恒成立，攻击者
    无需知道私钥 x 即可通过认证。
    """
    y_inv = pow(y, params.P - 2, params.P)  # y 在素数阶群中的模 p 逆元
    return (pow(params.G, s, params.P) * pow(y_inv, c, params.P)) % params.P


def recover_private_key(s1: int, s2: int, c1: int, c2: int) -> int:
    """A-02 由两次响应恢复私钥：x = (s1 - s2) · (c1 - c2)^(-1) mod q。

    前提是两次响应对应同一承诺 r（即 s_i = r + c_i·x），且 c1 != c2。
    """
    diff_c = (c1 - c2) % params.Q
    if diff_c == 0:
        raise ValueError("c1 and c2 must differ to recover the private key")
    diff_s = (s1 - s2) % params.Q
    inv = pow(diff_c, params.Q - 2, params.Q)
    return (diff_s * inv) % params.Q
