# 需求追踪矩阵

状态取值：待开始 / 进行中 / 待验证 / 已完成 / 持续要求。
任何状态变更都必须附证据路径或 Git commit；不能只凭口头判断。

## 一、题目技术要求与量化指标

| ID | 要求 | 验收标准 | 负责人 | 状态 | 证据 |
|---|---|---|---|---|---|
| R-01 | 实现零知识身份认证的注册与验证流程 | 注册、承诺、挑战、响应、验证流程可完整运行 | 编码会话 | 已完成（T-002，已合并 main） | commit 33f1db3；merge c719148；`src/zk_auth/`、`tests/` |
| R-02 | 实现重放、并行会话、挑战可预测三类攻击 | 三类攻击均可复现并有测试脚本 | 编码会话 / 本对话 | 已验证（编码+人工复跑） | commit e4affb3；`scripts/attacks/`、`tests/attacks/`；`evidence/attacks/` |
| R-03 | 验证攻击成功率并修复协议 | 有修复前后对照实验和修复说明 | 编码会话 / 本对话 | 已验证（修复模式拒绝三类异常，正常认证保持 100%） | `evidence/attacks/`；T-003 报告 |
| R-04 | 对比修复前后的性能与安全性 | 性能基准表和安全性分析 | 编码会话 / 报告会话 | 已完成（T-003 安全数据 + T-006 性能数据） | `evidence/attacks/`、`evidence/bench/performance_comparison.md` |
| R-05 | 修复前攻击成功率 ≥60% | 三类攻击分别统计，至少 100 次试验 | 编码会话 | 已验证；A-01/A-02/A-03 均 100/100 | `evidence/attacks/`；commit e4affb3 |
| R-06 | 修复后攻击成功率 ≤5% | 三类攻击分别统计；正常认证仍可成功 | 编码会话 | 已验证；三类均为 0/100，正常认证 100/100 | `evidence/attacks/`；commit e4affb3 |
| R-07 | 给出性能开销数据 | 注册、认证、验证、吞吐、CPU/内存等数据 | 编码会话 | 已完成（T-006，N=1000×3 轮） | `evidence/bench/bench_summary_20261223_181754.json`；`performance_comparison.md` |
| R-08 | 现场机考：给认证交互报文，指出可重放字段 | 能逐字段解释并指出修复点 | 人工负责人 | 待开始 | |
| R-09 | Python/Go 实现 Schnorr 或 zk-SNARK 原型 + 攻击脚本 | 方案选定、代码可运行、版本记录完整 | 编码会话 | 已完成（Python Schnorr 原型 + T-003 攻击脚本，已合并 main） | commit 33f1db3、e4affb3；merge c719148、d04a8f8 |
| R-10 | 产品形态：协议库 + 认证 API + 攻击测试集 | 三部分均存在且可演示 | 编码会话 | 已完成（协议库、API、攻击测试集、Web 控制台、部署与基准） | commit 4f90516；merge 6734acc、4f90516 |

## 二、产品级交付基线 P1–P8

| ID | 要求 | 验收标准 | 负责人 | 状态 | 证据 |
|---|---|---|---|---|---|
| P1 | 一键部署 | `docker compose up` 在干净 Ubuntu 22.04 环境 10 分钟内跑通 | 编码会话 | 进行中（最终端口 1764 已 health 通过；待提交/合并与耗时证据） | 当前 `.env` 部署验证；待补 commit |
| P2 | 配置与密钥分离 | 通过配置文件/环境变量配置，仓库无口令和私钥 | 编码会话 | 已完成（环境变量、`.env.example`、客户端私钥；仓库无 `.env`/数据库/私钥） | commit 4f90516；git 文件检查 |
| P3 | 可调用接口 | ≥1 个 REST API 或 CLI，参数与错误码有文档 | 编码会话 | 已完成（API/CLI 及 `docs/API.md`） | commit 33f1db3、dbceb72；`docs/API.md` |
| P4 | 面向用户的输出 | Web 界面/告警看板/报告导出至少一种 | 编码会话 | 已完成（Web 控制台、报告导出、性能摘要；最终端口 1764 页面正常） | commits dbceb72、4f90516；`evidence/t004_web_console*.png` |
| P5 | 测试 | 单元测试覆盖率 ≥60%，含端到端用例 | 编码会话 | 已完成（77 passed，覆盖率 92%，CI 通过） | commit ecc77bf；`evidence/t005_ci_final.png` |
| P6 | 自动化 | CI（lint/test/build/镜像）通过，有 tag 与 CHANGELOG | 编码会话 | 已完成（feature/main/v0.1.0 的 CI 均通过；tag 与 CHANGELOG 已存在） | `ecc77bf`；tag `v0.1.0`；`CHANGELOG.md`；GitHub Actions |
| P7 | 文档 | README + 用户手册 + 设计说明书（含技术取舍） | 编码会话 / 报告会话 | 进行中（README/INSTALL/USER_GUIDE/API 已生成，待人工审阅） | commit dbceb72；`docs/*.md` |
| P8 | 质量与基准 | 指标达标，提供延迟/吞吐/资源基准表并声明局限 | 编码会话 / 本对话 | 已完成（T-006 基准表、吞吐与 CPU/RSS；声明顺序单客户端和 WSL 局限） | commit 4f90516；`evidence/bench/` |

