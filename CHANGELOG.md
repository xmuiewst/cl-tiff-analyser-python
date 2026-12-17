# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.23.0] - 2026-12-17
**中文** · **English**

### Changed / 优化

- **Rulers can be selected, moved, rotated and deleted**: in Measure mode click a ruler (line or
  label) to select it - it gets a halo and its label a plate; drag the line to move the whole
  ruler (integer-pixel translation, clamped inside the map), drag the label to move just the
  text; **Ctrl+R** rotates the label by 90 degrees (0 -> 90 -> 180 -> 270); **Delete / Backspace**
  removes the selected ruler. The exported map honours the rotation and offsets, and the ROI map
  follows the same edits (local <-> full-image coordinates).
  / **标尺可选中、移动、旋转、删除**：在 Measure 模式下点击标尺（线或数字）选中它（高亮描边 + 数字衬底）；
  拖线整体平移标尺（整数像素、限制在图内），拖数字只移动文字；**Ctrl+R** 让数字旋转 90°（0→90→180→270）；
  **Delete / Backspace** 删除选中的标尺。导出的地图会保留旋转与偏移，ROI 图同步（局部↔全图坐标换算）。
- **Measurement group slimmed down**: the Measure / Clear all / Reset label positions buttons are
  gone - the toolbar Measure button is the single entry, the group keeps just the ruler list
  (per-row delete stays).
  / **Measurement 分组精简**：去掉 Measure / Clear all / Reset label positions 三个按钮——快捷栏的
  Measure 作为测量总入口，分组里只留已画标尺的汇总列表（每行的删除按钮保留）。
