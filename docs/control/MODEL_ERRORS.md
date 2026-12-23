# 模型错误与纠正记录（M4）

本文件对应任务书 M4，需整理 **≥5 个真实模型输出错误实例**，类型包括：幻觉、API 误用、安全缺陷、过时用法等。每条都要写清“错误是什么、如何发现、如何修正、证据在哪里”。

> 规则：只记录真实发生的错误，不编造。环境阶段的候选案例是否计入 M4 由你在报告阶段确认；建议在编码/协议阶段再补充至少 3 个技术类案例。

## 已记录的候选案例

| ID | 时间 | 模型 | 任务/场景 | 错误输出或行为 | 错误类型 | 如何发现 | 修正方法 | 证据 |
|---|---|---|---|---|---|---|---|---|
| E-001 | 2026-12-19 | DeepSeek Harness | Docker Desktop 代理配置 | 建议在 Docker Desktop 的 Manual proxy 中使用 `http://host.docker.internal:10830`；本环境中 Docker 引擎无法解析该主机名，报 `lookup host.docker.internal: no such host` | 环境/API 用法错误 | `docker run --rm hello-world` 的报错信息 | 改用 Windows WLAN IP 加 v2rayN 混合端口，并确认 Allow LAN | 对话记录；最终 `Hello from Docker!` 截图 |
| E-002 | 2026-12-19 | DeepSeek Harness | Windows PowerShell 代理测试命令 | 给出 Linux 风格 `curl -x` 测试命令，但 Windows PowerShell 的 `curl` 是 `Invoke-WebRequest` 别名，`-x` 被解释为参数错误 | API/用法错误 | PowerShell 报 `Invoke-WebRequest: 找不到与参数名称“x”匹配的参数` | 改在 WSL 中执行 Linux curl，或 PowerShell 中使用 `curl.exe` | 对话截图 |

## 编码/协议阶段待补充（至少 3 条）

| ID | 时间 | 模型 | 任务/场景 | 错误输出或行为 | 错误类型 | 如何发现 | 修正方法 | 证据 |
|---|---|---|---|---|---|---|---|---|
| E-003 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro | T-002 群参数实现 | 模型初次凭记忆硬编码 RFC 5114 群参数，q 非素数、q 不整除 p−1、g^q≠1，不能构成合法素数阶群 | 参数记忆/幻觉错误 | 编码会话的参数校验与测试发现后，改为对照 RFC 5114 §2.3 原文并用脚本核验 | 从 RFC 5114 §2.3 重新获取 p/q/g；核验 q 素数、q | p−1、g^q≡1、g 非单位元；写入 `params.py` 并保留测试 | commit 33f1db3；`params.py`、`test_params.py`；编码会话报告 |
| E-004 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro | T-003 重放脆弱模式 | 初版重放实验配置未一次性齐备“固定挑战 + 放行重复承诺 + 缺少一次性消费”三个条件，按任务验收标准不自洽 | 安全定义/实验设计不完整 | 自检对照 `ATTACK_MATRIX.md` 与 T-003 验收标准发现并补齐 | 补齐三个条件后重新生成实验数据并复跑测试 | commit e4affb3；T-003 报告；`evidence/attacks/replay/` |
| E-005 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro | T-004 Docker/环境配置 | 生成的 `.env.example` 将 `ZK_AUTH_DB_PATH` 设为本地开发路径 `data/zk_auth.db`，而 compose 会用它覆盖容器内的 `/data/zk_auth.db`；按 README 复制 `.env` 后数据库不再落在数据卷，且非 root 容器可能无写权限；静态 Docker 测试未覆盖该组合 | 部署配置/测试覆盖缺陷 | 控制会话在核对 `.env` 与 compose 的变量传递时发现；无 `.env` 时首次启动掩盖了问题 | 待 T-004 修订：让 compose 固定容器内 `/data/zk_auth.db`（或分离变量），补充带 `.env` 的 compose 配置/启动测试并更新文档 | commit dbceb72；`.env.example`、`compose.yaml`、`README.md`、`docs/INSTALL.md` |

## 常见检查点

- 攻击公式、参数或会话绑定是否正确；
- 是否把“实现漏洞”说成“协议安全”；
- 是否使用过时 API、错误的 Docker/Compose/CI 配置；
- 是否遗漏权限、随机数、重放、并发、输入校验等安全要求；
- 是否在报告中给出没有实验数据支撑的结论。
