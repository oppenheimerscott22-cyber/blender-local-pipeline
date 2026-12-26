# V2 的局部保护与交付工具

先按 [工作站](workstation.md) 设定 `$k`、`$b`、`$py`、全新可写 `$qa`、已保存 `$src` 和 `$rev`。工具不保存原工程。只用可信任的本地文件，QA 放在工程和被比较目录之外。敏感工程的 NPZ 含原顶点坐标，JSON 含路径与对象名称，只作本地验收，不随公开成品发布。

| 要证明什么 | 最小证据与边界 |
|---|---|
| 确认是本轮修改的版本 | 源文件路径、大小与 SHA-256；检查实开场景、依赖和未存修改。渲染图名不能证明输入工程 |
| 只改指定的眼睫或衣料 | 先比较整工程 `--weights --look`，再在共用网格上冻结允许区域；两者都做。名称不同先人工对齐 |
| 材质改动没带动模型 | 对比 `differences.meshes` 的 positions、topology、uv、shapes、material_indices，以及 objects 的矩阵和权重、rigs 的 rest。对驱动引起的变形另看实际求值 |
| 灯变了还是材质变了 | `subitems.materials`、`shader_groups` 找具体节点；`context_changed` 检查引擎、单位、相机、曝光。实际灯位、灯强、环境与合成仍要另查 |
| 贴图包没被换错 | 按清单查头、尺寸、字节与 SHA-256；前后包同一相对路径由 `compare.py assets` 对比。颜色空间、材质实际采样和压缩后观感单查 |
| 动画没退步 | 先恢复相同动作、NLA、缓存与帧，再看求值后的中性、半程、极值和回稳，不能用基础网格哈希替代 |

快照签名不是 .blend 的文件哈希。开始前运行 `$srcHash = (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash`，完成后用 `(Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash -eq $srcHash` 确认原件未改，并另记 `Get-FileHash -LiteralPath $rev -Algorithm SHA256`。外部贴图与链接库不在主文件的哈希范围内。

## 1. 只改一块：在修改前冻结白名单

例：只修双眼共用的脸壳上某一组点，而不是允许整张脸变化。先确认**同一对象、同一网格和索引**，从基线查实际名字，不猜“右眼”。允许组按正权重成员计算；可以使用已有清晰的区域组，不能拿包含整张脸的宽泛蒙皮组代替。没有准确的组时从经确认的选区记录零基顶点索引到一个 JSON 数组，不能从改后差异反推白名单。

```powershell
# $objName 与 $groupName 来自本次原件；零基索引方式用另一种 $allow。
$ref = Join-Path $qa 'base-region.npz'
$report = Join-Path $qa 'protected.json'
$guard = Join-Path $k 'scripts\region_guard.py'
$allow = @('--allow-group', $groupName)
# $allow = @('--allow-indices', (Join-Path $qa 'approved-ids.json'))
$domain = @('--object', $objName)
# 核查某个形态键的绝对点坐标时两端都加；不加即检查基形。
# $domain += @('--key', 'Blink')
# 若项目无单位，先用标尺核实每单位毫米数，两端同时指定。
# $domain += @('--mm-per-unit', $verifiedMM)
& $b -b --factory-startup --disable-autoexec $src --python-exit-code 12 --python $guard -- freeze --expect $src --reference $ref @domain @allow
if ($LASTEXITCODE -ne 0) {throw '未建立可信冻结区'}
# 之后才制作另存的 $rev。示例 0.001 mm 仅用于同拓扑、小幅编辑，按尺度和浮点精度确认公差。
& $b -b --factory-startup --disable-autoexec $rev --python-exit-code 12 --python $guard -- test --expect $rev --reference $ref @domain --tol-mm 0.001 --out $report
$exitCode = $LASTEXITCODE
if (Test-Path -LiteralPath $report) { Get-Content -LiteralPath $report -Raw -Encoding utf8 }
if ($exitCode -ne 0) {throw '超出许可区域或输入不可比，暂停合并'}
```

