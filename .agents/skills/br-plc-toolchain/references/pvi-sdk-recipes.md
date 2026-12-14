# 上游参考入口

按 [技能入口](../SKILL.md) 获取 $skill，再读取当前安装的原文。

```powershell
Get-Content -LiteralPath (Join-Path $skill "references/pvi-sdk-recipes.md") -Encoding UTF8
```
