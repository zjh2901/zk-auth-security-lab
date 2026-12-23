# 编码任务卡

规则：一卡一目标；编码会话只按任务卡和已冻结设计工作；完成后由人工或控制会话验收并回填。

## 通用模板

```text
任务编号：
日期：
目标：
输入/必读文件：
本次允许修改的文件：
禁止事项：
验收标准：
需要运行的测试/命令：
需要返回的证据：
时间限制：
状态：待开始 / 进行中 / 待验证 / 已完成
结果与 commit：
未解决问题：
```

## T-001：环境与仓库基线（已完成）

- 日期：2026-12-18 至 2026-12-19
- 目标：完成 WSL2 Ubuntu 22.04 开发环境、Python 虚拟环境、Docker 连通、Git 仓库和目录基线。
- 输入/约束：任务书环境要求、五天工期、不占用 C 盘。
- 验收结果：
  - Ubuntu 22.04.5，Python 3.10.12，venv 已激活；
  - `docker run --rm hello-world` 成功；
  - 初始提交存在，分支 `main`；
  - `evidence/env.txt` 已生成。
- 证据：`evidence/env.txt`、对话截图、初始提交 `a78c720`。
- 说明：本卡完成后不再继续折腾环境，进入设计冻结。

## T-002：核心协议与最小认证服务（待开始）

- 日期：2026-12-23
- 目标：按 `docs/DESIGN.md` 实现修复模式的核心协议库、FastAPI 服务、SQLite 状态存储和 Python CLI Prover，完成最小注册/认证闭环。
- 输入/必读：`docs/DESIGN.md`、`docs/ATTACK_MATRIX.md`、`docs/TEST_PLAN.md`、`docs/control/DECISIONS.md`、`docs/control/SELECTION.md`。
- 允许修改：`src/`、`tests/`、依赖配置文件、`.env.example`；不得修改 `docs/control/`。
- 禁止事项：不实现脆弱模式/攻击脚本；不做 Web UI 和 Docker；不修改既定协议、群参数和指标；不提交密钥；不写无法解释的魔法常量。
- 验收标准：
  1. 能生成标准群参数下的密钥并注册公钥；
  2. 正常认证流程通过（start → verify）；
  3. 校验非法公钥/承诺/响应、未知终端、重复终端、错误会话；
  4. 会话一次性、TTL、终端绑定和重复 R 检查有效；
  5. 服务端代码不接触私钥；
  6. 单元测试/API 测试通过。
- 需要运行的测试：`pytest`（含正常认证、非法输入、会话过期/重放/重复 R 等）；使用 `~/.venvs/zk-auth`。
- 需要返回的证据：commit hash、变更文件、测试输出、未解决问题、AI 使用摘要（人工修改/采纳情况）。
- 时间限制：约 0.5–1 天。
- 状态：编码会话实现完成；人工于 2026-12-23 复跑 pytest 和 CLI smoke 均通过；待合并到 main
- 结果与 commit：分支 `feat/t002-core-auth`，commit `33f1db3ccf73f246cae71778994a603a047b69f5`；51 passed，覆盖率 91%；实现协议库、SQLite 状态、FastAPI 服务、CLI Prover 与 19 个变更文件。
- 验收决定：
  - 接受 `/api/auth/verify` 显式带 `terminal_id`，见 D-014；DESIGN 已同步；
  - 默认模块级 `app = create_app()` 会在 import 时创建 `data/zk_auth.db`，属本地开发副作用，T-004 设置数据卷路径时处理；
  - FastAPI/Starlette 的 TestClient 依赖提示为警告，不阻塞 T-002；
  - 参数错误（RFC 5114 初次硬编码错误）已记入 `MODEL_ERRORS.md` 的 E-003。
- 人工复跑：2026-12-23 在 WSL 中执行 `pytest --cov=zk_auth --cov-report=term-missing`，结果 51 passed、总覆盖率 91%；2 个警告为非阻塞依赖提示。
- 人工 CLI smoke：keygen 生成私钥文件（0600，仅客户端）；register 返回 HTTP 201；auth 返回 `success/authenticated: true`。
- 证据：编码会话报告、commit 33f1db3、`src/zk_auth/`、`tests/`、人工 pytest/CLI 截图；建议截图归档到 `evidence/t002_human_verification.png`。

## T-003：脆弱模式与三类异常验证（已验证，待合并）

