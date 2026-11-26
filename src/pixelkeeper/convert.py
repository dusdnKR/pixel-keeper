"""Use the installed Word renderer, then restore original image pixels."""

from pathlib import Path
import subprocess
import sys
import tempfile
import shutil

from .core import restore


def convert(source, output, *, overwrite=False, engine='auto'):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.suffix.lower() != '.pdf':
        raise ValueError('Output must have a .pdf extension')
    suffix = source.suffix.lower()
    if suffix not in {'.docx', '.pptx', '.xlsx', '.odt', '.odp', '.ods'}:
        raise ValueError('For HWP/HWPX, export PDF in Hancom first and use restore with an HWPX source')
    if not source.is_file():
        raise FileNotFoundError(source)
    if output == source or (output.exists() and not overwrite):
        raise FileExistsError(output)
    if engine not in {'auto','word','libreoffice'}:
        raise ValueError('Unknown conversion engine')
    if engine == 'auto':
        engine = 'word' if suffix == '.docx' and sys.platform in {'win32','darwin'} else 'libreoffice'
    if engine == 'word' and suffix != '.docx':
        raise ValueError('Word backend supports DOCX only')
    with tempfile.TemporaryDirectory(prefix='pixelkeeper-') as directory:
        exported = Path(directory)/'export.pdf'
        if engine == 'libreoffice':
            binary = shutil.which('soffice') or shutil.which('libreoffice')
            if not binary:
                for name in ('/Applications/LibreOffice.app/Contents/MacOS/soffice',
                             'C:/Program Files/LibreOffice/program/soffice.exe'):
                    if Path(name).is_file(): binary = name; break
            if not binary:
                raise RuntimeError('Install LibreOffice or put soffice on PATH')
            profile = (Path(directory)/'profile').as_uri()
            subprocess.run([binary,f'-env:UserInstallation={profile}','--headless','--convert-to','pdf',
                            '--outdir',directory,str(source)],check=True,capture_output=True,timeout=180)
            exported = Path(directory)/(source.stem+'.pdf')
        elif sys.platform == 'darwin':
            try:
                import docx2pdf
            except ImportError as exc:
                raise RuntimeError('Install the mac extra: pip install ".[mac]"') from exc
            # A child process keeps progress output away from MCP stdout.
            subprocess.run([sys.executable,'-m','docx2pdf','--keep-active',str(source),str(exported)],
                           check=True,capture_output=True,timeout=180)
        elif sys.platform == 'win32':
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass',
                        '-File',str(Path(__file__).with_name('export-word.ps1')),
                        '-Source',str(source),'-Target',str(exported)],check=True)
        else:
            raise RuntimeError('Word backend requires Windows or macOS')
        if not exported.is_file():
            raise RuntimeError('Renderer did not produce a PDF')
        return restore(exported,source,output,overwrite=overwrite)
