# GitHub 工作树同步记录（2026-12-03）

本次按用户确认，仅同步 `D:/Car2LGEO_3D_LLM` 的源码、脚本、测试与文档到
`imxiaoxian/Car2LGEO_3D_LLM` 的 `codex/chinese-vehicle-library` 分支，
沿用 [草稿 PR #1](https://github.com/imxiaoxian/Car2LGEO_3D_LLM/pull/1)。
`D:/Car2LEGO_3D` 和 `D:/lego-project-archives` 保持本地；不重建旧远端。
本次同步不合并 main，不部署服务，不恢复先前已暂停的研发目标。

同步内容包括模块级计划与宿主确定性扩展、原生模块安装与嵌套关节、
检查点和候选资源绑定恢复、有界规划证据、形状证据原子写出及来源字节一致性修复，
以及问题清单、验收边界和试验脚本。48 个原有待提交文件及本记录一并发布。
环境、模型权重、第三方源码、运行/训练数据及恢复档案保持原有忽略规则。

## 发布前验证

- Python 全量：**1490 通过、0 失败、0 错误、0 跳过**，710.54 秒，
  14 项依赖弃用警告。命令：
  `python -m pytest tests -q --durations=15 --junitxml=runs/publish-20261203/python-results.xml`。
- 前端生产构建通过，包括编译、lint、类型检查和静态页面生成。
  使用独立 `.next-publish-20261203` 输出；构建修改的配置文件已恢复。
- `python -m scripts.verify_examples` 通过：106 项文件哈希和全部 LDraw/BOM 总数。
- `git diff --cached --check` 通过；本次 staged 文件仅来自 docs、scripts、src 和 tests。
- 历史第三批 13 份证据文件的哈希与当前执行身份再次核验一致。
  当前 execution_hash：
  `3edafde385f10e12746b2868950843b369ea6d2c30409e34810fb45d8048ce62`。

本次验证报告保存在本地 `runs/publish-20261203/`，不上传运行目录。
GitHub CI 由推送触发，其结果须以该提交的实际检查为准。

11 月的真实 Codex 模板改编 v2 是历史实测，本次未重复模型调用。
本地回归和模板改编均不构成整车、通用物品或实物验收；未完成事项继续见
[问题清单](current-issues-20261031-zh.md)。
