# API 文档

服务端为 FastAPI，所有 JSON 错误统一返回 `{"error": CODE, "message": ...}`。
字段名与 [docs/DESIGN.md](DESIGN.md) §6/§8 一致：`R` 为承诺、`c` 为挑战、`s` 为响应，
三者均为十六进制字符串编码的大整数；`terminal_id` 用于终端绑定校验。

Base URL：`http://<host>:<port>`（默认端口由 `ZK_AUTH_PORT` 配置）。

## 端点总览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| POST | `/api/register` | 注册终端公钥（不接收私钥） |
| POST | `/api/auth/start` | 提交承诺 R，返回 session_id、挑战 c、expires_in |
| POST | `/api/auth/verify` | 提交响应 s，原子校验并标记会话已使用 |
| GET | `/api/terminals` | 终端列表 |
| GET | `/api/sessions` | 会话列表（不含任何私钥） |
| GET | `/api/report` | Web 控制台只读报告（模式、攻击快照、报文示例） |
| GET | `/` | Web 演示控制台首页（静态） |

## GET /api/health

响应：

```json
{ "status": "ok" }
```

## POST /api/register

请求体：

```json
{ "terminal_id": "T001", "public_key": "<y 的十六进制编码>" }
```

- `terminal_id`：字符串，长度 1–128。
- `public_key`：十六进制编码的群元素 y；服务端校验群成员身份。

成功响应（HTTP 201）：

```json
{
  "status": "registered",
  "terminal_id": "T001",
  "public_key": "<规范化后的 y 十六进制>",
  "registered_at": 1734936000.0
}
```

## POST /api/auth/start

请求体：

```json
{ "terminal_id": "T001", "R": "<R = g^r mod p 的十六进制编码>" }
```

成功响应：

```json
{
  "session_id": "<64 位十六进制>",
  "c": "<挑战 c 的十六进制编码>",
  "expires_in": 120
}
```

- `expires_in`：会话 TTL 秒数（默认 120）。
- 修复模式拒绝重复承诺 R（`DUPLICATE_COMMITMENT`）。

## POST /api/auth/verify

请求体：

```json
{ "session_id": "<会话 ID>", "terminal_id": "T001", "s": "<s 的十六进制编码>" }
```

成功响应：

```json
{
  "status": "success",
  "authenticated": true,
  "session_id": "<会话 ID>",
  "terminal_id": "T001"
}
```

服务端以会话中保存的终端绑定为准，`terminal_id` 仅作显式一致性校验（D-014）。
验证成功后在单个数据库事务内原子标记会话已使用。

## GET /api/terminals

响应：

```json
{
  "terminals": [
    { "terminal_id": "T001", "public_key": "<y>", "created_at": 1734936000.0 }
  ]
}
```

## GET /api/sessions

响应：

```json
{
  "sessions": [
    {
      "session_id": "...", "terminal_id": "T001",
      "commitment": "<R>", "challenge": "<c>", "response": null,
      "status": "pending", "created_at": 1734936000.0,
      "expires_at": 1734936120.0, "used_at": null
    }
  ]
}
```

会话记录只含公开协议报文，不包含任何私钥字段。

## GET /api/report

Web 控制台只读报告聚合（T-004 新增）：

```json
{
  "mode": "fixed",
  "vulnerable_flags": {
    "LAB_VULN_REPLAY": false,
    "LAB_VULN_PREDICTABLE": false,
    "LAB_VULN_CLIENT_REUSE": false
  },
  "attack_results": [
    { "attack": "a01_replay", "label": "A-01 重放（旧认证报文再次提交）",
      "mode": "vuln", "n": 100, "successes": 100, "success_rate": 1.0,
      "seed": 20261223, "commit": "e4affb3e...", "started_at": "20261223_132741" }
  ],
  "snapshot_source": { "evidence_dir": "...", "description": "..." },
  "message_examples": [ { "step": 1, "title": "...", "fields": [...] } ],
  "generated_at": "2026-12-23T05:41:27+00:00"
}
```

- `mode`：`fixed`（修复模式）或 `experiment`（任一脆弱开关开启）。
- `attack_results`：来自仓库内只读快照；快照缺失时为空数组（前端显示“待测”）。

## 错误码

| 错误码 | HTTP 状态 | 含义 |
|---|---|---|
| `INVALID_REQUEST` | 400 | 参数缺失、类型错误、非法十六进制或越界标量 |
| `UNKNOWN_TERMINAL` | 404 | 终端不存在 |
| `DUPLICATE_TERMINAL` | 409 | 终端重复注册 |
| `DUPLICATE_COMMITMENT` | 409 | 承诺 R 已被使用（重放/复用） |
| `UNKNOWN_SESSION` | 404 | 会话不存在 |
| `SESSION_EXPIRED` | 410 | 会话已过期 |
| `SESSION_USED` | 409 | 会话已被消费（重放） |
| `TERMINAL_MISMATCH` | 403 | 终端与会话绑定不符 |
| `INVALID_PROOF` | 401 | 验证失败 |
| `INTERNAL_ERROR` | 500 | 内部错误 |

错误响应示例：

```json
{ "error": "SESSION_USED", "message": "session has already been used" }
```
