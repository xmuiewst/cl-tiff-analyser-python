# Contributing

Thanks for taking an interest. This is a small research tool, so the process is
deliberately light.

## Before you start

- Bug reports and feature ideas: open an issue. Include the ODEMIS file shape
  (page count, band count) when the problem is data dependent, and the exact
  message if the app raised one.
- Please do not attach full acquisitions to an issue unless they are small. A
  screenshot of the window plus the numeric output is usually enough.

## Releasing

Every release must carry **two copies of the installer**, identical in content:

| Asset | Who asks for it |
| --- | --- |
| `cl_tiff_analyser_setup.exe` | builds from 4.0 onward |
| `odemis_tiff_analyser_setup.exe` | anything older, which predates the rename |

The repository rename redirects old URLs, but an asset name is not a URL: a build
that asks for the old file name gets a 404 unless that name exists on the release.
The workflow copies the installer under the legacy name and fails the build if the
two hashes differ; upload both when publishing.

```bash
gh release create vX.Y --title "CL TIFF Analyser vX.Y" --notes-file NOTES.md \
  output/cl_tiff_analyser_setup.exe output/odemis_tiff_analyser_setup.exe
```

The updater itself also falls back through both names, so a release that forgets
one still works for builds that know the other.

## Setting up

```bash
git clone https://github.com/xmuiewst/cl-tiff-analyser-install.git
cd cl-tiff-analyser-install
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run with `python app.py`. The `install.bat` script does the same thing; use it if
you prefer the shortcut.

## Layout

`core/` holds everything that does not need a window: reading, mapping, fitting,
processing, export. Each module is importable on its own and has no Qt
dependency, so you can test logic from a plain script.

`ui/` holds the Qt layer. `main_window.py` wires the panels together; the panel
modules stay unaware of each other.

If you add a mapping or an export format, it belongs in `core/`, and the UI only
gains a button.

## Style

- No comments and no docstrings. Names and structure carry the meaning.
- Keep `core/` free of Qt imports.
- NumPy for array work; avoid calling into scipy optimisers in per-pixel loops,
  the pure-numpy path exists because the optimiser was both slower and less
  stable there.

## Before opening a pull request

1. `python -m compileall -q core ui app.py`
2. Open a real acquisition and exercise the panel you touched
3. If you changed the writer, re-import the exported file and compare the pixel
   data against the source
4. If you changed a mapping, confirm the numbers against a known pixel

There is no CI yet; state in the pull request what you ran.

## Licence

Contributions are accepted under the MIT licence, see [LICENSE](LICENSE).
