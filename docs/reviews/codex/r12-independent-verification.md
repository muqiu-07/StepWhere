# StepWhere R12 独立复验报告

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | 发现并修复 2 个 B 类缺陷；v1.0.12 已重建；**v1.0.12 真机复测正常（2026-12-22 21:21，用户确认，WorkBuddy 记录）** |
| 写入者 | CODEX |
| 会签 | DS（待） |
| 原实现基线 | `67ef0f1` / 记录 `149b5bf` / v1.0.11 |

## 1. 独立审查结论

WorkBuddy 的 v1.0.11 实现总体正确：

- 简单上标规则工作正常。
- 所有使用的组件仅用 Vue 文本插值与 `<sup>`，没有 `v-html`，不存在 HTML 注入路径。
- 步骤链、提示、定位证据、重写证据、变式 title/stem、capture stem 与演示 title/stem/evidence 均已接入。
- textarea/StepEditor 保持原始 `x^3`，请求体和保存内容没有 `<sup>`。
- 320px/360px 离线横幅面板与两档上标验证通过。

独立审查发现 2 个 B 类缺陷，并在 v1.0.12 最小修复：

1. `a^b^c`、`x^1^2` 被转换成两个相邻 `<sup>`，视觉上像指数合并，丢失第二个 `^`。
2. 在线页顶部 compact 面板只有宽度约束，没有 `max-height:70vh; overflow:auto`，短屏内容增高时不能滚动。

没有发现 A 类安全、数据、主链或回归错误。

## 2. 上标解析边界

### 2.1 v1.0.11 复现

```json
[
  {"input":"x^3","parts":[{"type":"text","value":"x"},{"type":"sup","value":"3"}]},
  {"input":"x^10","parts":[{"type":"text","value":"x"},{"type":"sup","value":"10"}]},
  {"input":"x^{n+1}","parts":[{"type":"text","value":"x"},{"type":"sup","value":"n+1"}]},
  {"input":"x^{-1}","parts":[{"type":"text","value":"x"},{"type":"sup","value":"-1"}]},
  {"input":"x^-1","parts":[{"type":"text","value":"x"},{"type":"sup","value":"-1"}]},
  {"input":"e^x","parts":[{"type":"text","value":"e"},{"type":"sup","value":"x"}]},
  {"input":"x^","parts":[{"type":"text","value":"x^"}]},
  {"input":"x^{}","parts":[{"type":"text","value":"x^{}"}]},
  {"input":"^","parts":[{"type":"text","value":"^"}]},
  {"input":"case_001/step_ref_001_1","parts":[{"type":"text","value":"case_001/step_ref_001_1"}]},
  {"input":"a^b^c","parts":[{"type":"text","value":"a"},{"type":"sup","value":"b"},{"type":"sup","value":"c"}]},
  {"input":"x^1^2","parts":[{"type":"text","value":"x"},{"type":"sup","value":"1"},{"type":"sup","value":"2"}]}
]
```

`a^b^c` 与 `x^1^2` 属于 B 类展示误导，已在 v1.0.12 修复。

### 2.2 v1.0.12 修复后

`app/src/math-text.js`：

- 第 4–27 行：拆出 `readExponent()`。
- 第 29–42 行：检测连续指数链。
- 第 44–70 行：遇到连续链整体保留原文，只转换孤立合法指数。

修复后断言：

```text
x^3                 -> x + sup(3)
x^10                -> x + sup(10)
x^{n+1}             -> x + sup(n+1)
x^{-1} / x^-1       -> x + sup(-1)
e^x                 -> e + sup(x)
a^b^c               -> 原文 a^b^c
x^1^2               -> 原文 x^1^2
x^2^3^4             -> 原文 x^2^3^4
x^1 ^2              -> x + sup(1) + 空格 + sup(2)
x^                  -> 原文 x^
x^{}                -> 原文 x^{}
^                   -> 原文 ^
case_001/step_ref_001_1 -> 原文，不被转换
x^2 + y^3           -> x² + y³ 两个独立上标
空值/null/undefined -> []
数字 123            -> 文本 123
```

含 HTML/特殊字符：

```text
<img src=x onerror=alert(1)> -> 普通 text 分段
< > &                       -> 普通 text 分段
x^{a<b}&c                   -> sup 文本 a<b，其余 &c 为普通文本
```

`math-text.vue` 只使用文本插值和 `<sup>`，没有 `v-html`。

