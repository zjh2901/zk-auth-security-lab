# T-006 实现提示词（归档）

- 日期：2026-12-23
- 模型/工具：Claude Code（Harness）+ DeepSeek v4 Pro（模型）
- 会话角色：编码会话
- 对应任务卡：T-006 性能基准与报告数据
- 分支/提交：`feat/t006-benchmark`；`63efcb7`、`4f90516`；main 快进合并到 `4f90516`
- 证据：77 passed、0 failed、0 skipped；ruff 通过；`evidence/bench/bench_summary_20261223_181754.{json,csv}`、`evidence/bench/performance_comparison.md`、`evidence/bench/micro_bench_20261223_204010.json`；`evidence/t006_ci_final.png`

## 实际提示词

```text
你是本项目的实现工程师，当前在 WSL2 Ubuntu 22.04 中工作，工作区为：

/mnt/d/信息安全实践课设代码及报告/repo

当前 main 已包含 T-005，工作区应干净。不要在 Windows PowerShell 中通过 wsl -d 调用命令；所有命令直接在 WSL 中执行。

先阅读：
- docs/control/TASK_CARDS.md 的 T-006
- docs/TEST_PLAN.md
- docs/DESIGN.md
- docs/ATTACK_MATRIX.md
- 现有 src/zk_auth/、scripts/attacks/、tests/
- README.md

本次只执行 T-006：性能基准与报告数据。不要修改协议数学、API 字段、错误码、脆弱开关语义、Docker 部署方式；不要修改 docs/control；不要写课程报告或视频。

必须完成：
1. 在 scripts/bench/ 新增可重复运行的基准脚本，测量：
   - register；
   - auth start；
   - auth verify；
   - 完整认证（start + verify）。
2. 每项 N=1000、重复 3 轮；启动真实本地 Uvicorn HTTP 服务进行测量，记录请求/响应时延。若某项只能使用 TestClient，必须在结果中明确说明方法、原因和局限。
3. 固定修复模式至少完成四类操作；同时用 T-003 的实验脆弱开关（replay / predictable / client_reuse）对完整认证做性能基线对比。固定模式与脆弱模式都必须记录实际使用的 flags；脆弱模式只能用于实验，不作为默认配置。
4. 每轮使用独立临时 SQLite 数据库，避免历史数据影响；设置足够大的 TTL 防止测量中会话过期。先做预热，预热样本不计入统计。
5. 输出并保存：
   - mean / median / p95 / p99（毫秒）；
   - 吞吐量（requests/s）；
   - 服务进程 CPU 时间和内存占用（说明采集方法）；
   - N、轮次、seed、环境、Python 版本、操作系统/硬件、commit；
   - 每轮原始 CSV/JSON 和汇总 CSV/JSON。
6. 数据写入：
   /mnt/d/信息安全实践课设代码及报告/evidence/bench/
   原始数据必须可复查，不能只保留一个汇总数字。不要编造、复用或复制 T-003 攻击数据当作性能数据。
7. 输出一份修复模式与实验脆弱模式的性能对比结论；结合 T-003 的攻击成功率数据讨论安全性与性能的权衡，但不要篡改 T-003 结果。
8. 如时间允许，可增加一个只读的性能摘要快照（如 `performance_summary.json`）并让 Web 控制台显示性能区块；若无数据则显示“待测”。这是可选项，不得影响 T-006 主验收，也不得硬编码假数据。
9. 运行：
   pytest
   ruff check src tests scripts
   所有现有测试和 lint 必须继续通过。
10. 不提交 .env、私钥、数据库、token；不访问外部网络目标。
11. 在独立分支 feat/t006-benchmark 上工作，完成后 commit。如果 git push 遇到认证或网络问题，只报告一次并保留本地 commit，由人工推送；不要反复重试。
12. 提交信息注明 AI 辅助部分。

完成后返回：
1. 分支和 commit hash；
2. 基准运行命令；
3. 各操作的 mean/median/p95/p99、吞吐量、CPU/内存汇总表；
4. 固定模式与三种实验脆弱模式的完整认证对比；
5. 原始数据与汇总数据路径；
6. pytest 与 ruff 结果；
7. 是否增加 Web 性能摘要；
8. 未解决问题；
9. 用于 AI 使用台账的摘要。
```

## 后续收尾提示词

```text
只做 T-006 的收尾修复，不进入报告、视频，不修改协议、API、Docker 部署方式或 docs/control。

修复：
1. tests/test_docker.py::test_compose_config_resolves_env_file 在 WSL + Docker Desktop 下因 /tmp 路径映射失败。
   把测试用环境文件改到仓库内可被 Docker Desktop 访问的唯一路径（如 REPO_ROOT / ".env.test-<pid>"），
   并在 finally 中清理；不能简单跳过测试。
2. 运行 docker info，确认 Docker Desktop 运行；重新运行完整 pytest，确保不再出现失败的测试，
   并尽量让 Docker smoke test 不再 skipped。
3. 重新运行 ruff check src tests scripts。
4. performance_comparison.md 注明基准实际基于 commit 38553e4；或者重跑基准让证据记录新 commit。
5. “SQLite 10ms/模幂2.15ms”要么补充微基准证据，要么改为推测性表述。
6. 提交修复；不要再把 commit hash 写错。当前实际分支为 feat/t006-benchmark，当前实际 commit 为 63efcb7。
7. 若 push 认证失败，只报告一次并保留本地 commit；不要反复重试。

返回：pytest 结果、ruff 结果、修复后的 commit、push/branch 状态、benchmark 证据 commit 说明。
```

## 关键输出、人工决策与后续修正

- 基准脚本使用真实本地 Uvicorn HTTP 服务，N=1000×3 轮，独立临时 SQLite、预热、顺序单客户端；输出每轮原始和汇总 CSV/JSON。
- 四类操作固定模式与三种脆弱模式的 full_auth 对比；修复/脆弱差异在 ±3% 内。
- 生成微基准证据：sqlite_request_ms=13.30、sqlite_txn_only_ms=4.47、mod_exp_ms=2.03、verify_ms=8.29。
- 增加 Web 性能摘要和只读快照；后续修复 Docker 测试路径后，pytest 为 77 passed、0 skipped。
- 基准证据实际 commit 为 `38553e4`；`63efcb7` 和 `4f90516` 为后续基准/展示/测试提交，核心协议、API、存储路径未改变，已在性能对比文档中说明。
- GitHub Actions 在分支和 main 均通过；T-006 合并到 main 到 `4f90516`。
