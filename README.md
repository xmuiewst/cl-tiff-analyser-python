<p align="center">
  <img src="assets/icon-256.png" width="96" alt="CL TIFF Analyser">
</p>

<h1 align="center">CL TIFF Analyser</h1>

<p align="center">
  读取、浏览、分析并回写阴极发光（CL）光谱 TIFF 的 Windows 桌面工具<br>
  <sub>Read, explore, analyse and write back cathodoluminescence (CL) spectral TIFFs — for Windows</sub>
</p>

<p align="center">
  <a href="https://github.com/xmuiewst/cl-tiff-analyser-install/releases/latest/download/cl_tiff_analyser_setup.exe">
    <img src="https://img.shields.io/badge/Download-Windows_installer_(66_MB)-2e7dff?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows">
  </a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT"></a>
  <a href="https://github.com/xmuiewst/cl-tiff-analyser-install/releases"><img src="https://img.shields.io/github/v/release/xmuiewst/cl-tiff-analyser-install?label=version" alt="Version"></a>
  <a href="https://github.com/xmuiewst/cl-tiff-analyser-install/releases"><img src="https://img.shields.io/github/downloads/xmuiewst/cl-tiff-analyser-install/total?label=downloads" alt="Downloads"></a>
  <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078d4.svg" alt="Platform">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab.svg?logo=python&logoColor=white" alt="Python 3.11+"></a>
  <img src="https://img.shields.io/badge/MCP-stdio%20server-6f42c1.svg" alt="MCP server">
  <a href="https://github.com/xmuiewst/cl-tiff-analyser-skill"><img src="https://img.shields.io/badge/Agent%20Skill-cl--tiff--analyser-2e7d32.svg" alt="Agent Skill"></a>
  <a href="https://github.com/xmuiewst/cl-tiff-analyser-python/commits/main"><img src="https://img.shields.io/github/last-commit/xmuiewst/cl-tiff-analyser-python" alt="Last commit"></a>
</p>

<p align="center">
  <a href="#中文文档">中文文档</a> · <a href="#english">English</a>
</p>

