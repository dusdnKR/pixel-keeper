<div align="center">

# PixelKeeper

**Keep original image pixels when exporting documents to PDF.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
&nbsp;
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

<img src="assets/overview.png" alt="Native PDF export and original image extraction feed visual matching, lossless restoration, and verification; uncertain matches remain unchanged" width="100%">

<em>Original raster pixels are restored without rebuilding the PDF page layout.</em>

</div>

## Overview

PDF exporters can downsample figures even when a document contains high-resolution originals. Screenshots and plots lose detail while the surrounding text stays sharp.

**PixelKeeper** matches PDF images with their originals and restores larger raster images without rebuilding the page layout. It preserves available detail; it does not upscale or generate missing detail.

## Features

- Automatic matching, rectangular OOXML crops, transparency, and shared image handling.
- Uncertain matches stay unchanged and appear in a JSON report.
- CLI, Python API, MCP tools, and an agent skill.

<table width="100%">
<thead>
<tr>
<th>Task</th>
<th width="10000">Requirements</th>
</tr>
</thead>
<tbody>
<tr>
<td>DOCX&nbsp;to&nbsp;PDF</td>
<td>Windows/macOS + Word; macOS also needs <code>.[mac]</code></td>
</tr>
<tr>
<td>Office/ODF&nbsp;to&nbsp;PDF</td>
<td>Installed LibreOffice with <code>--engine libreoffice</code></td>
</tr>
<tr>
<td>Restore&nbsp;an&nbsp;exported&nbsp;PDF</td>
<td>Original DOCX/PPTX/XLSX/HWPX/ODF or raster images; no Office installation</td>
</tr>
</tbody>
</table>

**Initial release:** Windows Word conversion has been exercised on a real document. macOS Word and LibreOffice adapters have automated routing tests, but no native end-to-end verification yet. HWP must be saved as HWPX and exported to PDF in Hancom first. HWPX/ODF crop metadata is not supported. See [platform support](docs/platforms.md).

Matching is heuristic: inspect the report and rendered output. Already-lost detail, vector artwork, and unsupported effects cannot be restored. See [limitations](docs/architecture.md).

## Repository layout

```text
pixel-keeper/
├── src/pixelkeeper/      # Engine, CLI, and MCP server
├── skills/pixelkeeper/   # Agent instructions
├── tests/               # Generated-document regression tests
├── docs/                # Platform, API, and architecture guides
└── assets/              # Workflow image
```

## Getting started

### Installation

From a downloaded checkout, use Python 3.11+ in your preferred virtual environment:

```bash
python -m pip install .
```

For macOS Word, use `python -m pip install ".[mac]"`. Installation and renderer details are in the [platform guide](docs/platforms.md).

### Conversion

```bash
pixelkeeper convert /path/to/document.docx -o /path/to/preserved.pdf
pixelkeeper convert /path/to/slides.pptx -o /path/to/slides.pdf --engine libreoffice
```

### Inspection and restoration

```bash
pixelkeeper inspect /path/to/export.pdf --source /path/to/document.docx
pixelkeeper restore /path/to/export.pdf --source /path/to/document.docx -o /path/to/preserved.pdf
```

`--source` also accepts HWPX/ODF files or a folder of original raster images. Inputs remain untouched; existing outputs require `--overwrite`. Add `--report /path/to/report.json` to save diagnostics. A successful exit may include skipped images; check the report's `restored` count and statuses.

### Agent integration

```bash
python -m pip install ".[mcp]"
python -m pixelkeeper.server --root /path/to/documents
```

The local MCP server exposes inspection, restoration, and conversion tools. To use the skill, copy `skills/pixelkeeper` into your agent's skill directory after installing the package. See [agent configuration](docs/agents.md) and [Python API](docs/api.md).

### Development

```bash
python -m pip install -e ".[test,mcp]"
python -m pytest -q
```

Tests generate their own artwork; no private documents are distributed.

## Acknowledgment

Built with [pypdf](https://github.com/py-pdf/pypdf), [Pillow](https://github.com/python-pillow/Pillow), and the optional [MCP SDK](https://github.com/modelcontextprotocol/python-sdk) and [docx2pdf](https://github.com/AlJohri/docx2pdf). No third-party source files are vendored.

## License

MIT for PixelKeeper's source; see [LICENSE](LICENSE). Dependencies, external renderers, fonts, and document content retain their own terms: [licensing notes](THIRD_PARTY_NOTICES.md).