- 每个对象/形态键单独用新文件名。只要拓扑、对象名、网格名、场景、帧、单位或 Blender 版本不同就停止比较；点序有疑点也要人工查。若重拓扑，改用同机位深度和表面距离、UV 及实际动作比较，绝不直接用旧索引。
- 脚本比较的是**未求值**网格的基形或指定键绝对坐标，不是形态键相对增量或混合后姿态。取“旧世界线性变换下的局部位移”和“实际世界位置位移”中的较大值，统一为 mm。`inside/outside` 给出区域大小、超差数、最大值与最差 10 个点号。`protected_ok` 还要求对象变换未变、使用顶点组时正权重成员未变。权重数值另用 `--weights` 查。
- 测试失败时先看是否有**本次新生成的**报告。区外位移、成员或对象变换变化有报告且返回非零；参数错误、输入不相容等可能没有新报告。禁止使用旧报告冒充通过。`protected_ok=true` 仅说明所查位置没越界；若要求确有形变，另看 `inside.max_mm` 和同机位渲染。单点未动不代表材质或动画没变。

## 2. 排除“只换了一张图”以外的差异

`compare.py blend` 的 `--strict` 用于预期零差异的回读；正常改版时先不加，按清单逐项看。`delta_count` 不计上下文差异；即使它是 0，也要看 `context_changed`。材质签名会检查一些未连接输入及未使用的材质，不会识别所有节点类型、自定义驱动、字节相同但解释方式不同的最终效果。灯光和贴图都要单独查。

**清单工具**适用于 UTF-8/BOM CSV，默认位于纹理根目录的 `Textures.csv`，每行一张 PNG。必含 `Folder,Name,SHA256`（根目录文件的 Folder 为空），另填 `Width,Height`；仅当文件夹名为 `Proxy2K`、`Work8K`、`Master16K` 时，缺尺寸可按 2048、8192、16384 正方形补齐。`Bytes` 非空才比较。清单必须来自可信基线，而不能为验证未知包现算现填。

```powershell
& $py -I -B -X utf8 "$k\scripts\check_maps.py" $texRoot --manifest Textures.csv
if ($LASTEXITCODE -ne 0) {throw '清单或 PNG 校验未通过'}
# $proxyCsv 是根目录下仅列代理图的独立清单；$count 来自预期交付规格
& $py -I -B -X utf8 "$k\scripts\check_maps.py" $texRoot --manifest $proxyCsv --expect-count $count --decode
if ($LASTEXITCODE -ne 0) {throw '代理图未全部通过解码'}
```

默认仅用标准库检查路径、重名、PNG 文件头、IHDR CRC、尺寸、可选字节数及 SHA-256，不从路径外取文件。`--decode` 另需外部解释器可用的 Pillow，逐张读取静态 PNG，限制单张最多 8192² 像素与 512 MiB，超限报错，勿用于整套 16K。原 W33 的 69 项来自三档各 23 张，不是其他项目的固定数量。工具不验证 ColorSpace、像素 CRC 或清单外新增文件。退出码 0 通过，1 清单项目出错，2 参数或清单配置错误。

## 3. 换机后最短自测

1. 在真正的用户工程之外用一个已保存小样，跑两次同参数快照到**不同路径**，严格比较应为零差异。对照副本只改一个材质的一个参数，确认 `--look` 能报出目标节点；只改曝光时应报上下文而不是网格改变。
2. 在小样上选一小组已确认索引，组内移动一处应通过区域保护；组外移动超过公差应失败；把出界点追加到目标组仍应失败。测试使用新文件，不要覆盖原件。
3. 新资产包检查解压最外层是否唯一；压缩包与实际目录做严格比对。核查链接、丢图、渲染和导入另行完成。需要排查时，可在技能根目录运行 `Select-String -Path .\references\*.md -Pattern '闭唇|黑雾|Look8G' -Encoding utf8`，按命中的文件与章节选读。
