# StepWhere 代理执行约束

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | 已冻结（随 v1.0，2026-12-21） |
| 写入者 | CODEX |
| 会签 | DS（未单独会签，随 v1.0 冻结） |

本文件面向在 StepWhere 仓库内工作的代理。文件归属与流程以 `docs/COLLAB.md` 为最终依据，本文件只把执行约束写成检查清单。当前处于 P0：应用、服务、评测代码和依赖均未实现，也没有安装。

## 1. 工作根与先决检查

- 工作根是仓库根目录，所有相对路径均从该目录解释。
- 开工前读取 `docs/COLLAB.md`、`docs/BLUEPRINT.md`、`CODEOWNERS` 和本文件。若另一个代理正按任务并行写入某路径，读取其已提交基线，不读取其未提交内容，也不改动其工作区。
- 动手前确认 `git status --short` 与并行写入边界；只修改任务已声明的路径。其他代理已声明的并行路径只记录、不触碰；若路径重叠或归属无法确认，立即停止并报告，不清理他人的工作区。
- 不执行未经授权的 Git 写操作。DS 不执行 Git 写操作；CODEX 仅在协调者授权时暂存和提交。

## 2. 可写路径与禁写路径

### CODEX 可写

- 根目录治理文件：`.gitignore`、`.env.example`、`README.md`、`CODEOWNERS`、`AGENTS.md`。
- `app/**`，但不含 `app/src/fixtures/**`。
- `server/**`，但不含 `server/prompts/**`。
- `eval/harness/**`、`scripts/**`、`docs/reviews/codex/**`。
- `.git/**` 只用于经授权的 Git 操作，不直接编辑内部文件。

### DS 可写

- `app/src/fixtures/**`、`server/prompts/**`、`eval/cases/**`、`docs/contracts/**`、`docs/reviews/ds/**`。
- `docs/**` 中未被 CODEX 路径明确覆盖的部分；每个 `docs/CR/*.md` 文件只归该 CR 的提案人。

### 禁止越界

- 任何代理不得写入 `.env`、真实密钥、个人凭据或未落表的归属路径。
- CODEX 不得修改 DS 路径；DS 不得修改 CODEX 路径。归属变化必须先有获批的 CR，再由对应 owner 修改。
- 不得用“只改一行”、格式化或同步实现为理由越过 `CODEOWNERS`。
- 不得修改评测金标来迁就实现结果；确需变更时先走 CR，并由 DS 更新。

## 3. 计划命令

以下是 P1 的目标命令，**当前尚未实现，均未验证**：

```powershell
# 仓库根目录：后端
python -m uvicorn server.main:app --reload

# 仓库根目录：评测
python eval/harness/run.py

# 另开终端，仓库根目录：前端
cd app
npm run dev
```

执行前必须确认依赖已经按项目文件安装。未安装依赖时不得把命令不可运行误报成产品故障。

## 4. 三条红线

1. 不得擅自修改 `eval/cases/**` 的标签、金标或期望值；此类变更只走 CR 和 DS 写入。
2. 不得硬编码用例答案、按题面文本或题目编号分支，或让实现读取金标冒充诊断结果。
3. 不得生成或提交任何密钥。`.env` 已在 `.gitignore` 首行，真实值只放本地环境变量；只提交空值示例。

## 5. 验收目标

以下均为待实现验收，当前状态为“未验证”：

| 验收项 | 通过标准 |
|---|---|
| 后端存活 | `GET /health` 返回 HTTP 200 |
| 前端主链 | `capture`、`review`、`diagnose`、`retry` 四页路由可切换；`log` 页留到 P2 |
| 离线评测 | `python eval/harness/run.py` 退出码为 0，并产出包含样本数、分母和排除项的报告 |

未实际执行的验收不得写成“通过”。P2 的 Android 构建只有在可用 SDK、JDK、模拟器/设备与固定版本完成实测后才能标记通过。

## 6. 提交与失败输出

- CODEX 产出使用提交前缀 `[cod]`；DS 产出使用 `[ds]`。混合归属不得硬塞进同一提交，除非 CR 明确要求。
- 声明、提交和交接必须列出实际路径；提交前核对 `git diff --name-only` 与 `git status --short`。
- 命令失败时贴出命令、退出码以及真实的 stdout/stderr。环境能力缺失写“未安装/未找到/未验证”，不得推测或改写输出。
