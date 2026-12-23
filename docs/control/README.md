# 项目控制文件

本目录保存本项目的需求追踪、关键决策、任务卡、会话交接和 AI 协作记录。它不是最终用户文档，而是项目过程控制与证据索引。

## 使用规则

1. 本目录在 Git 仓库内，所有修改随提交留痕。
2. 关键决定必须落盘，不能只留在聊天记录中。
3. 每次使用模型后更新 `AI_USAGE_LEDGER.md`；发现模型输出错误时更新 `MODEL_ERRORS.md`。
4. 编码前在此登记任务卡；编码完成后回填结果、测试和证据路径。
5. `PROMPTS/` 只保存脱敏后的关键提示词和对话摘要，严禁写入 API Key、密码、私钥、token、Cookie 或个人敏感信息。
6. 报告阶段只引用经过验证的数据、代码和测试结果，不引用未验证的模型推测。
7. 原始实验日志、截图、覆盖率、CI 记录放仓库外的 `evidence/`；本目录只保存结论和索引。

## 文件索引

| 文件 | 用途 |
|---|---|
| `PROJECT_STATUS.md` | **压缩版项目进度摘要**；新会话先读这个文件 |
| `REQUIREMENTS_MATRIX.md` | 任务书要求、P1–P8、M1–M6、交付物的逐项追踪 |
| `DECISIONS.md` | 已确认的技术与流程决策、备选方案、理由和验证 |
| `SELECTION.md` | M2 独立方案对比与人工选型记录 |
| `TASK_CARDS.md` | 编码会话的任务卡和完成情况 |
| `HANDOFFS.md` | 会话之间的交接记录 |
| `AI_USAGE_LEDGER.md` | M3 模型使用台账 |
| `MODEL_ERRORS.md` | M4 真实错误案例与修正记录 |
| `PROMPTS/` | 脱敏 prompt 和关键对话摘要 |

## 当前阶段（2026-12-23）

- 环境与工具链：已完成；
- 本地 Git 仓库：已初始化并完成初始提交；
- M2 独立方案：千问与 Kimi 已分别提交，已选定交互式 Schnorr；
- 设计文档：已生成并提交 `docs/DESIGN.md`、`docs/ATTACK_MATRIX.md`、`docs/TEST_PLAN.md`；编码任务卡 T-002–T-006 已写入 `TASK_CARDS.md`；
- 实现：T-002 已合并 main（`c719148`）；T-003 已合并 main（`d04a8f8`）；T-004 编码完成（分支 `feat/t004-product-demo`，commit `dbceb72`，73 passed/1 skipped）；Docker 环境验证待完成；
- 证据：`evidence/attacks/` 有三类实验数据；`evidence/t004_web_console*.png` 有 Web 截图；
- 测试、CI、报告、视频：CI、报告、视频尚未开始。

## 会话分工

- 本对话（DeepSeek Harness）：方向、需求、设计、任务卡、验收与记录；
- 编码会话（Claude Code 为主）：实现、测试、Docker、CI；
- 独立评审会话：方案对比、代码审查、攻击复核；
- 报告会话：基于已验证结果整理报告、图表和视频脚本；
- 人工负责人：运行、复现、决策、核对、提交和答辩。

## 模型计数说明

- 任务书的“模型”按底层模型家族理解，不能把同一模型的多个会话或不同 Harness 当成多个模型。
- Claude Code 只是 Harness；当前它接入的是 **DeepSeek v4 Pro**，与本对话的 DeepSeek 同属 DeepSeek 家族，不新增模型数量。
- 为满足 M1，仍需引入至少两个不同模型家族（例如 Kimi、千问、Codex/OpenAI、真实 Claude 模型等），并在台账中分别记录工具、底层模型和角色。
