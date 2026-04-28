# Restock Radar

中文 | [English](README.md)

给小店和独立经营者用的本地库存补货雷达：在断货之前告诉你今天该补什么、向谁补、补多少。

- 支持常见 Shopify / Square / 手工表格导出的 CSV，并做弹性字段映射。
- 计算补货点、安全库存、预计断货日期、供应商采购金额和 ABC/XYZ 优先级。
- 提供本地浏览器看板，并导出 Markdown / JSON 报告。

![Restock Radar demo](docs/restock-radar-demo.png)

快速演示：

```bash
python server.py
# 打开 http://127.0.0.1:8783
```

## Hero Section

Restock Radar 会把库存数量和近期销售数据转成补货队列、断货预测和供应商采购看板。它适合还在用表格或 POS 导出来做补货判断的小型零售店、咖啡店、工作室和电商店主。

## 问题

很多小店其实知道哪些货架快空了，但真正下单前还要查当前库存、近期销量、供应商交期、最小起订量、在途库存，以及这次采购会占用多少现金。这个流程很容易被拖到最后，结果要么畅销品断货，要么慢销品继续占用货架和资金。

## 为什么现有方式不够

表格能存数据，但通常不会告诉你今天最该处理哪些 SKU。POS 或电商后台可能会显示低库存，但小团队仍然需要一个本地工具，把导出的库存和销量数据变成补货优先级、供应商批次和可复核的采购建议，而不是马上迁移到复杂的库存系统。

## 这个项目做什么

CSV 导出或粘贴 CSV -> 弹性字段映射 -> 销售速度和交期分析 -> 补货点、安全库存、断货预测、供应商看板、Markdown/JSON 报告。

## Why this is useful

Restock Radar 不只是提示“库存低”。它会解释某个 SKU 为什么有风险、供应商交期如何改变补货点、按 MOQ 取整后建议补多少、哪个供应商批次需要优先处理，以及哪些慢销品不应该继续补货。

## 核心功能

- 常见库存导出字段的弹性 CSV 映射。
- 基于销售速度和供应商交期计算补货点与安全库存。
- 预计断货日期和断货期间收入风险估算。
- ABC/XYZ 分类，用于区分高价值和波动需求商品。
- 按供应商聚合采购动作。
- 本地导出 Markdown 和 JSON 报告。
- 无账号、无外部 API、本地浏览器运行。

## 演示 / 截图

![Restock Radar dashboard](docs/restock-radar-demo.png)

样例数据包含 30 个 SKU，包括已断货商品、快销品、慢销品、在途库存、多供应商、包装耗材和易耗食品。

## 快速开始

```bash
python server.py
```

打开 `http://127.0.0.1:8783`，点击 `Load realistic sample`，再点击 `Analyze restock risk`。

## 输入 / 输出示例

输入：`samples/inventory_30_skus.csv`

输出：

- `outputs/restock-radar-report.md`
- `outputs/restock-radar-report.json`
- 仓库内示例：`examples/restock-radar-report.md` 和 `examples/restock-radar-report.json`

报告包含摘要、补货优先队列、供应商采购汇总、单品解释和敏感性提示。

## 使用场景

- 咖啡店每周检查包装杯、奶、烘焙品和零售商品该补什么。
- 小电商在周末促销前检查哪些 SKU 可能断货。
- 小零售商按供应商整理本周采购动作。
- 店主识别不该继续补货的慢销品。

## 工作原理

Restock Radar 会把常见 CSV 表头映射成统一库存模型。它用 7 天、30 天、90 天销量估算加权日销量，再结合供应商交期计算交期需求，根据需求波动加入安全库存，按最小起订量取整建议采购数量，并按严重程度排序。敏感性结果会展示需求或交期变化对补货点的影响。

## 项目结构

```text
restock_radar/analyzer.py   核心导入和补货分析
server.py                   本地 Web 服务和 API
web/                        浏览器看板
samples/                    真实感和异常 CSV 样例
tests/                      单元测试
scripts/smoke_test.py       用户视角 smoke test
```

## 路线图

- Shopify / Square / QuickBooks 导出预设。
- 采购单草稿生成。
- 多仓/多门店调拨建议。
- 供应商历史交期记录。
- GitHub 发布用截图 / GIF。

## 限制

Restock Radar 是本地补货规划工具，不是会计系统，也不是实时 POS 集成。它目前不会连接 Shopify、Square、QuickBooks 或供应商系统。收入风险和补货建议都是估算，正式下采购单前需要人工复核。

## 许可证

MIT

## 语言

- 中文：`README.zh-CN.md`
- English：`README.md`
