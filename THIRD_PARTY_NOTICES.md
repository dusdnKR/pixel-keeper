# Dependencies and licensing

PixelKeeper's original source is MIT licensed. That license does not relicense dependencies, document content, fonts, Microsoft Office, or Hancom software. No third-party source code, application executables, fonts, or user documents are bundled in this repository.

| Direct dependency | License / upstream notice | Use |
|---|---|---|
| pypdf | [BSD-3-Clause](https://github.com/py-pdf/pypdf/blob/main/LICENSE) | PDF reading/writing |
| Pillow | [MIT-CMU](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | Raster processing |
| defusedxml | [PSF](https://github.com/tiran/defusedxml/blob/main/LICENSE) | XML parsing |
| MCP Python SDK (optional) | [MIT](https://github.com/modelcontextprotocol/python-sdk/blob/main/LICENSE) | Agent transport |
| docx2pdf (optional, macOS) | [MIT](https://github.com/AlJohri/docx2pdf/blob/main/LICENSE) | Installed Word automation |

Development dependencies (pytest, ReportLab, pypdfium2) retain their respective upstream licenses. Installed packages may include transitive libraries or native components with additional notices. If distributing a bundled executable or environment, include the licenses and notices for the exact resolved dependency set; this source-only inventory is not a complete binary redistribution audit.

Microsoft Word, LibreOffice, and Hancom are external renderers installed separately. PixelKeeper does not grant rights to use or redistribute them. In particular, Hancom's automation licensing distinguishes local desktop workflows from some commercial services: see the [Hancom developer response](https://forum.developer.hancom.com/t/topic/2836). No Hancom automation API is used here. Verify applicable vendor terms before deploying a commercial/server conversion service.

Users must have permission to process and distribute their documents, embedded artwork, and fonts. Hancom's [PDF export documentation](https://help.hancom.com/hoffice_mac/ko_kr/hwp/file/to_pdf.htm) explicitly discusses font embedding permissions. Open-sourcing this tool does not change those permissions. This document records dependency choices and boundaries, not a legal opinion or warranty of non-infringement.
