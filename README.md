<p align="center">
  <img src="assets/icon-256.png" width="96" alt="CL TIFF Analyser">
</p>

<h1 align="center">CL TIFF Analyser</h1>

<p align="center">
  读取、浏览、分析并回写阴极发光（CL）光谱 TIFF 的桌面工具<br>
  <sub>Source repository — a desktop tool for cathodoluminescence spectral TIFF files</sub>
</p>

<p align="center">
  <a href="https://github.com/xmuiewst/cl-tiff-analyser-install/releases/latest/download/cl_tiff_analyser_setup.exe">
    <img src="https://img.shields.io/badge/Download-Windows_installer_(66_MB)-2e7dff?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows">
  </a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab.svg?logo=python&logoColor=white" alt="Python 3.11+"></a>
  <a href="https://github.com/xmuiewst/cl-tiff-analyser-install/releases"><img src="https://img.shields.io/github/v/release/xmuiewst/cl-tiff-analyser-install?label=version" alt="Version"></a>
  <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078d4.svg" alt="Platform">
</p>

> **普通用户请用安装版**：[cl-tiff-analyser-install](https://github.com/xmuiewst/cl-tiff-analyser-install) —— 双击即可安装，无需配置 Python。
>
> **本仓库**面向需要阅读源码、二次开发或嵌入自有流程的开发者。

> **End users: use the installer** — [cl-tiff-analyser-install](https://github.com/xmuiewst/cl-tiff-analyser-install), double-click and go, no Python setup.
>
> **This repository** is for reading the source, extending it, or embedding it in a pipeline.

![界面预览](docs/screenshot.png)

*顶部是 File / View / Image Preset / Help / MCP For AI 五个菜单和快捷栏（快捷栏带 Colour axis 下拉、Export 下拉和当前文件信息）；主图显示 Peak Wavelength（可见光真彩），带黄色 ROI 框和两条已量好的标尺（709.4 nm、300.0 nm）；右侧依次是显示选项（含 Colour axis 色轴）、映射、测量、分析四组控制（Smoothing / Denoise 在 Analysis 组里，FWHM 算法下拉在 R2 右侧）*

*English: the File / View / Image Preset / Help / MCP For AI menus and the toolbar (which also carries the Colour axis dropdown, the Export dropdown and the current file info); the main map shows Peak Wavelength with an ROI box and two rulers (709.4 nm, 300.0 nm); the right column holds display (including the Colour axis), mapping, measurement and analysis (Smoothing / Denoise sit in the Analysis group, the FWHM selector sits beside R2).*

[中文文档](#中文文档) · [English](#english)

---

<a id="中文文档"></a>
## 中文文档

> **关于名称**：本项目与 Delmic B.V. 没有隶属、赞助或背书关系，ODEMIS 是 Delmic B.V. 的产品名称。本工具读取 ODEMIS 采集的 TIFF 并写出 ODEMIS 可直接打开的文件，这是格式兼容，不代表任何官方关联。

### 1. 这是什么

ODEMIS 把一次 CL 采集写成多页 OME-TIFF：一张合成预览图、一张 SEM 巡视图、一张并发图，然后每个波长 bin 一页。**波长轴不在普通 TIFF 标签里**，而在第 0 页 `ImageDescription` 的 OME-XML 中，以每个 `Channel` 一个 `EmissionWavelength` 的形式存放。

本工具做的事情：

1. 解析该结构并还原波长轴（含非均匀 bin 间距）
2. 逐像素映射分析（7 种映射 + 3 种半高宽算法）
3. 光谱多峰拟合、平滑、去噪
4. 温度 / 电压依赖拟合
5. 导出图片、数据、报告，以及能被 ODEMIS 重新打开的 OME-TIFF

### 2. 环境配置

项目自带 `environment.yml`：

```bash
conda env create -f environment.yml
conda activate odemis-py
python app.py
```

不想用 conda 也可以：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

**六个依赖**：

| 包 | 用途 |
| --- | --- |
| numpy | 数组运算、线性代数 |
| scipy | Savitzky-Golay 滤波、曲线拟合 |
| matplotlib | 光谱图与出版级图 |
| tifffile | 多页 TIFF 读写 |
| imagecodecs | **必需**：ODEMIS 的 TIFF 用 LZW 压缩，缺它无法解码 |
| PyQt6 | 界面 |

Python 3.11 及以上。

> **两个坑**：漏装 `imagecodecs` 会报 `requires the 'imagecodecs' package`；conda 的 MKL 版 numpy 在部分机器上 `np.linalg` 会崩溃，所以本项目用 conda 建空环境 + pip 装包（pip 的 wheel 自带 BLAS）。

Windows 也可直接双击 `run.bat`。

### 3. 界面布局

默认深色主题（`#0f141b` 背景、`#2e7dff` 主色、圆角控件、Segoe UI / 微软雅黑），可在 **View → Theme** 切换到浅色或跟随系统，详见下文「主题」。

```
┌──────────────────────┬──────────────────────┬──────────────────┐
│ ① 主图               │ ② 像素光谱            │ ⑤ 右侧控制面板    │
│   ↑点这里选像素        │   ↑点这里切换拟合模式   │                  │
│ [7个映射按钮][FWHM ▼] │                      │  Display Mode ▼  │
│ [Color ▼][Import][Exp]│ [Export ▼]           │  Colour axis ▼   │
├──────────────────────┼──────────────────────┼──────────────────┤
│ ③ ROI 图             │ ④ ROI 光谱            │  … Analysis ▼    │
│ [7个映射按钮][FWHM ▼] │                      │  Wavelength band  │
│ [Color ▼][Exp ▼]     │ [Export ▼]           │  [Select ROI]    │
└──────────────────────┴──────────────────────┴──────────────────┘
⑥ 状态栏：当前操作、警告、处理统计
```

### 4. 七种映射按钮

主图和 ROI 图下方各有一套，四组状态（两个映射、两个色图）完全独立。

| 按钮 | 算什么 | 单位 | 典型用途 |
| --- | --- | --- | --- |
| `Intensity` | 滑块波段内的光谱积分 | counts | 常规 CL 强度分布 |
| `Peak WL` | 每个像素峰值所在波长 | nm | 看发光峰位空间漂移 |
| `Peak Int` | 每个像素最大计数（全谱） | counts | 发光强弱，不受波段影响 |
| `Centroid` | 加权平均波长 `Σ(λ·I)/ΣI` | nm | 峰宽或有肩时比 Peak WL 稳 |
| `Ratio` | 两段波段强度之比 | 无量纲 | 成分 / 应变的空间梯度 |
| `Integ` | **全波段**积分 | counts | 与 Intensity 的区别只在积分范围 |
| `R2` | 单峰高斯拟合优度 0–1 | — | **判断其它映射是否可信** |

**容易混的两对**：

- `Intensity` vs `Integ`：前者只算滑块区间，后者永远算全部波长
- `Peak WL` vs `Centroid`：前者只认最高点（噪声会跳变），后者用整条谱的重心。双峰谱（380 与 505 nm、强度 1:2）时 Peak WL 给 505 nm，Centroid 给约 463 nm

`Ratio` 默认把滑块区间**对半分**：设 400–600 则算 `sum(400–500) / sum(500–600)`，值 >1 表示短波侧强。

### 5. FWHM 三种算法

| 算法 | 怎么算 | 速度 | 何时用 |
| --- | --- | --- | --- |
| Half-max | 找半高两侧交叉位置 | 0.2 ms/像素 | **首选**，不假设线型 |
| Gaussian | 逐像素高斯拟合 | 2.2 ms/像素 | 需要严格宽度 |
| Lorentzian | 逐像素洛伦兹拟合 | 2.2 ms/像素 | 洛伦兹线型 |

三种都**自动剔除物理上不成立的拟合**：宽度超过光谱窗口一半、或 R² < 0.4 的像素判为无效（图上显示 0）。

实测（6kV 数据，窗口 431 nm，上限 215.8 nm）：

| 映射 | 最大 FWHM |
| --- | --- |
| Half-max | 63.1 nm |
| Gaussian | 60.9 nm |
| Lorentzian | 107.5 nm |

全部远低于上限，过滤生效。

### 6. 颜色轴

| 选项 | 用途 |
| --- | --- |
| `Visible (380-780)` | **仅配 `Peak WL` 有意义**，物理真彩 |
| Parula / Turbo / Jet / HSV / Gray / Hot / Bone | 任意映射通用 |

可见光模式超范围像素不会被静默压平：低于 380 nm 走 **UV 端色带**（黑→品红），高于 780 nm 走 **IR 端色带**（暗红→棕），端带内颜色仍随波长渐变。

实测映射：

```
300 nm -> RGB (0, 0, 0)        黑（UV 端带起点）
380 nm -> RGB (255, 0, 255)    品红
450 nm -> RGB (0, 51, 255)     蓝
520 nm -> RGB (36, 255, 0)     绿
600 nm -> RGB (255, 176, 0)    橙
700 nm -> RGB (255, 0, 0)      红
900 nm -> RGB (204, 25, 38)    棕（IR 端带）
```

### 7. 光谱拟合（点击切换模式）

**在光谱图上点一次 = 开启，再点一次 = 关闭。** 开启后**自动跟随像素**：换像素、换 ROI 都会重新拟合。

| 操作 | 结果 |
| --- | --- |
| 点光谱图（第 1 次） | 开启，拟合当前谱 |
| 点主图换像素 | 自动拟合新像素的谱 |
| 点光谱图（第 2 次） | 关闭，恢复原始谱线与标题 |

拟合时显示：原谱实线、拟合曲线虚线、各分量点线、每峰标注中心波长与 FWHM、中心位置垂直虚线、标题显示分量数与 R²。相邻峰自动错开高度避免标签重叠。

峰数由 **BIC 准则**自动选择，并剔除**间距小于光谱窗口 2.5% 的冗余峰**（避免把单峰拆成两个）。

实测（6kV 数据）：

| 像素 | 结果 |
| --- | --- |
| (30, 25) | 2 峰，R²=0.9887，380.8 nm (FWHM 18.2) + 498.6 nm (FWHM 55.8) |
| (1, 1) | 2 峰，R²=0.9963，516.9 nm (FWHM 31.7) + 544.7 nm (FWHM 37.7) |
| (40, 40) | 2 峰，R²=0.9881，381.2 nm (FWHM 18.3) + 504.7 nm (FWHM 49.7) |

### 8. 平滑与降噪

**平滑（Smoothing）** 作用于两处：**光谱曲线的显示**，以及 **FWHM 与 R2 的逐像素拟合**。它**不改变** `Intensity`、`Peak WL`、`Centroid` 等统计量，所以在这些映射图上看不出变化是正常的——切到 `FWHM` 才能看到差异。

实测（相邻点差异之和，越小越平滑）：

```
None   : 5184
9 pt   : 2277
```

**降噪（Denoise）** 作用于整个**工作副本**，之后的光谱、映射、拟合都用降噪后的数据；原始数据保留，可随时切回 Off。完成时状态栏给出量化反馈：

```
PCA 4 comp (99.82% var): mean 9.70 counts, max 1618, 92.8% samples altered
```

**处理后可对比**：开启平滑或降噪时，光谱图额外叠加灰色点线显示未处理曲线（图例 `Raw (before processing)`），处理后曲线标为 `Processed`，标题后缀标出 `| smoothed N pt` 与 `| denoised`。

### 8.1 交互反馈

| 操作 | 界面反馈 |
| --- | --- |
| 主图点像素 | 红色方框标出该像素，右上显示其光谱 |
| ROI 图点像素 | ROI 图上同样出现红色方框（局部坐标），光谱切换到该像素 |
| 框 ROI（Select ROI） | 在主图上按住拖动拉出矩形框；框内按住可整体移动，拖 8 个手柄（四角/四边）改大小；按 **Enter** 确认、**Esc** 取消；确认后 ROI 图与 ROI 光谱才更新 |
| 线扫（Line scan） | 在任意一张图上按住拖出一条线：**带箭头的线，箭头指向终点**（ROI 图上拖会自动换算成全图坐标），松开即弹出结果窗口：强度曲线、峰值/质心漂移、光谱瀑布图；`Save figure...` 一次导出这三张图 |
| ROI 平均 | 弹出结果窗口：均值曲线 + min-max 带 + 多峰拟合标注 |
| 测量 | 在主图**或 ROI 图**上按住拖动即可量一段距离 |

**快捷栏**（菜单栏下方）：`Select pixel` / `Select ROI` / `Line scan` / `Measure`。测量也可从右侧 Measurement 分组的 Measure 按钮启动。

**ROI 框选**：`Select ROI` 后在主图上拖出一个矩形（拖动时显示尺寸）；框内拖动整体平移，四角/四边手柄改大小（光标随位置变成 ↕ ↔ ⤡）；按 `Enter` 确认后 ROI 图与 ROI 光谱才更新并把本次选择写进 ROI；`Esc` 取消重画。

**线扫结果窗口**的光谱瀑布图可以调：`Waterfall X axis` 选 `Distance` 或 `Wavelength`（另一项自动变成纵轴），`Colour axis` 选色图（Turbo / Viridis / Parula / Jet / Gray / Hot / Bone）；`Save figure...` 仍受地图 Image Preset 控制（字体、背景、dpi、网格等）。

**标尺支持多个并存**：每次拖动生成一条，颜色自动轮换（青、黄、红、蓝、紫），中点标注距离。右侧 Measurement 分组列出所有标尺，每项右侧有 `x` 可单独删除，底部 `Clear all` 一次清空，`Reset label positions` 一键把所有标签放回线旁（清掉拖动偏移）。

两张地图都能量。在 ROI 图上拖时，坐标会自动换算成全图坐标存下来，所以同一条标尺在主图上显示的是全图位置，在 ROI 图上显示的是局部位置——只有整条落在 ROI 范围内的标尺才会出现在 ROI 图上。

按像素尺寸换算：`距离 = √(dRow² + dCol²) × 像素尺寸`。6 kV 数据（0.02 µm/px）下 30 像素 = 600 nm。

**像素尺寸来自 TIF 本身**：读第 0 页 OME-XML 里的 `PhysicalSizeX`，不猜、不套默认值。

如果文件里**没有**这个字段（`Angle-resolved` 数据常见，某些手工导出的文件也会缺），标尺和线扫不会编造一个 nm 数值，而是改用**像素**计量并明确标注：

| 情形 | 标尺显示 | 线扫横轴 |
| --- | --- | --- |
| 有 `PhysicalSizeX` | `709.4 nm` | Distance (nm) |
| 无 `PhysicalSizeX` | `35.5 px` + `(uncalibrated)` | Distance (px) |

宁可显示像素，也不给一个看起来合理却错误的物理长度。

**切到 SEM 层时**（Display Mode 选 `SEM Survey` / `SEM Concurrent` / `Composited Preview`），地图上的 ROI 框、像素标记、扫描线和标尺都会收起，拾取同时关闭——SEM 是 512×384 的巡视图，光谱是 75×75，两套网格叠在一起只会误导。已量好的标尺不会丢，切回 `CL Band Intensity` 立刻重新显示，右侧 Measurement 列表里也一直在。

### 8.1.1 显示范围滑条

右侧 `Visualization Options` 里是两条独立的**直方图滑条**（ODEMIS 风格）：`Display range - total` 和 `Display range - ROI`（框出 ROI 之后才出现）——背景是当前映射值的分布直方图，选中区间高亮，下方显示 `Low` / `High`。两条各存各的范围，互不影响，同时作用于界面显示和导出的 PNG。

- 拖动两端可拉窄颜色范围，看对比度；拖动中间高亮区可整体平移（宽度不变），点击外侧则最近的手柄跳到点击处
- 刻度随当前数据现算（换映射、换文件、改波段都会变）
- **数据范围一变（切映射、改波段、平滑、降噪、改 ROI、导入新文件），旧范围自动清掉，滑条回到整段数据区间**——不会出现「手柄卡在最左端拖不动」
- ROI 滑条只重上色、不重算映射和光谱（复用已有结果），拖动手感与 total 一致

界面上的地图也显示比例尺：长度、位置、颜色、字号、衬底都跟随预设，主图和 ROI 图都有。

### 8.1.2 波长波段滑条

`Wavelength band` 是一条 ODEMIS 风格的双手柄波段滑条，取代了原来的 `Min WL` / `Max WL` 两个独立滑块：

- 中间是整幅图的平均光谱预览，两端手柄之间的区域高亮显示
- 上方 `Low` / `High` 显示当前波段（nm），下方 `Center` / `Bandwidth` 显示中心波长与带宽
- 拖任一手柄改波段；拖动中间高亮区整体平移（带宽不变）；`Intensity`、`Ratio` 与显示模式里的 `CL Band Intensity` 会跟着重算
- 平滑、降噪改变工作副本后，预览曲线同步更新

### 8.1 导出图片预设

**Image Preset → Edit preset...** 打开预设对话框，设定一次、长期生效：

| 项 | 可选 |
| --- | --- |
| Background | Dark / Light / White，另有 Transparent 开关 |
| Font | 读取系统全部字体（本机 207 种）；下拉可直接输入搜索，按包含匹配、不区分大小写；留空则用程序默认 |
| Font size | 4–48 pt |
| Bold text | 加粗开关 |
| Resolution | 72–1200 dpi |
| Grid lines | 网格开关（画在图像之上，预览与导出一致）|
| Legend frame and background | 线扫结果图里 `peak / centroid` 图例的边框与底框开关；关掉就是裸文字 |
| Scale bar | 比例尺开关，及下列五项；`Plate behind the bar label` 给标签垫半透明衬底 |
| Measurement rulers | 把测量标尺画进导出图，及下列三项；`Plate behind ruler labels` 同理 |

**线扫结果图的图例**跟着地图预设走：字体用 `Font`，字号是 `Font size − 2 pt`，`Bold text` 决定加粗，`Legend frame and background` 决定有没有边框/底框（和光谱页签里的图例开关效果一致）。

**标尺**需要先在界面上量好，导出时按预设的样式重画：

| 项 | 作用 |
| --- | --- |
| Ruler colour | 线段与标签颜色；留空则跟随文字色（深底白、浅底黑）|
| Ruler label size | 标签字号 4–48 pt |
| Ruler thickness | 线宽 0.5–12 pt |

**ROI 图导出时只画落在 ROI 内的标尺**，ROI 之外的那些自动跳过——主图上量了但不在选区里的尺子，不会出现在 ROI 的图里。

导出后标尺的默认位置在中点右上方；如果在图上挡住了别的东西，可以**直接拖动标签**换位置，导出的图会跟着走。

**比例尺**按 TIF 的真实物理尺寸绘制，不是装饰：填 `200 nm`，程序就用 `PhysicalSizeX` 换算出它在图上该有多长。

| 项 | 作用 |
| --- | --- |
| Bar length | 标称长度（nm），导出时按图像实际宽度换算 |
| Bar position | 左上 / 右上 / 左下 / 右下 |
| Bar colour | 线段和标签颜色；留空则跟随文字色（深底白、浅底黑）|
| Bar thickness | 线宽 0.5–20 pt |
| Bar label size | 标签字号 4–48 pt |

顶部两个位置会把标签放在线的下方，避免与标题重叠。如果填的长度超过图像宽度的 85%，该比例尺不会绘制——那个尺寸在图里已经失去意义了。

**Bar position 的四个角是基准位置**，下方的 `Nudge bar` 在此基础上微调：`←` `→` `↑` `↓` 每次移动 2%，中间显示当前偏移（`+8%, +10%`），`Center` 归零。偏移限制在 ±40% 以内，绘制时还会夹在画面内，比例尺及其标签不会跑到图外。

对话框是**左右分栏**：左边控件放在可滚动区域里，右边是**实时预览**——直接用当前打开的那张图渲染（真实标题、色图、显示范围和物理比例尺），改任何一项立刻重绘，所见即导出。设置保存到 `%APPDATA%\CL-Analyser\settings.json`。

**地图、线扫用下面这套地图预设；光谱类图用 Spectrum 页签里的光谱预设**（见 8.1.2）：

| 导出位置 | 使用的预设 |
| --- | --- |
| 地图（Image → PNG）| 地图预设 |
| 线扫结果三张图 | 地图预设 |
| 光谱（Image → PNG）| 光谱预设 |
| ROI 平均光谱图 | 光谱预设 |
| 分析报告图 | 光谱预设 |

CSV 和 OME-TIFF 不受影响——那是数据，不是图。

白色背景 + 加粗 + 无网格的组合可以直接贴进论文。

**预设可以导出成文件再导入**，方便在多套规格之间切换，或发给同组的人：

| 按钮 | 作用 |
| --- | --- |
| `Export...` | 把当前设置存成 `.json`（带 `kind` 标识和版本号）|
| `Import...` | 读取之前存的 `.json`，套用到表单并立即刷新预览 |
| `Reset` | 恢复默认值 |

典型用法：存一份 `paper-white.json`（白底、粗体、600 dpi、无网格）和一份 `slide-dark.json`（深底、14 pt、网格开），演示前导入即可。

文件内容形如：

```json
{
  "kind": "cl-tiff-analyser/image-preset",
  "version": 1,
  "background": "white",
  "font_family": "",
  "font_size": 12,
  "bold": true,
  "dpi": 600,
  "grid": false,
  "transparent": false
}
```

导入时会校验：不是合法 JSON、`kind` 对不上、字号或 dpi 越界，都会被拒绝或夹到合法范围，不会把界面搞坏。

### 8.1.2 光谱导出预设

光谱类图（ROI 平均光谱、带拟合的光谱、分析报告图）用另一套预设：**Image Preset → Edit preset...** 里的 **Spectrum** 页签，和地图预设互不影响：

| 项 | 可选 |
| --- | --- |
| Background | Dark / Light / White，另有 Transparent 开关 |
| Font | 系统字体，留空用程序默认 |
| Font size | 4–48 pt；图例与峰值标签跟着缩放（图例 −2 pt，标签 −3 pt）|
| Bold text | 加粗开关 |
| Resolution | 72–1200 dpi |
| Grid lines | 网格开关 |
| Min-max band | ROI 平均光谱的 min–max 阴影带，关掉后导出图不画底纹 |
| Plate behind peak labels | 峰值标签的半透明衬底，关掉后只剩文字 |
| Legend frame and background | 图例的边框和底色，关掉后图例只剩文字 |
| Legend position | 图例放在哪个角：Upper left / Upper right / Lower left / Lower right |
| Nudge legend | 在所选角的基础上微调：← → ↑ ↓ 每次 2%，旁边显示当前偏移，Center 归零（和比例尺同一套）|

右侧预览是一张四峰示例光谱（含一个低而宽的峰），改任何一项立即重绘，看到的即导出的样子。

**导出时会弹出编排窗口**（ROI 平均光谱窗口的 `Export figure...`，主界面光谱面板的 Image → PNG、Publication figure 同样走这里）：先看到按预设渲染好的成品预览；标签的字体与加粗跟随预设，在预览里点一个峰值/半高宽标签（或在下拉里选），就能改它的**颜色、字号和 X / Y 位置**，也可以直接在预览上拖动（拖动时文字跟着鼠标走，松手即定）；改哪一项预览立刻更新。`Reset labels` 把标签放回自动位置，`Save figure...` 存图。

自动位置会让标签避开它下方的那段光谱和 min–max 阴影带；靠得近的峰会按标签的实际高度错开，导出前也可以在编排窗口里手动挪开。ROI 平均光谱窗口和光谱面板里同样可以按住标签直接拖。

主图的坐标是全图坐标，ROI 图的坐标是 ROI 局部坐标，两者自动换算。两个图的选择互不影响：在主图点像素只改主图光谱，在 ROI 图点像素只改 ROI 光谱。
**ROI 光谱的两种模式**：框好 ROI 后默认显示平均值（标题 `ROI Average Spectrum`）；在 ROI 图上点任意像素，切换为该像素的光谱（标题 `ROI pixel [r, c]`），再框选一次即恢复平均。


### 8.2 色标条

每张映射图右侧带竖色标，上下标注当前映射的最小值和最大值（1.2k / 12.3M 这类紧凑写法），随色图和映射实时更新。

真彩模式（`Peak WL` + `Visible`）不显示色标，因为波长到颜色的对应是固定的，标尺没有意义。

下拉框始终反映实际使用的色图。`Visible` 只对 `Peak WL` 有意义：在其它映射下选它，程序会**把该面板的映射切到 `Peak WL`** 再上色，状态栏给一句提示；角度分辨（无波长轴）的数据则保持原样并提示改用 Turbo。



### 8.3 长任务进度

逐像素拟合比较慢（但比之前快了约 8 倍）：75×75 的高斯 FWHM 约 1.4 秒，洛伦兹相当，half-max 约 0.1 秒；345×326 的大图高斯/洛伦兹约 24–30 秒，half-max 约 2 秒。

选 `Gaussian` 或 `Lorentzian` 时弹出进度对话框：

- 每行更新一次，显示 `已处理/总行数`
- 实时给出「已用 / 预计剩余」秒数，跑几行后估算就稳定了
- 提供`Cancel`按钮，取消后保持原图不变
- 覆盖所有逐像素映射：三种 FWHM 以及 `R2`（高斯拟合优度，75×75 约 1.4 秒，345×326 约 30 秒）
- `Intensity`、`Peak WL`、`Centroid` 这类整体运算瞬间完成，不会弹窗
### 9. 趋势拟合面板

右侧 `Analysis` 选 `Trend / fit panel` → `Open`。

```
① 主窗口框好一个 ROI
② 在面板里填 Excitation 值（温度 K 或电压 V）
③ 点 [Add current ROI] 记录一个点
④ 换 ROI 或换文件，重复 ③
⑤ 攒够 4 个点后选拟合类型 → [Fit]
```

面板是**非模态**的：开着它也能直接回主窗口换 ROI、换文件，再回来点 `Add current ROI`。关掉窗口或切到别的分析项不会丢点——点存在 `%APPDATA%\CL-Analyser\settings.json` 的 `trend_points` 里，重新打开面板甚至重启程序都还在；要清空点 `Clear`。

| 拟合 | 公式 | 横轴 | 纵轴 |
| --- | --- | --- | --- |
| Varshni | `E(T) = E0 - αT²/(T+β)` | 温度 K | 峰值能量 eV |
| Arrhenius | `I(T) = I0 / (1 + C·e^(-Ea/kT))` | 温度 K | **峰值强度** |
| Linear | `y = ax + b` | 任意 | 峰值能量 eV |
| Quadratic | `y = ax² + bx + c` | 任意 | 峰值能量 eV |
| Power law | `y = a·x^b` | 任意 | 峰值能量 eV |

**参数怎么读**：`E0` 是外推到 0 K 的带隙（GaN 约 3.47 eV）；`α` 是温度系数（1e-4 ~ 1e-3 eV/K）；`β` 与德拜温度相关（200–1000 K）；`Ea` 是**激活能**（几十 meV 多为浅缺陷，几百 meV 涉及深能级）；`R²` 低于 0.9 基本说明模型不适用。

**四个必须注意**：

1. Varshni / Arrhenius 是**温度定律**，填电压算出的数没有物理含义——电压实验请用 Linear / Quadratic / Power
2. 温度必须填**开尔文**
3. 至少 4 个点才能拟合 3 参数模型
4. 所有点的峰值提取应来自同一套判据

### 9.1 当前文件

**顶部快捷栏右侧**显示**当前文件信息**（不再占用右侧栏），导入后显示：

| 项 | 内容 |
| --- | --- |
| 文件名 | 单行显示，太长时中间省略；悬停在上面可看完整文件名与所在目录 |
| 概要 | 尺寸 `75 x 75, 1024 bands`、波段 `283.0-714.7 nm`、像素尺寸 `0.02 µm/px`（同一行；悬停看完整文本） |

窗口标题也同步显示文件名：`CL TIFF Analyser - xxx.ome.tiff`。

没有空间标定的文件，像素尺寸一行会写 `no spatial calibration`。

### 10. 菜单与导出

顶部菜单：

| 菜单 | 内容 |
| --- | --- |
| **File** | Import TIFF... (Ctrl+O) · Export selected area ▸ · Quit (Ctrl+Q) |
| **View** | Theme ▸ Dark / Light / Follow system · Colour bar on maps |
| **Image Preset** | Edit preset... · Reset to defaults |
| **Help** | Documentation · Keyboard shortcuts · Report an issue · Check for updates · About |
| **MCP For AI** | What is MCP for AI?（弹出说明 + 可复制的 MCP 客户端配置）· Copy MCP client configuration |

**快捷栏**除四个工具按钮外还带：`Colour axis`（与右侧 Colour axis 同步，作用于当前选中的地图）、`Export ▾`（Image (PNG)... / Data (CSV)... / OME-TIFF...，与 File → Export selected area 相同）、以及右侧的当前文件信息。

**右侧栏**：Visualization Options（Display Mode、显示范围、Wavelength band、**Colour axis 色轴**、Select ROI/状态）；Mapping（7 个映射按钮 + **FWHM 算法下拉**在 R2 右侧的空格）；Measurement；Analysis（**Smoothing、Denoise** 以及分析下拉/Open/Export 和当前像素指标）。

**导出作用于「当前选中的面板」**。单击主图、ROI 图、主光谱或 ROI 光谱中的任意一个，它的边框会高亮，状态栏显示 `Selected: ...`，之后 File → Export selected area 就是导出这一块：

| 选中 | Image (PNG)... | Data (CSV)... | OME-TIFF... |
| --- | --- | --- | --- |
| 主图 / ROI 图 | 带标题、µm 坐标轴和色标条的 PNG | — | 见下 |
| 主光谱 / ROI 光谱 | 当前光谱图 | 波长-强度 CSV | — |

选中光谱时 OME-TIFF 自动禁用，选中地图时 CSV 自动禁用，菜单项会变灰。

导出下拉不再挤在每个面板底部：颜色轴移到右侧控制面板（带渐变预览），导入导出收进 File 菜单。

**OME-TIFF** 会先问要写什么：

| 选项 | 内容 | 典型体积 |
| --- | --- | --- |
| Full acquisition | 预览 + SEM 巡视图 + 并发图 + 全部波段，ODEMIS 可直接打开 | 7.6 MB |
| ROI, keeping SEM layers | SEM 图层完整，光谱栈保持原网格、ROI 外置 0，几何关系与源文件一致 | 2.7 MB |

既然已经适配 ODEMIS，不再单独提供「仅光谱页」的裁剪导出；真只要数值时用光谱的 CSV 导出更方便。

写出的 OME-TIFF 与源文件同构：4 个 TIFF 序列、`SubFileType`、LZW 压缩、每通道 `EmissionWavelength`、`TiffData` 的 `FirstC` 与 `PlaneCount` 全部对齐。

**每一层都保留自己的物理尺寸和位置。** ODEMIS 的这份数据里，预览图和 SEM 巡视图是 512×384、0.0136 µm/px（视场 6.98 × 5.24 µm），光谱是 75×75、0.0200 µm/px（视场 1.50 × 1.50 µm）——两套尺度本来就不一样，导出后仍按各自的值写入 `PhysicalSizeX/Y` 和 `PositionX/Y`。所以在 ODEMIS 里打开时，光谱叠加块相对 SEM 背景的大小和位置与原始采集一致。

这一点对裁剪导出同样成立：光谱栈保持原网格，只在 ROI 外置 0，几何关系不动。ane` 位置。

导出下拉执行后自动回到占位项，所以**可以连续重复导出**。

### 10.1 自动更新

启动几秒后会自动查一次新版本，有就弹窗：

| 按钮 | 作用 |
| --- | --- |
| **Download and install** | 下载安装包，静默安装完成后自动重启到新版本 |
| **Later** | 关掉提示；勾上 `Do not remind me for` 并可选择一周或一个月内不再打扰 |

卸载程序随安装一起更新，不会在安装目录留下旧东西。想手动查一次用 `Help → Check for updates`。

弹窗里的说明文字来自 release 的正文；如果 GitHub API 被限流（403），会回退到该 release 附带的 `RELEASE_NOTES.md` 资产，最多显示 6000 字符。

### 11. 特殊数据

**角分辨（AR）**：页名为 `Angle-resolved` 的文件自动识别。这类文件**没有波长标定**（`Spectrograph/@wavelength` 为 `0.0`），软件用**通道序号**（1…N）作轴并明确标注，绝不编造 400–800 nm。峰值图改名 **Peak Channel**，用非波长色图。

**无页名文件**：TIFF 若没有 `PageName` 标签，读取器会把所有页当作光谱栈处理（兼容简化导出的文件）。

**带 Anchor region 的文件**：加了校准框的采集会在 1024 个光谱页之后多出几页 `Anchor region`。读取时它不会进入光谱栈（通道数仍是 1024），导出 OME-TIFF 时也不写；各层的 `PhysicalSizeX/Y` 与 `PositionX/Y` 按每层自己的值保留，不会被 Anchor 的数值覆盖。

### 12. 结果可信度自检

1. **看 `R2` 映射**：暗处说明单峰模型不适用，那里 FWHM 不可信
2. **对照 `SEM Survey`**：右侧 Display Mode 切过去，确认 CL 亮区与样品结构对得上

**FWHM 图上的 0 不一定是没信号，也可能是拟合失败。**

### 13. 常见坑

1. 漏装 `imagecodecs` 会报 `requires the 'imagecodecs' package`；装到 2026.11 系列则报 `could not import name 'lzw_decode'`，执行 `pip install "imagecodecs<=2026.3.6"` 回退
2. conda 的 MKL 版 numpy 在部分机器上 `np.linalg` 崩溃——本项目用 conda 建环境 + pip 装包规避
3. ROI 框选和线扫都在主图 / ROI 图上操作，不是点光谱图
4. 点映射按钮前必须先框 ROI
5. 改波长滑块只有 `Intensity` / `Ratio` 会重算
6. PCA 去噪改变定量值，比较前切回 Off
7. AR 的通道号不是波长
8. 平滑只在 `FWHM` 上看得出来

### 14. 无界面调用

```python
from core.reader import read_odemis_tiff
from core.mappings import compute_mapping
from core.processing import apply_denoise
from core.writer import write_cropped_tiff

data = read_odemis_tiff('scan.ome.tiff')
data.spectral_cube          # (rows, cols, bands), uint16
data.wavelengths            # 每通道波长轴，与文件存储一致
data.pixel_size_um          # 来自 PhysicalSizeX

values, info = compute_mapping(data, 'fwhm_gauss', (400, 600))
cube, label, explained = apply_denoise(data.spectral_cube, 'pca4')
write_cropped_tiff('roi.tif', data.spectral_cube[10:40, 10:40], data.wavelengths)
```

### 14.1 MCP 服务器（无界面）

`mcp_server.py` 是无界面的 MCP（Model Context Protocol）服务器，走 stdio JSON-RPC，不依赖 PyQt，也不需要额外装包（只用标准库 + numpy + 现有 core）。

启动：`python mcp_server.py`（由 MCP 客户端拉起，JSON-RPC 走 stdin/stdout）。

| 工具 | 作用 |
| --- | --- |
| `read_tiff` | 读文件：尺寸、波长轴、像素尺寸、层、警告 |
| `compute_mapping` | 算映射（intensity / peak_wl / peak_intensity / centroid / band_ratio / integrated_top / fit_rsquare / fwhm / fwhm_gauss / fwhm_lorentz），可带 band、ROI、smoothing、denoise，并输出 PNG / npy |
| `get_spectrum` | 单像素或 ROI 平均光谱（含峰值、质心、总强度），可写 CSV |
| `fit_spectrum` | 多峰高斯/洛伦兹拟合 |
| `fit_trend` | Varshni / Arrhenius / linear / quadratic / power 拟合 |
| `denoise` | SG / PCA 降噪统计 |
| `export_ome_tiff` | 裁剪导出 ODEMIS 兼容 OME-TIFF |
| `get_preset` | 当前地图导出预设 |

本地调试：`python mcp_server.py --list`；`python mcp_server.py --call read_tiff "{\"path\":\"scan.ome.tiff\"}"`。

安装版（Windows）直接跑 `CL-Analyser.exe --mcp`，不需要 Python 环境：把 MCP 客户端的 `command` 设为安装目录里的 `CL-Analyser.exe`，`args` 设为 `["--mcp"]`。

MCP 客户端配置示例：

```json
{
  "mcpServers": {
    "cl-tiff-analyser": {
      "command": "python",
      "args": ["C:/path/to/odemis-tiff-analyser-python/mcp_server.py"]
    }
  }
}
```

坐标一律 1-based；`roi` 为 `[row_start, col_start, row_end, col_end]`（含端点）；`band` 为 `[low, high]`（nm）。

### 15. 参数速查

界面上所有可调项，以及它们真正影响什么。

| 参数 | 位置 | 取值范围 | 含义 | 默认 |
| --- | --- | --- | --- | --- |
| Wavelength band | 右侧谱图双柄滑条 | 数据实际波长范围 | `Intensity` 与 `Ratio` 的积分区间；上方 Low/High、下方 Center/Bandwidth；其它映射不受影响 | 全波段 |
| 映射模式 | 图下方 7 个按钮 | 7 种 | 见第 4 节 | `Intensity` |
| FWHM 算法 | 图下方下拉 | `Half-max` / `Gaussian` / `Lorentzian` | 见第 5 节 | `Half-max` |
| 颜色轴 | 图下方下拉 | 8 种 | 见第 6 节 | `Parula` |
| 显示模式 | 右侧下拉 | CL band / SEM Survey / SEM Concurrent / Composited / 对应 | 主图显示哪一层 | CL band |
| 平滑窗口 | 右侧 Smoothing | Off / 3 / 5 / 9 / 15 / 25 pt | Hann 窗长度，作用于**显示曲线**与 **FWHM、R2 的逐像素拟合** | Off |
| 降噪方式 | 右侧 Denoise | Off / SG 5 / SG 9 / PCA 2–6 | 作用于整个工作副本 | Off |
| 趋势拟合类型 | 趋势面板 | Varshni / Arrhenius / Linear / Quadratic / Power | 见第 9 节 | Varshni |

**以下是代码里的固定阈值**（改需要动源码）：

| 常量 | 值 | 位置 | 含义 |
| --- | --- | --- | --- |
| `MIN_RSQUARE` | 0.4 | `core/fitting.py` | 单峰拟合 R² 低于此值判为无效，图上显示 0 |
| `MAX_WIDTH_FRACTION` | 0.5 | `core/fitting.py` | 拟合宽度超过光谱窗口的此比例即判为无效，防止把噪声拟合成宽包 |
| 多峰上限 | 4 | `core/fitting.py` | BIC 搜索的最大峰数 |
| 峰间距下限 | 窗口 2.5% | `core/fitting.py` | 间距小于此值的两个峰判为冗余，合并 |
| UV / IR 端带 | 380 / 780 nm | `core/colormaps.py` | 可见光色图的边界，内外使用不同色带 |

**三个常被忽略的取值影响**：

1. **平滑窗口越大，窄峰被压得越狠**。光谱只有 1024 点、跨度约 430 nm，25 pt 相当于 10 nm 的窗，足以把 380 nm 那个半高宽 18 nm 的峰削掉一半。看包络趋势用 15–25 pt，量峰位和峰宽请用 3–9 pt。
2. **PCA 分量越少越平滑，但可能吃掉真实弱峰**。4 分量通常保留 99.8% 方差，是安全起点；2 分量适合信噪比极差的数据，但会让双峰结构塌成一个。
3. **波段滑块只对两个映射生效**。`Intensity` 和 `Ratio` 会跟着变，其余五个永远用全波段。所以拖滑块时看到其它图不动是正常的。
### 16. 作者与许可

作者：**Wang Sentong**，厦门大学。

### 16.1 许可

MIT，见 [LICENSE](LICENSE)。

---
<a id="english"></a>
## English

> **On the name**: this project is not affiliated with, endorsed by, or sponsored by Delmic B.V. ODEMIS is a product name of Delmic B.V. The tool reads TIFF files acquired through ODEMIS and writes files ODEMIS can open directly; that is format compatibility, not an official connection.

### What this is

It reads the multi-page OME-TIFF stack, recovers the wavelength axis from the per-channel `EmissionWavelength` entries in the page-0 OME-XML, and turns it into per-pixel maps, fitted spectra and ODEMIS-compatible exports.

### Setup

```bash
conda env create -f environment.yml
conda activate odemis-py
python app.py
```

Or with plain pip:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Python 3.11 or newer. Six packages: numpy, scipy, matplotlib, tifffile, **imagecodecs** (ODEMIS TIFFs use LZW compression, without it decoding fails), and PyQt6.

On Windows you can also double-click `run.bat`.

### Interface

The default theme is dark: `#0f141b` background, `#2e7dff` accent, rounded controls, Segoe UI / Microsoft YaHei UI. **View → Theme** switches to light or follow-system, see Theme below.

```
┌──────────────────────┬──────────────────────┬──────────────────┐
│ (1) main map         │ (2) point spectrum   │ (5) controls     │
│   click = pick pixel │  click = toggle fit  │                  │
│ [7 map buttons]      │                      │  Display Mode v  │
│ [FWHM v]             │ [Export v]           │  Colour axis v   │
├──────────────────────┼──────────────────────┼──────────────────┤
│ (3) ROI map          │ (4) ROI spectrum     │  ... Analysis v  │
│ [7 map buttons]      │                      │  Wavelength band  │
│ [FWHM v]             │ [Export v]           │  [Select ROI]    │
└──────────────────────┴──────────────────────┴──────────────────┘
(6) status bar: current action, warnings, processing statistics
```

### Interaction

| Action | Result |
| --- | --- |
| Click the main map | Red box marks the pixel (full coordinates), the top-right spectrum follows |
| Click the ROI map | Red box marks the pixel (ROI-local coordinates), the bottom-right spectrum follows |
| Select ROI | Drag a rectangle on the main map; drag inside it to move, drag any of the 8 handles (corners/edges) to resize; press **Enter** to confirm, **Esc** to cancel; the ROI map and spectrum update only after Enter |
| Line scan | Press and drag on either map: the line is drawn as an **arrow pointing at the end point** (ROI-map picks are converted to full coordinates); releasing opens the result window: intensity trace, peak and centroid drift, spectral waterfall. **Save figure writes all three** |
| ROI average | Result window: mean curve, min-max band, multi-peak fit annotations |
| Measure | **Drag** on the main map or the ROI map to measure a span |

**Toolbar** (under the menu bar): `Select pixel` / `Select ROI` / `Line scan` / `Measure`. Measuring also starts from the Measure button in the Measurement group.

**ROI box**: after `Select ROI`, drag a rectangle on the main map (its size is shown while dragging); drag inside it to move the whole box, drag any of the 8 corner/edge handles to resize (the cursor changes to ↕ ↔ ⤡). Press `Enter` to confirm - only then do the ROI map and spectrum update and the selection become the ROI; `Esc` cancels and lets you draw again.

**Line-scan result window**: the spectral waterfall can be adjusted - `Waterfall X axis` picks `Distance` or `Wavelength` (the other becomes the Y axis), `Colour axis` picks the colormap (Turbo / Viridis / Parula / Jet / Gray / Hot / Bone). `Save figure...` is still styled by the map Image Preset (font, background, dpi, grid...).

**Rulers stack.** Each drag adds one, cycling through cyan, yellow, red, blue and purple, with the length printed at its midpoint. The Measurement group lists them all; the `x` on each row deletes that ruler, `Clear all` empties the list, and `Reset label positions` puts every label back beside its line, discarding dragged offsets.

Both maps can be measured. A drag on the ROI map converts its local coordinates to full-image ones before storing, so the same ruler sits at its full-image position on the main map and at its local position on the ROI map - and only rulers lying entirely inside the ROI are drawn there.

Distance uses the pixel size: `length = sqrt(dRow^2 + dCol^2) * pixel size`. On 6 kV data (0.02 µm/px) 30 pixels read 600 nm.

**Switching to an SEM layer** (`SEM Survey`, `SEM Concurrent` or `Composited Preview` in Display Mode) puts the ROI box, the pixel marker, the scan line and the rulers away and turns picking off - the survey is 512×384 while the spectrum is 75×75, and overlaying one grid on the other only misleads. Rulers are not lost: they reappear the moment you switch back to `CL Band Intensity`, and the Measurement list always keeps them.

**The pixel size comes from the file**: `PhysicalSizeX` in the OME-XML of page 0. Nothing is guessed and no default is substituted.

When that field is **absent** (common on `Angle-resolved` data, and on some hand-exported files) the ruler and the line scan do not invent a nanometre value. They switch to **pixels** and say so:

| Case | Ruler reads | Line-scan axis |
| --- | --- | --- |
| `PhysicalSizeX` present | `709.4 nm` | Distance (nm) |
| `PhysicalSizeX` absent | `35.5 px` + `(uncalibrated)` | Distance (px) |

Pixels are honest; a plausible-looking wrong length is not.

### Display range sliders

`Visualization Options` holds two independent histogram sliders (ODEMIS style): `Display range - total` and `Display range - ROI` (the second appears once an ROI exists). The background is the histogram of the mapped values, the selected interval is highlighted and `Low` / `High` are printed below. Each keeps its own range; both drive the on-screen map and the exported PNG.

- Drag either end to narrow the colour range and raise contrast; drag the highlighted middle to slide the whole window (width unchanged); clicking outside jumps the nearest handle there
- The scale is recomputed from the data at hand (mapping, file and band changes move it)
- **Whenever the data domain changes - mapping, band, smoothing, denoise, ROI, new file - the old range is cleared and the slider reopens at the full range**, so the handles can never stick at the left end
- The ROI slider only re-colours: it reuses the cached map and spectrum instead of recomputing them, so dragging feels the same as the total slider

The maps on screen draw the scale bar too: length, position, colour, font size and plate follow the preset, on the main map and the ROI map alike.

### Wavelength band slider

`Wavelength band` is an ODEMIS-style two-handle band selector that replaces the old separate `Min WL` / `Max WL` sliders:

- The whole-image mean spectrum is drawn as a preview, with the selected band highlighted
- `Low` / `High` are shown above the preview; `Center` and `Bandwidth` below
- Drag either handle to change the band; drag the highlighted middle to slide the whole band (width unchanged); `Intensity`, `Ratio` and the `CL Band Intensity` display mode follow it
- Smoothing and denoising update the preview curve

### 10.1 Export image preset

**Image Preset → Edit preset...** opens a preset that applies to every PNG you export:

| Setting | Choices |
| --- | --- |
| Background | Dark / Light / White, plus a Transparent switch |
| Font | every installed family (207 here); the box is editable and filters by substring, case-insensitive; leave on default to inherit |
| Font size | 4–48 pt |
| Bold text | on or off |
| Resolution | 72–1200 dpi |
| Grid lines | on or off (drawn above the image; identical in preview and export) |
| Legend frame and background | frame/box of the `peak / centroid` legend on line-scan figures; off draws bare text |
| Scale bar | on, plus the five settings below; `Plate behind the bar label` puts a translucent plate behind the label |
| Measurement rulers | draw the rulers onto the export, plus the three settings below; `Plate behind ruler labels` likewise |

**Legends on line-scan figures** follow the map preset: `Font` for the family, `Font size − 2 pt` for the size, `Bold text` for weight, and `Legend frame and background` for the border/box (same behaviour as the legend switches in the Spectrum tab).

**Rulers** are measured in the window first, then redrawn at export time in the preset style:

| Setting | Effect |
| --- | --- |
| Ruler colour | line and label colour; empty follows the text colour |
| Ruler label size | 4–48 pt |
| Ruler thickness | 0.5–12 pt |

**A ROI export draws only the rulers that fall inside the ROI**; anything measured outside it is skipped, so a ruler on the main map never leaks into the close-up.

The label sits just above the midpoint by default. If it covers something, **drag the label** and the exported figure follows.

**The scale bar is drawn from the file's real pixel size**, not decorative: enter `200 nm` and it converts through `PhysicalSizeX` to the right on-image length.

| Setting | Effect |
| --- | --- |
| Bar length | nominal length in nm, converted at export |
| Bar position | top left / top right / bottom left / bottom right |
| Bar colour | line and label colour; empty follows the text colour |
| Bar thickness | 0.5–20 pt |
| Bar label size | 4–48 pt |

The two top positions put the label below the line so it cannot collide with the title. A length wider than 85% of the image is skipped - at that point it says nothing.

The four corners are the anchor; the `Nudge bar` row moves the bar from there: `←` `→` `↑` `↓` by 2% a press, with the current offset shown beside it (`+8%, +10%`), and `Center` resets it. Offsets are capped at ±40% and clamped inside the axes when drawn, so the bar and its label cannot leave the picture.

The dialog is **two columns**: the controls scroll on the left and on the right sits a **live preview** rendered from the map actually open - real caption, colormap, display range and physical scale bar. Change anything and it redraws at once, so what you see is what gets exported. Settings persist in `%APPDATA%\CL-Analyser\settings.json`.

**Maps and line scans follow the map preset; spectrum figures follow the Spectrum tab** (see 10.2):

| Where | Preset |
| --- | --- |
| Map (Image → PNG) | map preset |
| Line-scan result, all three figures | map preset |
| Spectrum (Image → PNG) | spectrum preset |
| ROI average spectrum | spectrum preset |
| Analysis report figure | spectrum preset |

CSV and OME-TIFF are untouched - those are data, not figures.

White background with bold text and no grid is ready to drop into a paper.

**Presets export to a file and import back**, so you can keep several and switch between them, or hand one to a colleague:

| Button | Effect |
| --- | --- |
| `Export...` | writes the current settings to a `.json` carrying a `kind` tag and version |
| `Import...` | loads such a file, fills the form and refreshes the preview |
| `Reset` | restores the defaults |

A typical pair: `paper-white.json` (white, bold, 600 dpi, no grid) and `slide-dark.json` (dark, 14 pt, grid on).

Import validates the file: invalid JSON, a mismatched `kind`, or an out-of-range size or dpi is rejected or clamped rather than leaving the dialog in a broken state.

### 10.2 Spectrum export preset

Spectrum figures (ROI average, fitted spectrum, analysis report figure) follow their own preset - the **Spectrum** tab of **Image Preset → Edit preset...** - independent of the map preset:

| Setting | Choices |
| --- | --- |
| Background | Dark / Light / White, plus a Transparent switch |
| Font | installed families; leave on default to inherit |
| Font size | 4–48 pt; the legend and the peak labels scale with it (legend −2 pt, labels −3 pt) |
| Bold text | on or off |
| Resolution | 72–1200 dpi |
| Grid lines | on or off |
| Min-max band | the shaded min–max band of the ROI average; off = no band in the export |
| Plate behind peak labels | translucent plate behind the FWHM label; off = bare text |
| Legend frame and background | the legend's border and fill; off leaves bare text |
| Legend position | which corner the legend sits in: Upper left / Upper right / Lower left / Lower right |
| Nudge legend | moves it from that corner: ← → ↑ ↓ by 2% a press, offset shown beside, Center resets (same scheme as the scale bar) |

The preview is a four-peak sample spectrum (including a low, broad peak); change anything and it redraws at once, so what you see is what gets exported.

**Exporting opens a layout window** (`Export figure...` in the ROI average window; Image → PNG and Publication figure from the spectrum panel use the same one): the preview is the figure exactly as the preset renders it. Peak labels take their family and weight from the preset. Click a label on the preview (or pick it from the list) to set its **colour, size and X / Y position**, or drag it directly - the text follows the pointer while you drag; every change redraws at once. `Reset labels` returns them to automatic placement, `Save figure...` writes the file.

Automatic placement keeps each label clear of the spectrum and the min–max band underneath it, and staggers close peaks by the label's real height; the layout window is there to nudge them by hand. Labels can also be dragged in the ROI average window and in the spectrum panel once fit mode is on.

### The seven mapping buttons

Both maps carry an identical set, and all four states (two mappings, two colormaps) are independent.

| Button | What it computes | Unit | Typical use |
| --- | --- | --- | --- |
| `Intensity` | Spectral integral inside the slider band | counts | Conventional CL intensity map |
| `Peak WL` | Wavelength of the maximum | nm | Spectral shift across the sample |
| `Peak Int` | Maximum count over the full spectrum | counts | Brightness, independent of the band |
| `Centroid` | Weighted mean wavelength `sum(l*I)/sum(I)` | nm | More stable than Peak WL on broad or skewed peaks |
| `Ratio` | Ratio of two band integrals | dimensionless | Composition or strain gradients |
| `Integ` | Integral over the **whole** spectrum | counts | Unlike Intensity, ignores the slider |
| `R2` | Single-Gaussian goodness of fit, 0-1 | - | **Tells you whether the other maps are trustworthy** |

Two pairs that are easy to confuse:

- `Intensity` vs `Integ`: the first integrates the slider band, the second always integrates every wavelength.
- `Peak WL` vs `Centroid`: the first takes the single highest point and jumps with noise; the second uses the centre of gravity of the whole spectrum. On a two-peak spectrum at 380 and 505 nm with a 1:2 ratio, Peak WL reports 505 nm while Centroid reports about 463 nm.

`Ratio` splits the slider band in half by default: with 400-600 it computes `sum(400-500) / sum(500-600)`.

### The three FWHM algorithms

| Algorithm | Method | Speed | When |
| --- | --- | --- | --- |
| Half-max | Half-maximum crossings | 0.2 ms/px | **Default**, assumes no line shape |
| Gaussian | Per-pixel Gaussian fit | 2.2 ms/px | When a strict width is needed |
| Lorentzian | Per-pixel Lorentzian fit | 2.2 ms/px | For Lorentzian lines |

All three reject physically impossible fits: a width above half the spectral window, or R2 below 0.4, is reported as invalid and drawn as zero.

Measured on the 6 kV dataset (431 nm window, 215.8 nm limit):

| Mapping | Worst FWHM |
| --- | --- |
| Half-max | 63.1 nm |
| Gaussian | 60.9 nm |
| Lorentzian | 107.5 nm |

All well below the limit, so the rejection works.

### Colormaps

| Option | Purpose |
| --- | --- |
| `Visible (380-780)` | **Only meaningful with `Peak WL`.** Physically based colour |
| Parula / Turbo / Jet / HSV / Gray / Hot / Bone | Any mapping |

`Visible` only makes sense for `Peak WL`: picking it on another mapping **switches that panel's mapping to `Peak WL`** first and says so in the status bar. Angle-resolved data (no wavelength axis) keeps its mapping and is told to use Turbo instead.

Out-of-range pixels are not silently flattened: below 380 nm uses a **UV end band** (black to magenta), above 780 nm an **IR end band** (dark red to brown), with colour still ramping inside each band.

```
300 nm -> RGB (0, 0, 0)        black, UV band start
380 nm -> RGB (255, 0, 255)    magenta
450 nm -> RGB (0, 51, 255)     blue
520 nm -> RGB (36, 255, 0)     green
600 nm -> RGB (255, 176, 0)    orange
700 nm -> RGB (255, 0, 0)      red
900 nm -> RGB (204, 25, 38)    brown, IR band
```

### Spectrum fitting (click to toggle)

**Click a spectrum once to start, click again to stop.** Once enabled it **follows the pixel automatically**: changing the pixel or the ROI refits.

| Action | Result |
| --- | --- |
| First click on a spectrum | Mode on, fits the current spectrum |
| Click a new pixel on the main map | Refits to the new spectrum |
| Second click on the spectrum | Mode off, restores the raw curve and title |

While fitting the plot shows the measured curve, the model as a dashed line, each component dotted, every peak annotated with centre wavelength and FWHM, a vertical guide at each centre, and a title with the component count and R2. Near-coincident peaks are staggered across three label heights.

The peak count is chosen by **BIC**, and peaks closer than 2.5 % of the spectral window are rejected so one feature is never split in two.

Measured on the 6 kV dataset:

| Pixel | Result |
| --- | --- |
| (30, 25) | 2 peaks, R2 0.9887, 380.8 nm (FWHM 18.2) + 498.6 nm (FWHM 55.8) |
| (1, 1) | 2 peaks, R2 0.9963, 516.9 nm (FWHM 31.7) + 544.7 nm (FWHM 37.7) |
| (40, 40) | 2 peaks, R2 0.9881, 381.2 nm (FWHM 18.3) + 504.7 nm (FWHM 49.7) |

### Smoothing and denoising

**Smoothing** applies to two places only: the **displayed spectrum**, and the per-pixel **FWHM and R2 fits**. It does **not** change `Intensity`, `Peak WL`, `Centroid` or `Integ`, so seeing no difference on those maps is expected - switch to `FWHM` to see it.

```
total variation of the spectrum   None: 5184   9 pt: 2277
```

**Denoise** applies to the whole **working copy**, so spectra, every mapping and every fit afterwards use the denoised data; the imported data is kept and switching to Off restores it. On completion the status bar reports the size of the change:

```
PCA 4 comp (99.82% var): mean 9.70 counts, max 1618, 92.8% samples altered
```

**Comparing before and after**: while processing is active the spectrum plot also draws the untouched curve as a grey dotted line labelled `Raw (before processing)`, with the processed curve labelled `Processed`, and the title gains `| smoothed N pt` or `| denoised`.

### Trend and dependence fits

Right column `Analysis` -> `Trend / fit panel` -> `Open`.

```
1. Define an ROI on the main window
2. Enter the excitation value (temperature in K, or voltage in V)
3. [Add current ROI] records one point
4. Change the ROI or the file and repeat 3
5. With at least 4 points, choose a model and press [Fit]
```

The panel is **non-modal**: leave it open, go back to the main window to change the ROI or import another file, then press `Add current ROI` again. Closing the window or switching to another analysis item keeps the points - they are saved under `trend_points` in `%APPDATA%/CL-Analyser/settings.json`, so reopening the panel or restarting the app restores them. `Clear` empties the list.

| Model | Equation | X axis | Y axis |
| --- | --- | --- | --- |
| Varshni | `E(T) = E0 - alpha*T^2/(T+beta)` | temperature K | peak energy eV |
| Arrhenius | `I(T) = I0 / (1 + C*exp(-Ea/kT))` | temperature K | **peak intensity** |
| Linear | `y = ax + b` | any | peak energy eV |
| Quadratic | `y = ax^2 + bx + c` | any | peak energy eV |
| Power law | `y = a*x^b` | any | peak energy eV |

`E0` is the gap extrapolated to 0 K (GaN about 3.47 eV); `alpha` the temperature coefficient (1e-4 to 1e-3 eV/K); `beta` relates to the Debye temperature (200-1000 K); `Ea` is the **activation energy** (tens of meV points to shallow defects, hundreds to deep levels); an `R2` below 0.9 means the model does not apply.

**Four things to watch**:

1. Varshni and Arrhenius are **temperature laws**. Feeding an acceleration voltage produces a number with no physical meaning; use Linear, Quadratic or Power law for voltage series.
2. Temperature must be in **kelvin**.
3. Three-parameter models need at least four points.
4. Every point should use the same peak-extraction criterion.

### The current file

**File info** now sits on the right side of the top toolbar (the right column no longer holds it) and shows, once a TIFF is loaded:

| Item | Contents |
| --- | --- |
| File name | single line, elided in the middle when long; hover for the full name and folder |
| Summary | shape `75 x 75, 1024 bands`, range `283.0-714.7 nm`, pixel size `0.02 µm/px` on one line (hover for the full text) |

The window title carries the file name too: `CL TIFF Analyser - xxx.ome.tiff`.

Files without a pixel size print `no spatial calibration` on that line.

### Menus and exports

Menus:

| Menu | Contents |
| --- | --- |
| **File** | Import TIFF... (Ctrl+O) · Export selected area ▸ · Quit (Ctrl+Q) |
| **View** | Theme ▸ Dark / Light / Follow system · Colour bar on maps |
| **Image Preset** | Edit preset... · Reset to defaults |
| **Help** | Documentation · Keyboard shortcuts · Report an issue · Check for updates · About |
| **MCP For AI** | What is MCP for AI? (explanation + copyable client configuration) · Copy MCP client configuration |

Besides the four tool buttons the **toolbar** carries: `Colour axis` (mirrors the right-hand Colour axis box, acts on the selected map), `Export ▾` (Image (PNG)... / Data (CSV)... / OME-TIFF..., same as File → Export selected area) and the current file info on the right.

**Right column**: Visualization Options (Display Mode, display ranges, Wavelength band, **Colour axis**, Select ROI/status); Mapping (7 mapping buttons + the **FWHM selector** in the grid cell beside R2); Measurement; Analysis (**Smoothing and Denoise** live here together with the analysis items and the Export button).

**Export acts on the selected panel.** Click the main map, the ROI map, the main spectrum or the ROI spectrum; its border highlights, the status bar reads `Selected: ...`, and File → Export selected area writes that one:

| Selected | Image (PNG)... | Data (CSV)... | OME-TIFF... |
| --- | --- | --- | --- |
| Main map / ROI map | PNG with title, µm axes and colour bar | — | see below |
| Main spectrum / ROI spectrum | the current spectrum figure | wavelength-intensity CSV | — |

OME-TIFF disables itself when a spectrum is selected and CSV when a map is, so the menu tells you what fits.

The per-panel dropdowns are gone: the colour axis moved to the right control column with gradient previews, and import/export moved into File.

**OME-TIFF** asks first:

| Option | Contents | Typical size |
| --- | --- | --- |
| Full acquisition | preview + SEM survey + concurrent + every band, ODEMIS opens it directly | 7.6 MB |
| ROI, keeping SEM layers | SEM layers complete, spectrum on the source grid with the rest zeroed, same geometry as the source | 2.7 MB |

Now that ODEMIS is supported there is no separate spectral-pages-only crop; reach for the spectrum CSV when you only want numbers.

The written OME-TIFF mirrors the source: four series, `SubFileType`, LZW, one `EmissionWavelength` per channel, plus `TiffData` `FirstC` and `Plane` positions.

The dropdown resets after use, so **repeated exports work without reselecting**.

**Every layer keeps its own physical size and position.** In this ODEMIS data the preview and the SEM survey are 512×384 at 0.0136 µm/px (a 6.98 × 5.24 µm field) while the spectrum is 75×75 at 0.0200 µm/px (1.50 × 1.50 µm) - two different scales by design. The export writes each layer's own `PhysicalSizeX/Y` and `PositionX/Y`, so the spectrum block lands over the SEM background at the size and offset it had during acquisition.

That holds for the cropped export too: the spectrum stays on the source grid with only the outside zeroed, leaving the geometry untouched.

### Updating

The app checks for a new release a few seconds after launch and offers to install it:

| Control | Effect |
| --- | --- |
| **Download and install** | downloads the installer, runs it silently and relaunches the app |
| **Later** | closes the prompt; tick `Do not remind me for` and pick a week or a month to stay quiet |

The uninstaller is refreshed as part of the install, so nothing old is left behind. `Help → Check for updates` runs the check again on demand.

The notes shown in the dialog come from the release body; when the GitHub API is rate-limited (403) the updater falls back to the `RELEASE_NOTES.md` asset attached to that release and shows up to 6000 characters.

### Special data

**Angle-resolved (AR)**: files whose pages are named `Angle-resolved` are recognised automatically. They carry **no wavelength calibration** (`Spectrograph/@wavelength` is `0.0`), so the app uses the **spectral channel index** (1..N) and labels it explicitly rather than inventing a 400-800 nm range. Peak maps become **Peak Channel** with a non-wavelength colormap.

**Files without page names**: if a TIFF has no `PageName` tag, the reader treats every page as a spectral slice, which keeps simply-written exports readable.

**Files with an Anchor region**: an acquisition with a calibration frame carries a few extra `Anchor region` pages after the 1024 spectral ones. The reader leaves them out of the spectral stack (the band count stays 1024) and they are not written to the exported OME-TIFF; each layer keeps its own `PhysicalSizeX/Y` and `PositionX/Y`, never the anchor's.

### Sanity-checking a result

1. **Look at the `R2` map**: dark regions mean the single-peak model does not apply, so FWHM there is not trustworthy.
2. **Overlay `SEM Survey`**: confirm that the CL bright regions line up with the sample structure.

**A zero on an FWHM map therefore does not necessarily mean no signal; it can also mean a failed fit.**

### Common pitfalls

1. Missing `imagecodecs` raises `requires the 'imagecodecs' package`. The 2026.11 series removed `lzw_decode` and fails with `could not import name 'lzw_decode'`; requirements.txt caps it at `<=2026.3.6`.
2. The conda MKL build of numpy crashes inside `np.linalg` on some machines, which is why this project creates the conda env and then installs the wheels with pip.
3. ROI selection and line scan both start on the main map or the ROI map, never on a spectrum plot.
4. A mapping button needs an existing ROI.
5. Changing the band only recomputes `Intensity` and `Ratio`.
6. PCA denoising changes quantitative values; switch it off before comparing.
7. The AR channel index is not a wavelength.
8. Smoothing only shows up on `FWHM`.

### Headless use

```python
from core.reader import read_odemis_tiff
from core.mappings import compute_mapping
from core.processing import apply_denoise
from core.writer import write_cropped_tiff

data = read_odemis_tiff('scan.ome.tiff')
data.spectral_cube          # (rows, cols, bands), uint16
data.wavelengths            # per-channel axis, exactly as stored
data.pixel_size_um          # from PhysicalSizeX

values, info = compute_mapping(data, 'fwhm_gauss', (400, 600))
cube, label, explained = apply_denoise(data.spectral_cube, 'pca4')
write_cropped_tiff('roi.tif', data.spectral_cube[10:40, 10:40], data.wavelengths)
```

### Headless MCP server

`mcp_server.py` is a headless MCP (Model Context Protocol) server over stdio JSON-RPC. It imports no Qt and needs no extra package (stdlib + numpy + the existing core).

Run: `python mcp_server.py` (launched by the MCP client; JSON-RPC on stdin/stdout).

| Tool | Purpose |
| --- | --- |
| `read_tiff` | shape, wavelength axis, pixel size, layers, warnings |
| `compute_mapping` | any mapping (intensity / peak_wl / peak_intensity / centroid / band_ratio / integrated_top / fit_rsquare / fwhm / fwhm_gauss / fwhm_lorentz) with band, ROI, smoothing, denoise; optional PNG / npy output |
| `get_spectrum` | pixel or ROI-mean spectrum (peak, centroid, total); optional CSV |
| `fit_spectrum` | multi-peak Gaussian/Lorentzian fit |
| `fit_trend` | Varshni / Arrhenius / linear / quadratic / power |
| `denoise` | SG / PCA denoise statistics |
| `export_ome_tiff` | cropped ODEMIS-compatible OME-TIFF |
| `get_preset` | current map export preset |

Local debugging: `python mcp_server.py --list`; `python mcp_server.py --call read_tiff "{\"path\":\"scan.ome.tiff\"}"`.

The installed Windows build serves MCP directly: run `CL-Analyser.exe --mcp` (no Python needed) — point the MCP client's `command` at the installed `CL-Analyser.exe` with `args: ["--mcp"]`.

MCP client configuration:

```json
{
  "mcpServers": {
    "cl-tiff-analyser": {
      "command": "python",
      "args": ["C:/path/to/odemis-tiff-analyser-python/mcp_server.py"]
    }
  }
}
```

Coordinates are 1-based; `roi` is `[row_start, col_start, row_end, col_end]` inclusive; `band` is `[low, high]` in nm.

### Notes

- Per-pixel fitting runs in a batched, multi-threaded pass: a Gaussian FWHM map over 75x75 takes about 1.4 s (345x326 about 30 s). Half-max is vectorised too, about 0.1 s for 75x75 and 2 s for 345x326; use it for a quick look.
- Fitting is pure numpy (closed-form linear solve plus coordinate descent) rather than a scipy optimiser, which keeps it fast and avoids the native crashes seen with the conda MKL build of numpy.
- Angle-resolved files carry no wavelength calibration, so the channel index is used and labelled as such. No wavelength axis is ever invented.



### Theme

**View → Theme** switches the colour scheme:

| Option | Meaning |
| --- | --- |
| Dark | dark, the default |
| Light | light, better for projectors and print |
| Follow system | tracks the Windows dark/light setting and updates live |

The choice is stored in `%APPDATA%\CL-Analyser\settings.json` and reused next launch. Widgets, plot backgrounds and tick colours all change together.

![Light theme](docs/screenshot-light.png)

*The same window under the Light theme*

### Parameter reference

Every control in the interface and what it actually changes.

| Parameter | Location | Range | Meaning | Default |
| --- | --- | --- | --- | --- |
| Wavelength band | Right-hand spectrum slider | The wavelengths present in the file | Integration window for `Intensity` and `Ratio`; shows Low/High above and Center/Bandwidth below; other mappings ignore it | Full range |
| Mapping | Seven buttons under each map | Seven modes | See the mapping table | `Intensity` |
| FWHM algorithm | Dropdown under each map | `Half-max` / `Gaussian` / `Lorentzian` | See the FWHM table | `Half-max` |
| Colour axis | Dropdown under each map | Eight palettes | See the colormap table | `Parula` |
| Display mode | Right column | CL band / SEM Survey / SEM Concurrent / Composited | Which layer the main map shows | CL band |
| Smoothing | Right column | Off / 3 / 5 / 9 / 15 / 25 pt | Hann window length, applied to the **drawn curve** and to the per-pixel **FWHM and R2 fits** | Off |
| Denoise | Right column | Off / SG 5 / SG 9 / PCA 2-6 | Applied to the whole working copy | Off |
| Trend model | Trend panel | Varshni / Arrhenius / Linear / Quadratic / Power | See the trend table | Varshni |

**Fixed thresholds in the source** (changing them means editing code):

| Constant | Value | File | Meaning |
| --- | --- | --- | --- |
| `MIN_RSQUARE` | 0.4 | `core/fitting.py` | A single-peak fit below this R2 is reported as invalid and drawn as zero |
| `MAX_WIDTH_FRACTION` | 0.5 | `core/fitting.py` | A fitted width above this fraction of the spectral window is rejected, so noise cannot pass as a broad band |
| Peak ceiling | 4 | `core/fitting.py` | Upper bound searched by BIC |
| Peak separation | 2.5 % of window | `core/fitting.py` | Peaks closer than this are treated as one feature |
| UV / IR bands | 380 / 780 nm | `core/colormaps.py` | Boundaries of the visible ramp; outside them the end bands apply |

**Three settings that are easy to misjudge**:

1. **A wider smoothing window flattens narrow peaks.** The spectrum holds 1024 points across roughly 430 nm, so 25 pt spans about 10 nm, enough to halve the 380 nm feature that is only 18 nm wide. Use 15-25 pt to read an envelope, 3-9 pt when peak position or width matters.
2. **Fewer PCA components means smoother but can swallow real weak peaks.** Four components usually retain 99.8 % of the variance and is a safe starting point; two suits very noisy data but can collapse a two-peak structure into one.
3. **The band sliders only affect two mappings.** `Intensity` and `Ratio` follow them; the other five always use the full spectrum, so those maps not moving is expected.
### Author and licence

Author: **Wang Sentong**, Xiamen University.

### Licence

MIT, see [LICENSE](LICENSE).