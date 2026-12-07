# Example 03 — 硬件选型 / 换型核对（结构化规格场景）

> 用户原话：
>
> > X20DI9372 是几路输入？换成别的 X20 数字输入模块还有哪些可选，背板要不要换？

## Skill 触发判定

- 关键词：X20 型号 / 几路 / 背板 / 换型 → **匹配**「硬件选型」触发组
- 行为：**结构化规格场景** → 走 `hardware_module_info`（必要时 `hardware_modules_list` 扩候选），**不要**用 `answer_with_citations` 让模型口算规格

## Tool 调用顺序（建议）

```jsonc
// 1) 查目标型号的结构化规格
{
  "tool": "hardware_module_info",
  "arguments": {"module_type": "X20DI9372"}
}

// 2) 需要同类候选时：用第 1 步候选页 breadcrumb 对应的章节 id 枚举整类
{
  "tool": "hardware_modules_list",
  "arguments": {"section_id": "<digital-input-section-id>", "max_depth": 2}
}

// 3) 对候选逐个核对通道/背板
{
  "tool": "hardware_module_info",
  "arguments": {"module_type": "X20DI4371"}
}
```

## 回答纪律

- **只引用 `spec` 里的字段**：`channels`（di/do/ai/ao 路数）、`bus_module_types`（背板，如 X20BM11）、`terminal_block_types`（端子，如 X20TB12）、`order_number`、`power_summary`。
- 每个结论**附 `url` 溯源链接**（本机 Help 页）。
- `found=false` → 直接说硬件章节没有该型号页，建议用户检查拼写或换 `search_help` 宽搜；**不要编造规格**。
- `spec.unparsed_fields` 非空 → 明示哪些字段文档页上没解析到，引导用户点 `url` 自查，**不要猜**。

## 推荐回答（模板）

````markdown
**X20DI9372**：12 路数字输入（di=12），24 VDC；背板 X20BM11，端子 X20TB12（均需单独订购）。
来源：[X20DI9372 数据页](/page/<page_id>.html)

同类可选（X20 数字输入，节选）：
- X20DI4371 — 4 路（来源：…）
- …

背板核对：上述候选与 X20DI9372 同用 X20BM11，无需更换背板。
````
