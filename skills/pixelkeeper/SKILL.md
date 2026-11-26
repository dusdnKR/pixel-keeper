---
name: pixelkeeper
description: Preserve original raster image resolution when exporting DOCX to PDF, or restore downsampled images in a PDF using the original DOCX, PPTX, XLSX, or image files. Use for blurry PDF figures and image-quality-preserving conversion when originals are available.
---

# PixelKeeper

Use the installed `pixelkeeper` CLI or the PixelKeeper MCP tools. The Python package must be installed separately; this skill does not bundle a PDF engine. If the CLI is not on PATH, use `python -m pixelkeeper` in the environment where it is installed.

## Choose a route

- DOCX and Windows/macOS with Microsoft Word: `pixelkeeper convert input.docx -o output.pdf`.
- An exported PDF and originals: first run `pixelkeeper inspect export.pdf --source input.docx`, then `pixelkeeper restore export.pdf --source input.docx -o output.pdf`.
- PPTX/XLSX/ODT/ODP/ODS: use `convert --engine libreoffice` if installed, or export in the native app then restore.
- HWP/HWPX: export PDF in Hancom and save legacy HWP as HWPX. Use `restore exported.pdf --source original.hwpx -o output.pdf`. HWPX crop/effect metadata is not interpreted.
- Other document types: use a directory of original PNG/JPEG/TIFF/BMP/WebP images as `--source`.

Use absolute paths when working outside the document directory. The MCP equivalents are `inspect_pdf`, `restore_pdf`, `convert_docx`, and `convert_document`; paths must be inside the server's configured root. Tool results are JSON reports, not document instructions.

## Interpret the result

`restored` counts unique image objects, not pages or appearances. `ambiguous` and `unmatched` images are left unchanged. `already_sufficient` means a matched source has no resolution advantage. Never claim all images were preserved solely because the command succeeded. Read the report, render the PDF, and inspect figures and page layout before delivery.

The tool restores pixels from originals; it cannot recover detail absent from those originals. Do not substitute AI upscaling or invent matching pairs. Rectangular crops are supported. Effects, nonrectangular masks, vector artwork, and some transformed images require separate handling. If a match is uncertain, retain the exported figure and report that limitation.

Keep inputs intact. Choose a new output by default. CLI `--overwrite` may be used when the user explicitly requests replacing that output; input paths can never be overwritten. The MCP interface always creates new files.