- **MCP For AI mentions the Agent Skill**: the dialog lists the skill repository
  (https://github.com/xmuiewst/cl-tiff-analyser-skill) and the menu has `Agent Skill on GitHub`.
  / **MCP For AI 加上 Skill 仓库**：说明窗口写出 skill 仓库地址，菜单多一项 `Agent Skill on GitHub`。
- **MCP `export_ome_tiff` keeps the SEM layers**: it now writes with the full writer (`preview`,
  SEM survey, concurrent layers, instrument metadata and per-layer geometry) instead of a
  layer-less cropped stack - the same as the GUI export. With `roi` the spectrum is zeroed
  outside the ROI (full grid kept, SEM layers intact, ODEMIS shows the map in place); the
  result also reports which layers were written.
  / **MCP `export_ome_tiff` 保留 SEM 各层**：改用完整 writer（preview、SEM survey、concurrent 层、
  仪器元数据与各层几何），不再只写一个无层的裁剪栈——与 GUI 导出一致。带 `roi` 时 ROI 外光谱置 0
  （保持原网格与 SEM 层，ODEMIS 就地显示）；返回值也报告写了哪些层。

## [5.22.0] - 2026-12-17
**中文** · **English**

### Added / 新增

- **MCP spectrum figures**: `get_spectrum` and `fit_spectrum` accept `output_png` and write a
  spectrum figure rendered with the spectrum export preset (background, font, dpi, grid,
  legend, peak labels / plate). `fit_spectrum` adds the fit curve, component curves and the
  per-peak labels; ROI-mode figures also draw the min-max band; titles match the GUI
  (`Spectrum at pixel [r, c]` / `ROI Average Spectrum` / `n peaks, R2 = ...`).
  / **MCP 可导出光谱图**：`get_spectrum` 与 `fit_spectrum` 新增 `output_png` 参数，按光谱导出预设
  （背景、字体、dpi、网格、图例、峰值标签/衬底）写出光谱 PNG。`fit_spectrum` 的图带拟合曲线、各分量
  曲线与逐峰标签；ROI 模式的图还画 min-max 带；标题与 GUI 一致（`Spectrum at pixel [r, c]` /
  `ROI Average Spectrum` / `n peaks, R2 = ...`）。peak-label 的纯计算函数挪到 `core/spectrum_labels.py`
  （`ui/peak_labels.py` 继续 re-export），MCP 渲染仍不依赖 Qt。

## [5.21.0] - 2026-12-17
**中文** · **English**

### Added / 新增

- **Headless MCP server (`mcp_server.py`) + `CL-Analyser.exe --mcp`**: a stdio JSON-RPC Model Context Protocol server
  that exposes the core headlessly - no Qt, no extra dependency. Tools: `read_tiff`,
  `compute_mapping` (with optional PNG / npy output), `get_spectrum`, `fit_spectrum`,
  `fit_trend`, `denoise`, `export_ome_tiff`, `get_preset`. `--list` and `--call` help
  local debugging.
  / **无界面 MCP 服务器（`mcp_server.py`）**：stdio JSON-RPC 的 Model Context Protocol 服务器，
  直接把 core 能力暴露出去——不依赖 Qt，也不需要额外装包。工具：`read_tiff`、`compute_mapping`
  （可输出 PNG / npy）、`get_spectrum`、`fit_spectrum`、`fit_trend`、`denoise`、`export_ome_tiff`、
  `get_preset`；`--list` / `--call` 便于本地调试。安装版用 `CL-Analyser.exe --mcp` 即可直接跑 MCP（无需 Python 环境）。
- **Agent Skill (`cl-tiff-analyser-skill`)**: a `SKILL.md` + tool reference that teaches an AI
  agent to drive the MCP server (when to use, conventions, workflows, pitfalls) -
  https://github.com/xmuiewst/cl-tiff-analyser-skill
  / **Agent Skill（`cl-tiff-analyser-skill`）**：给 AI Agent 用的 `SKILL.md` + 工具参考（何时用、约定、
  流程、坑）—— https://github.com/xmuiewst/cl-tiff-analyser-skill
- **ROI selection is now a draggable box**: `Select ROI` → drag a rectangle on the main map;
  drag inside to move it, drag any of the 8 corner/edge handles to resize (the cursor changes);
  press Enter to confirm, Esc to cancel. The ROI map and spectrum update only after Enter.
  / **ROI 改为可拖动/缩放的选框**：`Select ROI` 后在主图上按住拖出矩形；框内按住整体移动，8 个
  手柄（四角/四边）改大小、光标随位置变化；按 `Enter` 确认、`Esc` 取消；确认后 ROI 图与 ROI 光谱
  才更新。
- **Line scan is dragged like Measure**: press-drag-release on either map draws an arrow
  (the arrowhead marks the end point, so the direction is obvious) and opens the result
  window on release; ROI-map drags convert to full-image coordinates. The spectral
  waterfall gains a `Waterfall X axis` selector (Distance or Wavelength - the other becomes
  the Y axis) and a `Colour axis` colormap selector; `Save figure...` still applies the
  map Image Preset.
  / **线扫改为像 Measure 一样拖拽**：在任意一张图上按住拖到终点松开，画出来的线带箭头（箭头指向
  终点，方向一目了然），松开即弹出结果窗口；ROI 图上拖动自动换算全图坐标。光谱瀑布图新增
  `Waterfall X axis` 选择（Distance 或 Wavelength，另一项自动变 Y 轴）和 `Colour axis` 色图
  选择；`Save figure...` 仍受地图 Image Preset 控制。
- **Line-scan legends follow the map preset**: the `peak / centroid` legend now uses the
  preset's font family, size (`Font size − 2 pt`) and bold, and a new `Legend frame and
  background` checkbox in the Map image tab turns the frame on or off (off = bare text).
  The legend is drawn that way in the dialog as well as in the exported PNG.
  / **线扫图例跟随地图预设**：`peak / centroid` 图例改用预设的字体、字号（`Font size − 2 pt`）和
  加粗；Map image 页签新增 `Legend frame and background` 复选框控制边框/底框（关掉 = 裸文字）。
  对话框里看到的和导出的 PNG 一致。
- **Top-level `MCP For AI` menu** (after Help): `What is MCP for AI?` explains the headless
  MCP server and shows the client configuration with a Copy button; `Copy MCP client
  configuration` puts the JSON snippet on the clipboard.
  / **顶部新增 `MCP For AI` 菜单**（在 Help 后面）：`What is MCP for AI?` 说明无界面 MCP 服务器并给出
  客户端配置（可一键复制）；`Copy MCP client configuration` 直接把配置 JSON 放进剪贴板。
- **Toolbar shortcuts**: a `Colour axis` dropdown (kept in sync with the right-hand one) and
  an `Export` dropdown (Image PNG / Data CSV / OME-TIFF, same as File → Export selected area).
  / **快捷栏快捷**：`Colour axis` 色轴下拉（与右侧同步）和 `Export ▾` 导出下拉（Image PNG / Data CSV /
  OME-TIFF，等同 File → Export selected area）。
- **File info moved to the toolbar**: the right-column File info box is gone; the toolbar now
  shows the file name (elided, tooltip has name + folder) and a one-line summary
  (size, wavelength range, pixel size).
  / **文件信息挪到快捷栏**：右侧栏的 File info 框取消，快捷栏右侧显示文件名（过长中间省略，悬停看全名与
  目录）与单行概要（尺寸、波段、像素尺寸）。
- **Smoothing and Denoise moved into the Analysis group** (from Visualization Options).
  / **Smoothing 与 Denoise 移入 Analysis 分组**（原在 Visualization Options 里）。
- **FWHM dropdown next to the R2 button**: the Half-max/Gaussian/Lorentzian selector no
  longer takes a full row - it sits in the empty grid cell beside R2.
  / **FWHM 下拉挪到 R2 旁边**：Half-max / Gaussian / Lorentzian 选择不再独占一整行，放在 R2 右边的空格里。
- **Colour axis merged into Visualization Options**: the separate Colour axis group is gone;
  the label + combo now sit inside Visualization Options (after the wavelength band).
  / **色轴并入 Visualization Options**：单独的 Colour axis 分组取消，标签和下拉框放到 Visualization
  Options 里（波长波段滑条之后）。
- **Light theme: spectrum backgrounds fixed**: switching to the light theme at runtime left the
  spectrum axes background dark (only the figure face was recoloured). `PlotCanvas.redraw` now
  recolours the axes too, and the spectrum panels re-render so line and text colours follow the
  theme.
  / **浅色主题：光谱背景修复**：运行时切到浅色主题后，光谱坐标区背景仍是深色（原来只改了 figure
  底色）。现在 `PlotCanvas.redraw` 同时重设坐标区底色，光谱面板重新渲染让线条与文字颜色跟随主题。

## [5.20.0] - 2026-12-17
**中文** · **English**

### Fixed / 修复

- **Update dialog showed 'No release notes provided.'** when the unauthenticated
  GitHub API call was rate-limited (HTTP 403): the version came from the release
  redirect, but the notes came only from the API, so they were empty. The updater now
  falls back to a `RELEASE_NOTES.md` asset published with every release (no API quota)
  and shows up to 6000 characters instead of 1500. v5.19's release has the asset added
  retroactively.
  / **更新弹窗显示「No release notes provided.」**：未认证的 GitHub API 被限流（HTTP 403）时，
  版本号来自 release 重定向（可用），但更新说明只从 API 取，所以是空的。现在 updater 在 API 取不到
  时回退到每个 release 附带的 `RELEASE_NOTES.md` 资产（不占 API 配额），并放宽到最多 6000 字符
  （原 1500）。v5.19 的 release 已补上该资产。

## [5.19.0] - 2026-12-15
**中文** · **English**

### Added / 新增

- **Wavelength band slider (ODEMIS style)** replaces the two separate Min WL / Max WL
  sliders: one bar with the whole-image mean spectrum as a preview, two draggable
  handles, `Low` / `High` above it and `Center` / `Bandwidth` below. Smoothing and
  denoising refresh the preview curve.
  / **波长波段滑条（ODEMIS 风格）** 取代原来的 Min WL / Max WL 两个独立滑块：一条带整图平均光谱预览
  的滑条、两个可拖手柄，上方显示 `Low` / `High`，下方显示 `Center` / `Bandwidth`；平滑、降噪后
  预览曲线同步刷新。
- **Pan the selected range**: dragging inside the highlighted area of any of the three
  sliders (display range total, display range ROI, wavelength band) slides the whole
  window and keeps its width, with a horizontal resize cursor on hover; dragging either
  edge still resizes and clicking outside jumps the nearest handle.
  / **可整体平移选中区间**：三条滑条（显示范围 total、显示范围 ROI、波长波段）在中间高亮区按住拖动
  可整体平移、宽度不变，悬停时显示水平光标；拖两端仍是改范围，点击外侧最近手柄跳到点击处。

### Fixed / 修复

- **ROI display-range slider lag**: every handle move recomputed the ROI mapping and
  ROI spectrum (about 560 ms per step). It now reuses the cached ROI map result and
  only re-colours - about 4 ms per step, the same feel as the total slider. ROI mean
  spectrum is computed in float64 without copying the crop.
  / **ROI 显示范围滑条卡顿**：原来每动一下都重算 ROI 映射与 ROI 光谱（每步约 560 ms）。现在复用
  已缓存的 ROI 映射结果、只重新上色——每步约 4 ms，与 total 滑条手感一致；ROI 平均光谱也不再
  整块复制为 float64。

### Changed / 优化

- **Gaussian/Lorentzian FWHM and R2 fits are batched and multi-threaded.** The per-pixel
  spectrum fit is vectorised over 512-pixel chunks on 8 worker threads; the algorithm is
  unchanged (identical results to the old scalar loop: max FWHM difference 0, R2 3e-13).
  345x326x1024 stack: Gaussian 250 s -> 30 s, Lorentzian 194 s -> 24 s, Fit R2 250 s -> 30 s.
  75x75: 13 s -> 1.4 s. The progress dialog and Cancel still work.
  / **高斯/洛伦兹 FWHM 与 R2 拟合批量化 + 多线程**：每像素光谱拟合改为 512 像素分块向量化、8 线程
  并行；算法不变（与旧标量循环一致：FWHM 最大差 0，R2 差 3e-13）。345×326×1024：高斯 250 s → 30 s，
  洛伦兹 194 s → 24 s，Fit R2 250 s → 30 s；75×75：13 s → 1.4 s。进度框与取消照常工作。
- **Savitzky-Golay denoise** filters in one vectorised pass instead of a per-pixel loop:
  57 s -> 1 s on the same stack.
  / **Savitzky-Golay 降噪** 改为整块向量化滤波：同数据 57 s → 1 s。
- **PCA denoise** uses a randomised top-k SVD instead of the full 112k x 1024 SVD:
  24 s -> 1.5 s (explained variance matches to 1e-13, max pixel difference 1/65535).
  / **PCA 降噪** 改用随机化 top-k SVD：24 s → 1.5 s（解释方差一致到 1e-13，像素最大差 1/65535）。
- **Half-max FWHM** is vectorised as well: 345x326 4.5 s -> 2.1 s, 75x75 about 0.1 s;
  results match the scalar loop exactly (max difference 0.0, also with smoothing).
  / **half-max FWHM** 同样改为向量化：345×326 4.5 s → 2.1 s，75×75 约 0.1 s；与标量循环结果
  逐位一致（最大差 0.0，带平滑时也一致）。
- **Fixed overheads**: `denoise_statistics` is computed in chunks (1.8 s -> 1.3 s);
  `intensity`, `band_ratio`, `centroid`, `peak_intensity` and `integrated_top` map
  features no longer copy the whole cube to float64 (centroid ~0.95 s).
  / **固定开销**：`denoise_statistics` 分块计算（1.8 s → 1.3 s）；`intensity`、`band_ratio`、
  `centroid`、`peak_intensity`、`integrated_top` 不再整块复制为 float64（centroid 约 0.95 s）。
- **Large TIFF reading** stacks the pages once instead of 1024 strided assignments
  and sums the intensity map directly in float64: 92 MB test stack 3.2 s -> 1.6 s.
  / **大 TIFF 读取** 改为一次堆叠而非 1024 次跨步写入，总强度直接 float64 求和：92 MB 数据 3.2 s → 1.6 s。
- **Display range sliders are ODEMIS-style histograms**: `Display range - total` and
  `Display range - ROI` now draw a 64-bin histogram of the mapped values with the
  selected interval highlighted, two draggable handles and `Low` / `High` printed below
  (same geometry as the band slider).
  / **显示范围滑条改为 ODEMIS 风格直方图**：`Display range - total` 与 `Display range - ROI` 画出当前
  映射值的 64 档直方图，选中区间高亮，两个可拖手柄，下方显示 `Low` / `High`（与波段滑条同款几何）。
- **Wavelength dragging is smooth**: band changes now reuse the full-image cumulative sum
  for the ROI band sum instead of re-summing the ROI cube (ROI band map 20 ms -> 2 ms), and
  the 16 ms band timer throttles instead of debouncing, so both maps update while dragging
  (about 20 ms per step on 345x326x1024).
  / **波长拖动顺滑**：ROI 波段映射改用整图累积和的切片，不再重算 ROI 立方体（20 ms → 2 ms）；16 ms
  定时器由防抖改为节流，拖动过程中两张图都实时刷新（345×326×1024 约 20 ms/步）。

## [5.18.0] - 2026-12-15
**中文** · **English**

### Added / 新增

- Spectrum figures (ROI average, fitted spectrum, analysis report figure) get their own
  export preset - the new **Spectrum** tab of **Image Preset → Edit preset...**, separate
  from the map preset: font family, font size (4-48 pt), bold, resolution (72-1200 dpi),
  background (Dark / Light / White) with a Transparent switch, grid lines, the min-max
  band toggle, a plate behind the peak labels, a legend frame toggle, and a legend
  position (four corners) with a nudge row (arrows move it 2% a press, Center resets).
  A four-peak sample spectrum previews every change live.
  / 光谱类图（ROI 平均光谱、带拟合的光谱、分析报告图）有了自己的导出预设：**Image Preset →
  Edit preset...** 里新增的 **Spectrum** 页签，与地图预设互不影响——字体、字号（4–48 pt）、
  加粗、分辨率（72–1200 dpi）、背景（Dark / Light / White，可透明）、网格、min-max 底纹开关、
  峰值标签衬底开关、图例边框开关，以及图例位置（四角可选）与微调（方向键每次 2%，Center
  归零）。右侧四峰示例光谱随改随预览。
- The legend and the peak/FWHM labels follow the preset font family and weight; their size
  scales with the base font size (legend -2 pt, labels -3 pt).
  / 图例和峰值/半高宽标签跟随预设的字体与加粗，字号按基础字号换算（图例 −2 pt，标签 −3 pt）。
- Exporting a spectrum opens a layout window, both for the ROI average (Export figure...)
  and for the spectrum panel (Image → PNG, Publication figure): the preview is the figure
  as the preset renders it; click a peak/FWHM label on the preview (or pick it from the
  list) to set its colour, size and X / Y position, or drag it - the text follows the
  pointer and every change redraws at once. Reset labels returns them to automatic
  placement; Save figure... writes the file.
  / 导出光谱图会弹出编排窗口——ROI 平均光谱窗口的 Export figure... 与光谱面板的 Image → PNG、
  Publication figure 都走这里：预览就是按预设渲染好的成品；点选某个峰值/半高宽标签（或
  下拉选取），可设它的颜色、字号与 X / Y 位置，也可直接拖动（文字实时跟着鼠标），改哪一项
  预览立即更新。Reset labels 回到自动位置，Save figure... 存图。
- Automatic label placement keeps a label clear of the curve and of the min-max band
  under it, staggers peaks that sit close together by the label's real height, and leaves
  headroom on the y axis so the labels stay inside the axes. Labels can also be dragged
  on screen in the ROI average window and in the spectrum panel's fit view.
  / 标签自动摆放会避开其下方曲线与 min-max 底纹的最高点，靠得近的峰按标签实际高度逐级
  错开，y 轴留出余量，标签不会跑出坐标区。在 ROI 平均光谱窗口和光谱面板拟合视图里也能
  直接按住标签拖动。

## [5.15.0] - 2026-12-14
**中文** · **English**

### Fixed / 修复

- Closing the main window left a non-modal trend-fit panel open (5.14), so the
  application could stay alive with only the panel on screen. The main window's
  closeEvent closes it now; the saved points are kept.
  / 主窗口关闭后，非模态的趋势拟合面板仍留在屏幕上（5.14 引入），程序可能只剩面板不退。现在主窗口
  的 closeEvent 会把它一起关掉；已保存的点不受影响。

## [5.14.0] - 2026-12-14
**中文** · **English**

### Fixed / 修复

- The trend-fit panel was modal, so changing the ROI or the file meant closing it - and
  closing it threw away every point collected. It is non-modal now and a single instance
  is reused, so you can leave it open, change the ROI or import another file, and keep
  adding points.
  / 趋势拟合面板是模态窗口，换 ROI 或换文件只能关掉它，而关掉就丢掉了之前攒的全部点。现在改为
  非模态、复用同一个实例：开着面板就能回主窗口改 ROI / 换文件，继续加点。
- Points are also written to `trend_points` in `settings.json`, so closing the panel or
  restarting the app no longer loses them. `Clear` empties the list.
  / 点同时写入 `settings.json` 的 `trend_points`，关面板甚至重启程序都不丢；`Clear` 清空。

## [5.13.0] - 2026-12-14
**中文** · **English**

### Fixed / 修复

- The display-range slider froze after switching mapping. The stored range belonged to
  the previous mapping (e.g. 283-714 nm for Peak WL) while the new data spanned
  3.1e5-4.2e5; both handles were clamped onto the left end, so dragging did nothing and
  the map rendered flat. The range is now cleared whenever the data domain changes -
  mapping switch, band change, smoothing, denoise, ROI change or a new file - and the
  slider reopens at the full range. Applies to the total and the ROI slider alike.
  / 切换映射后强度滑条会卡死。存的范围还是上一个映射的（如 Peak WL 的 283-714 nm），
  而新数据是 3.1e5-4.2e5，两个柄都被夹到最左端，拖不动、图也变成一片平色。现在数据范围一变
  （切映射、改波段、平滑、降噪、改 ROI、导入新文件）就清掉旧范围，滑条回到整个数据区间。
  主图和 ROI 滑条都适用。

## [5.12.0] - 2026-12-14
**中文** · **English**

### Fixed / 修复

- Maps were clipped by 20 px on every side. `clear(placeholder)` gave the QLabel an
  inline stylesheet with `padding: 20px`, and setting an image never removed it - so the
  label's content rect was 40 px smaller than its size while the canvas was composed at
  the full size. QLabel centred that canvas and cut 20 px from each edge, which is what
  looked like the map being trimmed at the top and bottom.
  / 地图四周被裁掉 20px。`clear(placeholder)` 给 QLabel 设了 `padding: 20px` 的内联样式，
  导入图片时没清掉——结果 label 内容区比控件小 40px，而画布按控件尺寸合成，QLabel 居中显示时
  四周各裁 20px。上下被截断就是这么来的。
- The canvas is now composed at the label's contents rect, and set_image clears the
  placeholder stylesheet.
  / 画布改按 label 内容区尺寸合成，set_image 时清掉占位样式。

## [5.11.0] - 2026-12-14
**中文** · **English**

### Fixed / 修复

- The map pixmap is redrawn when the label underneath changes size, not only when the
  surrounding widget does. If a layout pass resized the label after the image had been
  composed for the previous size, the old pixmap was shown centred and clipped at the
  top and bottom - which is what an image looking trimmed vertically would be.
  / 图像底下的 label 尺寸变化时也会重绘，不再只依赖外层控件尺寸变化。若布局在图像按旧尺寸合成
  之后才调整 label，旧 pixmap 会居中显示、上下被裁——看起来就像图被纵向截断。

## [5.10.0] - 2026-12-14
**中文** · **English**

### Fixed / 修复

- A file with an extra `Anchor region` layer got that layer's pixel size and position
  written into the spectrum layer. Layer geometry was matched by name with a catch-all
  else that assumed anything unrecognised was the spectrum, so the anchor overwrote the
  real one. Measured on a 5-layer acquisition: the source spectrum is 336x344 at
  0.100000 with pos (0.001754020, -0.014206402); the export carried 0.096691 and
  (0.001776736, -0.014205689) - the anchor's numbers. Unknown layer names are skipped
  now and the spectrum is matched explicitly.
  / 含 `Anchor region` 层的文件，会把该层的像素尺寸和位置写进光谱层。层几何按名字匹配时
  用了兜底 else，把不认识的名字都当光谱层，于是 anchor 覆盖了真正的光谱。实测：源文件光谱
  层 336x344、0.1、pos(0.001754020, -0.014206402)，导出写成了 0.096691、
  (0.001776736, -0.014205689)——正是 anchor 的值。现在未知层名直接跳过，光谱层显式匹配。
- `pixel_size_um` took the last `PhysicalSizeX` in the file, which on that same file was
  the anchor's 0.0967 rather than the spectrum's 0.1, skewing the on-screen scale bar.
  It now takes the spectrum layer (falling back through concurrent, survey, preview).
  / `pixel_size_um` 取文件里最后一个 PhysicalSizeX，在该文件上是 anchor 的 0.0967，
  而不是光谱的 0.1，界面比例尺会因此失准。现在按 spectrum、concurrent、survey、preview 的顺序取。

## [5.9.0] - 2026-12-13
**中文** · **English**

### Added / 新增

- **Scale bar in the window.** Maps show the bar and its label live, following the
  preset, on both the main map and the ROI map - it used to appear only in exports.
  / 界面地图也显示比例尺和标签，跟随预设，主图和 ROI 图都有。之前只在导出图里有。

### Fixed / 修复

- Selecting **Visible** colour on a mapping other than Peak WL silently fell back to
  gray. Choosing Visible now switches that panel's mapping to Peak WL, which is the
  only thing a wavelength-to-colour map can mean. On angle-resolved data it says so
  and stays put.
  / 在非 Peak WL 映射下选 Visible 会静默回退成灰色。现在选 Visible 会自动把该面板的映射切到
  Peak WL。角度分辨数据下会给出提示并保持原样。

## [5.8.0] - 2026-12-13
**中文** · **English**

### Fixed / 修复

- A ruler label sat half a text-width further right on screen than in the export. The
  widget drew from the anchor as a left edge while matplotlib centres on it, so with
  an 11 pt label on a 75-pixel map the visual disagreement was 6.1% of the width.
  The widget centres now: 0.7%.
  / 标尺标签在界面上比导出偏右半个文字宽度。控件从锚点向左起画，matplotlib 以锚点为中心，
  11pt 标签在 75 像素图上的视觉差达 6.1%。控件改为居中对齐后降到 0.7%。

## [5.7.0] - 2026-12-13
**中文** · **English**

### Added / 新增

- **Reset label positions** in the Measurement group puts every ruler label back beside
  its line, discarding accumulated drag offsets in one click.
  / Measurement 分组新增 **Reset label positions**，一键把所有标尺标签放回线旁，清掉累积的
  拖动偏移。

### Fixed / 修复

- The drag target for a ruler label was forgiving enough that a click meant for the
  map could grab the label instead, nudging it a little each time. It is now a few
  pixels around the text.
  / 标签的可抓取范围太宽，本想点地图却抓到了标签，偏移被一点点累积。现在收紧到紧贴文字的几像素。

## [5.6.0] - 2026-12-13
**中文** · **English**

### Fixed / 修复

- A ruler label dragged towards the edge was drawn outside the axes and clipped away,
  so a ruler on a long image could lose its number entirely. The label is now held
  inside the axes with a margin.
  / 标尺标签拖到边缘时会画到轴外被裁掉，长图上的标尺可能整个数字都看不见。现在标签会被
  限制在轴内并留出边距。

## [5.5.0] - 2026-12-13

### Fixed

- The scale-bar label sat at a different distance in the preview than in the export.
  The gap was written as 4.5% of the axes height, so on a tall exported axes it came
  to 23 px while the short preview gave 11 px - the text stayed the same size, so the
  label drifted away from the bar. The gap is now an offset in points, independent of
  the axes size: both measure 15.3 px.

## [5.4.0] - 2026-12-13
**中文** · **English**

### Added / 新增

- The ROI map gets its own display-range slider. The two ranges are independent: a
  ROI often holds a much narrower spread than the whole field, so stretching the full
  map washed the close-up out. The ROI slider appears once a region is framed.
  / ROI 图有了独立的强度范围滑条，与主图互不影响。ROI 内的数值跨度通常比整幅小得多，
  用主图的范围会把特写冲淡。框选 ROI 后该滑条才出现。

## [5.3.0] - 2026-12-13

### Fixed

- The update helper was launched with DETACHED_PROCESS. A detached process has no
  console, so cmd assigned a fresh one to every console child it started - tasklist
  and find each got a window of their own, and on some Windows builds find then
  blocked with no EOF, leaving the batch stuck before it ever reached the installer.
  That is the black window people saw, and why nothing was ever installed.
- The helper now launches with CREATE_NO_WINDOW, which hides the console without
  detaching (measured: zero extra consoles), and the batch itself no longer uses any
  pipe, timeout or find - delays are ping, cleanup is taskkill, and each step is
  written to %TEMP%\cl_update_<stamp>.log so a failure leaves evidence.

## [5.2.0] - 2026-12-13

### Fixed

- The scale-bar nudge arrows were inverted vertically: up moved the bar down and
  straight into the clamped edge, so it appeared frozen. Left and right were right.

## [5.1.0] - 2026-12-13

### Fixed

- The update helper waited up to 30 seconds for the old process to exit before
  installing, leaving a command window on screen that looked stuck - people closed
  it, which aborted the update and left the batch file behind. It now waits 3
  seconds and then ends whatever survives.

## [5.0.0] - 2026-12-13

### Changed

- The preset dialog puts the controls in a scrolling column beside the preview
  instead of stacking everything vertically, which pushed the buttons off a laptop
  screen once the ruler settings arrived.

### Fixed

- Grid lines never appeared: they were drawn beneath the image (axisbelow) at an
  alpha that vanished on a light background. They sit above the image now, in the
  preview and in the export.

## [4.9.0] - 2026-12-13

### Added

- The preset preview renders the file you have open rather than a synthetic sample,
  so the scale bar, rulers and colours appear exactly as they will be exported.
- A nudge row beside Bar position shifts the scale bar in 2% steps, for images whose
  proportions push it off the edge. The value is clamped so the bar stays in frame.

## [4.8.0] - 2026-12-13

### Fixed

- Export presets could vanish on their own. Three modules each did a read, modify
  and write of the same settings.json with no lock: when the theme poller read while
  a preset write was in flight it got a partial file, treated it as empty, and wrote
  back only the theme. All three go through core.settings now, which locks and
  replaces the file atomically.

## [4.7.0] - 2026-12-13

### Added

- The translucent plate behind a ruler or scale-bar label can be switched off in the
  preset, for both labels independently. A plate reads better over busy data; bare
  text suits a clean background.

## [4.6.0] - 2026-12-13

### Fixed

- A map exported with rulers on it came out nearly blank. The image is placed in
  micrometres while the rulers were plotted in row and column indices, so the axis
  stretched to 75 units and the picture shrank into the corner. Rulers are converted
  to micrometres now.
- Ruler labels could not be grabbed: the hit area was derived from the wrong corner
  of the text box. Labels are also drawn on a translucent plate so they stay
  readable over dark data.
- The export ignored the display-range slider and passed NaN straight to imshow,
  which leaves those pixels unpainted.

## [4.5.0] - 2026-12-13

### Fixed

- Rulers became invisible in 4.3. Adding the draggable label slot pushed the list
  index into the alpha parameter, so the first ruler drew at alpha 0 and the rest at
  1, 2, 3 - effectively nothing. The index is its own parameter now.

## [4.4.0] - 2026-12-13

### Fixed

- The update helper polled a hard-coded executable name instead of the one passed
  in, so on any build whose executable was named differently it waited out the full
  timeout before installing. It now uses the name it was given.
- The helper now ends any surviving process before running the installer, and
  relaunches by falling back to a wildcard when the expected name is gone. The
  timeout dropped from 60 to 30 seconds.
- The generated script double-spaced its lines because the write converted the
  line endings a second time.

## [4.3.0] - 2026-12-13

### Added

- A display-range slider with two handles over a gradient of the active colormap,
  so faint structure can be lifted out of the noise or highlights tamed.
- Measurement rulers can be drawn into exported maps, styled by the preset (colour,
  label size, thickness) instead of cycling through a fixed palette. A ROI export
  draws only the rulers lying inside it.
- Ruler labels can be dragged in the window to get them clear of the data, and the
  export honours the new position.

## [4.2.0] - 2026-12-13

### Fixed

- Upgrading from a pre-rename build left `ODEMIS-Analyser.exe` beside the new
  executable. The AppId did not change, so Setup upgrades in place at the old path
  and a differently named executable is neither overwritten nor removed, leaving
  two programs and an install directory still named ODEMIS. An `[InstallDelete]`
  entry clears the old names on every install.

## [4.1.0] - 2026-12-13

### Added

- The updater tries both the current and the pre-rename asset name, and every
  release ships the installer under both names, so builds from before 4.0 can still
  update. The workflow copies the file and fails if the hashes differ.

## [4.0.0] - 2026-12-13

### Changed

- Renamed from ODEMIS TIFF Analyser to CL TIFF Analyser. The tool is independent of
  Delmic B.V.; using their product name as ours was a trademark risk that carried no
  benefit. Repositories, the executable, the installer, the settings directory and
  the preset tag all follow the new name.
- Settings migrate from the old APPDATA directory on first launch, so presets and
  theme survive the rename.

### Fixed

- The default Instrument block claimed `Manufacturer="Delmic" Model="SPARC"` when a
  source file carried no instrument metadata, which stamped a false provenance onto
  the export. It now says Unknown.

### Unchanged

- File compatibility is untouched: page names such as `Spectrum with Spectrometer`,
  the OME 2012-06 namespace, `EmissionWavelength`, TiffData ordering and per-layer
  geometry are byte-for-byte the same, so files still open in ODEMIS.

## [3.7.0] - 2026-12-13

### Fixed

- `--selftest` raised 'Must construct a QApplication before a QWidget': the checks ran
  before the application object existed, and font enumeration needs it.

## [3.6.0] - 2026-12-13

### Fixed

- The exported OME-TIFF wrote one PhysicalSizeX for every layer, taken from the
  spectrum (0.0200) while the survey is 0.0136, inflating its field from 6.98 to
  10.24 um. Each layer now keeps its own pixel size and position.
- Rulers drawn on the spectrum stayed visible over the SEM layer at mismatched
  coordinates. They are cleared on that view and restored on the way back.

## [3.5.0] - 2026-12-13

### Fixed

- The update prompt depended on the launch: one attempt, exceptions swallowed. The
  redirect probe now retries three times, and the SSL context is cached.

## [3.4.0] - 2026-12-13

### Fixed

- Download and install crashed: the worker set the progress bar from a background
  thread. It now records byte counts and the main-thread poll renders them.

## [3.3.0] - 2026-12-13

### Fixed

- Exporting a white image turned the on-screen spectrum white for good. save_figure
  now snapshots every attribute it touches and restores it afterwards.

## [3.2.0] - 2026-12-13

### Added

- File info group: wrapped file name, parent folder, and a summary of shape, band
  range and pixel size. The window title carries the name too.

## [3.1.0] - 2026-12-13

### Fixed

- The update check failed silently where conda's OpenSSL points at a missing cafile;
  the context now loads the Windows certificate store.
- The anonymous API quota returned 403, indistinguishable from up to date. The tag
  comes from the releases/latest redirect instead.

## [3.0.0] - 2026-12-13

### Fixed

- PlotCanvas.axes called figure.clear() on every read, so any repaint or dialog
  blanked a spectrum panel. It returns the existing axes; callers clear explicitly.
- The spectrum legend appeared with a single trace. It shows only when a raw trace or
  a fit accompanies the processed one.

## [2.9.0] - 2026-12-13

### Fixed

- An explicit white scale bar was ignored: #ffffff doubled as the follow-the-text
  sentinel. The sentinel is an empty string now.
- The scientific-notation exponent above an axis ignored bold.

## [2.8.0] - 2026-12-13

### Fixed

- The pixel selection box never moved: set_marker did not redraw, and the main map
  never called it.
- Measuring on the ROI map drew onto the main map. Coordinates convert to the full
  image, and the ROI map shows the rulers that fit inside it.
- The exponent above a colour bar kept the theme colour on white exports.

## [2.7.0] - 2026-12-13

### Added

- Scale bar in the export preset: length in nm converted through the file's pixel
  size, four corner positions, colour, thickness and label size, drawn in the preview.
- The font list is editable and filters by case-insensitive substring.

## [2.6.0] - 2026-12-13

### Changed

- The author reads Wang Sentong only, in the installer publisher, the About box and
  the README.

## [2.5.0] - 2026-12-13

### Fixed

- The image preset only reached the map export. Spectrum images, line-scan figures,
  the ROI average and the analysis report ignored it. All share save_figure now.

## [2.4.0] - 2026-12-13

### Added

- Presets export to a .json file and import back.

### Fixed

- Files without PhysicalSizeX no longer produce a fabricated nanometre length; the
  ruler and the line scan count pixels and label themselves uncalibrated.

## [2.3.0] - 2026-12-13

### Fixed

- Crash on exit: the scheme timer and band throttle kept running into destroyed
  widgets. closeEvent stops and disconnects them.
- A truncated download is detected and deleted; a file that is not a PE image is
  refused before being handed to cmd.

## [2.2.0] - 2026-12-13

### Changed

- Image Preset becomes a top-level menu beside File and View.

## [2.1.0] - 2026-12-13

### Added

- Stacked drag rulers with a Measurement list.
- Export image preset: background, font, size, bold, dpi, grid, transparency, with a
  live preview.

### Changed

- Panel controls move from below each plot into the right column.
## [1.8.0] - 2026-12-13

### Removed

- The spectral-pages-only OME export. With ODEMIS support in place the two
  meaningful layouts are the full acquisition and the ROI with SEM layers, so the
  third radio button only invited the wrong choice. Numbers still leave through
  the spectrum CSV.

## [1.7.0] - 2026-12-13

### Added

- File, View and Help menus. File carries Import, Export selected area and Quit;
  View keeps Theme and gains a colour bar toggle; Help offers documentation,
  shortcuts, issue reporting, the release page and About.
- Panels are selectable. Clicking a map or spectrum highlights its border and the
  status bar names it; Export then acts on that panel, disabling the entries that
  do not apply.
- The colour axis moved to the right control column with a gradient preview per
  palette, applied to whichever map is selected.

### Removed

- Per-panel import buttons, export dropdowns and colour axis combos.

## [1.6.0] - 2026-12-13

### Changed

- The export menu dropped from four entries to two. Image or data stays as it
  was; the three TIFF variants collapsed into Export as OME-TIFF, which asks
  whether to write the full acquisition, the ROI with SEM layers, or the ROI
  spectrum alone, and shows the shape and page count of each choice.

## [1.5.0] - 2026-12-13

### Changed

- Map images exported as PNG now carry a title, µm axes and a colour bar with
  units. Previously the widget pixmap was written straight to disk, so the file
  was an unlabelled square. The figure is rebuilt with matplotlib at 300 dpi and
  follows the current theme.

## [1.4.0] - 2026-12-13

### Fixed

- Updating no longer leaves the application closed. The installer ran with
  /VERYSILENT and installer.iss passes skipifsilent on its launch entry, so the
  new build was installed but never started. The generated batch script now waits
  for this process to exit, installs, then relaunches the executable in the
  directory it came from.
- The wait loop had no exit. If another instance held the executable the script
  would spin forever; it now gives up after sixty seconds and installs anyway.

## [1.3.0] - 2026-12-13

### Added

- Light theme and a Follow system option under View - Theme. The choice is
  stored in the settings file and the system option tracks Windows live.
- Line scan save now writes all three figures (intensity, peak and centroid
  drift, spectral waterfall) instead of only the first.

### Changed

- The stylesheet is a template whose colours come from a palette, so widgets,
  plot backgrounds and tick colours change together.

## [1.2.0] - 2026-12-13

### Added

- A ROI OME-TIFF export that keeps the complete SEM stack. The preview, survey
  and concurrent images stay at their original sizes while the spectral stack
  keeps the source grid (for example 75x75) with everything outside the selected
  ROI set to zero, so ODEMIS reproduces the same geometry as the original
  acquisition.

### Notes

- Measured against ODEMIS: the viewer renders the whole spectral stack as one
  image and treats zero as data, so the ROI cannot be made the only visible
  region. A cropped stack with Plane PositionX/Y offsets was also tried; the
  viewer reads the offsets but places the stack close to the centre, which makes
  the ROI hard to locate. The zero-masked export was kept because it depends on
  no position metadata.

## [1.1.0] - 2026-12-13

### Changed

- Band sliders are roughly seven times more responsive. Band sums now come from
  a cached running sum instead of re-slicing the cube, the ROI average spectrum
  is no longer recomputed when only the band changes, and colormap lookup uses a
  256-entry table instead of per-pixel matplotlib calls. A full refresh fell from
  about 150 ms to 7 ms and the throttle dropped from 120 ms to 16 ms.

### Fixed

- Switching the display to a SEM survey, concurrent or composited image left the
  ROI rectangle on screen and still routed clicks into pixel selection, so a click
  on a 384x512 micrograph was read as a coordinate in the 75x75 spectral cube.
  Those layers now clear the overlays and ignore clicks entirely.
- Starting an ROI or line scan while a SEM layer was showing now switches back to
  a band image first.
- A dead code path left behind by the ROI average refactor was removed, along with
  several unused imports and locals.

### Added

- In-app update flow: checks the GitHub releases API on a background thread,
  shows the release notes, offers a day/week/month snooze, downloads with progress
  and replaces the installation in place through a detached batch script.
- The portable build self-tests with `--selftest` and writes `selftest-report.txt`.
- GitHub Actions builds the portable archive, runs the self-test and publishes the
  SHA256, which is the prerequisite for code signing.

## [1.0.0] - 2026-12-11

First public release.

### Added

**Reading**

- Multi-page ODEMIS OME-TIFF parsing; the wavelength axis is recovered from the
  `EmissionWavelength` entries of each `Channel` in the page-0 OME-XML, including
  non-uniform bin spacing
- Recognition of all four image kinds: composited preview, SEM survey, concurrent
  and the spectral stack
- Angle-resolved data detected and labelled with a channel index instead of an
  invented wavelength axis
- Fallback for simplified TIFFs that carry no `PageName` tag

**Analysis**

- Seven per-pixel mappings: intensity, peak wavelength, peak intensity, centroid,
  band ratio, full-band integral and R²
- Three FWHM methods: half-maximum crossings, Gaussian fit, Lorentzian fit
- Physical rejection of impossible fits: a width above half the spectral window or
  an R² below 0.4 is reported as invalid
- Multi-peak decomposition by separable least squares, peak count chosen by BIC,
  near-coincident peaks merged
- Hann smoothing, Savitzky-Golay and PCA denoising, with the raw trace kept
  alongside for comparison
- Varshni, Arrhenius, linear, quadratic and power-law trend fits
- Colour bars on every scalar map showing the live minimum and maximum

**Export**

- Full four-image ODEMIS OME-TIFF that the instrument software reopens directly
- Lightweight cropped cube containing only the spectral pages
- PNG, CSV, MAT and PDF figures

**Interface**

- Four panels: main map, point spectrum, ROI map, ROI spectrum, with independent
  selections
- Click-to-fit multi-peak mode that follows the selected pixel
- Line scan accepted on either map, path drawn on both
- Per-row progress with an estimate of the remaining time for the slow per-pixel
  fits, cancellable
- Dark theme, application icon across all seven icon sizes

**Distribution**

- `install.bat` one-click installer: detects Python 3.11+, creates a local
  virtual environment, installs the dependencies, adds a desktop shortcut
- `run.bat` and `uninstall.bat`
- Portable build for machines without Python, published as a release asset

### Verified

On a real 1027-page acquisition: 1024 bands across 283.04-714.67 nm, peak
wavelength 362.6-607.9 nm, worst half-maximum FWHM 63.06 nm, Gaussian 60.88 nm,
Lorentzian 107.52 nm. Exported OME-TIFF compared field by field against an
instrument file: page count, series layout, page names and pixel data identical.

















