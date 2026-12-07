# Example 01 — 写 ACOPOS P3 代码（写代码场景）

> 用户原话：
>
> > 帮我写一段 ST，控制 ACOPOS P3 的转矩输出。

## Skill 触发判定

- 关键词：ACOPOS P3 / 转矩 → **匹配**「ACOPOS / mapp Motion」触发组
- 行为：**写代码场景** → 走 `search_help` → `get_help_page` → 输出代码 + 引用

## Tool 调用顺序（建议）

```jsonc
// 1)
{
  "tool": "search_help",
  "arguments": {"query": "ACOPOS P3 torque control function block", "limit": 3, "source": "all"}
}

// 2) 假设命中 "mc_br_torquectrl"
{
  "tool": "get_help_page",
  "arguments": {"page_id": "mc_br_torquectrl", "format": "md"}
}
```

## 推荐回答（模板）

````markdown
> 参考 [^1] 的 input parameters，转矩控制走 `MC_BR_TorqueCtrl` 即可：

```st
PROGRAM _CYCLIC
    fbTorque(
        Axis    := gAxis,
        Enable  := TRUE,
        Torque  := 12.5,            (* Nm *)
        TorqueRamp := 5.0           (* Nm/s *)
    );
    IF fbTorque.Error THEN
        // 调用方按 ErrorID 自查 [^1]
        ;
    END_IF
END_PROGRAM
```

> 注意：`Torque` 单位为 Nm，正方向跟随 axis 配置；启用前先 `MC_Power(Enable:=TRUE)`。

[^1] MC_BR_TorqueCtrl — Automation software > Motion control > Function blocks
     http://127.0.0.1:8080/page/mc_br_torquectrl.html#input-parameters
````

## 反例（不要这样回答）

- ❌ 凭印象写 `MC_TorqueControl`、`MC_BR_Torque` 之类的 FB 名 —— **必须**先用 `search_help` 验证。
- ❌ 把 `get_help_page` 的整页正文（>200 行）原样贴回去。
- ❌ 不附引用 / URL。
