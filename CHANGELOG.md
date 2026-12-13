# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
















