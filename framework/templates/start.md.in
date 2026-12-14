# B&R PLC 工程开发

**日常使用只需关注三处**。把需求和资料放进 [customer/](customer/README.md)，在自己的 AS 工程里维护程序，到 [delivery/](delivery/README.md) 查看验收结果。

## 各目录由谁维护

| 目录 | 维护者 | 存放内容 | 框架升级时 |
| --- | --- | --- | --- |
| [customer/](customer/README.md) | **用户与项目工程师** | [项目说明](customer/project.md)、[功能需求](customer/requirements/)、客户规范、接口表、图纸和项目配置 | 只补缺失的目录和初始文件，保留已有内容 |
| `base_prj/` 或自有 AS 工程目录 | **项目工程师**，AI 协助开发 | `.apj` 工程、`Logical/` 程序、`Physical/` 硬件配置和 `br-auto-dev.json` | 不覆盖 |
| [tests/](tests/) | **项目工程师**，AI 协助编写 | 本项目可重复运行的回归测试脚本 | 不覆盖 |
| [delivery/](delivery/README.md) | **AI 归档，项目工程师验收** | [任务记录](delivery/tasks/)、[验收报告](delivery/reports/)和[原始证据](delivery/evidence/) | 保留历史记录，只补缺失的目录和索引 |
| [framework/](framework/README.md) | **框架维护者** | 通用规范、开发流程、模板、测试示例和升级脚本 | 更新框架同名文件 |
| [.agents/skills/](.agents/skills/) | **框架与工具链维护者** | 框架技能 `create-fb`、`fb-dev-pipeline`、`ashelp` 及工具链入口 `br-plc-toolchain` | 更新三个框架技能，工具链入口仅在缺失时初始化，保留其他技能 |

**客户专属规范请写在 [customer/standards/](customer/standards/)**，避免升级时被覆盖。根目录的 `README.md` 和 [todo.md](todo.md) 由项目团队维护，已有文件会保留。`AGENTS.md` 和 `CLAUDE.md` 默认随框架更新。

底层工具 `br_device_autodev` 在仓库外独立维护，多个项目共享当前全局安装。详见[架构与升级说明](framework/README.md)。

## 第一次使用

1. **已有工程**可直接[接入框架](framework/README.md)，无需改名。母版示例为 `base_prj/base_prj.apj`。同一仓库有多个工程时，请在需求中写明相对路径。
2. **提供资料**。可以使用现有的 Word、Excel、PDF、Markdown 或直接描述需求。需要标准化交付时可选用 [功能块规格模板](framework/templates/fb-spec.md)。
3. **开始对话**。例如，先让 AI 盘点资料，再确定要实现的内容和验收等级。

> 请读取 customer 里的技术协议和 IO 表，梳理设备初始化顺序。先列出缺失条件，不修改程序。

> 按客户命名规范实现张力控制功能块，使用 ST，验收到 L3。先给我开发方案。

## 资料如何流转

```mermaid
flowchart LR
    A["客户资料<br/>customer/"] --> B["工程框架<br/>需求、规范、验收"]
    B --> C["客户 AS 工程<br/>任意工程名"]
    B --> D["全局工具链<br/>br_device_autodev"]
    D -->|检查、构建、仿真| C
    D -->|实测结果| B
    B --> E["交付结果<br/>delivery/"]
```

[完整架构与升级](framework/README.md) · [AI 执行入口](AGENTS.md) · [验收流程](framework/workflows/verification.md)
