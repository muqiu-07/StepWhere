# CR-0001 DS 一次性仓库引导例外

| 项目 | 内容 |
|---|---|
| CR 编号 | CR-0001 |
| 状态 | 已批准，执行中（一次性例外） |
| 提出者 | 项目负责人 |
| 执行者 | DS |
| 会签 | CODEX（待） |
| 日期 | 2026-12-20 |
| 依据 | 负责人本轮明确批准：CODEX 缺席时，DS 一次性完成仓库引导 |
| 长期规则 | 不改变。仓库与 Git 写操作仍归 CODEX，DS 只写规格与内容资产 |

## 1. 背景与失败证据

StepWhere 目标根目录由 DS 按 W1 创建为空目录。在引导前执行只读检查，结果为：

```text
$ git rev-parse --is-inside-work-tree
fatal: not a git repository (or any of the parent directories): .git
exit=128
$ git config --local --list
fatal: --local can only be used inside a git repository
exit=128
$ git log --oneline -3
fatal: not a git repository (or any of the parent directories): .git
exit=128
```

因此，GATE-0 未通过，需先完成仓库初始化，才能写 S3 文档并留下可核验的 Git 证据。

## 2. 例外依据

1. 长期协作规则规定 DS 不执行 Git 写操作，版本库归 CODEX。
2. 负责人明确批准 CR-0001，允许 DS 在 CODEX 缺席时作为一次性的引导例外执行本 CR 列出的操作。
3. 本例外只覆盖本轮 B1–B6 与随后的 `[ds] docs` 提交；不得解释为长期权限变更。

## 3. 允许范围（仅此范围内）

- B1：确认根目录存在且目录中只有 `.gitignore`、`.env.example`、`docs/` 等内容前，先检查目录状态；发现非空且含非 `.git` 文件时停止。
- B2：`git init -b main`，使默认分支为 `main`。
- B3：仅写入仓库本地配置：中性用户名 `StepWhere`、中性本地邮箱、`core.quotepath=false`；禁止 `--global`。
- B4：创建 `.gitignore`、`.env.example` 和本 CR 文档。
- B5：首次提交 `[ds] bootstrap: init repo skeleton (CR-0001)`。
- B6：执行五条 Git 自证命令并保存真实输出。
- 本轮 S3：写入四份 DS 文档并提交 `[ds] docs: collab + data_model + blueprint + review v0`。

## 4. 明确不做

- 不写 `.py`、`.js`、`.vue`、`.html` 等实现文件。
- 不创建或修改 `app/`、`server/`、`eval/`、`scripts/` 下任何文件，本轮也不创建这些目录。
- 不安装依赖、不新增库、不接真实模型、不实现 OCR/登录/同步。
- 不配置远程，不执行 `git push`、`git reset --hard`、`rm -rf`，不改写历史。
- 不提交任何密钥；`.env` 必须被忽略，`.env.example` 只保留空值。
- 不在文档或提交者信息中出现校名、学院、姓名、学号、个人邮箱或手机号。

## 5. 验收标准

- 仓库位于 `StepWhere`，分支为 `main`，存在首个提交。
- 本地 Git 身份为中性值，配置中无真实姓名或真实邮箱。
- `git status --short` 为空；`git diff --name-only` 在交接时为空。
- `git ls-files` 只含 CR-0001 允许的文件，且不含 `.env`。
- 本 CR 在首次 `git init` 之前落盘。
- B6 五条命令均返回成功且输出可复核。

## 6. 交接与失效

- 引导完成后，本 CR 的一次性 Git 写权限自动失效；后续 Git 写操作回到 CODEX 归属。
- CODEX 会签后，本 CR 作为引导记录保留；不删除、不改写历史。
- 若任一验收未通过，DS 停止后续写入并报告卡点，不使用破坏性命令掩盖问题。
