# Prompt 与关键对话留档（M6）

本目录保存脱敏后的关键 prompt、模型回答摘要和人工采纳情况，用于任务书 M6 的可追溯性。

## 已归档文件

- `2026-12-22_qwen_m2.md`：千问 M2 独立方案提示词与复核。
- `2026-12-22_kimi_m2.md`：Kimi M2 独立方案提示词与复核。
- `2026-12-23_claude_code_deepseek_t002.md`：T-002 协议核心实现、参数纠错和接口决策。
- `2026-12-23_claude_code_deepseek_t003.md`：T-003 脆弱模式与三类攻击验证。
- `2026-12-23_claude_code_deepseek_t004.md`：T-004 Web/Docker 实现及 `.env` 收尾修复。
- `2026-12-23_claude_code_deepseek_t005.md`：T-005 测试、CI、tag、CHANGELOG。
- `2026-12-23_claude_code_deepseek_t006.md`：T-006 性能基准、微基准与 Web 性能摘要。
- 对应的验收记录、AI 使用台账和模型错误记录见 `docs/control/` 根目录。

## 命名建议

```text
YYYY-MM-DD_模型名_主题.md
```

例如（仅为格式示例，不是已发生记录）：

```text
2026-12-19_deepseek_environment.md
2026-12-20_claude_protocol-review.md
```

## 记录内容

- 日期、模型、会话角色、对应任务卡/选型编号；
- 脱敏后的 prompt 或关键问题；
- 模型输出的摘要；
- 采纳、修改或否决；
- 人工改动和验证结果；
- 关联的 commit、证据路径或台账 ID。

## 脱敏要求

严禁写入：

- API key、token、Cookie、密码、私钥；
- 学校账号密码、身份证号、手机号、真实住址；
- 未脱敏的完整环境变量、浏览器凭据。

只保留理解与复核所需要的最少信息。
