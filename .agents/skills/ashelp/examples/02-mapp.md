# Example 02 — mapp Motion PWM 频率（提问场景）

> 用户原话：
>
> > mapp Motion 的 PWM 频率怎么改？默认是多少？

## Skill 触发判定

- 关键词：mapp Motion / PWM → **匹配**「mapp / Automation Studio」触发组
- 行为：**提问场景** → 直接 `answer_with_citations`

## Tool 调用

```jsonc
{
  "tool": "answer_with_citations",
  "arguments": {
    "question": "mapp Motion 中 ACOPOS 的 PWM 频率默认值与修改方法",
    "k": 8,
    "include_user_docs": true
  }
}
```

> 收到形如 `{"answer": "...", "citations": [...], "model": "...", ...}` 的响应。

## 推荐回答（模板）

````markdown
> 简答：
> - mapp Motion 默认 PWM 频率由 ACOPOS 硬件决定，常见 ACOPOS P3 为 **20 kHz**[^1]；
> - 修改入口在 `MotionAxis` 配置 → **Inverter** → `PWMFrequency`，单位 Hz；
> - 频率越高电机噪声越小但驱动器损耗增加；调整后需要 **rebuild + warmstart**。

> **关键点**
> - 默认：20 kHz（ACOPOS P3）/ 5 kHz / 10 kHz（部分老型号）
> - 修改：`Configuration View → Motion → Axis → Inverter → PWMFrequency`
> - 风险：与电流环带宽强耦合，调整后需重新跑电流环 ID

> 参考：
[^1] PWMFrequency parameter — mapp Motion > Axis configuration > Inverter
     http://127.0.0.1:8080/page/pwmfrequency.html
[^2] Current loop tuning — Automation software > Motion control > Tuning
     http://127.0.0.1:8080/page/current_loop_tuning.html
````

## 反例

- ❌ 把 `answer` 原文 4-5 段全贴回用户 —— **要压缩到 3-6 句**。
- ❌ 没有把 `citations` 转成可点的 URL（`http://127.0.0.1:8080/page/...`）。
- ❌ 用户没说「只看官方」时把 `include_user_docs=false` 写死，会漏掉用户笔记。
