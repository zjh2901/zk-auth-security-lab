"""统一错误码与异常。

错误码取自 DESIGN.md 第 8 节建议清单，另补充 UNKNOWN_SESSION 用于区分
「会话不存在」与「会话已过期」。所有失败返回统一 JSON 结构，不泄露内部信息。
"""

from __future__ import annotations

# 错误码 -> 建议 HTTP 状态码
ERROR_STATUS = {
    "INVALID_REQUEST": 400,
    "UNKNOWN_TERMINAL": 404,
    "DUPLICATE_TERMINAL": 409,
    "DUPLICATE_COMMITMENT": 409,
    "UNKNOWN_SESSION": 404,
    "SESSION_EXPIRED": 410,
    "SESSION_USED": 409,
    "TERMINAL_MISMATCH": 403,
    "INVALID_PROOF": 401,
    "INTERNAL_ERROR": 500,
}


class AppError(Exception):
    """携带业务错误码的应用异常，由 FastAPI 异常处理器转为 JSON 响应。"""

    def __init__(self, code: str, message: str, status_code: int | None = None) -> None:
        if code not in ERROR_STATUS:
            raise ValueError(f"unknown error code: {code}")
        self.code = code
        self.message = message
        self.status_code = status_code if status_code is not None else ERROR_STATUS[code]
        super().__init__(f"{code}: {message}")


def invalid_request(message: str) -> AppError:
    return AppError("INVALID_REQUEST", message)


def internal_error(message: str = "internal server error") -> AppError:
    return AppError("INTERNAL_ERROR", message)
