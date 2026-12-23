"""HTTP 请求体模型（Pydantic v2）。

字段名与 DESIGN.md 第 6/8 节一致：``R`` 表示承诺、``c`` 表示挑战、``s`` 表示
响应，三者均为十六进制字符串编码的大整数。``terminal_id`` 在 verify 中一并
提交，用于服务端做终端绑定校验（对应 TERMINAL_MISMATCH）。
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    terminal_id: str = Field(..., min_length=1, max_length=128)
    public_key: str = Field(..., min_length=1)


class AuthStartRequest(BaseModel):
    terminal_id: str = Field(..., min_length=1, max_length=128)
    R: str = Field(..., min_length=1)


class AuthVerifyRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    terminal_id: str = Field(..., min_length=1, max_length=128)
    s: str = Field(..., min_length=1)
