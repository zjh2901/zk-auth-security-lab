# 会话交接记录

用于把控制会话的决定和证据传给编码/评审/报告会话，避免依赖聊天记忆。

## H-001：环境与仓库基线交接（已完成）

| 项 | 内容 |
|---|---|
| 日期 | 2026-12-19 |
| 发起会话 | DeepSeek Harness（本对话，控制会话） |
| 接收方 | 人工负责人；后续编码会话/报告会话 |
| 状态 | 已完成 |
| 工作目录 | `D:\信息安全实践课设代码及报告`；WSL 路径 `/mnt/d/信息安全实践课设代码及报告` |
| 仓库 | `repo/`，Git 分支 `main`，初始提交 `a78c720` |
| 环境 | Ubuntu 22.04.5、Python 3.10.12、venv `~/.venvs/zk-auth`、Docker 29.9.3、Compose v5.7.1、WSL 3.0.5 |
| 已完成产物 | 环境配置与验证；`.gitignore`、`.gitattributes`；目录骨架；`evidence/env.txt`；控制文件模板 |
| 未完成/风险 | 尚无应用代码；协议设计未冻结；GitHub 远端/CI 未建立；Docker 代理依赖 v2rayN 的 LAN 模式和当前 WLAN IP；模型台账需补齐其他模型 |
| 下一步 | 先完成 M2 独立方案对比并冻结协议设计；再由控制会话生成 T-002 任务卡 |

## H-002：设计冻结与 T-002 编码任务交接（待开始）

| 项 | 内容 |
|---|---|
| 日期 | 2026-12-23 |
| 发起会话 | DeepSeek Harness（本对话，控制会话） |
| 接收方 | 编码会话（Claude Code + DeepSeek v4 Pro）；人工负责人 |
| 状态 | 待人工确认设计与提交 |
| 工作目录 | `repo/`，WSL 路径 `/mnt/d/信息安全实践课设代码及报告/repo` |
| 已冻结设计 | 交互式 Schnorr；Python 3.10；RFC 5114 2048/256 标准群；FastAPI + SQLite；CLI Prover + Web 控制台；单容器；默认修复模式 |
| 输入文件 | `docs/DESIGN.md`、`docs/ATTACK_MATRIX.md`、`docs/TEST_PLAN.md`、`docs/control/DECISIONS.md`、`docs/control/SELECTION.md`、`docs/control/TASK_CARDS.md` |
| 本次任务 | 仅执行 T-002：核心协议、SQLite 状态、FastAPI 服务和 CLI Prover；不实现脆弱模式、攻击脚本、Web/Docker |
| 禁止事项 | 修改控制文件、改变协议/参数、默认开启脆弱模式、提交密钥、扩展到 UI/Docker |
| 给编码会话的问题 | 如果实现与设计冲突，先报告，不要自行改变协议或指标 |

## 交接模板

```text
交接编号：
日期：
发出方：
接收方：
任务卡编号：
输入文件/证据：
当前状态：
已完成：
未解决：
风险/环境依赖：
下一步动作：
```

## 会话约束

- 编码会话只读控制文件，不擅自修改已经冻结的需求和指标；遇到歧义先返回问题。
- 报告会话只接收已验证的代码、测试、实验数据和台账，不接收未验证推断。
- 控制会话负责把交接结果写入本文件；人工负责人负责最终确认。
