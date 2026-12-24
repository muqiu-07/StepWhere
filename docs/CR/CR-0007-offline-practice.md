# CR-0007 离线演练包与演练题库

| 项目 | 内容 |
|---|---|
| 状态 | 已批准（预批准，R16 直接执行） |
| 提出者 / 执行 owner | DS（内容与规格）；实现由 CODEX 负责 |
| 裁决者 | 负责人 |
| 日期 | 2026-12-24 |
| 开始前实测基线 | `main` @ `5a3064a`，tag `r13`，工作区 clean；`versionCode 13` / `v1.1.0`；CR 到 CR-0006；`docs/materials/` 仅有 `custom-case-and-glossary.md`；`app/src/fixtures/` 有 `demo-case.json`、`glossary.json`；项目计划 v0.9 |
| 本轮性质 | 离线演练包的范围、接口和静态题库规格；DS 写文档与题库，CODEX 写实现；不修改业务契约对象、指标或冻结 Prompt |

## 1. 目标与范围

在**无外网、无域名、无 DeepSeek key、无 Python/Node 环境**的 Windows 上，解压离线包、双击启动器即可连续练习 10 道演练题；手机在同一 Wi-Fi/热点下可用浏览器访问。用于给朋友和评委体验完整七步闭环，不把本地规则或演练记录当作评测证据。

R16 范围包括：

1. 后端环境开关：`STEPWHERE_MODEL_MODE=off|auto|on`（默认 `auto`）；`STEPWHERE_STATIC_DIR` 同源托管前端；`STEPWHERE_PRACTICE_FILE` 将演练题 seed 进运行库。
2. `scripts/offline/launcher.py`、PyInstaller exe 与离线打包/备用启动文件；演练库默认放入用户数据目录，不碰 `eval/cases`。
3. 前端新增 `/practice` 四步演练页；版本 `v1.2.0` / `versionCode 14`。
4. `app/src/fixtures/practice-cases.json` 十题、`docs/offline/quickstart.md`、`docs/materials/feature-roadmap.md`；BLUEPRINT 与项目计划的窄同步。

## 2. 环境开关、托管与种子

### 2.1 `STEPWHERE_MODEL_MODE=off|auto|on`（默认 `auto`）

- `auto`（未设置时）：保持当前模型启用语义——有进程环境 `DEEPSEEK_API_KEY` 时才可走模型，否则本地规则；不改变现有回退与严格校验。
- `off`：模型路径强制禁用；`gateway.model_enabled()` 恒为 False，不读取/不发送 key，不发起模型网络请求，统一走本地规则。离线启动器默认使用 `off`。
- `on`：试图启用模型路径，但**仍需** `DEEPSEEK_API_KEY`；无 key 时不能绕过 key 检查或伪造模型调用。`off` 不能被普通 `--with-model` 以外的路径偷偷覆盖。
- 不修改 `eval/harness` 的 CLI 文件。默认 `auto` 下，harness 的 `--mode local` 仍强制本地、`--mode model` 仍需 key 的既有语义不变；离线演练包不把 harness 纳入运行依赖。模型路径质量和效果仍以既有证据边界为准，不因本开关变成已验证。

### 2.2 `STEPWHERE_STATIC_DIR` 同源托管

- 设置且目录存在时，在后端既有 `/api/**` 路由注册之后挂载静态前端（`StaticFiles(directory=<dir>, html=True)`）；API 路由优先，不被静态回退覆盖。
- 未设置时零变化；不得改变 `/api/health`、`/api/cases` 等现有接口形状。前端 hash 路由的 `/practice` 可由同源静态页加载。
- 后端只绑定本机或局域网；离线启动器用 `127.0.0.1`，`--lan` 才监听 `0.0.0.0`。

### 2.3 `STEPWHERE_PRACTICE_FILE` 演练题 seed

- 仅当该环境变量显式指向有效文件时，在启动时读取 `practice-cases.json` 并写入既有 `cases`/`steps` 表；未设置时默认 `seed_cases()` 行为不变，不自动加载演练题，更不读 `eval/cases` 的 `gold`。
- 每题转成既有 `Case`：`case_id=case_901..case_910`，`source="seed"`，`case_type="main"`，`variant_of_case_id=null`，`active=true`，`tags` 含 `practice` 与 `topic`（如 `["practice","limit"]`），`reference_step_ids` 依报告顺序生成 `step_ref_<数字后缀>_<seq>`（如 `case_901 → step_ref_901_1`）。
- 参考步骤转成既有 `Step`：`owner_type="reference"`、`attempt_id=null`、`source="reference"`、`status="active"`、`seq` 从 1 连续递增、`content` 为原参考步骤文本。
- seed 必须幂等（重复启动不重复插入），不得覆盖既有非演练题；非法项记警告并跳过，缺失/无效的环境文件记警告，不阻断服务启动。不得写入 `gold`、`FirstError` 或学生 k；不产生评测报告。`case_1001+` 自建题与练习记录不受影响。

### 2.4 离线启动器与演练库

