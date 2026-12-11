# 功能块交付验收报告：{{LibName}} / {{FbName}}

> **报告日期**：YYYY-MM-DD  
> **需求规格**：[{{fb-spec 文件名}}](file:///{{绝对路径}})  
> **验收等级**：**L{{1/2/3}}** ｜ **选定骨架**：**骨架 {{A/B/C/D}}** ｜ **工具链版本**：`br-plc-toolchain {{x.y.z}}`  
> **最终结论**：**✅ PASS / ❌ FAIL（附阻塞项）**

---

## 1. 四条门禁核对总表

| # | 门禁项 | 要求 | 实测结果 | 状态 |
| :---: | :--- | :--- | :--- | :---: |
| 1 | 构建零错误 | `plc-cli build` `0 error` | `{{0 error / 未执行}}` | ✅ / ⏸️ |
| 2 | 警告增量控制 | 新增/修改文件 `0 warning`；全仓 ≤ 基线 | `{{0 warning，安全提示 N ≤ 4 / 未执行}}` | ✅ / ⏸️ |
| 3 | XML 完整性 | `plc-cli inspect` `integrity.ok == true` | `{{integrity.ok=true, errors=0}}` | ✅ / ❌ |
| 4 | 环境豁免 | 已知环境限制如实标注 | `{{无 / RUC fallback 等具体说明}}` | ✅ |

---

## 2. 功能块接口速查与集成说明

- **源码位置**：`base_prj/Logical/Libraries/{{LibName}}/`（依赖库：`{{standard, brsystem, ...}}`）
- **核心接口**：
  - 输入：`Enable`, `Update`, `Reset`, `{{业务输入}}`, `Parameters`
  - 输出：`Active`, `UpdateDone`, `Error`, `StatusID`, `{{业务输出}}`
- **错误码清单**：
  | 常量 | 数值 | 含义 |
  | :--- | :--- | :--- |
  | `ERR_NONE` | `0` | 正常 |
  | `{{ERR_...}}` | `{{...}}` | `{{...}}` |

---

## 3. L1 静态体检 & L2 构建打包实测

- **L1 静态体检**（`plc-cli inspect -p base_prj --json`）：
  - 结果：`integrity.ok = {{true/false}}`，`error_count = {{0}}`，`warning_count = {{0}}`
- **L2 环境校验**（`plc-cli validate -p base_prj -t arsim --json`）：
  - 结果：`{{7/7 checks passed}}`
- **L2 全量构建与 RUC 打包**（`plc-cli build -p base_prj -t arsim --ruc --json`）：
  - 编译器：`AS 6.7.0.187 / AR 6.7.8 / GCC 11.3.0`
  - 统计：`{{0 error / 0 warning / N security risk}}`
  - RUC 产物：`{{RUCPackage.zip 状态及 ruc_fallback 说明}}`
  - 构建摘要证据：`docs/evidence/{{证据目录}}/build-summary.md`

---

## 4. L3 ARsim 闭环回归、Trace 与 Logger 核查

> 若本次验收等级 < L3，本节写明“未执行（本次目标为 L1/L2）”。

- **仿真槽位与部署**：`{{arsim_slot2 (127.0.0.2)}}`，`arsim provision --readiness run` → RUN，测后已 `arsim stop` 释放。
- **回归脚本**：`plc-python tests/test_{{fb_name}}.py {{target}}`

### 4.1 用例通过矩阵（`{{X}} PASS / {{Y}} FAIL`）
| 用例 ID | 类型 | 场景说明 | 实测结果 | 耗时 | 状态 |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `TC01` | 规范必测 | `Enable=FALSE` 输出严格清零 | `{{实测数据}}` | `{{ms}}` | ✅ |
| `TC02` | 规范必测 | `Update` 沿锁存与不自清调用方输入（C3/C4） | `{{实测数据}}` | `{{ms}}` | ✅ |
| `TC_B01` | 业务用例 | `{{场景 1}}` | `{{实测数据}}` | `{{ms}}` | ✅ |

### 4.2 Trace 采集与动态指标
- **Trace 模式与周期**：`{{PVI Trace / CoTrace}}`，请求周期 `{{10 ms}}`，实测 `{{actual_interval_ms}} ms`，丢点 `{{0}}`
- **关键动态指标**：`{{如：PT1 阶跃响应 63.2% 到达时间 0.205 s（理论 0.200 s，误差 2.5%）}}`
- **原始数据路径**：`docs/evidence/{{证据目录}}/{{trace 文件}}`

### 4.3 Logger 核查
- 命令：`plc-cli logger read -p base_prj -t {{target}} --mode aggregate --min-severity warning --json`
- 结论：`{{0 新增业务 Error/Warning（或列出已核实的已知评估环境提示）}}`
- 快照路径：`docs/evidence/{{证据目录}}/logger_snapshot.json`

---

## 5. 变更清单与未动红线

| 文件路径 | 变更类型 | 说明 |
| :--- | :---: | :--- |
| `base_prj/Logical/Libraries/{{LibName}}/...` | 新增 | Tier 1 通用库功能块 |
| `base_prj/Logical/{{TestPkg}}/...` | 新增 | L3 ARsim 测试控制包 |
| `tests/test_{{fb_name}}.py` | 新增 | `ScenarioRunner` 自动化回归脚本 |

- **未动红线**：未修改生产配置、Safety 对象及其他无关业务模块。
- **遗留风险与未执行项**：{{如实记录；若无填“无（L4 实物台架未开启）”}}
