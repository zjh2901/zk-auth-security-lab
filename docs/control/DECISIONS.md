# 关键决策记录

每次决策写清“选了什么、为什么、放弃了什么、如何验证”。环境类决策已完成；协议类决策待 M2 选型后填写。

| ID | 日期 | 决策 | 备选/否决项 | 理由 | 状态与验证 |
|---|---|---|---|---|---|
| D-001 | 2026-12-19 | 使用 WSL2 Ubuntu 22.04.5，发行版数据放在 `D:\WSL\Ubuntu-22.04` | 继续用 Ubuntu 24.04；装在 C 盘 | 任务书要求 Ubuntu 22.04；避免占用 C 盘空间 | 已完成；`wsl -l -v`、`lsb_release -a`、`evidence/env.txt` |
| D-002 | 2026-12-19 | Docker Desktop 使用 WSL2 后端，Docker 数据位置改为 `D:\Docker\data` | 在 Ubuntu 内另装 Docker Engine；保留默认 C 盘数据位置 | 与 WSL 集成方便；集中放在 D 盘 | 已完成；`docker run --rm hello-world` 成功 |
| D-003 | 2026-12-19 | Python 3.10.12，项目虚拟环境放 `~/.venvs/zk-auth` | 使用 Windows Python；使用系统 Python 全局安装；使用 Python 3.12 | 与 Ubuntu 22.04 匹配；隔离依赖；虚拟环境不进 Git | 已完成；`which python`、`python3 -m pip --version` |
| D-004 | 2026-12-19 | 目录分离：源码仓库 `repo/`，报告 `report/`，证据 `evidence/`，视频 `video/`，提交物 `submission/` | 全部放一个文件夹；把报告/视频放仓库内 | 保持 Docker 构建上下文干净；方便打包和盲测 | 目录已建立；初始提交已完成 |
| D-005 | 2026-12-19 | 控制文档放 `repo/docs/control/`，随 Git 管理 | 放仓库外；只保留聊天记录 | 便于跨会话、版本管理和教师核对 M3/M6 | 已创建；待提交 |
| D-006 | 2026-12-19 | 会话分工：本对话负责控制/设计/验收，Claude Code 负责实现，独立模型评审，报告会话使用另一模型；至少 3 个不同模型 | 所有事情用同一个模型；同一个模型开多个会话充当多个模型 | 满足 M1–M6，同时避免上下文污染 | 已确定方案；模型台账持续记录 |
| D-007 | 2026-12-19 | Docker 访问外网使用 v2rayN 的 LAN 混合端口，Docker Desktop 手动代理填 Windows WLAN IP | 用 `127.0.0.1`；用 `host.docker.internal`；用 `DOCKER_CONFIG` 绕过 | 本环境 NAT 模式下 `127.0.0.1` 指向 WSL 自身，`host.docker.internal` 在本机 Docker 引擎中无法解析 | 已验证 `hello-world` 成功；IP/端口变化时需同步修改 |
| D-008 | 2026-12-19 | Git 默认分支设为 `main` | 保留 `master` | 与 GitHub 默认习惯一致 | 已完成；`git branch --show-current` 为 `main` |
| D-009 | 2026-12-19 | Claude Code 当前底层接入的是 DeepSeek v4 Pro；M1 模型计数按 DeepSeek 家族合并，不把它算作独立模型 | 把不同 Harness 或不同 DeepSeek 版本当作多个模型 | 任务书要求模型/角色多样；同一模型家族的不同外壳不能证明多模型协同 | 已明确；仍需引入至少两个不同模型家族（如 Kimi、千问、Codex/OpenAI、真实 Claude 模型） |
| D-010 | 2026-12-19 | 以 Schnorr 交互式认证、标准 2048/256 素数阶群、Python 3.10 + FastAPI + SQLite、Python CLI Prover + Web 控制台、单容器部署作为第一版工作基线 | zk-SNARK；椭圆曲线；Go + Redis；浏览器端 Prover | 在五天工期内能完整演示三类攻击、修复、性能对比和产品交付；实现与讲解成本可控 | M2 已完成；按此基线定稿（见 `SELECTION.md` S-001/S-002/S-003） |
| D-011 | 2026-12-19 | 并行会话攻击采用“脆弱 Prover 复用承诺 r，恶意验证者收集两个挑战并恢复 x”的定义 | 用服务器会话串话/重放来定义并行会话 | 这是 Schnorr 的典型 nonce 复用攻击，能真实恢复私钥并说明会话隔离的重要性 | 已定；报告中需明确攻击者角色和成功判定 |
| D-012 | 2026-12-19 | 默认运行修复模式；脆弱模式仅通过显式配置开启，仅用于攻击实验 | 默认开启脆弱模式或让攻击脚本硬编码成功 | 保证产品默认安全，同时让修复前后实验可复现 | 已定；实现时需加入配置检查和测试 |
| D-013 | 2026-12-22 | 完成 M2：千问与 Kimi 独立方案都推荐 Schnorr；选定交互式 Schnorr，保留 Python 3.10 + RFC 5114 2048/256 标准素数阶群，否定/暂缓 zk-SNARK、Go+Ristretto255、secp256k1/Ed25519 作为当前实现路线 | zk-SNARK；Go；曲线实现 | 两份独立方案均支持 Schnorr；当前 Python/WSL 环境就绪；五天工期下风险最低 | 已完成；见 `SELECTION.md` S-001/S-002/S-003 |
| D-014 | 2026-12-23 | 接受 T-002 的实现口径：`/api/auth/verify` 请求显式包含 `terminal_id`、`session_id`、`s`；服务端仍以会话中保存的终端绑定为准 | 让 verify 只接收 `session_id, s`，由服务端从会话取 terminal_id | 与已有 `TERMINAL_MISMATCH` 错误码和“错误终端”验收用例一致；是不改变协议数学的显式绑定校验 | 已接受；DESIGN.md §6/§8 已同步；T-002 测试覆盖 |
| D-015 | 2026-12-23 | 环境代理已从旧 v2rayN（10830）切换为 FlClash（当前端口 7890，Allow LAN 已开启）；Docker Desktop 手动代理已改到当前 WLAN IP:7890 | 继续用旧 v2rayN 配置；或直接跳过 Docker 验证 | 需要让 Docker 能拉取基础镜像；T-004 验收必须实测一键部署，不能用静态校验替代 | 已解决：带 `.env`、端口=学号后四位 1764 的 `docker compose up --build -d` 和健康检查通过；Web 页面可访问 |

## 待决事项

| 编号 | 问题 | 需要谁参与 | 决策前必须完成的动作 |
|---|---|---|---|
| Q-001 | 选 Schnorr 还是 zk-SNARK | 已由 M2/S-001 解决 | 千问、Kimi 独立方案均推荐 Schnorr；见 D-013 |
| Q-002 | 群参数/曲线选择 | 已由 M2/S-002 解决 | 采用 Python + RFC 5114 2048/256 标准素数阶群；Go/Ristretto255 与曲线方案暂缓 |
| Q-003 | 终端 Prover 是 Python CLI 还是浏览器端实现 | 已由 M2/S-003 解决 | 第一版采用 Python CLI Prover + Web 管理控制台；浏览器 Prover 作为可选增强 |
| Q-004 | 三类攻击的成功判定和样本量 | 本对话 / 编码会话 | 工作基线：三类分别统计，至少 100 次试验，修复前 ≥60%、修复后目标 0%/≤5%；设计冻结前写清定义 |
| Q-005 | 报告模板与格式要求 | 人工负责人 | 向老师确认/获取模板 |

> 规则：Q-001/Q-002 等关键路线在写代码前冻结；任何改变都要在本文件追加新决策，不覆盖旧记录。