- 日期：2026-12-23（依赖 T-002）
- 目标：实现显式脆弱配置和 A-01/A-02/A-03 验证脚本，完成修复前后对照实验；生成 `evidence/attacks/` 原始数据。
- 输入/必读：`docs/DESIGN.md`、`docs/ATTACK_MATRIX.md`、`docs/TEST_PLAN.md`、T-002 的实现。
- 允许修改：`src/` 中用于实验模式的部分、`scripts/attacks/`、`tests/attacks/`；不得修改 `docs/control/`。
- 禁止事项：不把脆弱模式设为默认；不硬编码攻击成功；不访问外部目标；不伪造数据；不把测试结果写死。
- 验收标准：
  1. A-01、A-02、A-03 修复前每类复现率 ≥60%；
  2. A-02 包含由两个响应恢复 x 并冒充的步骤；
  3. 修复后每类 ≤5%（目标 0%），正常认证 100% 成功；
  4. 原始数据写入 `/mnt/d/信息安全实践课设代码及报告/evidence/attacks/`；
  5. 日志记录配置、样本量、成功数、种子/环境和 commit。
- 需要运行的测试：攻击脚本、`tests/attacks/`、正常流回归。
- 需要返回的证据：攻击脚本、原始 JSON/CSV、汇总表、commit、测试输出。
- 时间限制：约 1 天。
- 状态：编码会话实现完成；人工复跑 pytest 与三类攻击脚本通过；待合并到 main
- 结果与 commit：分支 `feat/t003-vulnerability-lab`，commit `e4affb3e66f5d9cec732ca6e6649d5d9ebdc770e`；62 passed，覆盖率 93%；新增脆弱开关/攻击脚本/tests；A-01 100%→0%、A-02 恢复/冒充 100%→0%、A-03 100%→0%，正常认证 100%。
- 人工验证：2026-12-23 13:27–13:28 在 WSL 复跑 `python -m scripts.attacks.run_all --n 100 --seed 20261223`；新证据的 A-01/A-02/A-03 修复前均为 100/100，修复后均为 0/100；normal 各模式均为 100/100；全部 summary 的 commit 为 e4affb3。
- 已知限制：Storage 的唯一约束不跨模式迁移，同一 SQLite 库切换脆弱/修复模式需使用独立库；实验已使用独立临时库，T-004 如需可加显式校验。
- 证据：`evidence/attacks/` 下三类实验的 raw/summary CSV/JSON，均记录 commit e4affb3；编码会话报告。

## T-004：Web 控制台、Docker 与部署文档（已实现，待提交合并）

- 日期：2026-12-23（依赖 T-002/T-003）
- 目标：实现简单 Web 管理界面/报告导出，Dockerfile 和 Compose 一键部署，补 README/安装/API 文档。
- 输入/必读：`docs/DESIGN.md`、`docs/control/REQUIREMENTS_MATRIX.md`、T-002/T-003 产物。
- 允许修改：`web/` 或静态资源、Dockerfile、Compose、README/部署文档、必要 API；不得修改 `docs/control/`。
- 禁止事项：不引入 Redis/Kubernetes/TLS 等非必需组件；不在仓库提交 `.env`、私钥；界面不得生成/保存服务端私钥。
- 验收标准：
  1. 单页 Web 控制台可访问，包含：正常认证流程时间线、三类异常修复前后结果卡片、性能/测试摘要、认证报文及可重放字段分析、JSON/HTML 报告导出；
  2. 结果数据必须来自真实 API 或由 T-003 证据生成的快照，并标明数据来源/版本；无数据时显示“待测”，不得硬编码假结果；
  3. 使用静态 HTML/CSS/JS 或服务端模板，不引入 React/Vue/外部 CDN；实验模式需醒目提示，默认修复模式；
  4. `docker compose up --build` 在干净 Ubuntu 22.04 环境 10 分钟内可用；
  5. 端口按学号后四位，健康检查有效，SQLite 数据放数据卷，支持 `ZK_AUTH_DB_PATH`；
  6. 仓库无密钥和 `.env`，`.env.example` 说明配置；
  7. README/安装/用户手册/API 文档足以支持盲测和演示。
- 演示数据建议：将 T-003 的 summary JSON 汇总为仓库内只读快照（或由脚本生成到数据卷），页面显示 commit 与样本量；不要现场运行 100 次实验。
- 需要运行的测试：本地启动、健康检查、一次注册/认证、干净克隆部署演练。
- 需要返回的证据：启动耗时、页面截图、Docker 日志、README、commit。
- 时间限制：约 0.5–1 天。
- 状态：编码完成；Docker 最终端口 1764 与页面已人工验证；待最终提交和合并
- 结果与 commit：分支 `feat/t004-product-demo`，实现提交 `dbceb72b6909d3ed3176e476b48d460d36ffb2ae`；后续 `.env`/数据卷修复和 Docker 测试仍在工作树中待提交；最新测试 77 passed（含 6 个 Docker 测试和 smoke test）；新增 Web 控制台、`/api/report`、T-003 快照、Dockerfile/Compose、README/INSTALL/USER_GUIDE/API 文档；修复了 import 时默认创建 DB 的副作用。
- 人工复验：Docker 容器在最终端口 1764 健康启动，浏览器 `http://localhost:1764/` 正常；pytest 与 CLI 最终复验结果待补。
- Docker 环境：FlClash 已开启 Allow LAN（当前端口 7890），Docker Desktop 手动代理已改到当前 WLAN IP:7890；2026-12-23 最终端口 1764 的 `docker compose up --build -d` 和健康检查通过。
- `.env`/数据卷修复：compose 已固定容器内 `ZK_AUTH_DB_PATH=/data/zk_auth.db`；复制 `.env` 后仍应使用数据卷；该修复和补充测试待提交。
- 证据：`evidence/t004_web_console.png`、`evidence/t004_web_console_with_data.png`；部署截图/耗时待补。
- 未解决问题：空态截图在加载完成后是否显示“待测”仍需确认；Web 页面尚未包含性能/测试摘要，留待 T-006；Storage 跨模式约束限制仍留给后续。

