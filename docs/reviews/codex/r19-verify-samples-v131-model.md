# R18 verify 小样本
> 模型口径原始输出；12 条构造样本（非真人重写）；单次；temperature 0；非金标；不构成准确率或质量结论。

- 样本数：12
- local 期望=实际：12/12
- model：已用 MODEL_MODE=on 实跑（单次，temperature 0）
- model 期望=实际：12/12

| 编号 | case_id | 构造方式 | 期望 | local 实际 | local 一致? | local reason | model 实际 | model 一致? |
|---|---|---|---|---|---|---|---|---|
| 01 | case_001 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | correct | 是 |
| 02 | case_001 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 2 步仍与参考解不一致 | incorrect | 是 |
| 03 | case_001 | 参考链去掉最后一步 | incomplete | incomplete | 是 | 重写后的步骤链不完整，缺少参考解中的 1 步 | incomplete | 是 |
| 04 | case_005 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | correct | 是 |
| 05 | case_005 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 4 步仍与参考解不一致 | incorrect | 是 |
| 06 | case_005 | 参考链去掉最后一步 | incomplete | incomplete | 是 | 重写后的步骤链不完整，缺少参考解中的 1 步 | incomplete | 是 |
| 07 | case_016 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | correct | 是 |
| 08 | case_016 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 1 步仍与参考解不一致 | incorrect | 是 |
| 09 | case_016 | 参考链去除中间一步 | incomplete | incomplete | 是 | 重写后的步骤链不完整，缺少参考解中的 1 步 | incomplete | 是 |
| 10 | case_017 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | correct | 是 |
| 11 | case_017 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 1 步仍与参考解不一致 | incorrect | 是 |
| 12 | case_017 | 参考链去除中间一步 | incomplete | incomplete | 是 | 重写后的步骤链不完整，缺少参考解中的 1 步 | incomplete | 是 |
