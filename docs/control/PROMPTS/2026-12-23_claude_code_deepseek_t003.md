# T-003 实现提示词（归档）

- 日期：2026-12-23
- 模型/工具：Claude Code（Harness）+ DeepSeek v4 Pro（模型）
- 会话角色：编码会话
- 对应任务卡：T-003 脆弱模式与 A-01/A-02/A-03 异常验证
- 分支/提交：`feat/t003-vulnerability-lab`；`e4affb3`；合并 `d04a8f8`
- 证据：62 passed，覆盖率 93%；A-01/A-02/A-03 修复前 100/100、修复后 0/100；正常认证 100%；原始/汇总数据在 `evidence/attacks/`

## 实际提示词

```text
你是本项目的实现工程师，工作区是当前仓库，使用 WSL2 Ubuntu 22.04 和 ~/.venvs/zk-auth 环境。

先阅读：
- docs/DESIGN.md 的脆弱模式部分
- docs/ATTACK_MATRIX.md
- docs/TEST_PLAN.md
- docs/control/TASK_CARDS.md 的 T-003
- docs/control/DECISIONS.md
- docs/control/HANDOFFS.md

本次只执行 T-003：实现显式、仅实验用的脆弱配置和 A-01/A-02/A-03 三类异常验证脚本，完成修复前后对照实验。不要做 Web UI、Docker、CI，也不要改 docs/control。

必须实现：
1. A-01 重放：固定挑战且缺少一次性消费的实验模式，验证旧认证报文可再次通过；修复模式必须拒绝。
2. A-02 并发会话承诺复用：测试 Prover 在并发会话复用 r，恶意验证者得到两个不同挑战 c1、c2 和响应 s1、s2，计算 x=(s1-s2)(c1-c2)^-1 mod q，验证恢复出的 x 对应真实公钥，并用它冒充终端；修复模式必须阻止。
3. A-03 挑战可预测：弱随机实验模式，使攻击者能在收到挑战前推断 c，并伪造 g^s·y^(-c) 的承诺；修复模式必须拒绝。
4. 脆弱模式必须通过显式实验开关启用，默认配置绝不能启用；在日志中显示实验模式警告。
5. 三类实验各运行至少 100 次（N=100），修复前每类复现率 ≥60%，修复后 ≤5%（目标 0%），同时保持正常认证 100% 成功。
6. 实验必须真实调用协议流程，不能在脚本里硬编码 success；原始数据和汇总 CSV/JSON 写入以下目录：
   /mnt/d/信息安全实践课设代码及报告/evidence/attacks/
7. 保存每次记录：实验配置、样本量、成功数、随机种子/环境、commit。
8. 为脆弱模式和修复模式补充回归测试；修复模式现有测试必须继续通过。

限制：
- 在独立分支 feat/t003-vulnerability-lab 上工作；
- 不修改 docs/control 下的需求、设计、台账和任务卡；
- 不改变 Schnorr 协议、RFC 5114 2048/256 参数、API 字段与错误码；
- 不访问外部网络或真实系统，仅在本地服务/本地库上运行；
- 不提交 `.env`、私钥、数据库和原始证据到 Git。

完成后返回：
1. 分支和 commit hash；
2. 修改/新增文件；
3. 测试命令与结果；
4. A-01/A-02/A-03 修复前后每类的样本数、成功数、成功率和原始数据路径；
5. 是否实现 A-02 的 x 恢复与冒充验证；
6. 未解决问题；
7. 用于 AI 使用台账的摘要（模型、任务、采纳/修改/人工改动）。
```

## 关键输出、人工决策与后续修正

- 新增 `config.py` 的 `LAB_VULN_REPLAY`、`LAB_VULN_PREDICTABLE`、`LAB_VULN_CLIENT_REUSE` 三个默认关闭开关，以及 `vuln.py`、`lab.py` 和 `scripts/attacks/`。
- A-02 实现 `x=(s1-s2)(c1-c2)^{-1} mod q` 恢复私钥并冒充终端，而不只是验证两个会话成功。
- 实验数据保存在 `evidence/attacks/{replay,parallel,predictable,normal}/`，生成 raw/summary CSV 与 JSON。
- 自检发现初版重放实验配置未同时具备固定挑战、放行重复承诺、缺少一次性消费三个条件，补齐后重新跑数据；该问题记录为 E-004。
- 人工复跑三类攻击脚本确认：修复前 100%，修复后 0%，正常认证 100%；T-003 合并到 main。
- 遗留：Storage 唯一约束不跨模式迁移；实验使用独立临时库，T-004 文档中记录限制。