## 三、多模型协同要求 M1–M6

| ID | 要求 | 当前进展 | 状态 | 证据 |
|---|---|---|---|---|
| M1 | 角色分工：≥3 个不同模型且角色不同 | 已使用三个模型家族：DeepSeek（本对话/计划中的编码）、千问（M2 独立方案，后续多模态/格式辅助）、Kimi（M2 独立方案，后续长文档/报告）；Claude Code 仍是 DeepSeek 家族的 Harness。模型数量已达标，Qwen/Kimi 的长期角色差异需在后续任务固化 | 模型数量达标；角色固化进行中 | `AI_USAGE_LEDGER.md`、`PROMPTS/2026-12-22_qwen_m2.md`、`PROMPTS/2026-12-22_kimi_m2.md` |
| M2 | 方案选型：关键路线由 ≥2 个模型**独立**出方案，人工选定并写《选型对比》 | 千问与 Kimi 已分别提交独立方案；两份方案都推荐交互式 Schnorr。按工作基线选定 Schnorr；Go/Ristretto255 与 Python/2048-256 等取舍见 `SELECTION.md` | 已完成 | `SELECTION.md`；`PROMPTS/2026-12-22_qwen_m2.md`；`PROMPTS/2026-12-22_kimi_m2.md` |
| M3 | 使用台账：时间、模型、任务、输入摘要、采纳/修改/否决、人工改动说明 | 已记录 M2、T-002、T-003 使用；T-004 编码/验收新增 L-014、L-015 | 进行中，后续会话继续追加 | `AI_USAGE_LEDGER.md` |
| M4 | 纠错报告：≥5 个真实模型错误案例（幻觉/API 误用/安全缺陷/过时用法），说明发现与修正 | 已记录 E-001–E-005（E-005 为 T-004 的 `.env`/容器数据卷配置缺陷）；数量达到 5 条，报告阶段需核对证据与修正状态 | 进行中（数量达标） | `MODEL_ERRORS.md` |
| M5 | 禁止事项：不交不理解的模型代码；不伪造台账；漏洞和指标必须人工复现验证 | 持续执行；关键结论由人工运行验证 | 持续要求 | 实验记录、提交记录 |
| M6 | 可追溯：提交脱敏 prompt 和关键对话；Git 提交信息注明 AI 辅助部分 | 已归档 M2 两个独立方案 prompt；已补充 T-002–T-006 的实现/收尾提示词、输出摘要与验收结果；主要提交均注明 AI 辅助 | 已完成（实现提示词已归档） | `docs/control/PROMPTS/2026-12-23_claude_code_deepseek_t00*.md`；Git 提交记录 |

## 四、课程交付与通用要求

| ID | 要求 | 状态 | 证据/备注 |
|---|---|---|---|
| O-01 | Ubuntu 22.04 下一键安装部署包 + 安装说明 | 待开始 | |
| O-02 | 程序运行说明手册（图文并茂，图表编号和标题） | 待开始 | |
| O-03 | 运行视频（本人解说音频，音频下有配套文字） | 待开始 | 约 10 分钟 |
| O-04 | 课程设计报告 Word 版（目录、正文≥30页、图表编号、图表下有说明、不能整页截图） | 待开始 | 需按老师模板 |
| O-05 | 电子版按“学号+姓名”命名提交；打印稿需本人签名 | 待开始 | |
| O-06 | 基于 Web 的 B/S 模式，端口为学号后四位 | 待开始 | |
| O-07 | 60 分钟断网、禁用大模型的现场机考准备 | 待开始 | |
| O-08 | 独立完成、避免报告/截图/代码雷同，遵守 AI 使用规范 | 持续要求 | |

## 五、环境阶段已完成项的证据索引

| 项 | 证据 |
|---|---|
| Ubuntu 22.04.5 + Python 3.10.12 + Git/Docker 版本 | `evidence/env.txt` |
| WSL 发行版在 D 盘、默认发行版正确 | `wsl -l -v` 截图 / 对话记录 |
| WSL interop 正常 | `cmd.exe /c echo interop-ok` 截图 / 对话记录 |
| Docker 可用 | `docker run --rm hello-world` 成功截图 |
| Git 仓库初始化 | 初始提交 `chore: initialize repository` |
| 目录与控制文件骨架 | `repo/docs/control/` |
