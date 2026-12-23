# T-005 实现提示词（归档）

- 日期：2026-12-23
- 模型/工具：Claude Code（Harness）+ DeepSeek v4 Pro（模型）
- 会话角色：编码会话
- 对应任务卡：T-005 完整测试、CI、标签与变更记录
- 分支/提交：`feat/t005-ci-release`；`ecc77bf`；main 快进合并；tag `v0.1.0`；验收文档 `38553e4`
- 证据：77 passed、覆盖率 92%；ruff 通过；GitHub Actions 的 lint/test/Docker build 在 feature、main、v0.1.0 均通过；`evidence/t005_ci_final.png`

## 实际提示词

```text
你是本项目的实现工程师，当前在 WSL2 Ubuntu 22.04 中工作，工作区为：
/mnt/d/信息安全实践课设代码及报告/repo

先阅读：
- docs/control/TASK_CARDS.md 的 T-005
- docs/TEST_PLAN.md
- docs/control/DECISIONS.md
- docs/control/PROJECT_STATUS.md
- README.md
- pyproject.toml
- 现有 tests/ 和 Dockerfile/compose.yaml

本次只执行 T-005：完整测试、覆盖率、CI、tag、CHANGELOG。不要实现 T-006 的性能基准，不要修改协议、API、脆弱开关、Docker 部署方式，也不要修改 docs/control。

必须完成：
1. 运行并记录完整测试和覆盖率：
   pytest --cov=zk_auth --cov-report=term-missing
   覆盖率必须 ≥60%；当前基线 77 passed，不能降低或删除已有测试。
2. 选择并实现 lint 检查。建议使用 ruff：
   - 将 ruff 加入开发/测试依赖；
   - 添加合理的 ruff 配置；
   - 修复检查出的真实问题；
   - 不进行无意义的大规模重构，不改变协议行为和 API。
3. 添加 GitHub Actions 工作流（.github/workflows/ci.yml）：
   - 在 push 和 pull_request 时触发；
   - 至少包含 lint、test、build image 三个部分；
   - lint 运行 ruff check；
   - test 运行 pytest ... --cov-fail-under=60，并上传覆盖率报告为 artifact；
   - build 运行 docker build，验证 Dockerfile 可以构建镜像；
   - 不依赖 GitHub Secrets，不推送镜像到远程仓库；
   - 工作流必须能在当前仓库实际运行。
4. 更新 CHANGELOG.md：
   - 按版本记录 T-002 到 T-005 的主要功能、安全行为、测试和部署变更；
   - 与实际代码一致，不编造功能。
5. 创建 Git tag：
   - 标签与项目版本保持一致；可选择 v0.1.0 或 v1.0.0，但 pyproject、README、Web footer、Docker image tag、CHANGELOG 中的版本号必须一致。
6. 更新 README.md 必要的 CI/测试说明和徽章（徽章不是必须，但 CI 运行说明要写清）。
7. 推送分支并让 GitHub Actions 真正运行；如果因 PAT 权限无法推送工作流，向人工报告，不要重复尝试。
8. 确认：
   - git status 干净；
   - 仓库没有 .env、私钥、数据库、token；
   - 既有测试全部通过；
   - Docker 构建成功；
   - CI 运行通过；
   - tag 和 CHANGELOG 存在。
9. 不要修改 docs/control/；完成后 commit 并在提交信息注明 AI 辅助部分。

完成后返回：
1. 分支和 commit hash；
2. lint 命令和结果；
3. pytest 及覆盖率结果；
4. GitHub Actions 运行链接或截图路径；
5. Docker build 结果；
6. tag 名称和 CHANGELOG 路径；
7. 未解决问题；
8. 用于 AI 使用台账的摘要。
```

## 关键输出、人工决策与后续修正

- 新增 `.github/workflows/ci.yml`，包含 lint/test/build 三个 job；test job 使用 `--cov-fail-under=60` 并上传覆盖率 artifact。
- 选择 `ruff` 作为 lint 工具，CI 与本地检查均通过。
- 新增 `CHANGELOG.md`，记录 T-002–T-005 的主要功能和安全行为；版本保持 `0.1.0`，tag 为 `v0.1.0`。
- 77 passed，覆盖率 92%；GitHub Actions 在 feature、main、tag 三处均成功。
- 当前仓库远端：`https://github.com/zjh2901/zk-auth-security-lab`。
- CI 警告为 GitHub Actions 的 Node.js 20 弃用提示，非项目失败。
