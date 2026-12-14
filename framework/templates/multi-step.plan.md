# 计划：{{跨文件/多阶段任务标题}}

> created_at: YYYY-MM-DD HH:MM
> updated_at: YYYY-MM-DD HH:MM

## 目标

{{一句话描述本计划完成后的最终终态，以及明确的非目标。}}

## 依据与已读证据

- `AGENTS.md`
- `framework/standards/coding-spec.md`
- {{列出启动本计划前实际阅读过的关键文件}}

## 步骤

> 类型标注：`〔auto〕` 可按序推进的执行步骤；`〔verify〕` 最终交叉校验与收口步骤。

- [ ] s01 〔auto〕 {{步骤 1 要做的事与边界}} ｜files: `{{文件1}}`, `{{文件2}}` ｜verify: {{可判定验收标准}} ｜landed: 待执行
- [ ] s02 〔auto〕 {{步骤 2 要做的事与边界}} ｜files: `{{文件3}}` ｜verify: {{可判定验收标准}} ｜deps: s01 ｜landed: 待执行
- [ ] s03 〔verify〕 检查 diff、链接一致性、门禁结果与未执行项；更新任务单与 `todo.md`，不触碰非范围文件。 ｜files: `delivery/tasks/NNN-...md`, `todo.md` ｜verify: 修改范围与清单一致，证据真实无虚报。 ｜deps: s01, s02 ｜landed: 待执行

## 待澄清

- {{执行前或执行中发现的阻塞问题，解决后标明结论}}

## 历史

- YYYY-MM-DD HH:MM · 创建计划，s01 待启动