- `scripts/offline/launcher.py`（源码运行）与 PyInstaller 构建的 `StepWhere-Offline.exe` 使用同一逻辑：冻结时素材根取 `sys._MEIPASS`，源码时取仓库根；读取 `--lan`、`--port N`、`--no-browser`，可选 `--with-model`。
- 默认端口 8000，占用时顺延至最多 8020；打印实际访问 `http://127.0.0.1:<port>/`（并打开/提示 `/#/practice`）；未传 `--no-browser` 时自动打开浏览器。`--lan` 时绑定 `0.0.0.0` 并打印局域网地址和“同一 Wi-Fi/热点，手机浏览器打开”的提示。
- 默认子进程环境：`STEPWHERE_MODEL_MODE=off`（除非明确 `--with-model`）、`STEPWHERE_STATIC_DIR=<base>/app/dist`、`STEPWHERE_PRACTICE_FILE=<base>/app/src/fixtures/practice-cases.json`、`STEPWHERE_DB_PATH=<用户数据目录>/StepWhere-Offline/stepwhere-practice.sqlite3`；不得设置 `DEEPSEEK_API_KEY`。Windows 用户数据目录用 `%LOCALAPPDATA%`，其他平台用 `~/.stepwhere-offline/`。
- 演练库独立于开发库；首屏必须标明“StepWhere 离线演练 · 本地规则 · 练习数据仅存本机，不计入评测”；Ctrl+C 干净退出。启动器/打包脚本归 CODEX，构建产物放约定的工作区 offline 目录、不提交 APK/exe 到仓库。
- PyInstaller 打包打包 `app/dist`、后端、Prompt、`practice-cases.json` 等运行素材；若打包不可用，只能交付带 `start-offline.bat` 的目录包并如实报告“exe 未产出及原因”，不得写成 exe 已交付。

## 3. practice-cases.json 契约与映射

### 3.1 结构与限制

- 顶层**只允许** `notice`、`cases`；`notice` 固定为：“离线演练示例：非评测夹具，练习记录仅存本机，不计入评测。”
- `cases` 为 10 项，`case_id` 连续 `case_901`–`case_910`；每题**只允许** `case_id`、`topic`、`title`、`stem`、`sample_input`、`reference_steps` 六键。
- `topic ∈ {limit, derivative, integral, series}`；`title` 中性、不透露错误类型/方法/答案；`stem` 是既有题面原文；`sample_input` 是既有错例原文，保留换行（一行一步）；`reference_steps` 是按原顺序的字符串数组，去掉步骤编号前缀，内容逐字与既有 `reference_steps[].content` 相同。
- 文件不得含 `gold`、`first_error`、`k`、`error_type`、`student_k`、学生 k 或答案字段；不用 `case.json` 的外层包装；不写真实身份或可定位个人的信息。
- 只读复制既有题面/错例/参考步骤，不修改 `eval/cases/**` 文本或金标；练习题不是评测夹具，不改写 20 例报告。

### 3.2 定稿映射

| 演练题 | 来源夹具 | topic | 中性 title |
|---|---|---|---|
| `case_901` | `case_001` | limit | 极限练习 1：求极限 |
| `case_902` | `case_004` | derivative | 导数练习 1：闭区间最值 |
| `case_903` | `case_005` | integral | 积分练习 1：计算积分 |
| `case_904` | `case_006` | integral | 积分练习 2：旋转体体积 |
| `case_905` | `case_007` | series | 级数练习 1：判断命题 |
| `case_906` | `case_016` | derivative | 导数练习 2：求导 |
| `case_907` | `case_017` | integral | 积分练习 3：计算定积分 |
| `case_908` | `case_018` | series | 级数练习 2：判断敛散性 |
| `case_909` | `case_019` | derivative | 导数练习 3：求导数 |
| `case_910` | `case_020` | integral | 积分练习 4：计算定积分 |

- 十题逐题核对方法：以 `case_id` 对应原夹具，比较 `stem == case.stem`、`sample_input == student_raw_input`、`reference_steps == [s.content for s in reference_steps]`、题目键集合恰为六键、`topic` 属于枚举、`title` 唯一且中性。已按此方法逐题通过；`case_901–910` 和 `case_1001+` 不冲突；`eval/cases` 未被写。
- `case_901–910` 为 CR-0006 为后续演练预留的号段，本 CR 启用；`source="seed"` 不是 `user_input`，不创建自建题。自建题仍从 `case_1001` 起。

## 4. 前端 /practice 四步

1. **看题**：只展示 10 道演练题；可“填入示例错例”把 `sample_input` 放进可编辑步骤文本；调用既有 `createAttempt` 后展示切分链，可改/删/增；出现“你猜首错在第几步？”步骤 chips（可跳过）。
2. **看诊断**：调用既有 diagnose，并排显示“你猜 k / 系统 k”及猜中/未猜中/系统未发现错误；显示 `first_error.evidence` 与 `hint.hint_text`（MathText 展示，不用 `v-html`）。
3. **重写**：第 k 步前只读，k 及之后可编辑；调用既有 retry，展示 correct/incorrect 与相应证据；不绕过既有锁前和状态约束。
4. **对照自评**：参考步骤默认折叠；三选一“改对了/还差点/没改对”记录并进入下一题（可跳过）。题目可从“给别人练”模式隐藏参考链，改“揭晓参考”按钮显示。

