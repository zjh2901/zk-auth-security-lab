# AI 使用台账（M3）

本文件对应任务书 M3。每次使用模型后追加记录，至少包含：时间、模型、任务、输入摘要、采纳/修改/否决、人工改动说明、证据或提交。

> 规则：本表只记录真实使用；不要补写未发生的使用。编码会话、独立评审会话和报告会话的记录必须继续追加。  
> 当前已实际使用的底层模型家族有三个：DeepSeek（本对话的 DeepSeek Harness）、千问（M2 独立方案，免费网页版）、Kimi（M2 独立方案，免费网页版）。计划中的 Claude Code 是 Harness，底层接入 DeepSeek v4 Pro，仍属 DeepSeek 家族，**不能作为第二个模型计量**。ChatGPT/Codex（OpenAI 家族）因限制未参与安全方案部分，仅可作后续通用代码审查。

| ID | 时间 | 模型/工具 | 会话/角色 | 任务 | 输入摘要 | 输出与实际采用 | 人工改动 | 证据/commit |
|---|---|---|---|---|---|---|---|---|
| L-001 | 2026-12-18 至 12-19 | DeepSeek Harness | 本对话 / 总控 | 研读任务书，解析题目 21 的要求、交付物和评分约束 | 任务书全文、题目表第 21 行 | 输出需求拆解、风险分析、五日节奏建议；采纳作为项目计划输入 | 你确认只有五天并选择优先保核心指标与交付物 | 本对话；`docs/control/REQUIREMENTS_MATRIX.md` |
| L-002 | 2026-12-18 至 12-19 | DeepSeek Harness | 本对话 / 环境排查 | 解决 Ubuntu 版本、WSL 安装位置、WSL interop、Docker 凭据助手和 Docker 代理问题 | 多张 WSL/PowerShell/Docker 截图与报错：`exec format error`、`lookup host.docker.internal`、Docker Hub 连接超时等 | 输出排查顺序和修复建议；部分采纳、部分修改后采用：最终使用 Windows WLAN IP 配置 Docker Desktop 手动代理，升级 WSL 后启用 interop | 你实际执行命令、核实版本、重启 WSL/Docker Desktop；根据实际输出修正路径和 IP | `evidence/env.txt`；`docker run --rm hello-world` 成功截图；`cmd.exe /c echo interop-ok` 输出 |
| L-003 | 2026-12-19 | DeepSeek Harness | 本对话 / 工程基线 | 设计项目目录，创建 `.gitignore`、`.gitattributes`，初始化 Git 并建立控制文件模板 | 工作目录为空、任务书交付物、当前环境信息 | 输出目录结构和配置文件；控制模板已创建，采纳但尚待你提交 | 你执行 `git init`、首次提交并调整分支为 `main`；如后续修改以你的确认为准 | 初始提交 `a78c720`；`repo/docs/control/` |
| L-004 | 2026-12-19 | DeepSeek Harness | 本对话 / 协作设计 | 设计多模型会话分工与控制文件结构 | 任务书 M1–M6、你提出的三会话计划 | 输出“本对话总控、Claude Code 实现、独立评审、报告会话”的分工建议；采纳中 | 你确认使用控制目录；模型数量和第三方评审待落实 | `docs/control/README.md`、`DECISIONS.md` |
| L-005 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro（模型） | 编码会话 / T-002 | 按 T-002 实现核心协议库、SQLite 会话、FastAPI 服务、CLI Prover 与测试 | docs/DESIGN.md、ATTACK_MATRIX.md、TEST_PLAN.md 及控制文件 | 已实现并提交（commit 33f1db3）；51 passed，覆盖率 91%；verify 请求增加 terminal_id；AI 初次凭记忆写错 RFC 5114 参数后通过脚本核验修正 | 人工于 2026-12-23 复跑 pytest：51 passed、覆盖率 91%、2 个非阻塞警告；人工 CLI smoke 通过（register 201、auth success）；合并待完成；verify 额外字段已接受（D-014）；默认 DB 路径副作用留待 T-004 | commit 33f1db3；`src/zk_auth/`、`tests/`；编码会话报告；人工 pytest/CLI 截图 |
| L-006 | 待开始 | ChatGPT/Codex（OpenAI 家族） | 独立审查（计划） | 后续通用代码审查、函数级重构（不参与安全场景方案） | 待填写 | 待开始；模型受政策限制，只做允许的防御/工程任务 | | |
| L-007 | 待开始 | Kimi（免费网页版，已用于 M2） | 报告会话（计划） | 长文档、报告、图表说明与文档整理 | 待填写 | 待开始 | | |
| L-008 | 2026-12-22 | 千问（免费网页版） | 独立新会话 / M2 独立方案评审 | 独立比较 Schnorr 与 zk-SNARK，给出 M2 方案 | 课程要求摘要：注册/认证、三类异常场景、≥60%/≤5%、5天、API/Web/Docker/测试 | 输出完整方案，推荐 Schnorr；原始回答已保存；已用于 M2 对比 | 复核发现：Ed25519 表述需澄清、挑战生成方式前后不一致、并行会话缺少恢复私钥的步骤、样本量偏小；由人工决定是否修订 | `docs/control/PROMPTS/2026-12-22_qwen_m2.md` |
| L-009 | 2026-12-22 | Kimi（免费网页版） | 独立新会话 / M2 独立方案评审 | 独立比较 Schnorr 与 zk-SNARK，给出 M2 方案 | 同 M2 题目提示词；不读取其他模型结论 | 输出完整方案，推荐 Go + 交互式 Schnorr + ristretto255；原始回答已保存；用于 M2 对比 | 复核发现：Go/Ristretto255 方案可作参考，但切换工具链成本高；并行会话验证以“两个会话都成功”为违规，缺少恢复 x 的明确步骤；`T` 摘要字段增加实现量；已记录并供选型使用 | `docs/control/PROMPTS/2026-12-22_kimi_m2.md` |
| L-010 | 2026-12-23 | DeepSeek Harness | 本对话 / 总控 | 按 M2 结果编写设计说明书、异常验证矩阵、测试计划，并拆分 T-002–T-006 编码任务卡 | M2 选型、环境基线、两份独立方案与复核意见 | 输出 `DESIGN.md`、`ATTACK_MATRIX.md`、`TEST_PLAN.md` 和任务卡；待人工审阅和提交 | 待人工审阅；编码会话按任务卡执行 | `docs/DESIGN.md`、`docs/ATTACK_MATRIX.md`、`docs/TEST_PLAN.md`、`docs/control/TASK_CARDS.md` |
| L-011 | 2026-12-23 | DeepSeek Harness | 本对话 / 验收 | 审查 T-002 的实现报告和代码，确认接口偏差并更新设计/任务卡 | commit 33f1db3、51 测试报告、`src/zk_auth/`、`tests/` | 接受 T-002 主体；接受 verify 的 `terminal_id` 字段并记 D-014；记录 RFC 5114 参数错误为 E-003；保留默认 DB/依赖告警给后续任务 | 人工已复跑 pytest 与 CLI smoke 并通过；T-002 已合并 main（c719148）；后续按 T-003 继续 | 本轮文档更新；T-002 分支 commit 33f1db3 |
| L-012 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro（模型） | 编码会话 / T-003 | 实现脆弱模式与 A-01/A-02/A-03 异常验证，生成修复前后数据 | docs/ATTACK_MATRIX.md、TEST_PLAN.md、T-003 任务卡 | 已实现并提交（commit e4affb3）；62 passed，覆盖率 93%；三类恢复/冒充率 100%→0%；未硬编码成功；证据写入 `evidence/attacks/` | 自检补齐重放定义；人工已复跑并通过；合并待完成；Storage 跨模式约束限制待 T-004 处理 | commit e4affb3；`src/zk_auth/`、`scripts/attacks/`、`tests/attacks/`、`evidence/attacks/` |
| L-013 | 2026-12-23 | DeepSeek Harness | 本对话 / 验收 | 审查 T-003 代码、测试报告和证据 JSON，核对统计结果并更新记录 | T-003 报告、commit e4affb3、`evidence/attacks/**/*_summary.json` | 接受 T-003 主体；核对 n=100、修复前 100%、修复后 0%、正常认证 100%；记录 E-004（重放定义自检修正）；保留 Storage 跨模式约束为 T-004 待办 | 人工复跑已完成（2026-12-23 13:27–13:28 新证据）；合并 feat 分支待完成 | 本轮文档更新；T-003 分支 commit e4affb3 |
| L-014 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro（模型） | 编码会话 / T-004 | 实现单页 Web 控制台、`/api/report`、T-003 快照、Docker/Compose、README/安装/用户手册/API 文档 | docs/DESIGN.md、TEST_PLAN.md、T-003 证据、T-004 任务卡 | 已实现并提交（commit dbceb72）；73 passed、1 skipped、2 warnings；Web 截图与文档已产出；import 副作用修复；Docker 镜像构建未完成（代理配置失效） | 人工复验与 Docker 代理环境修复待完成；空态截图需确认 | commit dbceb72；`src/zk_auth/web/`、`scripts/build_snapshot.py`、`Dockerfile`、`compose.yaml`、`docs/*.md` |
| L-015 | 2026-12-23 | DeepSeek Harness | 本对话 / 验收 | 审查 T-004 报告、提交文件、Web 截图与 Docker 产物 | T-004 报告、commit dbceb72、截图、Dockerfile/compose | 接受 Web/文档/测试主体；发现 Docker 环境验证未完成、`.env`/数据卷配置冲突和空态截图问题；Docker 代理改为 FlClash 7890 后已验证最终端口 1764 | 修复工作树待提交；人工 pytest/CLI 与空态最终确认待完成；T-004 合并待完成 | 本轮文档更新；T-004 分支 commit dbceb72 及未提交修复 |
| L-016 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro（模型） | 编码会话 / T-005 | 实现完整测试、ruff、GitHub Actions CI、覆盖率门槛、tag 与 CHANGELOG | T-005 任务卡、TEST_PLAN、现有测试和 CI 产物 | 已提交 ecc77bf；77 passed、覆盖率 92%；CI 三个 job 通过；tag v0.1.0 与 CHANGELOG 落地；远端已推送 | 人工 pytest/CI 证据核对通过；GitHub Actions Node.js 20 弃用提示为非阻塞 | commit ecc77bf；`.github/workflows/ci.yml`、`CHANGELOG.md`；`evidence/t005_ci_final.png` |
| L-017 | 2026-12-23 | DeepSeek Harness | 本对话 / 验收 | 核对 T-005 的 main/tag CI、覆盖率、tag、CHANGELOG 与远端状态 | GitHub Actions 截图、覆盖率表、git 状态 | 确认 T-005 验收通过；main 与 v0.1.0 CI 均绿色；覆盖率 92% | 无阻塞项；后续进入 T-006 | 本轮文档更新；`evidence/t005_ci_final.png` |
| L-018 | 2026-12-23 | Claude Code（Harness）+ DeepSeek v4 Pro（模型） | 编码会话 / T-006 | 实现性能基准、微基准、Web 性能摘要和 Docker 测试路径修复 | T-006 任务卡、T-004/T-005 产物、基准结果 | 已提交 `63efcb7` 和 `4f90516`；77 passed、0 failed、0 skipped；N=1000×3 数据与微基准证据齐备；ruff 通过；Web 性能摘要已实现 | 证据 commit 与基准/收尾 commit 的差异已在对比文档中说明 | commits 63efcb7、4f90516；`scripts/bench/`、`performance_summary.json`、`evidence/bench/` |
| L-019 | 2026-12-23 | DeepSeek Harness | 本对话 / 验收 | 核对 T-006 的 CI、测试、基准数据、微基准与证据 commit 说明 | T-006 报告、`evidence/bench/`、CI 截图 | 确认 T-006 验收通过；main 和 branch 的 CI 均绿色；基准和微基准的可复现证据存在 | 无阻塞项；设计/实现任务 T-002–T-006 完成 | 本轮文档更新；`evidence/t006_ci_final.png` |

## 更新检查清单

- [ ] 每次编码/评审/报告结束后追加新行；
- [ ] 写清模型名与会话角色，不能把同一模型的多个会话算成多个模型；
- [ ] 记录“采纳/修改/否决”，不要把未采纳的建议写成已采用；
- [ ] 用 commit hash、证据路径或文件名关联实际产物；
- [ ] 与最终报告中的 AI 使用章节保持一致。
