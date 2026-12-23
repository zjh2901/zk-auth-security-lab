"""RFC 5114 2048/256 标准群参数与基础运算/校验。

群参数取自 RFC 5114 第 2.3 节「2048-bit MODP Group with 256-bit Prime
Order Subgroup」，作为固定公开参数，运行时不得重新生成或修改。

参数已用脚本核验：
- p 为 2048 位素数，q 为 256 位素数；
- q | (p - 1)；
- g^q ≡ 1 (mod p) 且 g^2 ≠ 1 (mod p)，即 g 的阶为 q；
- 私钥/承诺随机数 r ∈ [1, q-1]，挑战 c ∈ [0, q-1]。
"""

from __future__ import annotations

import secrets

# ---------------------------------------------------------------------------
# 标准群参数（RFC 5114 Section 2.3）
# ---------------------------------------------------------------------------

P = int(
    "87A8E61DB4B6663CFFBBD19C651959998CEEF608660DD0F25D2CEED4435E3B00"
    "E00DF8F1D61957D4FAF7DF4561B2AA3016C3D91134096FAA3BF4296D830E9A7C"
    "209E0C6497517ABD5A8A9D306BCF67ED91F9E6725B4758C022E0B1EF4275BF7B"
    "6C5BFC11D45F9088B941F54EB1E59BB8BC39A0BF12307F5C4FDB70C581B23F76"
    "B63ACAE1CAA6B7902D52526735488A0EF13C6D9A51BFA4AB3AD8347796524D8E"
    "F6A167B5A41825D967E144E5140564251CCACB83E6B486F6B3CA3F7971506026"
    "C0B857F689962856DED4010ABD0BE621C3A3960A54E710C375F26375D7014103"
    "A4B54330C198AF126116D2276E11715F693877FAD7EF09CADB094AE91E1A1597",
    16,
)

Q = int("8CF83642A709A097B447997640129DA299B1A47D1EB3750BA308B0FE64F5FBD3", 16)

G = int(
    "3FB32C9B73134D0B2E77506660EDBD484CA7B18F21EF205407F4793A1A0BA125"
    "10DBC15077BE463FFF4FED4AAC0BB555BE3A6C1B0C6B47B1BC3773BF7E8C6F62"
    "901228F8C28CBB18A55AE31341000A650196F931C77A57F2DDF463E5E9EC144B"
    "777DE62AAAB8A8628AC376D282D6ED3864E67982428EBC831D14348F6F2F9193"
    "B5045AF2767164E1DFC967C1FB3F2E55A4BD1BFFE83B9C80D052B985D182EA0A"
    "DB2A3B7313D3FE14C8484B1E052588B9B7D2BBD2DF016199ECD06E1557CD0915"
    "B3353BBB64E0EC377FD028370DF92B52C7891428CDC67EB6184B523D1DB246C3"
    "2F63078490F00EF8D647D148D47954515E2327CFEF98C582664B4C0F6CC41659",
    16,
)

MODULUS_BITS = 2048
SUBGROUP_BITS = 256

# ---------------------------------------------------------------------------
# 基础运算
# ---------------------------------------------------------------------------


def mod_exp(base: int, exponent: int, modulus: int) -> int:
    """模幂（等价于 pow(base, exponent, modulus)，作为协议原语显式暴露）。"""
    return pow(base, exponent, modulus)


# ---------------------------------------------------------------------------
# 安全随机源（均使用 secrets 模块的 CSPRNG）
# ---------------------------------------------------------------------------


def random_scalar_nonzero() -> int:
    """私钥 x 或承诺随机数 r，均匀取自 [1, q-1]。"""
    return secrets.randbelow(Q - 1) + 1


def random_challenge() -> int:
    """挑战 c，均匀取自 [0, q-1]。"""
    return secrets.randbelow(Q)


def random_session_id() -> str:
    """会话 ID，256 位安全随机数，十六进制编码（64 个字符）。"""
    return secrets.token_hex(32)


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------


def is_valid_scalar(value: int) -> bool:
    """校验标量 s/c 是否落在 [0, q-1]。"""
    return isinstance(value, int) and 0 <= value < Q


def is_valid_group_element(value: int) -> bool:
    """校验群元素：1 < value < p 且 value^q ≡ 1 (mod p)。

    该判据把值限制在 q 阶子群内，并拒绝 1、p-1 等退化值以及不在子群中的
    非法编码。
    """
    if not isinstance(value, int):
        return False
    if value <= 1 or value >= P:
        return False
    return pow(value, Q, P) == 1


# ---------------------------------------------------------------------------
# 协议原语（密钥、承诺、响应、验证）
# ---------------------------------------------------------------------------


def generate_keypair() -> tuple[int, int]:
    """生成私钥 x ∈ [1, q-1] 与公钥 y = g^x mod p。"""
    x = random_scalar_nonzero()
    y = mod_exp(G, x, P)
    return x, y


def commit(r: int) -> int:
    """承诺 R = g^r mod p。"""
    return mod_exp(G, r, P)


def compute_response(r: int, c: int, x: int) -> int:
    """响应 s = (r + c·x) mod q。"""
    return (r + c * x) % Q


def verify(R: int, c: int, s: int, y: int) -> bool:
    """验证等式 g^s ≡ R · y^c (mod p)。

    对 R、y 做群成员校验，对 c、s 做标量范围校验；任一项非法即判失败。
    """
    if not is_valid_group_element(R):
        return False
    if not is_valid_group_element(y):
        return False
    if not is_valid_scalar(c):
        return False
    if not is_valid_scalar(s):
        return False
    lhs = mod_exp(G, s, P)
    rhs = (R * mod_exp(y, c, P)) % P
    return lhs == rhs


# ---------------------------------------------------------------------------
# 十六进制编解码辅助
# ---------------------------------------------------------------------------


def int_to_hex(value: int) -> str:
    """整数转小写十六进制（无 0x 前缀、无前导零）。"""
    return format(value, "x")


def hex_to_int(value: str) -> int:
    """十六进制字符串转整数；非法输入抛 ValueError。"""
    if not isinstance(value, str) or not value:
        raise ValueError("empty hex string")
    text = value.strip().lower()
    if text.startswith("0x"):
        text = text[2:]
    if not text or any(ch not in "0123456789abcdef" for ch in text):
        raise ValueError("invalid hex string")
    return int(text, 16)