- 题库页显示十题进度、猜中/自评计数、题型分布与用时；进度只写本机 localStorage 键 `stepwhere_practice_v1`，可清空重练；下载的 Markdown/JSON 文件名用 `stepwhere-practice-<日期>`，不含个人标识。
- `/practice` 只做演练体验，不改变现有五个 tab 与七步主链；仍复用既有接口、对象和状态。360px 无横向溢出；有错误/409/400 时行内提示且不丢内容。
- 不要求在线服务或模型 key；若 `/api/cases/case_901` 返回 404，提示“当前后端未加载离线演练题库，请用离线启动器启动”，不得伪造题目或诊断。

## 5. 边界、归属与不改变项

- 不改七步主链、七个业务对象字段、状态机、指标口径、冻结 Prompt、`eval/cases/**` 与金标、`eval/harness` 语义、既有 `p0-model-local`/`p2-final-local`/真人协议等冻结报告。
- 演练记录只落本机用户数据目录的演练库和本机浏览器进度；**不计入 n=20、p0-user-trial、任何评测报告或对外指标**；不写真实身份信息，不联网上传。
- 正式演示仍用在线模型版 APK；离线演练使用本地规则，结果仅供练习，参考步骤为准；不得写成学习效果、学习收益或模型质量证据。
- 归属：`practice-cases.json`、`docs/offline/**`、`docs/materials/**`、`docs/CR/CR-0007-offline-practice.md` 归 DS；`scripts/offline/**`、`server/**`、`app/**` 的实现归 CODEX。`practice-cases.json` 位于既有 `app/src/fixtures/** @ds` 下。CODEOWNERS 由 CODEX 追加 `/docs/CR/CR-0007-offline-practice.md @ds`；DS 本轮不修改 CODEOWNERS、README 或其他代码。

## 6. 窄同步清单（落笔时实测行号）

| 文件 | 改前 → 改后 | 改动 |
|---|---|---|
| `docs/BLUEPRINT.md` | L6 → L6 | 状态行 `CR-0006 窄同步` → `CR-0007 窄同步` |
| `docs/BLUEPRINT.md` | L10 → L10 | 最后更新已是 2026-12-24，保持该日期 |
| `docs/BLUEPRINT.md` | L76（概念小卡段后）→ L77 | §2.4 新增 CR-0007 离线演练包段：无外网/本地规则/同源托管/只存本机/不计评测/正式演示仍在线；写明“离线演练包（v1.2.0）为交付体验，不构成猜想证据” |
| `docs/BLUEPRINT.md` | 原 L250 后 → L253–260（新行 84–91） | §6 文件清单追加 8 项：DS 四文件为“本步已创建”，CODEX 的 launcher、build 脚本、practice-page、R16 报告为“待 R16 落盘” |
| `docs/project-plan.md` | L1、L6、L7、L14 | 标题/版本 v0.9→v1.0；日期 2026-12-22→2026-12-24；L14 追加“离线演练包（v1.2.0）纳入交付范围，仅作本机体验，不计入评测或证据”，并把旧 CR-0006“待实现”改为“R15 已实现”；删掉原句的末句套话以维持字数 |

改后 `docs/project-plan.md` 汉字 **4998**（≤5000，总字符 10518），除 L1、L6、L7、L14 外未改。`docs/BLUEPRINT.md` 仅上述行/段改动。

## 7. 回退、影响与未验证边界

- **回退**：删除 `app/src/fixtures/practice-cases.json`、`docs/offline/quickstart.md`、`docs/materials/feature-roadmap.md`、本 CR；撤销 CODEX 的 `/practice`、环境变量、seed、launcher/打包与版本变更；BLUEPRINT 恢复 L6 的状态与 L10 日期、删除 L77、删除 §6 L253–260；计划书 L1/L6/L7/L14 恢复 v0.9 文本。若只关闭演练，保留代码但不要设置 `STEPWHERE_PRACTICE_FILE`/不启动 launcher；既有 n=20、五页和自建题不受影响。
- **影响面**：新增 `/practice` 静态页面和读取演练题的运行库记录；不改业务对象/字段/状态/指标。练习数据会永久留在用户数据目录，直到用户清理；`case_901–910` 占用保留号段，自建题 `case_1001+` 不变。
- **未验证边界**：本轮仅预批准规格、题库、quickstart 和路线图，离线包/exe/`/practice` 代码尚待 CODEX 实现与验收；不写已构建或已通过。离线规则仅供练习、非评分或人工批改，不保证诊断质量；模型路径效果、真人试验、hint 评分、verify、4.4/4.5、公网 HTTPS 等仍未验证；朋友机器、手机 `--lan` 真机、v1.2.0 APK 真机复测留给负责人/WorkBuddy。演练数据不进任何评测报告，也不构成猜想证据。
