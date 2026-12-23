# 安装与部署说明（Ubuntu 22.04）

本文给出在**干净的 Ubuntu 22.04** 环境中的完整安装与部署步骤，覆盖 Docker 一键部署与
本地开发两种方式，并附「干净环境盲测」步骤与耗时记录方法。

## 1. 环境要求

| 项 | 要求 |
|---|---|
| 操作系统 | Ubuntu 22.04（本项目在 WSL2 Ubuntu 22.04.5 验证） |
| Python | 3.10.12（仅本地开发方式需要） |
| Docker | Docker Engine 或 Docker Desktop + Compose 插件（Docker 方式） |
| 端口 | 学号后四位，例如 `8123`（需确保未被占用） |

## 2. 方式 A：Docker 一键部署（推荐）

### 2.1 安装 Docker（若未安装）

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER   # 之后重新登录，或直接用 sudo 运行 docker
```

验证：

```bash
docker --version
docker compose version
```

### 2.2 部署

```bash
# 进入仓库
cd repo

# 复制配置模板（.env 不入库）
cp .env.example .env

# 设置端口为学号后四位（示例 8123）
sed -i 's/^ZK_AUTH_PORT=.*/ZK_AUTH_PORT=8123/' .env

# 构建并启动
docker compose up --build -d

# 观察健康状态（STATUS 应出现 healthy）
docker compose ps
docker compose logs -f zk-auth
```

> 说明：`.env` 中的 `ZK_AUTH_DB_PATH` 仅对**本地开发**（直接运行 uvicorn）生效；
> Docker 部署时容器内数据库**固定**写到数据卷 `/data/zk_auth.db`，不会读取 `.env`
> 中的该值。因此复制 `.env` 后只需设置 `ZK_AUTH_PORT`，无需（也不应）修改数据库路径。

### 2.3 验证可访问

```bash
curl -s http://localhost:8123/api/health
# 期望输出：{"status":"ok"}

curl -s http://localhost:8123/api/report | python3 -m json.tool | head
# mode 应为 "fixed"
```

浏览器访问 `http://localhost:8123` 打开 Web 演示控制台。

## 3. 方式 B：本地开发（Python 虚拟环境）

```bash
cd repo
python3 -m venv ~/.venvs/zk-auth
source ~/.venvs/zk-auth/bin/activate
pip install -r requirements.txt

# 启动服务（数据库写到显式路径，避免仓库内产生默认 data/zk_auth.db 副作用）
ZK_AUTH_DB_PATH=/tmp/zk_auth.db python -m uvicorn zk_auth.api:app --host 0.0.0.0 --port 8123
```

## 4. 干净环境盲测步骤

按 [docs/TEST_PLAN.md](TEST_PLAN.md) §7 执行，用于复现「10 分钟内可用」的交付标准：

1. 准备干净环境（新克隆 / 新容器 / 新数据卷）。
2. `git clone <repo>` 并 `cd repo`。
3. `cp .env.example .env`，设置 `ZK_AUTH_PORT=<学号后四位>`。
4. 记录起始时间，执行 `docker compose up --build -d`。
5. 等待 `docker compose ps` 显示 `healthy`。
6. `curl http://localhost:<端口>/api/health` 返回 `{"status":"ok"}`。
7. 浏览器访问 Web 控制台，执行一次注册 + 认证（见用户手册）。
8. 检查 `docker compose logs zk-auth` 中无任何私钥、无 `.env` 明文内容。
9. 记录从开始到可访问的耗时（目标 ≤10 分钟，含镜像构建）。

### 耗时记录模板

```text
环境：Ubuntu 22.04.x / Docker x.y.z / Python 3.10.12（如适用）
端口：8123
构建开始：HH:MM:SS
健康检查通过：HH:MM:SS
首次可访问 /：HH:MM:SS
总耗时：约 M 分 S 秒
```

## 5. 常见问题

| 现象 | 处理 |
|---|---|
| 端口被占用 | 修改 `.env` 的 `ZK_AUTH_PORT`，重新 `docker compose up -d` |
| 容器无法写数据库 | 确认数据卷 `zk-auth-data` 存在；`docker volume rm zk-auth-data` 后重建（会清空数据） |
| 想完全重置数据 | `docker compose down -v`（删除容器与数据卷）后重新 `up --build` |
| 想临时验证脆弱模式 | 仅本地：`LAB_VULN_REPLAY=1 docker compose up -d`，用完立即 `down` 并清空 |
