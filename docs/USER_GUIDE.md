# 用户手册

本手册说明如何使用 **Web 演示控制台** 与 **CLI Prover** 完成终端注册、零知识认证，
以及如何查看三类异常攻击的修复前后结果与导出报告。

## 1. 访问 Web 演示控制台

启动服务后，浏览器打开：

```text
http://localhost:<ZK_AUTH_PORT>
```

页面顶部为模式徽标：

- **修复模式（默认）**：绿色，服务端使用 CSPRNG 挑战、一次性会话、拒绝重复承诺。
- **实验脆弱模式**：红色醒目警告条，仅当通过环境变量开启 `LAB_VULN_*` 时出现。

> 脆弱模式不能通过 Web UI 开关，也不能作为默认部署配置；它只用于本地攻击验证。

## 2. 页面功能

### 2.1 正常认证流程时间线

静态展示三条消息的交互式 Schnorr 流程：

1. 终端提交承诺 `R = g^r mod p`；
2. 服务端签发一次性挑战 `c`；
3. 终端本地计算响应 `s = (r + c·x) mod q`（私钥不出终端）；
4. 服务端核验 `g^s ≡ R · y^c (mod p)` 后认证成功。

### 2.2 三类异常修复前后摘要

读取 T-003 证据生成的**只读快照**，每个攻击卡片展示：

- 修复前（脆弱模式）攻击成功率；
- 修复后（修复模式）攻击成功率；
- 样本量 N、随机种子、数据来源 commit。

数据来源标注在卡片下方；**无快照时显示“待测”**，不会硬编码假结果。

### 2.3 终端注册 / 会话查询

实时读取服务端 SQLite 状态：

- 已注册终端列表（含公钥截断显示）；
- 认证会话列表（status：`pending` / `used`，不含任何私钥）。

无数据时显示“待测”。点击「刷新数据」重新拉取。

### 2.4 交互报文示例与可重放字段

逐字段说明 `R`、`c`、`s`、`session_id`、`terminal_id` 等字段中哪些是一次性的、
攻击者会尝试重放哪些，用于现场机考「指出可被重放利用的字段」。

### 2.5 报告导出

点击右上角：

- **导出 JSON**：下载 `zk-auth-report.json`（模式、攻击结果、快照来源）。
- **导出 HTML**：下载 `zk-auth-report.html`（攻击结果表格）。

## 3. 使用 CLI Prover 完成注册与认证

CLI Prover 模拟终端，私钥只保存在客户端本地文件（默认 `~/.zk-auth/terminals/`），
服务端与仓库均不接触私钥。

```bash
# 1) 生成密钥对并本地保存（keygen 不联网）
python -m zk_auth.prover keygen --terminal-id T001 --key-dir /tmp/zk-keys

# 2) 注册公钥
python -m zk_auth.prover register --terminal-id T001 --key-dir /tmp/zk-keys --url http://127.0.0.1:8123

# 3) 发起一次完整认证（每次生成新的承诺随机数 r）
python -m zk_auth.prover auth --terminal-id T001 --key-dir /tmp/zk-keys --url http://127.0.0.1:8123
```

`auth` 成功会输出：

```json
{
  "status": "success",
  "authenticated": true,
  "session_id": "<64 位十六进制>",
  "terminal_id": "T001"
}
```

密钥文件权限为 `0600`，位于 `--key-dir` 指定的客户端目录；不要把它提交到仓库。

## 4. 三类异常实验（仅本地验证）

攻击脚本位于 `scripts/attacks/`，在独立临时数据库上运行，不污染服务数据：

```bash
# 运行全部三类攻击 + 正常认证对照（各 N=100）
python -m scripts.attacks.run_all --n 100 --seed 20261223
```

结果写入仓库外 `evidence/attacks/`。Web 控制台的摘要来自这些结果的快照，
如需更新快照：

```bash
python -m scripts.build_snapshot \
  --evidence-dir /mnt/d/信息安全实践课设代码及报告/evidence/attacks \
  --output src/zk_auth/web/static/data/t003_summary.json
```

## 5. 注意事项

- 私钥文件、`.env`、数据库文件、证据文件均**不入库**（已加入 `.gitignore`）。
- 切换脆弱/修复模式需使用**独立数据库**（SQLite 唯一约束不跨模式迁移）。
- 服务端不持有任何终端私钥，Web 控制台只做查询与展示，不代替 Prover 计算。
