"""Optional local stdio MCP server. File access is bounded to a configured root."""

import argparse
from pathlib import Path

from .core import restore
from .convert import convert


def build_server(root):
    from mcp.server.fastmcp import FastMCP
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Root must be a directory')
    server = FastMCP('PixelKeeper')

    def bounded(value):
        path = Path(value)
        path = (root/path).resolve() if not path.is_absolute() else path.resolve()
        if not path.is_relative_to(root):
            raise ValueError('Path is outside the configured root')
        return path

    @server.tool()
    def inspect_pdf(pdf: str, source: str) -> dict:
        """Read an exported PDF and original sources; report matches without modifying files."""
        return restore(bounded(pdf),bounded(source))

    @server.tool()
    def restore_pdf(pdf: str, source: str, output: str) -> dict:
        """Write a new PDF with confidently matched originals; never overwrite existing files."""
        return restore(bounded(pdf),bounded(source),bounded(output))

    @server.tool()
    def convert_docx(source: str, output: str) -> dict:
        """Convert DOCX using the native renderer and restore images to a new PDF."""
        return convert(bounded(source),bounded(output))

    @server.tool()
    def convert_document(source: str, output: str, engine: str = 'auto') -> dict:
        """Convert DOCX/PPTX/XLSX/ODT/ODP/ODS with Word or LibreOffice to a new PDF."""
        return convert(bounded(source),bounded(output),engine=engine)

    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root',required=True,help='Allowed local document directory')
    args = parser.parse_args()
    build_server(args.root).run(transport='stdio')


if __name__ == '__main__':
    main()
