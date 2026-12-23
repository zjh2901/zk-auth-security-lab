# 项目状态摘要（压缩版）

更新时间：2026-12-23

用途：这是后续**设计/控制会话**的进度入口。不要在对话里重复环境搭建过程；需要细节时读取仓库文件。

## 1. 项目目标

课程项目：电力终端零知识身份认证协议实现与攻击验证。

要实现：

- 注册与零知识认证流程；
- 重放、并行会话（承诺复用）、挑战可预测三类异常场景的可复现验证；
- 修复协议并验证修复前后安全性和性能；
- 协议库、认证 API、验证测试集、Web 控制台、Docker 部署和测试；
- 达到课程指标：修复前异常场景复现率 ≥60%，修复后 ≤5%，并给出性能数据。

## 2. 已定技术基线（M2 已定稿）

- 协议：交互式 Schnorr；
- 参数：RFC 5114 2048/256 标准素数阶群；
- 语言/环境：Python 3.10.12、WSL2 Ubuntu 22.04.5；
- 服务端：FastAPI + SQLite；
- Prover：Python CLI/协议库，私钥只在客户端；
- 前端：简单 Web 管理控制台/报告导出；
- 部署：Docker Compose 单容器，端口为学号后四位；
- 默认运行修复模式；脆弱模式仅通过显式实验配置开启；
- 已被否决或暂缓：zk-SNARK、Go + ristretto255、secp256k1/Ed25519 曲线实现、浏览器端 Prover。

## 3. 当前进度

已完成：

- WSL2 Ubuntu 22.04、Python 3.10.12、venv、Docker/Compose、Docker 代理和项目目录；
- Git 仓库，分支 `main`；
- 控制文件：需求矩阵、决策记录、AI 台账、模型错误记录、方案选型、任务卡等；
- M1 模型使用：DeepSeek、千问、Kimi 三个模型家族；ChatGPT/Codex 受安全限制，只作后续通用审查；
- M2：千问和 Kimi 分别独立提交方案，均推荐交互式 Schnorr；否决 zk-SNARK；
- M2 记录已提交：commit `4ea400b`；
- 设计文档已生成并提交：commit `dbedcb7`：
  - `docs/DESIGN.md`
  - `docs/ATTACK_MATRIX.md`
  - `docs/TEST_PLAN.md`
- 编码任务卡 T-002–T-006 已写入 `docs/control/TASK_CARDS.md`；
- 交接记录 H-002 已写入 `docs/control/HANDOFFS.md`；
- T-002 已完成并合并 main（merge commit `c719148`）：51 个测试通过，覆盖率 91%；人工复跑 pytest 与 CLI smoke 通过；2 个警告为非阻塞依赖提示；
  - 已实现核心协议库、SQLite 状态、FastAPI 服务、CLI Prover 和测试；
  - `/api/auth/verify` 显式包含 `terminal_id`，已接受并记录 D-014；
  - RFC 5114 参数初次硬编码错误已记录 E-003。
- T-003 已由编码会话完成并合并 main（merge commit `d04a8f8`）：commit `e4affb3`；62 passed，覆盖率 93%；
  - A-01 修复前 100%→修复后 0%；
  - A-02 恢复/冒充 100%→0%；
  - A-03 100%→0%；
  - 正常认证修复前后均 100%；
  - 证据位于 `evidence/attacks/`（raw/summary CSV/JSON，记录 commit e4affb3）；
  - 自检修正的重放定义补充已记录 E-004；
  - 人工复跑通过（2026-12-23 13:27–13:28 新证据）；已合并。
- T-004 已完成并合并 main（merge commit `6734acc`）：77 passed（含 Docker 测试/smoke test）；Web 控制台截图已归档；README/INSTALL/USER_GUIDE/API 文档已落地；修复了 import 时创建默认 DB 的副作用；
  - 带 `.env`、端口=学号后四位 1764 的最终部署已验证：容器 healthy、端口 1764、浏览器页面正常；
  - `.env`/数据卷路径修复已提交；空态提示与 Web 性能摘要仍作为后续小项（性能摘要留待 T-006）。
- T-005 已完成并合并 main（commit `ecc77bf`，tag `v0.1.0`）：77 passed、覆盖率 92%；GitHub Actions 的 lint、test、Docker build 三个 job 在 feature、main、v0.1.0 tag 均通过；`CHANGELOG.md` 已添加；
  - 远端仓库：`https://github.com/zjh2901/zk-auth-security-lab`；CI 截图归档为 `evidence/t005_ci_final.png`。
- T-006 已完成并合并 main（`4f90516`）：77 passed、覆盖率 92%、0 failed、0 skipped；ruff 通过；
  - 基准基于 N=1000×3 轮：register 17.60ms、auth_start 17.95ms、auth_verify 23.36ms、full_auth 41.28ms；修复模式与三种实验脆弱模式差异在 ±3% 内；
  - 微基准与原始/汇总数据位于 `evidence/bench/`；Web 性能摘要已实现；
  - 分支与 main 的 CI 均通过，CI 截图归档为 `evidence/t006_ci_final.png`。
- M4 已有 E-001–E-005 共 5 条真实模型错误记录。
- M6 实现提示词归档已补齐：`docs/control/PROMPTS/2026-12-23_claude_code_deepseek_t002.md` 至 `t006.md`，包含主要提示词、输出摘要、人工决策和验收结果。

## 4. 设计/实现范围状态

T-002–T-006 的技术实现、测试、CI、攻击验证和性能基准均已完成并通过人工/CI 验收。  
本对话范围内不再有待开发的代码任务；课程报告、视频和打印/提交材料不在本对话范围内。

## 5. 会话分工

- **本对话/控制设计会话**：设计、需求解释、关键技术决策、任务卡、验收、台账和记录；
- **原理助教会话**：只讲解原理、代码和答辩问题，不改文件、不做实现；
- **编码会话**（Claude Code + DeepSeek v4 Pro）：按任务卡实现、测试、部署；
- **独立审查/代码审查**：Codex/ChatGPT 仅做通用工程审查；不提供攻击载荷；
- **报告会话**：Kimi 免费版负责长文档/报告；千问可负责截图、多模态和格式核对。

## 6. 需要遵守的约束

- 不重做环境配置，不再讨论代理和 WSL 安装；
- 不改变已定 Schnorr + Python + RFC 5114 2048/256 基线，除非用户明确要求并在 `DECISIONS.md` 追加新决策；
- 三类异常按 [ATTACK_MATRIX.md](../ATTACK_MATRIX.md) 定义：
  - A-01 重放；
  - A-02 并发会话承诺复用；
  - A-03 挑战可预测；
- A-02 必须包含由两个响应恢复 x 的步骤，不能只验证服务端拒绝复用；
- 默认修复模式，脆弱模式不能作为默认配置；
- 每类异常至少 100 次尝试，修复后目标 0%（≤5%）；
- 任何代码修改都不得提交私钥、`.env`、数据库或凭证；
- M4 目前只有环境阶段候选错误，编码/模型评审中发现的真实错误要补充，不编造。

## 7. 先读哪些文件

设计/控制会话开始前按顺序读取：

1. `docs/control/PROJECT_STATUS.md`（本文件）
2. `docs/DESIGN.md`
3. `docs/ATTACK_MATRIX.md`
4. `docs/TEST_PLAN.md`
5. `docs/control/DECISIONS.md`
6. `docs/control/SELECTION.md`
7. `docs/control/TASK_CARDS.md`
8. 代码完成后读取真实源码和测试。

如果无法访问仓库，不需要猜测；先让用户提供上述文件或对应摘要。
