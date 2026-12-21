# CODEX 可行性审查

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | 已冻结（随 v1.0，2026-12-21） |
| 写入者 | CODEX |
| 会签 | DS（未单独会签，随 v1.0 冻结） |
| 审查基线 | `af4acae` 中的 `docs/COLLAB.md` v0 与 `docs/BLUEPRINT.md` v0 |

本审查不把计划当作验证结果。DS 正在并行写入的蓝图、契约、CR 与 `eval/cases/README.md` 未作为本轮输入；本审查只覆盖基线蓝图 §7、已裁决偏差、真实环境输出和本轮文件。

## 1. 环境实测

```text
$ node -v
v24.22.0

$ python --version
Python 3.13.14

$ java -version
java version "21.0.12.1" 2026-08-18 LTS
Java(TM) SE Runtime Environment (build 21.0.12.1+1-LTS-4)
Java HotSpot(TM) 64-Bit Server VM (build 21.0.12.1+1-LTS-4, mixed mode, sharing)

$ npm -v
npm : 无法加载文件 D:\node.js\npm.ps1，因为在此系统上禁止运行脚本。
所在位置 行:2 字符: 1
+ npm -v
+ ~~~
    + CategoryInfo          : SecurityError: (:) []，PSSecurityException
    + FullyQualifiedErrorId : UnauthorizedAccess

$ npm.cmd -v
11.19.1

$ Write-Output "ANDROID_HOME=[$env:ANDROID_HOME]"
ANDROID_HOME=[]

$ Write-Output "ANDROID_SDK_ROOT=[$env:ANDROID_SDK_ROOT]"
ANDROID_SDK_ROOT=[]

$ Write-Output "JAVA_HOME=[$env:JAVA_HOME]"
JAVA_HOME=[]

$ where.exe adb
INFO: Could not find files for the given pattern(s).

$ where.exe emulator
INFO: Could not find files for the given pattern(s).
```

退出码：`node -v`、`python --version`、`java -version` 和 `npm.cmd -v` 为 0；`npm -v`、`where.exe adb` 与 `where.exe emulator` 为 1。

结论边界：Node、Python、Java 可调用；npm 本体存在，但直接运行 `npm` 被执行策略拦截。Android SDK 环境变量为空，`adb` 与模拟器均未找到，因此当前环境视为未安装/未配置，Android 构建、安装和运行均**未验证**。Node 24.22.0 与 Java 21 对拟选 Vite/Capacitor/Gradle 版本的兼容性也**未验证**。

## 2. 蓝图 §7 八项会签

| 项号 | 结论 | 理由 | 一条可执行修正建议 | 证据 |
|---:|---|---|---|---|
| 1 | 需调整 | 在 3 周、单人加两个代理的条件下，P1 已含完整文本链、四页 Web、SQLite、提示链与 harness；P2 再压入 Android、OCR、日志、变式、演示模式和指标验收，范围和外部依赖过重。当前 Android 链路还无法实测。 | 把 P1 出口固定为“文本主链 + 四页 + SQLite + 离线 harness”；P2 先完成至少 20 例回归和日志页；只有 Android 工具链在 P2 首日门禁通过，才保留 OCR/Android，否则转为 P3 可选项并从 P2 验收移出。 | 本轮环境实测；`docs/BLUEPRINT.md` §5 的 3/7/7/6 天与 P1/P2 产出表；P0 尚无实现代码。 |
| 2 | 需调整 | Node、Python、Java 已存在，但直接 `npm -v` 被拦截，Android SDK 根目录为空，`adb` 与 `emulator` 未找到；因此当前无法给出 Android 可构建验收。 | 在任何 P2 Android 承诺前设置工具链门禁：修复 PowerShell 脚本策略或明确使用 `npm.cmd`，安装并定位 Android SDK/平台工具，固定 Capacitor/Gradle 版本，再实跑一次 debug 构建和模拟器安装；未通过前把 Android 项保持“未验证”。 | 本文件 §1 的真实命令与退出码；`where.exe adb`、`where.exe emulator` 均退出 1。 |
| 3 | 需调整 | `CODEOWNERS` 已按要求使用角色占位句柄 `@ds`、`@codex` 并在头部写映射；但 Git 主机不会自动把自定义角色名解析成用户或团队，本地 Git 本身也不强制执行 CODEOWNERS。 | 平台启用前由协调者把两个角色映射为真实用户或组织团队句柄，再用同一映射替换文件中的占位句柄并开启必需审查；在此之前只把本文件视为仓库治理声明，不声称平台保护已生效。 | `CODEOWNERS` 头部映射与路径规则；`docs/COLLAB.md` §3 的逐文件归属表。 |
| 4 | 需调整 | 当前没有 `app/`、依赖锁、Capacitor 配置或已验证的 Android SDK，不能在蓝图里诚实预填最低 API、Capacitor 版本和产物路径。 | 将三项都设为 P2 门禁产物：依赖版本写入 `package.json` 与锁文件，实际生成配置后记录所选版本和最低 API，完成构建后记录真实产物路径；未构建前统一写“待锁定/未验证”。 | 基线蓝图 §6 将 `app/capacitor.config.js` 等列为未创建；本文件 §1 显示 Android 工具缺失。 |
| 5 | 需调整 | 蓝图只规定网关边界和环境变量密钥，尚未选定供应方、请求协议、超时/重试或离线替身，无法签认外部调用可用性或成本。 | P1 先验收供应商无关网关和默认离线的确定性替身，真实适配器默认关闭；选定供应方后以一次真实冒烟测试固化模型名、超时、重试与失败码，密钥只从环境读取且不写日志。 | `docs/BLUEPRINT.md` §2.2、§2.3、§3.2；P0 无 `server/gateway.py` 或可运行评测。 |
| 6 | 需调整 | 12 例能发现明显回归，但不足以支撑 80%/60%/25% 的稳定结论；错误类型、无错样本和边界样本稍有波动就会让分母失真。 | 首批改为至少 20 例，按错误位置、错误类型、无错对照和变式覆盖分层；金标先冻结再跑，报告逐例计数、分母、排除项与原始命中数，阈值在样本集完成后作为 P2 退出门槛评审，不从小样本推真实用户效果。 | 基线蓝图 §4.1、§5 仅列 12 例；当前 harness 与用例尚未实现，无法给出实测分母。 |
| 7 | 需调整 | SQLite 放本地运行目录并忽略是可行的；但 P2 增加生成式变式会引入模型稳定性、去重、答案验证和隐私风险，与当前供应方未定及排期紧张冲突。 | 采用 `STEPWHERE_DB_PATH` 覆盖、默认 `server/data/stepwhere.sqlite3` 的运行时策略并仅在运行时创建目录；本轮已忽略 `.db`、`.sqlite3`、日志文件和 `server/data/`；P2 只做固定变式池，明确不做生成式变式，未来另走 CR。 | 本轮 `.gitignore` 新增规则；基线蓝图 §3.1、§6 把生成式变式留待会签；环境未提供模型供应方证据。 |
| 8 | 可行 | `app/src/fixtures/**` 放演示用非代码内容，不承担引擎逻辑；更具体的后置规则可以覆盖 `/app/** @codex`，边界清楚。 | 在导入前加入文件类型检查，只允许 JSON、图片或 Markdown 等数据资产，禁止 `.js/.ts/.vue/.py` 等代码文件进入该目录，并由应用只读解析。 | `CODEOWNERS` 先写 `/app/** @codex`，后写 `/app/src/fixtures/** @ds`；`docs/COLLAB.md` §3 对内容资产有明确限定。 |

