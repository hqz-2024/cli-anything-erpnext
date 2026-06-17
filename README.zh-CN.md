# ERPNext CLI 中文部署说明

本仓库包含两部分：

- 本地 ERPNext Docker 服务，默认访问地址是 `http://localhost:8090`
- `cli-anything-erpnext` Python CLI，让 AI agent 通过真实 Frappe HTTP API 操作 ERPNext

CLI 支持 JSON 输出、`--dry-run` 预演、通用 DocType 操作，以及面向单个岗位/单个环节的 `flow` 工作流命令。

## 当前机器状态

这台机器上，CLI 已经以 editable 模式部署：

```powershell
python -m pip show cli-anything-erpnext
```

应看到类似输出：

```text
Name: cli-anything-erpnext
Editable project location: C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
```

本地 ERPNext 默认信息：

```text
地址: http://localhost:8090
用户: Administrator
密码: admin
```

全局 agent skill 已同步到：

```text
C:\Users\bestarc\.agents\skills\cli-anything-erpnext\SKILL.md
```

## 前置依赖

全新部署前，先准备：

- Docker Desktop，带 Docker Compose
- Python 3.10 或更新版本
- Git
- Windows PowerShell

检查命令：

```powershell
docker compose version
python --version
git --version
```

## 一、部署本地 ERPNext

进入仓库根目录：

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli
docker compose up -d
```

这个 `compose.yaml` 会启动：

- ERPNext v16
- MariaDB
- Redis
- worker 队列
- scheduler
- websocket
- frontend，映射到本机 `8090` 端口

查看容器：

```powershell
docker ps
```

重点确认这些容器在运行：

```text
erpnext_cli-frontend-1    0.0.0.0:8090->8080/tcp
erpnext_cli-backend-1
erpnext_cli-db-1          healthy
erpnext_cli-redis-cache-1
erpnext_cli-redis-queue-1
```

浏览器打开：

```text
http://localhost:8090
```

首次启动时，`create-site` 服务会创建默认站点，管理员密码是 `admin`。

## 二、安装 CLI

进入 CLI harness 目录：

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -m pip install -e .
```

验证命令入口：

```powershell
cli-anything-erpnext --help
cli-anything-erpnext --help | Select-String -Pattern "flow"
```

应看到：

```text
flow      Run role-scoped ERPNext workflow helpers.
```

这里使用 editable 安装模式。也就是说，`cli-anything-erpnext` 命令会直接指向当前仓库源码。之后如果只是改 Python 代码，一般不需要重新安装；如果改了 `setup.py`、依赖或 console entry point，再执行一次：

```powershell
python -m pip install -e .
```

## 三、配置 CLI 登录

创建或刷新本地 profile：

```powershell
cli-anything-erpnext --json auth login --url http://localhost:8090 --user Administrator --password admin --profile local
```

验证当前登录用户：

```powershell
cli-anything-erpnext --json auth whoami
cli-anything-erpnext --json site status
```

正常情况下应返回：

```text
user: Administrator
reachable: true
```

默认 profile 配置文件在：

```text
%USERPROFILE%\.erpnext-cli\config.json
```

如果你想隔离测试 profile，可以临时设置 `ERPNEXT_CLI_HOME`：

```powershell
$env:ERPNEXT_CLI_HOME = "C:\Temp\erpnext-cli-home"
cli-anything-erpnext --json auth login --url http://localhost:8090 --user Administrator --password admin --profile local
Remove-Item Env:\ERPNEXT_CLI_HOME
```

## 四、部署 Agent Skill

其他 AI agent 主要通过 `SKILL.md` 理解如何使用这个 CLI。需要保持三份 skill 内容一致：

```text
skills\cli-anything-erpnext\SKILL.md
erpnext\agent-harness\cli_anything\erpnext\skills\SKILL.md
C:\Users\bestarc\.agents\skills\cli-anything-erpnext\SKILL.md
```

如果仓库里的 skill 更新了，用下面命令同步到全局环境：

```powershell
$src = "C:\Users\bestarc\Desktop\erpnext-cli\skills\cli-anything-erpnext\SKILL.md"
$dstDir = "C:\Users\bestarc\.agents\skills\cli-anything-erpnext"
New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
Copy-Item -LiteralPath $src -Destination (Join-Path $dstDir "SKILL.md") -Force
```

检查三份文件哈希是否一致：

```powershell
Get-FileHash C:\Users\bestarc\Desktop\erpnext-cli\skills\cli-anything-erpnext\SKILL.md
Get-FileHash C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness\cli_anything\erpnext\skills\SKILL.md
Get-FileHash C:\Users\bestarc\.agents\skills\cli-anything-erpnext\SKILL.md
```

## 五、部署后冒烟测试

基础连通性：

```powershell
cli-anything-erpnext --json site status
cli-anything-erpnext --json doctype schema Customer
cli-anything-erpnext --json doc list Customer --fields "[`"name`",`"customer_name`"]" --limit 5
```

测试 `flow` dry-run。PowerShell 下建议把 JSON 写入文件，不要直接内联复杂 JSON：

```powershell
$rates = "C:\Temp\rates.json"
[System.IO.File]::WriteAllText($rates, '{"CELL-001":12.5}', [System.Text.UTF8Encoding]::new($false))

