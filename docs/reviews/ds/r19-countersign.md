# R19 会签（v1.3.1 / cc89bfa）

| 项目 | 内容 |
|---|---|
| 会签方 | DS |
| 日期 | 2027-01-02 |
| 会签对象 | R19（commit `cc89bfa`，v1.3.1，versionCode 16；承接 R18 v1.3.0） |

## 核对项

- **verify 结构门禁**：缺尾/断链先经结构对齐并返回 `incomplete`，模型不能覆盖；12 条构造样本 local **12/12**，模型口径单次 **12/12**，不构成准确率结论。
- **`/workbench` 真实接口**：`app/src/pages/workbench-page.vue` 与 `/workbench` 路由已落盘；E2E 用 `case_001` 走通五步链路并展示变式卡，360×800 无溢出、无 console error；真机未测。
- **离线包精简**：v1.3.1 APK **3,384,660 B**、离线 zip **40,731,254 B**、exe **41,122,287 B**；随包 quickstart 指向 v1.3.1 zip；当前机器无 Python PATH 冒烟通过，他机未测。
- **测试隔离**：`tests/conftest.py` 固定 `STEPWHERE_MODEL_MODE=off` 并删除 `DEEPSEEK_API_KEY`；含 key 环境与关闭模式复跑 **18 passed**。
- **export 脚本**：默认目标存在且无 `--force` 时退出 2、不覆盖；显式 `--force` 才写；`--mode local` 固定本地口径；help 不写文件。
- **CI 与其他**：GitHub Actions 两次 push run 通过，E2E 未进 CI；hint 13 条辅助评分与 verify 12 条样本按原文和边界引用，不作正式质量结论。

## 遗留与结论

- **遗留**：模型对“结构完整但内容错”的链仍直接采用模型 result/reason，未做交叉仲裁；**E2E 未进 CI**；Docker 未构建；v1.3.1 真机仅完成部分项，其余未测。
- **结论**：在以上核对范围内，R19 交付与报告一致，可按 v1.3.1 阶段材料存档；该结论不外推为 verify 准确率、hint 正式质量或学习效果。本会签仅针对 R19，不补 R18 会签。