## 3. 三个已裁决偏差

### ① P1 四页，`log-page` 留到 P2

**同意。** P1 的四页是 `capture`、`review`、`diagnose`、`retry`，正好覆盖“输入→校对→定位/提示→重写”的文本主链；`log-page` 依赖历史记录聚合与持续使用数据，放在 P2 更合理。建议把 P1 路由验收固定为这四页可往返切换，且不引用未完成的 `log-page`。

### ② 夹具至少 20 例，门槛后置

**可行，但门槛后置不等于取消门槛。** 20 例能比 12 例更完整地覆盖首错、无错对照和高风险边界，但仍属于小样本工程回归。建议先冻结至少 20 例金标，再运行 harness；在 P2 退出评审时按实际分母确认 80%/60%/25% 门槛，同时总是报告原始 `命中数/分母`，禁止改金标凑指标，也不把工程结果外推成真实学习效果。

### ③ 首错主指标改为 `k` 命中率，`type` 单列

**合理。** 产品直接依赖“从第几步开始错”，`k` 命中才是可行动的主目标；错误类型是解释层能力，和步骤定位混在一个复合指标里会掩盖两者失败来源。建议主指标定义为 `k_hit`，单列 `type_accuracy`，并额外报告 `k` 命中且类型命中的数量；类型指标的分母需区分“全部可判定样本”与“`k` 已命中样本”，由 DS 在指标口径中写死并同时展示样本数。

## 4. 3 周单人 + 两个代理排期风险排序

1. **最高：Android/OCR 的外部工具链与范围风险。** 当前 Android SDK、`adb`、模拟器缺失，却把 Android/OCR 放在 P2 的 7 天内。缓解方式是先过工具链门禁，未过即明确移出 P2 硬验收，保住文本闭环。
2. **次高：P1/P2 同时铺开四页、存储、五环节、20+ 夹具和指标。** 任何一层规格变动都会拖住整链集成。缓解方式是以可运行文本主链为唯一关键路径，Prompt/夹具先冻结小批次，后续只增不改契约，并把阈值评审放在真实样本分母形成之后。
3. **第三：版本与运行入口未验证。** 直接 `npm -v` 已被 PowerShell 策略拦截，Node/Java 与 Vite/Capacitor/Gradle 的版本组合也尚未实测。缓解方式是尽早固定依赖锁和可重复的入口命令，在 P1 开工先做最小构建冒烟测试，再扩展页面和原生壳。

## 5. 待 CR-0002 跟进

- `docs/COLLAB.md` 的 `eval/reports/**` 归属一行若获 CR-0002 批准，下一回合应在 `CODEOWNERS` 补 `/eval/reports/** @ds`；本轮未写该规则。
- 若 CR-0002 正式调整夹具数量、门槛评审时点或 P1 四页范围，README、AGENTS 与本审查需按获批文本同步；本轮不预写未批准规则。