浏览器安全断言：

```json
{
  "xss_executed": false,
  "injected_img": false,
  "literal_text_visible": true,
  "sup_count": 1
}
```

## 3. 接入点审查

需要 MathText：

- `step-chain.vue`：步骤内容与 latex 文本，已接入。
- `hint-card.vue`：提示文本，已接入。
- `diagnose-page.vue`：首错 evidence，已接入。
- `retry-page.vue`：错误 evidence 与变式 title/stem，已接入。
- `capture-page.vue`：选中题目 stem，已接入。
- `app-root.vue`：演示 title、stem、evidence 已接入；演示步骤/提示分别经 StepChain/HintCard 覆盖。

不需要或有意保持原文：

- `step-editor.vue` textarea：必须显示 `x^3` 原文，不能插入标签。
- capture 下拉 option 的 title：当前题目 title 无公式；任务指定 capture 仅 stem。若未来 title 出现 `^`，需另做文本选项显示方案；列为 C 类建议，本轮不改。
- 日志页/MistakeSummary：只显示 error_type、topic tag、case_ids、variant 状态与时间，不展示步骤/证据/hint/title/stem，无需转换。
- demo notice/说明文案：不含公式，无需转换。
- case_id、step_id、learner_id 等标识：不转换，避免破坏下划线/ID。

在线链路请求隔离：

```json
{
  "post_raw": "原式是 0/0 型未定式。\n错误 a^b^c 与 x^3\n代入得原式 = (-x^3/6 + o(x^3)) / x^3。\n取极限得 -1/6。",
  "post_has_literal": true,
  "post_has_tag": false,
  "evidence": {
    "text": "第 2 步与参考解不一致：你写的是「错误 a^b^c 与 x3」；该步方法选择不适用。",
    "supCount": 1,
    "sups": ["3"],
    "keeps_chain": true
  }
}
```

修复后，证据中合法 `x^3` 被转换，而连续链 `a^b^c` 保持字面原文；提交内容仍是原始 `^`，无 `<sup>`。

## 4. 窄屏面板与 CSS

### 4.1 离线演示横幅面板

v1.0.12 在 320×740 与 360×800：

```json
{
  "320": {
    "panel": {
      "left": 10.390625,
      "right": 309.609375,
      "maxHeight": "518px",
      "overflowY": "auto",
      "scrollWidth": 297,
      "clientWidth": 297,
      "documentScrollWidth": 320,
      "panelInViewport": true,
      "noHorizontalOverflow": true
    }
  },
  "360": {
    "panel": {
      "left": 10.390625,
      "right": 349.609375,
      "maxHeight": "560px",
      "overflowY": "auto",
      "scrollWidth": 337,
      "clientWidth": 337,
      "documentScrollWidth": 360,
      "panelInViewport": true,
      "noHorizontalOverflow": true
    }
  }
}
```

面板按钮均为 44px。sticky 横幅滚动后 top=0，面板仍完整位于视口内。

### 4.2 在线顶部 compact 面板

v1.0.11 审查发现其计算样式为 `max-height:none; overflow:visible`，属于 B 类短屏缺陷。

v1.0.12 在 `app/src/styles.css` 第 128–129 行为通用 compact 面板增加 `max-height:70vh; overflow:auto`。修复后：

```json
{
  "320": {
    "left": 16,
    "right": 304,
    "maxHeight": "518px",
    "overflowY": "auto",
    "documentScrollWidth": 320,
    "panelInViewport": true,
    "noHorizontalOverflow": true
  },
  "360": {
    "left": 16,
    "right": 344,
    "maxHeight": "560px",
    "overflowY": "auto",
    "documentScrollWidth": 360,
    "panelInViewport": true,
    "noHorizontalOverflow": true
  }
}
```

## 5. Headless 回归

### 5.1 离线壳

两档 320/360：

```json
{
  "supCount": 5,
  "supTexts": ["3", "3", "3", "3", "3"],
  "postCount": 0,
  "apiMethods": ["GET http://127.0.0.1:8090/api/health"],
  "consoleErrors": []
}
```

五 tab 与只读区块正常，无 console error。

### 5.2 在线完整链路

临时 SQLite、后端不设置模型 key，case_001 自定义含 `x^3` 错误链：

