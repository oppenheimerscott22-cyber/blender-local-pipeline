# 工作站与运行方式

## 最小探查

下面以 Windows PowerShell 7 为例。任意工作目录都可执行；若使用移动副本，直接把 `$k` 设为含 SKILL.md 的路径。脚本默认只读，既不安装软件也不写用户偏好。选择本地路径，避免把离线盘或云占位符当作可用工程。

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$k = Join-Path $homeDir 'skills\blender-local-pipeline'
$envInfo = & "$k\scripts\inspect_host.ps1" | ConvertFrom-Json
$envInfo | ConvertTo-Json -Depth 8
```

- `-Project` 可传具体文件或目录；只列目录本层的候选，不递归扫盘。传入 Unity 工程根目录还会读 `ProjectSettings\ProjectVersion.txt`。
- `-Probe` 显式启动受信任的 Blender 后台工厂进程，查询外部 Python 包发现情况和 NVIDIA 显存。先看候选入口，确认版本符合工程；可用 `-Blender` 和 `-Python` 指定完整路径。未提供 `-Blender` 时选择首个存在的候选：当前会话 `BLENDER_EXE`、示例安装目录、Program Files 下 Blender Foundation 目录。外部 Python 可用 `BLENDER_QA_PYTHON` 指定；避免从 PATH 自动执行 Store 别名。导出器注册不等于成功导出；找到模块不等于二进制依赖都能导入。
- 以下为原工作站配置示例，路径已泛化，使用前换成本机实际路径。

| 场景 | 已知入口或经验 |
|---|---|
| 主程序 | `D:\Blender\blender.exe`，5.2.1 LTS，内置 Python 3.13.13。用 Blender 的 `--python` 跑 bpy，不把系统 Python 模块目录塞进 Blender。 |
| 兼容旧工程 | 同目录下 Blender45 / Blender40 / Blender36；按原工程和插件版本选。旧版只在兼容副本试开，勿回存高版本源文件。 |
| 外部数据处理 | `D:\Python\.venv\Scripts\python.exe`，3.10.21，曾检测到 NumPy、SciPy、Pillow、OpenCV、trimesh、PyYAML。只借解释器，不启动 ComfyUI 或更改其依赖。`python`、`py` 可能只是 WindowsApps 别名。 |
| 配置 | `%APPDATA%\Blender Foundation\Blender\5.2` 下 `extensions\user_default` 与 `scripts\addons` 分别存放扩展与旧式插件。曾见 Fleshy、LoopTools、Eye Animation、Shape Key Mirror Plus、MCP、face_orbit。按当前使用的版本核查。 |
| 资源 | `E:\Blender` 是数据目录，不是程序安装目录。`projects`、`textures`、`cache`、`output`、`autosave` 用途不同。不要把自动保存当可丢弃缓存。 |
| 引擎交付 | 可见 `D:\UnityIntl\2021.3.34f1\Editor\Unity.exe` 和 `C:\Program Files\Unity 2021.3.34f1\Editor\Unity.exe`；读工程版本，确认编辑器渠道、导入设置和平台。不要默认升级工程。 |
| 性能 | 本机曾检测到 RTX 5070 Ti Laptop，约 12 GiB 显存。用当下空闲值而非总量估算；后台 Blender、前台视窗和其他程序会争用显存。 |

**插件状态分三层**：磁盘存在、当前用户会话启用、在目标对象上可运行。工厂启动只验证内置环境。若连接到用户授权的 Blender 会话，先只读以下字段；缺少连接时明确说未核实，不启动第二个监听服务。

```python
import bpy
print(bpy.app.version_string, bpy.data.filepath, bpy.data.is_dirty)
print(bpy.context.scene.name, getattr(bpy.context.active_object, "name", None))
print(sorted(bpy.context.preferences.addons.keys()))
```

## 工程快照与差异

选好两个**已保存**的 .blend 后，在工程外的可写目录运行以下示例。`$src` 和 `$rev` 必须是本轮确认过的原版与改版完整路径。不给它们隐式默认值。固定使用相同的 Blender 版本；先确认内存足够，不并发开大文件。

```powershell
$b = $env:BLENDER_EXE
$py = $env:BLENDER_QA_PYTHON
$hostInfo = & "$k\scripts\inspect_host.ps1" -Probe -Blender $b -Python $py | ConvertFrom-Json
$hostInfo.blender_factory
$qa = Join-Path $PWD ('QA_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
New-Item -ItemType Directory -Path $qa -ErrorAction Stop | Out-Null
function New-BlendReport([string]$File,[string]$Label) {
  $f = (Get-Item -LiteralPath $File -ErrorAction Stop).FullName
  $target = Join-Path $qa "$Label.json"
  & $b --background --factory-startup --disable-autoexec $f --python-exit-code 12 --python "$k\scripts\blend_snapshot.py" -- --expect $f --out $target --weights --look
  if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $target -PathType Leaf)) { throw "快照失败：$Label" }
}
New-BlendReport $src 'before'
New-BlendReport $rev 'after'
& $py -I -B -X utf8 "$k\scripts\compare.py" blend "$qa\before.json" "$qa\after.json" --out "$qa\delta.json"
if ($LASTEXITCODE -ne 0) { throw '比对未完成' }
Get-Content -LiteralPath "$qa\delta.json" -Raw -Encoding utf8
```

- 顺序有意义：先禁止自动运行文件脚本，再加载文件，最后运行指定检查脚本。`--expect` 防误查默认立方体。工厂环境下依赖自定义驱动或插件的最终变形仍须在对应环境验收。
- 快照按已保存的数据块记录基础网格、顶点顺序、面/边、UV、角法线（接口可用时）、材质槽和面分配、形态键坐标、父子关系、骨架静置姿态。`--weights` 额外比较每顶点组与权重，较慢；两端保持一致。统计按唯一基础网格，不是可见面、细分后面数或引擎开销。零面积按基础三角形面积等于零计，近零、穿插、法线方向仍单查。
- `delta_count` 是发生增删改的条目数，不是改变的顶点数或相似百分比。对象改名会表现为增删。相同拓扑不等于相同位置；`positions` 非预期变动时先查共享 Mesh。对于“只改眼睛”且眼脸共网格，另用原始顶点索引核对允许区域之外的最大位移；先确认拓扑相同并按世界变换和 `scale_length` 换算毫米。
- `--look` 是可选扩展，两份快照必须同开同关。比较材质和着色组的节点名、常见参数、输入输出默认值、色带、连线及当前相机/曝光等。改了未使用节点也可能有差异，改了未覆盖的自定义属性、灯光或纹理内容也可能零差异；用 [局部验收](verification.md) 交叉核对。旧快照不含该字段时仍可相互对比。
- 文件图像区分已打包、存在、缺失、待查；UDIM、序列、生成图、链接库需另查。快照不测像素内容、全部节点属性、修改器参数、约束、驱动求值、动画曲线或最终画面。
- 脚本不保存 .blend；输出 JSON 必须是新文件。`compare.py` 不给 `--out` 时只打印；给 `--strict` 时差异或帧/场景/版本上下文不同返回 2，适合期望完全一致的回读。先确认命令参数和报告确实有效。

## 归档与目录比对

比较原始归档 A 和当前目录 B，先看 ZIP 的根目录；只有多包了一层统一文件夹才传 `--strip-a 1`。两端也可以都是目录或 ZIP。先手动设定 `$zip`、`$tree` 为本次用户资产路径。

```powershell
$z = [IO.Compression.ZipFile]::OpenRead($zip)
try { $z.Entries | Select-Object -First 8 -ExpandProperty FullName } finally { $z.Dispose() }
& $py -I -B -X utf8 "$k\scripts\compare.py" assets $zip $tree --strip-a 1
```

相对 A，`added` 是 B 独有，`removed` 是 B 缺少，`changed` 给出同路径的两端 SHA-256。默认每侧最多 4096 MiB 未压缩数据；按需改 `--limit-mib`。不解包、不回填，不自动忽略大小写冲突、链接或空输入。不在被比较的树内写报告。结果用于定位差异，不自动决定哪个版本正确。

## 换机使用

解压时只保留一个 `blender-local-pipeline` 文件夹，确认 `SKILL.md` 直接在它下面；放到目标 Codex 的用户 skills 目录，或直接把它作为只读手册与脚本目录使用。不要复制原电脑的用户配置覆盖新电脑。检查命令中四个变量：`$k` 是技能根，`$b` 是实际 Blender 主程序，`$py` 是外部 Python 3.10+，`$qa` 是当前项目之外的可写新目录。

非 Windows 环境跳过 .ps1，手动指定入口；下面是等价参数示例，先设置环境变量为本地真实路径。Blender 脚本使用其内置 bpy 与 NumPy，而非普通 Python。原机已测版本见上表，换系统或 Blender 版本需先用小工程自测。

```sh
"$BLENDER_EXE" -b --factory-startup --disable-autoexec --python-exit-code 12 --python "$K/scripts/blend_snapshot.py" -- --host
"$BLENDER_EXE" -b --factory-startup --disable-autoexec "$SRC" --python-exit-code 12 --python "$K/scripts/blend_snapshot.py" -- --expect "$SRC" --out "$QA/before.json" --weights --look
```

转移真实工程时另备所有授权的关联资产；先记录 Libraries、FILE/UDIM、缓存、字体和绑定依赖。由 Blender 解析 `//` 路径，移动时保留层级。对只在旧盘存在的绝对路径逐项建立映射，仅在副本重定位后重开，不能全盘按同名图片替换。缺解算插件可先看已烘焙副本，不能由此宣称已恢复可编辑模拟。