cli-anything-erpnext --json --dry-run flow purchase-order create-from-bom BOM-SMOKE `
  --supplier "Battery Supplier" `
  --company "Demo Company" `
  --schedule-date 2026-06-30 `
  --qty 1 `
  --warehouse "Stores - DC" `
  --item-rates $rates
```

正常返回应包含：

```text
ok: true
command: flow.purchase_order.create_from_bom
data.dry_run: true
data.next.command_template: cli-anything-erpnext --json flow purchase-receipt receive-from-po ...
```

## 六、运行测试

进入 harness 目录：

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -B -m pytest cli_anything\erpnext\tests -v
```

验证安装后的真实命令入口，而不是只验证源码 import：

```powershell
$env:CLI_ANYTHING_FORCE_INSTALLED = "1"
python -B -m pytest cli_anything\erpnext\tests\test_full_e2e.py::TestCLISubprocess::test_help_displays_command_groups -v -s
Remove-Item Env:\CLI_ANYTHING_FORCE_INSTALLED
```

输出里应该出现：

```text
[_resolve_cli] Using installed command: ...\cli-anything-erpnext.EXE
```

## 七、远程 ERPNext 部署

远程 ERPNext 不需要改变 CLI 部署方式，只需要换 profile。

推荐使用 API key/secret：

```powershell
cli-anything-erpnext --json auth token `
  --url https://erp.example.com `
  --api-key KEY `
  --api-secret SECRET `
  --profile remote

cli-anything-erpnext --json auth use remote
cli-anything-erpnext --json site status
```

也可以单次命令覆盖 URL：

```powershell
cli-anything-erpnext --json --url https://erp.example.com site status
```

## 八、更新部署

拉取新代码并重新安装：

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli
git pull
cd .\erpnext\agent-harness
python -m pip install -e .
python -B -m pytest cli_anything\erpnext\tests -v
```

如果 `SKILL.md` 有变更，需要重新同步全局 skill，参考“四、部署 Agent Skill”。

## 九、回滚

查看提交记录：

```powershell
git log --oneline -5
```

推荐用普通 revert 生成回滚提交：

```powershell
git revert <commit-to-undo>
cd .\erpnext\agent-harness
python -m pip install -e .
```

如果只是临时测试旧版本，可以 detached checkout：

```powershell
git switch --detach <commit>
cd .\erpnext\agent-harness
python -m pip install -e .
```

测试完回到主分支：

```powershell
git switch master
cd .\erpnext\agent-harness
python -m pip install -e .
```

回滚或切换版本后，重新执行冒烟测试和 skill 哈希检查。

## 十、给 AI Agent 的使用规则

- 根选项必须放在命令组前面：`cli-anything-erpnext --json flow ...`
- 不确定 payload 时先用 `--dry-run`
- 只有用户明确要求提交时才加 `--submit`
- 不要编造业务数据。价格、数量、仓库、客户、供应商、日期必须来自用户或上游系统
- 非 dry-run 的 ERPNext 写操作成功后，应视为已经在服务端提交
- `flow` 是单岗位、单环节命令，不是一键跑完整生产到销售链路的自动化

## 常用 flow 命令

```powershell
cli-anything-erpnext --json flow bom refresh-cost BOM-0001
cli-anything-erpnext --json flow purchase-order create-from-bom BOM-0001 --supplier "Battery Supplier" --company "Demo Company" --schedule-date 2026-06-30 --qty 10 --warehouse "Stores - DC" --item-rates .\rates.json --submit
cli-anything-erpnext --json flow purchase-receipt receive-from-po PUR-ORD-0001 --received-items .\received-items.json --posting-date 2026-06-30 --submit
cli-anything-erpnext --json flow work-order create-from-bom BOM-0001 --company "Demo Company" --qty 10 --wip-warehouse "WIP - DC" --fg-warehouse "Finished Goods - DC" --submit
cli-anything-erpnext --json flow stock-entry transfer-for-manufacture MFG-WO-0001 --qty 10 --source-warehouse "Stores - DC" --target-warehouse "WIP - DC" --submit
cli-anything-erpnext --json flow stock-entry manufacture-complete MFG-WO-0001 --qty 10 --source-warehouse "WIP - DC" --target-warehouse "Finished Goods - DC" --submit
cli-anything-erpnext --json flow sales-order create --customer "Battery Customer" --company "Demo Company" --delivery-date 2026-07-05 --items .\sales-items.json --submit
cli-anything-erpnext --json flow delivery-note deliver-from-so SAL-ORD-0001 --delivery-items .\delivery-items.json --posting-date 2026-07-06 --submit
cli-anything-erpnext --json flow verify document-chain --documents .\chain.json
cli-anything-erpnext --json flow graph document-chain --documents .\chain.json
```
