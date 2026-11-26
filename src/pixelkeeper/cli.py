"""Command-line interface with machine-readable JSON output."""

import argparse
import json
import sys
import subprocess
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError
from defusedxml.common import DefusedXmlException
from pypdf.errors import PdfReadError

from .convert import convert
from .core import restore, write_report


def main():
    parser = argparse.ArgumentParser(description='Preserve original raster pixels in exported PDFs')
    sub = parser.add_subparsers(dest='command',required=True)
    for name in ('inspect','restore','convert'):
        p = sub.add_parser(name)
        p.add_argument('input',help='Office/ODF document for convert; exported PDF otherwise')
        if name != 'convert':
            p.add_argument('--source',required=True,help='Original Office/HWPX/ODF document, image, or image directory')
        if name != 'inspect':
            p.add_argument('-o','--output',required=True)
            p.add_argument('--overwrite',action='store_true')
        if name == 'convert':
            p.add_argument('--engine',choices=['auto','word','libreoffice'],default='auto')
        p.add_argument('--report',help='Optional JSON report path')
    args = parser.parse_args()
    try:
        if args.report:
            from pathlib import Path
            protected = [Path(args.input).resolve(), Path(getattr(args,'source',args.input)).resolve()]
            if getattr(args,'output',None): protected.append(Path(args.output).resolve())
            if Path(args.report).resolve() in protected:
                raise ValueError('Report path must differ from document paths')
        if args.command == 'convert':
            report = convert(args.input,args.output,overwrite=args.overwrite,engine=args.engine)
        else:
            report = restore(args.input,args.source,getattr(args,'output',None),overwrite=getattr(args,'overwrite',False))
        if args.report:
            write_report(report,args.report)
        print(json.dumps(report,indent=2,ensure_ascii=False))
        return 0
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, BadZipFile,
            ParseError, DefusedXmlException, PdfReadError) as exc:
        print(f'pixelkeeper: {exc}',file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
