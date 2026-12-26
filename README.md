# Blender Local Pipeline · V2.0.0

面向 Codex 的中文 Blender 建模 Skill，涵盖二次元角色、道具与场景制作。重点是用同机位对比和数据检查回答：改了哪里？其他部位有没有跟着变？

## 安装

下载本仓库 ZIP 并解压，将包含 `SKILL.md` 的目录重命名为 `blender-local-pipeline`，放进 `~/.codex/skills/`（设置了 CODEX_HOME 时使用其下的 skills）。在新会话中调用：

> $blender-local-pipeline 对比两个已保存的 Blender 工程，检查睫毛之外的顶点、权重和材质有没有变化。

## 从哪里开始

- [技能入口](SKILL.md) · [工作站设置](references/workstation.md) · [局部保护和验收](references/verification.md)
- [重建与协作](references/rebuild.md) · [通用流程](references/production.md) · [历史案例](references/lineage.md)
- [脸与眼](references/face-eyes.md) · [材质光影](references/surfaces.md) · [形变与动作](references/deformation.md) · [维什戴尔案例](references/wisadel.md)

测试环境为 Blender 5.2.1、PowerShell 7 和外部 Python 3.10。先指定可信的 Blender 与 Python 路径；PNG 完整解码另需 Pillow。脚本说明见验收手册。历史案例中的版本、尺寸和参数不是通用预设。

仅发布工作流和 5 个检查脚本，不含角色资产、游戏资源、聊天记录、第三方插件或本地工程。非官方项目。发布前请自行检查生成的 QA 报告，里面可能含有文件路径与模型数据。
