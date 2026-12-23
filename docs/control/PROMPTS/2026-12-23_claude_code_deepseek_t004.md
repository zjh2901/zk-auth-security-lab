# T-004 实现提示词（归档）

- 日期：2026-12-23
- 模型/工具：Claude Code（Harness）+ DeepSeek v4 Pro（模型）
- 会话角色：编码会话
- 对应任务卡：T-004 Web 控制台、Docker 与部署文档
- 分支/提交：`feat/t004-product-demo`；实现 `dbceb72`；修复 `fe4d077`；验收文档 `a4085e5`；合并 `6734acc`
- 证据：77 passed（含 Docker 测试和 smoke test）；最终端口 1764 容器 healthy、页面正常；`evidence/t004_web_console.png`、`evidence/t004_web_console_with_data.png`

## 首轮实现提示词

```text
你是本项目的实现工程师，工作区是当前仓库，使用 WSL2 Ubuntu 22.04 和 ~/.venvs/zk-auth 环境。

先阅读：
- docs/DESIGN.md
- docs/TEST_PLAN.md
- docs/control/TASK_CARDS.md 的 T-004
- docs/control/DECISIONS.md
- docs/control/SELECTION.md
- docs/control/PROJECT_STATUS.md
- evidence/attacks/ 下 T-003 的 summary JSON
- 现有 src/zk_auth/ 代码和测试

本次只执行 T-004：实现单页 Web 演示控制台、Dockerfile/Compose、README/安装文档/用户手册/API 文档。不要实现 T-005 的 CI 或 T-006 的完整性能基准，不要修改 docs/control，也不要改变已冻结的 Schnorr 协议、API 字段、错误码和脆弱实验开关。

具体目标：
1. 单页 Web 控制台，用浏览器可访问，至少包括：
   - 正常认证流程时间线（R → c → s → 验证成功）；
   - 终端注册/会话查询；
   - 三类实验的修复前后摘要卡片（读取真实的 T-003 summary 数据或由它生成的只读快照，标明数据来源和 commit）；
   - 交互报文示例与可重放字段说明；
   - JSON/HTML 报告导出；
   - 无数据时显示“待测”，不能硬编码假结果。
2. 界面使用静态 HTML/CSS/JS 或服务端模板，不引入 React/Vue/外部 CDN；默认显示修复模式；实验模式要有醒目警告。
3. Docker：
   - 单服务 Dockerfile 和 compose；
   - SQLite 使用数据卷，支持 ZK_AUTH_DB_PATH；
   - 端口通过环境变量配置，文档中说明使用学号后四位；
   - healthcheck；容器内非 root（若可行）；
   - 不使用 Redis/Kubernetes/TLS；
   - 仓库不提交 `.env`、私钥、数据库或证据文件；提供 `.env.example`。
4. 修复 T-004 相关的已知问题：
   - 避免应用导入时在仓库内默认创建 data/zk_auth.db 的副作用，数据库路径由配置决定；
   - 脆弱模式不能通过 Web UI 开关，不能作为默认部署配置；文档中写清实验模式只用于本地验证。
5. README、安装说明、用户手册、API 文档：
   - 包含部署步骤、端口、配置变量、演示流程、已知限制；
   - 安装说明能在干净 Ubuntu 22.04 环境按文档执行。
6. 测试：
   - 现有 62 个测试必须继续通过；
   - 增加 Web/API 和 Docker 基本冒烟测试；
   - 不降低安全测试标准。
7. 分支：feat/t004-product-demo；完成后 commit，注明 AI 辅助部分。
8. 完成后返回：
   - 分支和 commit hash；
   - 新增/修改文件；
   - pytest 结果；
   - 服务启动方式、端口和页面截图路径；
   - Docker 干净环境启动耗时；
   - README/安装/API 文档路径；
   - 未解决问题；
   - 用于 AI 使用台账的摘要。
```

## 后续收尾提示词

```text
只做 T-004 收尾修复，不进入 T-005，不修改协议、API 字段、错误码或脆弱开关。

必须修复：
1. .env.example 中 ZK_AUTH_DB_PATH=data/zk_auth.db 与 compose.yaml 的容器数据卷路径冲突。
   要求：执行 `cp .env.example .env` 后，容器内数据库路径仍然必须是 /data/zk_auth.db；
   不要让宿主/本地开发路径覆盖容器内路径。compose 中容器 DB 路径固定为 /data/zk_auth.db 即可。
2. 补充带 .env 的测试或检查：复制 .env、设置一个测试端口后，`docker compose config` 必须显示：
   - ZK_AUTH_DB_PATH: /data/zk_auth.db；
   - 端口映射与设置一致；
   - 脆弱开关默认仍为 0。
   并实际验证容器能启动、健康检查通过、页面可访问。
3. 更新 README.md、docs/INSTALL.md 的配置说明，避免“复制 .env 后数据库路径”的歧义；说明 .env 不入库。
4. 确认空数据时页面加载完成后显示“待测”，不是一直显示“加载中…”；如果代码有问题请修复。
5. 不改 docs/control/；现有测试必须继续通过，补充的测试要覆盖上述配置。
6. 完成后 commit，并返回 pytest 结果、docker compose config 输出、启动/健康检查结果和 commit hash。
```

## 关键输出、人工决策与后续修正

- 实现单页 Web 控制台、`/api/report`、T-003 只读快照、JSON/HTML 导出、Web 性能和报文说明。
- 实现 Dockerfile/Compose、非 root 用户、数据卷、healthcheck 和 `.env.example`。
- 删除模块级 `app = create_app()`，改为 PEP 562 惰性入口，解决 import 时创建默认数据库的副作用。
- 人工验收发现 `.env.example` 的本地 DB 路径会覆盖 Compose 容器路径，构成部署缺陷；修复为 Compose 固定 `/data/zk_auth.db`，补充带 `.env` 的测试。该缺陷记录为 E-005。
- Docker 代理从旧 v2rayN 地址切换到 FlClash 后，最终端口 1764 的 Compose 验证通过；Docker Desktop 代理配置记录为 D-015。
- 最终测试 77 passed（含 Docker 测试和 smoke test）；T-004 合并到 main。
