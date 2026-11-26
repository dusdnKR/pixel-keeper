# Platforms and document formats

## macOS

For DOCX, install desktop Microsoft Word and `python -m pip install ".[mac]"`, then use the normal `pixelkeeper convert input.docx -o output.pdf` command. The adapter invokes the MIT-licensed docx2pdf package in a child process and leaves Word running. macOS may ask for Automation permission to control Word. Close or save documents before conversion because this backend operates through the running desktop app.

The adapter has argument/routing regression tests. A real macOS machine with Word has not been tested in this release. Cross-platform CI tests the restoration engine, not the installed Office applications.

## LibreOffice

Install LibreOffice separately, then use:

```bash
pixelkeeper convert slides.pptx -o slides.pdf --engine libreoffice
pixelkeeper convert workbook.xlsx -o workbook.pdf --engine libreoffice
pixelkeeper convert document.odt -o document.pdf --engine libreoffice
```

DOCX, PPTX, XLSX, ODT, ODP, and ODS are accepted. An isolated temporary LibreOffice profile avoids sharing the user's running profile. The renderer has a 180-second timeout. This adapter is tested with a mocked process; native LibreOffice conversion has not been verified in this release. Fonts, pagination, print areas, and Office compatibility can differ from the original app. Restoring image pixels cannot fix layout differences introduced by the renderer. Inspect output in a PDF viewer.

`auto` selects Word for DOCX on Windows/macOS and LibreOffice otherwise. It does not silently switch renderers if Word fails. Choose `--engine libreoffice` explicitly to use it for DOCX.

## Hangul: HWP and HWPX

1. Open the original document in a licensed Hancom application.
2. Save a PDF using the native PDF export command.
3. For legacy `.hwp`, also save a copy as `.hwpx`.
4. Run:

```bash
pixelkeeper inspect exported.pdf --source original.hwpx
pixelkeeper restore exported.pdf --source original.hwpx -o preserved.pdf
```

This restores matching embedded raster originals from HWPX's `BinData` directory. HWPX crop/effect metadata is not interpreted in this release, so cropped or altered pictures can remain unmatched. ODF inputs similarly extract originals from `Pictures` without interpreting crop/effect metadata. Reports explicitly state this limitation.

Legacy binary HWP parsing and direct HWP/HWPX-to-PDF rendering are not implemented. PixelKeeper does not redistribute Hancom software or call its automation APIs. This route works wherever Python runs, including macOS, after native PDF export.

Hancom references: [macOS PDF export](https://help.hancom.com/hoffice_mac/ko_kr/hwp/file/to_pdf.htm), [HWPX Save As](https://help.hancom.com/hoffice130/ko-KR/Hwp/file/save_as/save_as.htm).