> **普通用户 → 直接下载安装包**：[cl-tiff-analyser-install](https://github.com/xmuiewst/cl-tiff-analyser-install)（Windows 10/11，双击安装，无需 Python）。
> **本仓库** 是源码、开发与二次集成用的仓库。
>
> **End users → grab the installer** from [cl-tiff-analyser-install](https://github.com/xmuiewst/cl-tiff-analyser-install) (Windows 10/11, no Python needed). **This repository** holds the source for reading, extending or embedding.

| 仓库 | 内容 |
| --- | --- |
| [cl-tiff-analyser-install](https://github.com/xmuiewst/cl-tiff-analyser-install) | 安装包、Release、更新日志、给用户的 README |
| [cl-tiff-analyser-python](https://github.com/xmuiewst/cl-tiff-analyser-python) | 源码（app.py / core / ui / mcp_server.py） |
| [cl-tiff-analyser-skill](https://github.com/xmuiewst/cl-tiff-analyser-skill) | 给 AI Agent 用的 Skill（SKILL.md） |

![界面预览](docs/screenshot.png)

---

<a id="中文文档"></a>
## 中文文档

> **关于名称**：本项目与 Delmic B.V. 没有隶属、赞助或背书关系，ODEMIS 是 Delmic B.V. 的产品名称。本工具读取 ODEMIS 采集的 TIFF 并写出 ODEMIS 可直接打开的文件，这只是格式兼容。

### 1. 能做什么

- **读**：ODEMIS / Delmic SPARC 多页 OME-TIFF —— 从 OME-XML 还原非均匀波长轴，识别预览 / SEM 巡视图 / 并发图 / 光谱栈 / Anchor region / Angle-resolved 页
- **看**：主图与 ROI 图（7 种映射 + 3 种 FWHM），像素光谱与 ROI 平均光谱，随点随变的拟合
- **算**：Intensity / Peak WL / Peak Int. / Centroid / Ratio / Integ / R² 七种映射，Half-max / Gaussian / Lorentzian 三种 FWHM，Hann 平滑，SG / PCA 降噪
- **拟合**：多峰（Gaussian / Lorentzian，BIC 选峰数），趋势（Varshni / Arrhenius / Linear / Quadratic / Power）
- **量**：多标尺距离测量（百分比像素尺寸自动换算 nm，缺标定则用 px）
- **导**：地图 PNG、光谱 PNG、ROI 平均图、线扫三图（强度 / 峰位-质心 / 光谱瀑布图）、CSV、ODEMIS 兼容 OME-TIFF；样式走 **Image Preset**（地图 / 光谱两套）
- **AI 接入**：无界面 **MCP 服务器**（stdio JSON-RPC，8 个工具；安装版 CL-Analyser.exe --mcp 无需 Python）

### 2. 下载与安装

Windows 10 / 11（x64）：

1. 下载 [cl_tiff_analyser_setup.exe](https://github.com/xmuiewst/cl-tiff-analyser-install/releases/latest/download/cl_tiff_analyser_setup.exe)
2. 双击安装（默认 C:\Program Files\CL TIFF Analyser，或按用户的 %LOCALAPPDATA%\Programs\CL TIFF Analyser）
3. 启动 CL-Analyser.exe；启动几秒后会检查更新（也可 Help → Check for updates）

从源码运行（Python 3.11）：

```bash
pip install -r requirements.txt
python app.py
python app.py --selftest     # 自检（依赖 + LZW 读写 + 示例文件）
```

### 3. 界面

- **顶部菜单**：File · View · Image Preset · Help · MCP For AI
- **快捷栏**：Select pixel / Select ROI / Line scan / Measure ｜ Colour axis 下拉（与右侧同步，作用于当前选中地图）｜ Export ▾（Image PNG / Data CSV / OME-TIFF）｜ 当前文件信息（文件名 + 单行概要，悬停看完整路径）
- **左列**：主图（上）、ROI 图（下）
- **中列**：Total / Import Spectrum（上）、ROI Spectrum（下）
- **右列**四组：
  - **Visualization Options**：Display Mode、Display range total / ROI（直方图滑条）、Wavelength band（光谱滑条）、Colour axis、Select ROI + ROI 状态
  - **Mapping**：7 个映射按钮 + **FWHM 下拉**（在 R2 右侧）
  - **Measurement**：已画标尺的汇总列表（点选标尺：拖线移动、拖数字改位置，Ctrl+R 旋转 90°，Delete 删除；每行可删）
  - **Analysis**：**Smoothing、Denoise**、分析下拉 + Open、分析导出下拉 + Export、当前像素指标
- **状态栏**：操作反馈、警告、处理统计
- **主题**：View → Theme：Dark / Light / Follow system

### 4. 快速上手

1. File → Import TIFF...（Ctrl+O）
2. 看图：Display Mode、Colour axis、Display range 滑条（拖两端改范围，拖中间整体平移）、Wavelength band 滑条
3. 框 ROI：Select ROI → 在主图拖出矩形 → 拖框内移动 / 拖 8 个手柄改大小 → **Enter 确认**（Esc 取消）
4. 分析：Mapping 按钮 → 选映射、FWHM 算法；Analysis 里改 Smoothing / Denoise；点击光谱图切换拟合模式
5. 导出：Export ▾ 或 File → Export selected area（先点一下目标面板）；先在 Image Preset → Edit preset... 调样式

### 5. 七种映射

| 按钮 | 计算 | 单位 | 用途 |
| --- | --- | --- | --- |
| Intensity | 波段内求和 | counts | 总发光强度分布（受 Wavelength band 影响） |
| Peak WL | 每像素峰值波长 | nm | 发光峰位漂移 |
| Peak Int | 每像素峰值强度 | counts | 峰高 |
| Centroid | Σ(λ·I)/ΣI | nm | 比 Peak WL 稳的加权波长 |
| Ratio | 两波段积分之比 | — | 成分/应变对比 |
| Integ | 全波段求和 | counts | 不受波段影响的总强度 |
| R2 | 单高斯拟合优度 | — | 判断单峰假设是否成立 |

### 6. FWHM 三种算法

| 算法 | 做法 | 适用 |
| --- | --- | --- |
| Half-max | 5% 分位为基线，半高宽线性插值 | 快，最稳 |
| Gaussian | 单高斯 + 常数基线，坐标下降最小二乘 | 对称峰 |
| Lorentzian | 单洛伦兹 + 常数基线 | 带长尾的峰 |

逐像素拟合改为分块向量化 + 8 线程：75×75 高斯约 1.4 s、345×326×1024 高斯约 30–45 s、half-max 约 2 s；有进度框可取消。

### 7. 光谱拟合与趋势拟合

- 点击任一光谱图 → 进入拟合模式（再次点击退出）；多峰用 BIC 自动选峰数
- 拟合显示：原谱、拟合曲线、各分量、峰位/FWHM 标注、R²
- 趋势（Analysis → Trend / fit panel）：Varshni E(T)=E0−αT²/(T+β)、Arrhenius I(T)=I0/(1+C·e^(−Ea/kT))、Linear、Quadratic、Power；点存在设置里（trend_points），关面板、换 ROI/换文件、重启都不丢

### 8. 平滑、降噪与长任务

- **Smoothing**（Analysis）：Hann 窗 5/9/15/25 pt，作用于显示光谱与 FWHM/R² 拟合，不改 Intensity/Peak WL/Centroid
- **Denoise**（Analysis）：Savitzky-Golay 11/21 pt、PCA 4/8/16 分量；作用于整个工作副本，状态栏给出 mean/max/变化比例
- 长任务（FWHM/R²）弹进度框：已处理/总数、已用/预计剩余、Cancel

### 9. 交互细节

**ROI 框选**：Select ROI → 拖矩形（实时显示像素尺寸）→ 框内拖动整体平移，四角/四边手柄改大小（光标随位置变化）→ **Enter** 确认（ROI 图与 ROI 光谱此时才更新）→ Esc 取消重画；框外点击不丢框。

**线扫**：按住拖出一条**带箭头**的线（箭头指向终点，方向一目了然）→ 松开弹出结果窗口：
- 沿线的积分强度曲线
- 峰值 / 质心漂移
- **光谱瀑布图**：Waterfall X axis 可选 Distance / Wavelength（另一项自动变纵轴），Colour axis 可选 Turbo / Viridis / Parula / Jet / Gray / Hot / Bone；Save figure... 一次导出三张图，仍受地图 **Image Preset** 控制
- ROI 图上拖会自动换算成全图坐标

**测量**：在 Measure 模式下按住拖动 → 添加一条标尺（颜色轮换、中点标距离）。点击标尺的线或数字可**选中**它（高亮描边）；拖线整体移动标尺（整数像素、不出图），拖数字只移动文字；选中后 **Ctrl+R** 让数字旋转 90°（0→90→180→270），**Delete / Backspace** 删除标尺（Measurement 列表每行也有删除按钮）；旋转与偏移都会画进导出的图。按 PhysicalSizeX 换算 nm，缺标定显示 px。

**显示范围滑条**（直方图，ODEMIS 风格）：背景是当前映射值的 64 档直方图，选中区高亮；下方 Low/High；拖两端改范围，拖中间整体平移；数据域一变自动清空回整段。ROI 滑条复用缓存的 ROI 映射结果，只重新上色（约 4 ms/步）。

**波长波段滑条**（ODEMIS 风格）：中间是整图平均光谱预览，上方 Low/High，下方 Center/Bandwidth；拖两端改波段，拖中间平移（带宽不变）；平滑/降噪后预览曲线同步刷新。

**色轴**（Visualization Options）：Visible（380–780 nm 真彩，超出走 UV/IR 端色带）、Parula、Turbo、Jet、HSV、Gray、Hot、Bone；选 Visible 时若映射不是 Peak WL 会自动切换并提示。

### 10. 导出与 Image Preset

| 导出物 | 路径 | 预设 |
| --- | --- | --- |
| 地图 PNG / TIFF / PDF（带标题、坐标、色标、比例尺、标尺） | 快捷栏 Export ▾ 或 File → Export selected area | 地图预设 |
| 光谱 PNG（峰值标签可拖 / 改色 / 改字号）+ CSV | 光谱面板选中时 Export ▾ 或 File → Export selected area | 光谱预设 |
| 分析报告 CSV / Publication figure | Analysis 的 Export | 光谱预设 |
| ROI 平均光谱图 | ROI 平均窗口的 Export figure... | 光谱预设 |
| 线扫三图 | 线扫结果窗口 Save figure... | 地图预设 |
| OME-TIFF（保留各层物理尺寸与位置） | Export ▾ → OME-TIFF 或 File → Export selected area | — |

**Image Preset**（Image Preset → Edit preset...，左右分栏、实时预览、存于 %APPDATA%\CL-Analyser\settings.json）：

| 项 | 可选 |
| --- | --- |
| Background / Transparent | Dark / Light / White；透明开关 |
| Font / Font size / Bold text | 系统字体（可搜索）/ 4–48 pt / 加粗 |
| Resolution | 72–1200 dpi |
| Grid lines | 网格开关（画在图像之上） |
| Legend frame and background | 线扫图例边框与底框开关（关 = 裸文字） |
| Scale bar | 开关、长度 nm、位置、颜色、线宽、字号、标签衬底、微调 ±40% |
| Measurement rulers | 是否画进导出图、颜色、字号、线宽、标签衬底（标尺位置、数字偏移与 Ctrl+R 旋转按界面为准） |
| Spectrum 页签 | 光谱类图的字体、字号、加粗、背景、网格、min-max 带、标签衬底、图例框与位置、微调 |

预设可 Export... / Import... 成 JSON 文件；Reset to defaults 还原。

### 11. MCP（Model Context Protocol）

软件内置无界面 MCP 服务器（stdio JSON-RPC），AI Agent（Claude Desktop / Cursor / DSH 等）可直接调用：

- 安装版：CL-Analyser.exe --mcp（无需 Python；与桌面窗口互不干扰）
- 源码：python mcp_server.py（或 python app.py --mcp）

```json
{
  "mcpServers": {
    "cl-tiff-analyser": {
      "command": "C:/Program Files/CL TIFF Analyser/CL-Analyser.exe",
      "args": ["--mcp"]
    }
  }
}
```

| 工具 | 作用 |
| --- | --- |
| read_tiff | 尺寸、波长轴、像素尺寸、层、警告 |
| compute_mapping | 任意映射（可带 band / ROI / smoothing / denoise），可选输出 PNG / npy |
| get_spectrum | 单像素或 ROI 平均光谱（峰值/质心/总强度），可选 CSV 或光谱 PNG（`output_png`，按光谱预设渲染） |
| fit_spectrum | 多峰高斯/洛伦兹拟合；可选拟合图 PNG（`output_png`，带拟合曲线与峰值标签） |
| fit_trend | Varshni / Arrhenius / Linear / Quadratic / Power |
| denoise | SG / PCA 降噪统计 |
| export_ome_tiff | 导出 ODEMIS 兼容 OME-TIFF（保留 preview / SEM survey / concurrent 各层与原始几何；带 roi 时 ROI 外光谱置 0，与 GUI 的 ROI 导出一致） |
| get_preset | 当前地图导出预设 |

- 菜单：MCP For AI → What is MCP for AI? 弹出说明与配置（一键复制，含 skill 仓库链接）；Copy MCP client configuration 直接复制 JSON；Agent Skill on GitHub 打开 skill 仓库
- 约定：坐标 1-based；roi=[row_start, col_start, row_end, col_end]（含端点）；band=[low, high] nm
- 输出文件：compute_mapping → `output_png` / `output_npy`；get_spectrum → `output_csv` / `output_png`（光谱图）；fit_spectrum → `output_png`（拟合曲线 + 分量曲线 + 逐峰标签，ROI 模式带 min-max 带）；export_ome_tiff → OME-TIFF
- 例：`python mcp_server.py --call fit_spectrum '{"path":"scan.ome.tiff","roi":[10,10,40,40],"model":"gaussian","output_png":"fit.png"}'`
- 本地调试：python mcp_server.py --list / --call read_tiff "{...}"
- **Agent Skill**：[cl-tiff-analyser-skill](https://github.com/xmuiewst/cl-tiff-analyser-skill)（SKILL.md：何时用、约定、流程、坑）

### 12. 从 Python 调用（无界面）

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

### 13. 特殊数据与边界

- **波长轴在 OME-XML 里**（第 0 页 ImageDescription，每 Channel 一个 EmissionWavelength），可含非均匀 bin
- **Anchor region 页**不进入光谱栈，也不写入 OME-TIFF；各层物理尺寸/位置按各自的值保留
- **Angle-resolved**（页名 Angle-resolved）：无波长标定 → 用通道序号作轴并明确标注，Peak 图改名 Peak Channel，用非波长色图
- **无页名文件**：全部页当作光谱栈
- **缺 PhysicalSizeX**：标尺与线扫改用 px，不编造 nm
- **SEM 层**（Survey / Concurrent / Composited）：地图上的 ROI 框、像素标记、线扫箭头、标尺收起，拾取关闭；切回 CL 层恢复

### 14. 参数速查

| 参数 | 位置 | 取值 | 默认 |
| --- | --- | --- | --- |
| Display Mode | 右侧 | CL Band Intensity / SEM Survey / SEM Concurrent / Composited Preview | CL Band |
| Display range | 右侧滑条 | 数据范围；直方图双柄 | 全段 |
| Wavelength band | 右侧滑条 | 数据波长范围 | 全段 |
| Smoothing | Analysis | None / 5 / 9 / 15 / 25 pt | None |
| Denoise | Analysis | Off / SG11 / SG21 / PCA4 / PCA8 / PCA16 | Off |
| 映射 | Mapping | 7 种 + FWHM 下拉 | Intensity / Half-max |
| Colour axis | Visualization Options | Visible / Parula / Turbo / Jet / HSV / Gray / Hot / Bone | Parula |

### 15. 常见坑

1. 漏装 imagecodecs 会报 requires the 'imagecodecs' package；装到 2026.11 系列报 lzw_decode 缺失，执行 pip install "imagecodecs<=2026.3.6"
2. conda 的 MKL 版 numpy 在部分机器上 np.linalg 崩溃 —— 用 conda 建环境 + pip 装包
3. ROI 框选和线扫都在主图 / ROI 图上操作，不是点光谱图
4. 点映射按钮前先框 ROI
5. 改波长波段只有 Intensity / Ratio 会重算
6. PCA 去噪改变定量值，比较前切回 Off
7. 角度分辨数据的轴不是波长
8. 平滑只在 FWHM / R² 上看得出来
9. 线扫与 ROI 平均都走临时结果窗口，关掉不保留（只有趋势面板的点会持久化）

### 16. 自动更新

启动几秒后查一次新版本；Download and install / Later（可勾选一周或一月不再提醒）。说明文字来自 release 正文，API 限流时回退到 release 附带的 RELEASE_NOTES.md。

### 17. 作者与许可

MIT。作者：王森童（Sentong Wang），厦门大学。与 Delmic B.V. 无隶属关系。

---

<a id="english"></a>
## English

### What this is

A Windows desktop tool for **ODEMIS / Delmic SPARC** cathodoluminescence spectral TIFFs: reads the multi-page OME-TIFF (wavelength axis recovered from OME-XML, including non-uniform bins), shows maps and spectra, computes per-pixel spectral mappings, fits peaks and trends, and exports figures, CSV and ODEMIS-compatible OME-TIFF. It also ships a **headless MCP server** so an AI agent can drive it.

### Download and setup

Windows 10 / 11 (x64): download [cl_tiff_analyser_setup.exe](https://github.com/xmuiewst/cl-tiff-analyser-install/releases/latest/download/cl_tiff_analyser_setup.exe) and run it - no Python needed. The app checks for updates a few seconds after start (Help → Check for updates any time).

From source (Python 3.11):

```bash
pip install -r requirements.txt
python app.py
python app.py --selftest
```

### Interface

- **Menus**: File · View · Image Preset · Help · MCP For AI
- **Toolbar**: Select pixel / Select ROI / Line scan / Measure ｜ Colour axis combo (in sync with the right panel, acts on the selected map) ｜ Export ▾ (Image PNG / Data CSV / OME-TIFF) ｜ current file info (name + one-line summary, hover for the full path)
- **Left column**: main map, ROI map. **Middle**: total / ROI spectrum.
- **Right column**: Visualization Options (Display Mode, display ranges histogram sliders, Wavelength band slider, Colour axis, Select ROI + status), Mapping (7 map buttons + FWHM dropdown beside R2), Measurement, Analysis (Smoothing, Denoise, analysis combo + Open, export combo + Export, pixel metrics).
- **Themes**: View → Theme: Dark / Light / Follow system.

### Quick start

1. File → Import TIFF... (Ctrl+O)
2. Look: Display Mode, Colour axis, Display range sliders (drag the ends to resize, drag the middle to slide the window), Wavelength band slider (spectrum preview + handles + Center / Bandwidth)
3. ROI: Select ROI → drag a rectangle → drag inside to move, drag any of the 8 handles to resize → **Enter** confirms (Esc cancels); the ROI map and spectrum update after confirmation
4. Analyse: Mapping buttons, FWHM algorithm, Smoothing / Denoise in Analysis, click a spectrum to toggle fitting
5. Export: Export ▾ or File → Export selected area (click the target panel first); style lives in Image Preset → Edit preset...

### Mappings

| Button | Computes | Unit | Use |
| --- | --- | --- | --- |
| Intensity | band sum | counts | total emission within the wavelength band |
| Peak WL | wavelength of the maximum | nm | spectral shift |
| Peak Int | maximum intensity | counts | peak height |
| Centroid | Σ(λ·I)/ΣI | nm | robust wavelength average |
| Ratio | two band integrals ratio | — | composition / strain contrast |
| Integ | full-band sum | counts | band-independent total |
| R2 | single-Gaussian goodness | — | tests the single-peak assumption |

### FWHM algorithms

Half-max (fast, 5%-floor baseline + linear crossing), Gaussian and Lorentzian (single peak + constant baseline, least squares). Per-pixel fits are batched on 8 threads: 75×75 Gaussian about 1.4 s, 345×326×1024 Gaussian about 30–45 s, half-max about 2 s; a cancellable progress dialog is shown.

### Spectrum and trend fits

Click a spectrum plot to toggle fitting (BIC picks the number of peaks; Gaussian or Lorentzian, up to 4 by default). Trend fits in Analysis → Trend / fit panel: Varshni, Arrhenius, Linear, Quadratic, Power; collected points persist in trend_points across panel close, ROI/file changes and restarts.

### Smoothing and denoising

- **Smoothing** (Analysis): 5 / 9 / 15 / 25 pt Hann window on the displayed spectrum and the FWHM / R² fits (not on Intensity / Peak WL / Centroid).
- **Denoise** (Analysis): Savitzky-Golay 11 / 21 pt or PCA 4 / 8 / 16 components on the whole working copy; the status bar reports mean/max change and % altered.

### Interaction details

- **ROI box**: drag, move, 8 resize handles, Enter to confirm, Esc to cancel; clicking outside without dragging keeps the box.
- **Line scan**: press-drag-release on either map draws an **arrow** (head = end point) and opens the result window: intensity trace, peak/centroid drift, **spectral waterfall** with Waterfall X axis (Distance ↔ Wavelength swap) and Colour axis (Turbo / Viridis / Parula / Jet / Gray / Hot / Bone). Save figure... writes all three using the map Image Preset. ROI-map drags convert to full-image coordinates.
- **Measure**: in Measure mode drag on either map to add a ruler (colour cycles, midpoint length). Click a ruler line or label to **select** it (highlight halo); drag the line to move the whole ruler (integer pixels, stays inside the map), drag the label to move just the text; with a ruler selected **Ctrl+R** rotates the label by 90 degrees (0 -> 90 -> 180 -> 270) and **Delete / Backspace** removes it (each row in the Measurement list also has a delete button); rotation and offsets are drawn in exported figures. nm from PhysicalSizeX, px when missing.
- **Display range sliders**: ODEMIS-style 64-bin histogram of the mapped values with the selected interval highlighted, Low / High below; drag ends to resize, drag the middle to slide; the range resets whenever the data domain changes; the ROI slider reuses the cached ROI map (about 4 ms per step).
- **Wavelength band slider**: mean-spectrum preview, Low / High above, Center / Bandwidth below; drag ends or slide the middle; the preview follows smoothing / denoising.
- **Colour axis**: Visible (380–780 nm true colour with UV/IR end ramps), Parula, Turbo, Jet, HSV, Gray, Hot, Bone; choosing Visible under another mapping switches that map to Peak WL and says so.

### Export and Image Preset

| Output | Where | Preset |
| --- | --- | --- |
| Map PNG / TIFF / PDF (title, axes, colour bar, scale bar, rulers) | toolbar Export ▾ or File → Export selected area | map preset |
| Spectrum PNG (peak labels draggable / colour / size) + CSV | select a spectrum panel, then Export | spectrum preset |
| Analysis report CSV / Publication figure | Analysis Export | spectrum preset |
| ROI average spectrum figure | ROI average window Export figure... | spectrum preset |
| Line-scan three figures | line-scan window Save figure... | map preset |
| OME-TIFF (keeps per-layer physical size and position) | Export ▾ → OME-TIFF | — |

**Image Preset** (Image Preset → Edit preset..., two-column live preview, saved in %APPDATA%\CL-Analyser\settings.json): background / transparent, font / size 4–48 pt / bold, dpi 72–1200, grid, **Legend frame and background** (line-scan legends: font, size = base−2 pt, bold; frame on/off), scale bar (length, position, colour, thickness, label size, plate, nudge ±40%), measurement rulers (colour, size, thickness, plate), and a **Spectrum** tab (font, size, bold, background, grid, min-max band, label plate, legend frame / position / nudge). Presets export / import as JSON.

### MCP (Model Context Protocol)

A headless MCP server (stdio JSON-RPC) is built in:

- Installed build: CL-Analyser.exe --mcp (no Python needed)
- Source: python mcp_server.py (or python app.py --mcp)

```json
{
  "mcpServers": {
    "cl-tiff-analyser": {
      "command": "C:/Program Files/CL TIFF Analyser/CL-Analyser.exe",
      "args": ["--mcp"]
    }
  }
}
```

| Tool | What it does |
| --- | --- |
| read_tiff | shape, wavelength axis, pixel size, layers, warnings |
| compute_mapping | any mapping (band / ROI / smoothing / denoise); optional PNG / npy output |
| get_spectrum | pixel or ROI-mean spectrum (peak, centroid, total); optional CSV or spectrum PNG (`output_png`, spectrum preset) |
| fit_spectrum | multi-peak Gaussian / Lorentzian fit; optional fitted-spectrum PNG (`output_png`, fit curve + peak labels) |
| fit_trend | Varshni / Arrhenius / Linear / Quadratic / Power |
| denoise | SG / PCA denoise statistics |
| export_ome_tiff | ODEMIS-compatible OME-TIFF keeping the preview / SEM survey / concurrent layers and original geometry; with roi the spectrum is zeroed outside the ROI (same as the GUI ROI export) |
| get_preset | current map export preset |

- Menu: MCP For AI → What is MCP for AI? (explanation + copyable config, with the skill repo link), Copy MCP client configuration, Agent Skill on GitHub (opens the skill repo)
- Conventions: 1-based coordinates; roi=[row_start, col_start, row_end, col_end] inclusive; band=[low, high] nm
- File outputs: compute_mapping → `output_png` / `output_npy`; get_spectrum → `output_csv` / `output_png` (spectrum figure); fit_spectrum → `output_png` (fit curve + components + per-peak labels, min-max band on ROI); export_ome_tiff → OME-TIFF
- Example: `python mcp_server.py --call fit_spectrum '{"path":"scan.ome.tiff","roi":[10,10,40,40],"model":"gaussian","output_png":"fit.png"}'`
- Local debugging: python mcp_server.py --list / --call read_tiff "{...}"
- **Agent Skill**: [cl-tiff-analyser-skill](https://github.com/xmuiewst/cl-tiff-analyser-skill) (SKILL.md: when to use, conventions, workflows, pitfalls)

### Headless Python use

```python
from core.reader import read_odemis_tiff
from core.mappings import compute_mapping
from core.processing import apply_denoise
from core.writer import write_cropped_tiff

data = read_odemis_tiff('scan.ome.tiff')
values, info = compute_mapping(data, 'fwhm_gauss', (400, 600))
cube, label, explained = apply_denoise(data.spectral_cube, 'pca4')
write_cropped_tiff('roi.tif', data.spectral_cube[10:40, 10:40], data.wavelengths)
```

### Special data

- **Wavelength axis lives in the OME-XML** (page 0 ImageDescription, one EmissionWavelength per Channel; may be non-uniform).
- **Anchor region** pages never join the spectral stack; per-layer PhysicalSize / Position are kept as stored.
- **Angle-resolved** pages: no wavelength calibration → the channel index is used and labelled; Peak WL becomes Peak Channel with a non-wavelength colormap.
- **No PageName** → all pages treated as the spectral stack.
- **No PhysicalSizeX** → rulers / line scan read in px, never an invented nm.
- **SEM layers** (Survey / Concurrent / Composited): ROI box, pixel marker, line-scan arrow and rulers are hidden and picking is disabled; they come back on the CL layer.

### Parameter reference

| Setting | Where | Values | Default |
| --- | --- | --- | --- |
| Display Mode | right | CL Band / SEM Survey / SEM Concurrent / Composited Preview | CL Band |
| Display range | right sliders | data range, dual-handle histogram | full |
| Wavelength band | right slider | data wavelength range | full |
| Smoothing | Analysis | None / 5 / 9 / 15 / 25 pt | None |
| Denoise | Analysis | Off / SG11 / SG21 / PCA4 / PCA8 / PCA16 | Off |
| Mapping | Mapping | 7 buttons + FWHM combo | Intensity / Half-max |
| Colour axis | Visualization Options | Visible / Parula / Turbo / Jet / HSV / Gray / Hot / Bone | Parula |

### Common pitfalls

1. Missing imagecodecs → requires the 'imagecodecs' package; 2026.11 releases break LZW → pip install "imagecodecs<=2026.3.6"
2. Conda MKL numpy can crash in np.linalg on some machines — use a conda env + pip packages
3. ROI and line scan start on the main / ROI map, never on a spectrum plot
4. Select an ROI before pressing a mapping button
5. Changing the wavelength band only recomputes Intensity and Ratio
6. PCA denoise changes quantitative values — switch it Off before comparing
7. Angle-resolved data is not in nm
8. Smoothing only shows on FWHM / R²
9. Line-scan and ROI-average windows are transient; only trend points persist

### Updating

A few seconds after launch the app checks for a newer release: Download and install or Later (snooze a week or a month). Notes come from the release body, falling back to the release's RELEASE_NOTES.md asset when the GitHub API is rate-limited.

### Author and licence

MIT — Sentong Wang, Xiamen University. Not affiliated with, sponsored by or endorsed by Delmic B.V.; ODEMIS is a Delmic B.V. product name and is used here only to describe file-format compatibility.
