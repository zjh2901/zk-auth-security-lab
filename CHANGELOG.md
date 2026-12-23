# Changelog

本文件记录 zk-auth（电力终端零知识身份认证演示原型）各版本的主要功能、安全行为、测试与部署变更。
格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [0.1.0] - 2026-12-23

### 主要功能

- 实现交互式 Schnorr 零知识身份认证协议库（`src/zk_auth/params.py`），采用 RFC 5114 2048/256 标准素数阶群，公开参数运行时不再生成（T-002）。
- 实现 FastAPI 服务与 SQLite 状态存储：`POST /api/register`、`POST /api/auth/start`、`POST /api/auth/verify`、`GET /api/terminals`、`GET /api/sessions`、`GET /api/health`（T-002）。
- 实现 Python CLI Prover（`python -m zk_auth.prover` 的 keygen/register/auth），私钥仅保存在客户端，服务端与仓库均不接触私钥（T-002）。
- 实现显式脆弱实验开关（`LAB_VULN_REPLAY` / `LAB_VULN_PREDICTABLE` / `LAB_VULN_CLIENT_REUSE`）与 A-01 重放、A-02 并发承诺复用、A-03 挑战可预测三类攻击验证脚本（`scripts/attacks/`，T-003）。
- 实现单页 Web 演示控制台（纯静态 HTML/CSS/JS，无框架、无外部 CDN）与只读报告聚合 `GET /api/report`（T-004）。
- 新增安装/用户/API 文档（`docs/INSTALL.md`、`docs/USER_GUIDE.md`、`docs/API.md`）。

### 安全行为

- 默认运行**修复模式**：挑战由 CSPRNG 生成；承诺 R 全局唯一（`sessions.commitment` UNIQUE 约束）；会话一次性消费（单事务 + `UPDATE ... WHERE status='pending'` rowcount 兜底）；会话 TTL 与终端绑定校验。
- 脆弱模式仅通过环境变量显式开启，不作为默认部署配置，不通过 Web UI 开关；实验仅用于本地攻击验证。
- 三类异常修复前均可复现、修复后均被阻断：A-01 重放 100%→0%、A-02 承诺复用（含由两次响应恢复私钥并冒充）100%→0%、A-03 挑战可预测 100%→0%；正常认证修复前后均 100%（N=100，种子 20261223）。
- 仓库不提交 `.env`、私钥、数据库或凭证，仅提供 `.env.example`；Docker 容器以非 root 用户 `appuser` 运行。

### 测试

- 单元/API/安全回归/E2E/Web/Docker 测试共 77 项全部通过，覆盖率达到 91.87%（阈值 ≥60%）。
- 测试覆盖正常认证闭环、非法公钥/承诺/响应、未知/错误终端、重复承诺、会话过期/重放/复用、并发“检查—标记使用”不双成功，以及三类脆弱模式的修复前后对照。
- 新增 ruff lint 检查（`ruff check src tests scripts`）并修复真实问题；新增 GitHub Actions CI（`lint` / `test` / `build` 三段流水线）。

### 部署变更

- 新增 `Dockerfile` 与 `compose.yaml` 单容器部署：端口按学号后四位（默认 8000，本地验证 1764）、健康检查、SQLite 数据卷 `zk-auth-data`、非 root 运行。
- 修复 `import zk_auth.api` 时默认在仓库创建 `data/zk_auth.db` 的副作用（改为惰性模块级 `app`）。
- 修复 Docker 容器内数据库路径被 `.env` 本地路径覆盖的问题（容器内固定为 `/data/zk_auth.db`，挂载数据卷；`ZK_AUTH_DB_PATH` 仅对本地开发生效）。
