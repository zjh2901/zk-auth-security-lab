# T-002 实现提示词（归档）

- 日期：2026-12-23
- 模型/工具：Claude Code（Harness）+ DeepSeek v4 Pro（模型）
- 会话角色：编码会话
- 对应任务卡：T-002 核心协议、SQLite 状态、FastAPI 最小服务、Python CLI Prover
- 分支/提交：`feat/t002-core-auth`；`33f1db3`；合并 `c719148`
- 证据：51 passed；覆盖率 91%；T-002 人工 pytest 和 CLI 冒烟通过；`evidence/t002_human_verification.png`、`evidence/t002_human_verification.txt`

## 实际提示词

```text
你是本项目的实现工程师。你正在 WSL2 Ubuntu 22.04 中工作，工作区为：

/mnt/d/信息安全实践课设代码及报告/repo

【执行环境强制要求】
1. 所有命令必须在 WSL2 Ubuntu 22.04 中执行。
2. 使用 Python 3.10.12；测试前先执行：
   source ~/.venvs/zk-auth/bin/activate
3. 如果发现当前 shell 是 Windows PowerShell/CMD、当前目录包含 C:\ 或 D:\、或使用的是 Windows Python，立即停止并报告，不要继续。
4. 不得运行 Windows 的 python、pytest、uvicorn 或 docker 命令。
5. 编码前用 `pwd`、`python --version` 确认真实环境。

【开始前必须阅读】
- docs/DESIGN.md
- docs/ATTACK_MATRIX.md
- docs/TEST_PLAN.md
- docs/control/DECISIONS.md
- docs/control/SELECTION.md
- docs/control/TASK_CARDS.md
- docs/control/HANDOFFS.md

【本次任务】
只执行 T-002：实现修复模式的核心协议库、SQLite 会话状态、FastAPI 最小服务和 Python CLI Prover，完成最小注册/认证闭环。

必须至少完成：
1. 标准群参数与基础运算/校验；
2. 终端密钥生成、注册；
3. 认证开始（提交 R、获得挑战 c 和 session_id）；
4. 认证验证（提交 s、服务端验证等式）；
5. 会话一次性、TTL、终端绑定、重复承诺检查；
6. Python CLI Prover，私钥只在客户端保存；
7. 正常认证、非法输入、异常状态的单元/API 测试。

【限制】
- 不实现脆弱模式、异常验证脚本、Web UI 和 Docker；
- 不修改 docs/control 下的任何文件；
- 不改变 Schnorr 协议、RFC 5114 2048/256 标准参数、会话 TTL 和验收标准；
- 不提交 `.env`、私钥、数据库或任何凭证；
- API 返回结构化 JSON，方便后续 Web 控制台读取，但本次不做前端；
- 如果设计与实现冲突，先停下来报告，不要自行扩大范围；
- 使用独立分支：feat/t002-core-auth；
- 完成后运行测试再 commit，commit 信息注明 AI 辅助部分。

【返回格式】
完成后返回：
1. 分支名和 commit hash；
2. 新增/修改的文件；
3. 运行的测试命令和结果；
4. 正常注册/认证结果；
5. 未解决问题；
6. 用于 AI 使用台账的摘要：模型/任务、采纳/修改/人工改动说明。

只有正常认证、非法输入、会话过期、重复承诺、会话重复使用等测试都通过后，才把 T-002 标记为完成。
```

## 关键输出、人工决策与后续修正

- AI 初次凭记忆硬编码的 RFC 5114 参数被验证脚本发现（q 非素数、q 不整除 p−1、g^q≠1），随后改为 RFC 5114 §2.3 原文并保留参数性质测试；该错误记录为 `MODEL_ERRORS.md` 的 E-003。
- 实现了 `params.py`、`storage.py`、`api.py`、`prover.py`、`schemas.py` 及测试。
- `/api/auth/verify` 额外要求 `terminal_id`，用于落实终端绑定；人工验收接受并记录为 D-014，随后更新 DESIGN。
- 发现模块级 `app = create_app()` 会产生默认数据库副作用，留待 T-004 修复。
- 人工复跑 pytest 和 CLI smoke 均通过；T-002 合并到 main。
