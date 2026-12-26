# 维什戴尔｜版本证据、历史参数与恢复入口

这些结论来自 2026-12-26 可读的源文件目录、脚本、说明和 QA。表中数值是**对应版本的记录**，不是本轮重渲或新角色的目标值。文件是否仍可用要现场复核。未见原件的版本不插值补史。跨机查找先按相对路径和文件名，再按报告、内容和 SHA-256 匹配。

## 路径缩写与分流

- `P`：原工作区 `PROJECT_ROOT`。`D`：`D:\Documents`。`E`：`E:\`。`W`：`E:\Documents\Wisadel`。
- `B`：`D\Wisadel_W47\W480\A482`，`B\Build` 是一批历史制作程序。`A`：`B\Eye512\A4_Refine`。`O`：`A\Look8_AmberSilk\Fork\OpticsLab`。路径缩写只用于本页，不是环境变量。
- 问“原来那版”先用**想保留的局部**反查。找眼神不要把全身工程整个倒退；找未换骨架版不要只换回一张贴图。对手改、镜像、平滑、平涂和灯光试版分别确认；锁住非目标数据。
- `_Eyes`、工作台、Demo、Acting、渲染、ZIP 是不同用途；只有指定版本的可编辑工程与关联文件齐全时才算能接着改。`.blend1` 不是新版本。较新的图可出自较早的模型。
- **只借一项**：取来源与目标各一份快照，检查对象、本地坐标、拓扑和顶点序、UV/骨表是否同一套。相同才按原索引迁移局部增量；否则按轮廓和解剖位置建对应，分区重投影。复制控制时查驱动依赖。中性、半程、极值与关闭新控制四态验收。不存在“照抄另一张脸又保证表情完全不变”的默认前提。

## 从试装到分件、绑定和烘焙

| 目标 | 找哪份证据 | 留下的做法与陷阱 |
|---|---|---|
| 初期脸与发冠 | `P\Wisadel_R8\00_交接说明.md` | 静态试装稿，头部与全身、白模与彩稿分别看。发顶塌先查发根高度、分缝与后脑，不用材质亮斑撑体积。与 W 目录下后来的 R8 交接不同。 |
| 身体、鞋裤和拆件 | `P\Wisadel_UV13\使用说明.txt`、`Wisadel_Body16\说明.md`、`Wisadel_White17\使用说明.md` | 早期身体七分件。`_PBR`、`_Project`、`_UV` 分别对应原坐标材质件、装配坐标件、有 UV 白模。只替换指定编号，先隐藏旧件排除共面。ID 色不是底色，参考图不是展开贴图。 |
| 眼眶、头发与头饰 | `P\Wisadel_Eyes18\说明.md`、`Wisadel_Design21`、`Wisadel_24\使用说明.md` | W18 的 01–08 加 09A 发与 09B 头饰，共十个装配网格，分件各用 0–1 UV；勿合并后共用一张图。W24 的 Gaze 默认 38°，局部刘海透光是合成效果，不把眼睛放到发片前；侧后方须衰减。 |
| 服装层、初绑 | `E\Wisadel_W26\使用说明.md`、`E\Wisadel_W27\操作说明.md` | W26 记录 23 张内嵌图，外套／内搭／试衣／武器四层切换。W27 Rig 才是编辑版，Demo 的 96 帧、24 fps、第 66 帧闭眼用于测试，不是后续固定时间码。 |
| 高分贴图和旧 PV | `E\Wisadel_W33\打开工程.md`、`使用说明.md`、`Textures.csv` | 名为 W33 的根目录实际并存 W34–W40。W36c 的 Hero／Acting 分开，Proxy2K 调形、Work8K 复查、Master16K 留母版。W36 的 72 个 5° 方位可复查断层；方内眼角是当时试法，不能覆盖后来的圆钝要求。W39 Figure、Game 与 W40 独立动作文件用途不同。 |
| 口型、手、衣料 | `D\Wisadel_W41\读我.md`、W42 `交付说明.md`、W43 `参考与验收.md` | W41 口型和衣料分开比较。W42 GLB 记录 113,407 三角、91 蒙皮关节、10 段动作；通用查看器与自定灯光表现不同。W43 的 A/B 是同版内迭代，跨版手型看 `QA/W43_hands.png`。 |
| 服装受力、背挂与五件道具 | W45、W46 的 `W*_使用说明.md`，W47 `W47_4_说明.md`，`B\Armory487`、`B\Set496\Mounts.json` | W45 TEdit 不是现行 A 姿。W46 局部受力 0/1、2K 预览采样上限是重要变量。W47.4 四件背挂与后续五件分件口径不同。后者是 Cannon、Dagger、Lance、Launcher、Mantis；矩阵先确认参考空间，不能跨骨架直接用。 |
| 高低模与放松闭口 | `B\Release\使用说明.md`、`B\Rest483` | W48.2 的 Low_A 是编辑版，High_A 为烘焙源，FaceLab 是独立演示。GLB 标准/轻量记录 99,844 / 60,925 三角、174 变形骨、最多 4 权重；低模含控制器共 297 骨，勿混作导出骨数。隐藏的 `01_Face.001` 是驱动源。W48.3 另有 FaceLab、FleshyLab、TailLab 和不同绑定版。 |
| 发尾和动作模板 | `B\Groom484`、Spring485/486、Silver489、Hair491、Stage492/493、Motion494 | Original_A 与 Perlica_A 区分骨架。W49.2 的来源记录为 Silver489 的 Original_A；W49.3 的 Contact、Proxy 是求解用，HandK 是动作。模板换动作必须重算缓存。详见 [形变案例](deformation.md)。 |
| 精修前眼神、手改和 A4 | `B\Set496\Wisadel_Eyes_Before495.blend`、`Wisadel_Eye_Edit.blend`，`B\Eye512\Wisadel_W512_Full.blend` 与 `Wisadel_W512_Eyes.blend` | 早期眼神与 W51.2 是不同回退点。A4 全身另在 `E\Wisadel_W512\Star\HandMirror\Canthus\A4\W512_A4_Full.blend`。A4 派生文件有外链，迁移勿漏母文件。用户点名平滑版时，确认预览、修改历史与手改范围；目录存在不代表某个全身版还在。 |

## 逐项恢复 Look 系列

每条均为有出处的例子；开关名中的数字是控件顺序，不跨文件通用。临时要一项时只追该项，尤其不要把带笑嘴、上扬眉或试验瞳色连带回移。

| 证据（相对 A，另有标明除外） | 记住什么 |
|---|---|
| `IrisArc_QA.json`、`TurnIn_QA.json`、`Look4_QA.json` | 从控制项和镜像方向辨认试版。检查非目标区位移、眼白遮挡、驱动、外链和能否回退，勿按“左边那个”猜文件。 |
| `Look5_Arc8682_QA.json` | 这一次参考滚转约 31.65°；98 样点的平均曲线误差 6.851 → 1.058 px，RMS 8.321 → 2.095 px。睫峰 X 35.135 → 39.614 mm，宽约 49.499 mm 不变，非上睫区和下睫毛记录位移为 0。这不是整脸相似度或其他图的滚转角。 |
| `Look5_SilkTip_QA.json`、`Look6_Plume_QA.json` | 内睫圆锋与丝感分控。Look6 的叠束、细锋和柔光独立测试；当时两层每眼 11／16 条，新增 5,792 三角，属近景成本，别自动套给低模。 |
| `Look7_CelAmber_QA.json` | 从 Look6_Plume 出发，虹膜平涂 1、眼白平涂 1、睫毛平涂 0.36、虹膜自发光 0.78；D/E 均是 4096² sRGB 彩图。几何对照为零也可能改变整个眼神。 |
| `Look8_AmberSilk\Look8_QA.json` | 由 Look7 派生。两眼各 56 个边缘采样点，按该脚本的有符号深度由 −0.2574 到 1.7923 mm。内凹、遮挡、分层、高光、透色独立。回退检查 0 mm；不把局部深度当球体半径。 |
| `Look8_AmberSilk\Fork\Look8B_QA.json` | Fork 不只分叉，还涉及眉眼角、颌面、鼻唇和净色；面部提光记录 0.78。比例字段以其脚本的 axes 定义为准。找闭唇先核实其下 Rest512、SoftLip 和 Closed 各自的基线，而不是用带笑口型直接压平。 |
| `O\Look8C\check.json`、`O\Look8D\checks.json` | C 来源是 Fork 下的 SoftLip；D 从 C 改建。D 双眼有眼白衬底、星瞳和两种独立高光，报告双眼 1,054 点、1,828 三角；不是脸部总数。`OpticsLab` 是研究用，不等于最终角色。 |
| `O\Look8E\Verified.json` | 从 D 做材质对照。该次主光 −31.70°，面部阴影 0.68、交界柔度 6 mm、双高光 0.86、第二法线 0.52、透光 0.66、肤色阴影 0.55、补光 0.45。用材质开关隔离影响，换头部尺度重校毫米值。 |
| `W\Look8F\F_build.json`、`F_check.json` | F 从 E 转入新目录。记录 329 骨、97 张打包图，14 项表情控制中闭口线 1，其他项 0。查中性态、牙龈舌体、脸部权重与睫毛跟随，不把名称里的旧骨数当实数。 |
| `W\Look8G\G_art_build.json`、`G_art_check.json` | G 的 Art 交付从 F 构建，另存 `Wisadel_Look8G_Art.blend`。记录 6 层 UV、97 张打包图、121 项 F/G 驱动；调色前后姿态差 0。构建记录 G 的零三角 6 与回读 neutral 的 2 口径不同，先复现同一姿态和统计范围，不宣称“修掉 4 个”。历史目录相对 ZIP 多四个 Velvet 文件，另有虹膜和配置两处差异。 |
| `P\Look9Tools\studio.py`、`make.py` 与 `W\Look9\QA\cameras.jsonl` | 工具把 Look8G_Art、第 1 帧当起点，依赖 QA/source.json 的对象编号。历史首张 G_day_0 是 800×848、263 mm、12 采样的 EEVEE 草图。检查时该目录有试验资料但未见保存版 Look9 .blend；目标文件名、效果图和工具存在均不证明已交付。 |
| `W\R7\Checks\verified.json` | 另一条 Unity 资产验收线：2021.3.34f1，世界/UI 独立骨架实例、共享几何，7 网格、377,227 三角，采样 207 帧。报告明确未供动画控制器、未作游戏运行测试。R9 交接也不能当作 Look9 定稿。 |

## 程序考古：先读后移植

- `B\Build`：拆件／腰带看 `waistfit483_qa.py`、`zip483.py`；道具看 `arm487.py`、`metal488.py`、`metal489.py`；运动看 `spring485.py`、`gait491.py`、`walk494.py`；眼部看 `Look5_Arc8682.py`、`Look5_SilkTip.py`、`Look6_Plume.py`、`Look7_CelAmber.py`。先读参数的坐标空间、输入版号、绝对路径、导入时执行内容及保存副作用，勿整套重跑。
- `P`：`Look8_AmberSilk.py`、`Look8B_Fork.py`、`AmberC.py`、`DawnD.py`、`Look8E.py`、`Look8F.py`、`Look8G_Art.py` 及 `Look9Tools` 是历史实现线索。只迁移所需算法，在当前资产上按对象名、结构和单位重新定位，输出到新路径。
- 若只剩 QA 或渲染，标为“有方法/有对照、无可编辑源”。若原机资料不在，依本页的参数案例和对应专题重做小样，不能声称从原件恢复。