- capture stem 显示 1 个 `<sup>3</sup>`。
- POST `/api/attempts` 的 raw_input 保留 `x^3`，无 `<sup>`。
- 校对预览显示上标，textarea 值仍是 `x^3`。
- PUT `/steps` 的 content 保留原文。
- 定位证据显示上标。
- 故意提交错误重写后，证据出现 3 个上标 `3`，文本为 x³ 形式。
- 继续修正后显示“已修正”。
- 分配变式后，变式 stem 出现 1 个上标。
- 无 demo-banner。

## 6. Harness 回归

未运行 model：

```text
引擎模式：local
生成时间：2026-12-22T21:11:11+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

## 7. 问题清单与处置

| 等级 | 问题 | 处置 |
|---|---|---|
| A | 无 | 无 |
| B | 连续指数链 `a^b^c`、`x^1^2` 被合并成相邻 sup，可能误导数学含义 | v1.0.12 保留整条连续链为字面文本 |
| B | 在线 compact 面板缺 `max-height/overflow`，短屏内容增高时不可滚动 | v1.0.12 为通用 compact 面板增加 70vh 与 auto |
| C | capture 下拉 option 的 title 尚不走 MathText | 当前 title 无公式且任务只要求 stem；暂不改 |
| C | 尚不支持嵌套指数、下标、分式、根号和完整 LaTeX | 保持原文，不擅自扩展 |

## 8. 构建可复现与 APK

审查开始时核对工作区 v1.0.11 APK：

| 包 | 字节 | sha256 |
|---|---:|---|
| release | 3,337,807 | `56247a34a04cd7aaffd66c577c56168d4fb82fb36fc561482f92085015e8e602` |
| debug | 4,262,852 | `a5e6289b6da3b0003174456ca0bcd92330d7acd1fdcc7c340f3dd5564073f1f3` |

与 WorkBuddy 报告一致。由于审查发现 B 类缺陷，最终产物升级为 v1.0.12，完整重建后：

```text
npm run build:
✓ 44 modules transformed.
✓ built in 10.67s

cap sync android:
[info] Sync finished in 0.392s

Gradle:
assembleDebug assembleRelease --no-daemon --console=plain
BUILD SUCCESSFUL in 45s
199 actionable tasks: 75 executed, 124 up-to-date
GRADLE_EXIT=0
DURATION_MS=46190
```

### Debug APK

```text
仓库：app/android/app/build/outputs/apk/debug/app-debug.apk
WorkBuddy：D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk
大小：4,263,122 字节
sha256：d12884e597648af597f5b4238243b626483e96a200347c1395dfeed49e4cb0a3
versionCode 12 / versionName 1.0.12
签名：Android Debug
```

### Release APK

```text
仓库：app/android/app/build/outputs/apk/release/app-release.apk
WorkBuddy：D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-release.apk
大小：3,338,026 字节
sha256：7e8aeda842f09ad576965050997c9027fd44926d3072b1ddc9036ff16f748093
versionCode 12 / versionName 1.0.12
签名：Verifies；v1/v2 true；CN=StepWhere
```

`aapt2` 两包均为 `com.stepwhere.app`、minSdk 23、targetSdk 35、MainActivity。

## 9. 未做项

- v1.0.12 真机复测：已由用户确认“正常”（2026-12-22 21:21，见 §10）。
- 不支持下标、分式、根号与完整 LaTeX；textarea 编辑态保持 `^` 原文。
- capture option title 的公式显示未扩展。
- 本轮未运行 model、未修改 server/eval/契约。

## 10. 真机复测（v1.0.12，2026-12-22 21:21，用户执行，WorkBuddy 记录）

- 设备：OPPO R11 / MIUI 12.5.1 / Android 10，Android System WebView；安装包为工作区 `StepWhere-release.apk`（versionCode 12 / 1.0.12，3,338,026 字节，sha256 `7e8aeda8…8093`，`CN=StepWhere`）。
- 用户覆盖安装后确认「v1.0.12 复测正常」（口头确认，未附新截图）：离线演示上标（`x³`）正常、窄屏「服务器地址」面板展开正常、在线链路正常，与 v1.0.11 确认结果一致且未出现新回归。
- 仍未验证：手机在线走真实模型密钥路径；手机在线采集页图片入口真机点击；其他机型/Android 版本与长时间稳定性；v1.0.12 对连续指数链（`a^b^c`）保持原文的视觉确认（headless 已断言，真机未专门输入该类文本）。
