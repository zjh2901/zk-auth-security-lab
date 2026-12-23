# zk-auth · 电力终端零知识身份认证演示原型

[![CI](https://github.com/zjh2901/zk-auth-security-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/zjh2901/zk-auth-security-lab/actions/workflows/ci.yml)

交互式 **Schnorr** 零知识身份认证的教学原型：终端（Prover）向服务端（Verifier）
证明自己持有私钥 `x`，全程不发送 `x`。支持终端注册、发起认证、获取挑战、提交响应
与验证，并提供 **单页 Web 演示控制台**、**Docker 一键部署**、**三类异常攻击的修复前后
对照**（重放、并发承诺复用、挑战可预测）。

- 协议：交互式 Schnorr（三条消息：R → c → s）
- 群参数：RFC 5114 2048/256 标准素数阶群（公开参数，运行时不再生成）
- 服务端：Python 3.10 + FastAPI + SQLite
- 前端：静态 HTML/CSS/JS 单页控制台（无框架、无外部 CDN）
- 部署：Docker Compose 单容器，端口为学号后四位
- 默认**修复模式**；脆弱实验模式仅通过环境变量显式开启，仅用于本地攻击验证

> 本仓库是**教学原型**，不宣称达到生产级密码工程安全标准，不涉及真实电力系统。

## 目录

- [快速开始（Docker）](#快速开始docker)
- [快速开始（本地开发）](#快速开始本地开发)
- [配置变量](#配置变量)
- [演示流程](#演示流程)
- [项目结构](#项目结构)
- [测试](#测试)
- [已知限制](#已知限制)
- [文档索引](#文档索引)

## 快速开始（Docker）

```bash
# 1. 复制配置模板（.env 不入库）
cp .env.example .env

# 2. 把端口改为学号后四位（例如 8123）
#    编辑 .env：ZK_AUTH_PORT=8123

# 3. 一键构建并后台启动
docker compose up --build -d

# 4. 查看健康状态
docker compose ps

# 5. 浏览器访问
#    http://localhost:8123        （Web 演示控制台）
#    http://localhost:8123/api/health
```

完整部署与干净 Ubuntu 22.04 盲测步骤见 [docs/INSTALL.md](docs/INSTALL.md)。

## 快速开始（本地开发）

```bash
# WSL2 Ubuntu 22.04 + Python 3.10.12，虚拟环境 ~/.venvs/zk-auth
cd repo
source ~/.venvs/zk-auth/bin/activate        # 或直接使用绝对路径
pip install -r requirements.txt

# 启动服务（默认端口 8000；数据库写到指定路径，不在仓库内产生默认副作用）
ZK_AUTH_DB_PATH=/tmp/zk_auth.db python -m uvicorn zk_auth.api:app --host 127.0.0.1 --port 8000

# 另开终端：生成密钥、注册、认证（CLI Prover，私钥只保存在客户端）
python -m zk_auth.prover keygen   --terminal-id T001 --key-dir /tmp/zk-keys
python -m zk_auth.prover register --terminal-id T001 --key-dir /tmp/zk-keys --url http://127.0.0.1:8000
python -m zk_auth.prover auth     --terminal-id T001 --key-dir /tmp/zk-keys --url http://127.0.0.1:8000
```

CLI 用法与密钥说明见 [docs/USER_GUIDE.md](docs/USER_GUIDE.md)。

## 配置变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `ZK_AUTH_PORT` | `8000` | 服务监听/映射端口，**按学号后四位填写** |
| `ZK_AUTH_DB_PATH` | `data/zk_auth.db` | SQLite 数据库路径，**仅本地开发生效**。Docker 容器内固定为 `/data/zk_auth.db`（挂数据卷），不受 `.env` 影响 |
| `ZK_AUTH_SESSION_TTL` | `120` | 认证会话 TTL（秒） |
| `LAB_VULN_REPLAY` | `0` | A-01 重放脆弱模式（实验开关，默认关闭） |
| `LAB_VULN_PREDICTABLE` | `0` | A-03 挑战可预测脆弱模式（实验开关，默认关闭） |
| `LAB_VULN_CLIENT_REUSE` | `0` | A-02 并发承诺复用脆弱模式（实验开关，默认关闭） |

- 脆弱开关**只能通过环境变量**开启，**不能通过 Web UI 开关**，且**不是默认部署配置**；
  仅用于本地攻击验证实验。
- `ZK_AUTH_DB_PATH` 仅对**本地开发**（直接运行 uvicorn）生效；`docker compose` 部署时
  容器内数据库**固定**写到数据卷 `/data/zk_auth.db`，不会读取 `.env` 中的该值。
- `.env`、私钥、数据库与证据文件均**不入库**；仓库只提供 `.env.example`。

## 演示流程

1. 打开 Web 控制台，顶部显示运行模式（默认绿色“修复模式”）。
2. 「正常认证流程时间线」展示 R → c → s → 验证成功的完整过程。
3. 「三类异常修复前后摘要」读取 T-003 证据只读快照，展示每类修复前/修复后成功率，
   并标明 commit 与样本量（N=100）。
4. 「终端注册 / 会话查询」实时读取 SQLite 状态；无数据时显示“待测”。
5. 「交互报文示例」逐字段说明哪些内容是一次性的、可被重放攻击者盯上的字段。
6. 点击「导出 JSON / 导出 HTML」下载报告。

## 项目结构

```text
src/zk_auth/          协议库、FastAPI 服务、存储、报告聚合
src/zk_auth/web/      单页 Web 控制台静态资源 + T-003 只读快照
scripts/attacks/      A-01/A-02/A-03 攻击验证脚本
scripts/build_snapshot.py  从 evidence 生成快照
tests/                单元 / API / E2E / Web / Docker 测试
docs/                 设计、测试计划、安装、用户手册、API 文档
Dockerfile            compose.yaml  docker-compose 单容器部署
```

## 测试

```bash
# 全部测试 + 覆盖率（阈值 ≥60%，--cov-fail-under 会在不达标时失败）
pytest --cov=zk_auth --cov-report=term-missing --cov-fail-under=60

# 单独运行某类测试
pytest tests/test_web.py                 # Web/API 与导入副作用回归
pytest tests/test_docker.py              # Docker 产物校验 + 可选镜像冒烟（需 daemon）

# 静态检查（lint）
ruff check src tests scripts
```

镜像冒烟测试需要本机 Docker daemon，否则自动跳过；干净环境完整演练见
[docs/INSTALL.md](docs/INSTALL.md)。

### 持续集成（CI）

GitHub Actions 工作流见 `.github/workflows/ci.yml`，在每次 `push` 与 `pull_request` 时运行：

- **lint**：`ruff check src tests scripts`；
- **test**：`pytest --cov=zk_auth --cov-report=term-missing --cov-report=xml --cov-fail-under=60`，并把覆盖率报告（`coverage.xml`）上传为 artifact；
- **build**：`docker build -t zk-auth:ci .`，验证 Dockerfile 可构建镜像（不推送任何镜像，不依赖 GitHub Secrets）。

本地开发依赖安装：`pip install -e ".[test]"`（含 pytest、pytest-cov、httpx、ruff）。
CI 运行状态见仓库顶部徽章或 Actions 页面。

## 已知限制

- 仅本地教学模拟，不代表分布式/生产部署；未启用 TLS。
- 注册为“受控预置/管理员注册”，无私钥持有证明与真实身份审核。
- 使用 RFC 5114 2048/256 标准群，不宣称生产级长期安全。
- 性能基准属于 T-006，本仓库（T-004）不包含完整性能数据。
- 脆弱模式为教学注入的缺陷，不代表真实系统漏洞或协议本身不安全。

## 文档索引

- [安装与部署（干净 Ubuntu 22.04）](docs/INSTALL.md)
- [用户手册](docs/USER_GUIDE.md)
- [API 文档](docs/API.md)
- [设计说明书](docs/DESIGN.md)
- [测试与验证计划](docs/TEST_PLAN.md)
- [攻击验证矩阵](docs/ATTACK_MATRIX.md)
