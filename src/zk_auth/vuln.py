"""显式、仅实验用的脆弱挑战源与实验模式警告。

默认（修复模式）绝不启用本模块中的任何行为；``api.create_app`` 只会在
``settings.vulnerable`` 为真时调用本模块。所有脆弱行为都只影响本地攻击实验，
不改变 Schnorr 协议数学、群参数或 API 契约。
"""

from __future__ import annotations

import logging
import random

from . import params

logger = logging.getLogger("zk_auth.lab")

# 固定挑战值（A-01 重放脆弱模式）：取 256 位范围内一个明确、稳定的常量。
FIXED_CHALLENGE = (
    int(
        "5EED5EED5EED5EED5EED5EED5EED5EED5EED5EED"
        "5EED5EED5EED5EED5EED5EED5EED5EED5EED5EED",
        16,
    )
    % params.Q
)

# 可预测挑战的固定种子（A-03）：公开且可复现，攻击者可据此提前推断挑战。
PREDICTABLE_SEED = 0x5EED

_announced: set[tuple[str, ...]] = set()


def fixed_challenge() -> int:
    """返回 A-01 重放模式使用的固定挑战 c。"""
    return FIXED_CHALLENGE


class PredictableChallenge:
    """可预测挑战源（A-03）。

    使用固定种子的 ``random.Random``（Mersenne Twister，非 CSPRNG）产生序列，
    任何掌握该种子的人都能按调用顺序提前推断下一个挑战值。
    """

    def __init__(self, seed: int = PREDICTABLE_SEED) -> None:
        self._rng = random.Random(seed)

    def next(self) -> int:
        return self._rng.randrange(params.Q)


def warn_experiment_mode(settings) -> None:
    """在日志中输出明显的实验模式警告（同一组开关只警告一次）。"""
    flags = []
    if settings.vuln_replay:
        flags.append("replay")
    if settings.vuln_predictable:
        flags.append("predictable")
    if settings.vuln_client_reuse:
        flags.append("client-reuse")
    key = tuple(flags)
    if key in _announced:
        return
    _announced.add(key)
    logger.warning(
        "EXPERIMENT MODE ACTIVE: vulnerable flags=[%s] — local security lab only, "
        "never enable in production",
        ", ".join(flags),
    )