## T-005：完整测试、CI、标签与变更记录（已完成）

- 日期：2026-12-23（依赖 T-004）
- 目标：补齐单元/端到端测试，覆盖率达到 ≥60%；配置 CI（lint/test/build 镜像），创建 tag 和 CHANGELOG。
- 允许修改：`tests/`、CI 配置（如 `.github/workflows/`）、README 测试说明、CHANGELOG、tag；不得修改 `docs/control/`。
- 禁止事项：不通过降低安全测试标准来凑覆盖率；不伪造 CI 结果；不把本地未通过的命令写成已通过。
- 验收标准：覆盖率证据、E2E 证据、CI 流水线通过、tag 和 CHANGELOG 存在。
- 需要返回的证据：覆盖率报告、CI 链接/截图、tag、commit、测试日志。
- 时间限制：约 0.5 天。
- 状态：已完成并合并 main；CI 在 feature、main、v0.1.0 tag 三处均通过
- 结果与 commit：分支 `feat/t005-ci-release`，commit `ecc77bf`；main 已合并到 `ecc77bf`；77 passed，覆盖率 92%；ruff、pytest、Docker build 三个 CI job 通过；tag `v0.1.0`；`CHANGELOG.md` 已添加。
- 远端：`https://github.com/zjh2901/zk-auth-security-lab`；Actions 最新 run 对 `main` 和 `v0.1.0` 均显示成功；CI 截图归档为 `evidence/t005_ci_final.png`。
- 验收记录：覆盖率 92% ≥ 60%；端到端与 Docker 测试包含在 77 passed 中；lint 检查（ruff）CI job 通过；仓库无 `.env`/数据库/私钥；tag 与 CHANGELOG 存在且版本一致。
- 已知非阻塞项：GitHub Actions 对 Node.js 20 的弃用提示；不影响当前 CI。

## T-006：性能基准与报告数据（已完成并合并 main）

- 日期：2026-12-23（依赖 T-004）
- 目标：测量注册、start、verify 和端到端性能；对比修复前后；导出可复现数据。
- 输入/必读：`docs/TEST_PLAN.md`、`docs/ATTACK_MATRIX.md`。
- 允许修改：`scripts/bench/`、报告数据导出代码；数据写入 `evidence/bench/`。
- 禁止事项：不编造数据；不使用明显不同的硬件/负载；不混入故障注入的测试结果。
- 验收标准：N=1000（重复 3 轮）或记录限制；输出 mean/median/p95/p99、吞吐、CPU/内存；包含环境和 commit。
- 需要返回的证据：基准脚本、原始 CSV/JSON、汇总表。
- 时间限制：约 0.5 天。
- 状态：已完成并合并 main；CI 在 feature 与 main 均通过
- 结果与 commit：分支 `feat/t006-benchmark`，提交 `63efcb7`（基准/Web）和 `4f90516`（Docker 测试路径/微基准）；main 已快进到 `4f90516`；CI 的 lint/test/build 三个 job 在分支和 main 均通过。
- 测试：77 passed、0 failed、0 skipped；Docker smoke test 实际运行并通过；ruff 通过。
- 基准：N=1000×3 轮；register 17.60ms、auth_start 17.95ms、auth_verify 23.36ms、full_auth 41.28ms（均值）；修复模式与三种实验脆弱模式的完整认证差异在 ±3% 内；微基准证据 `evidence/bench/micro_bench_20261223_204010.json`。
- 证据：`evidence/bench/bench_summary_20261223_181754.{json,csv}`、各操作/模式原始目录、`performance_comparison.md`；主基准实际基于 commit `38553e4`，收尾提交未改变核心协议/存储/API 路径，已在对比文档中说明。
- Web：性能摘要只读快照 `src/zk_auth/web/static/data/performance_summary.json` 与页面性能区已实现。
- CI 截图：`evidence/t006_ci_final.png`。

> 任务卡由控制会话生成；编码完成后追加结果，不修改已完成任务的目标和验收标准。所有编码任务都在独立分支执行，并在 commit 信息中注明 AI 辅助部分。
