from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import sys
from types import SimpleNamespace

import pytest

from pixelkeeper.convert import convert
from pixelkeeper.core import restore
from test_restore import artwork,pdf_with


@pytest.mark.parametrize('suffix,prefix',[('hwpx','BinData'),('odt','Pictures'),('odp','Pictures'),('ods','Pictures')])
def test_archive_originals(tmp_path,suffix,prefix):
    im=artwork();buffer=BytesIO();im.save(buffer,format='PNG')
    source=tmp_path/f'doc.{suffix}'
    with ZipFile(source,'w') as z:z.writestr(f'{prefix}/image.png',buffer.getvalue())
    pdf_with(tmp_path/'in.pdf',im.resize((300,200)))
    report=restore(tmp_path/'in.pdf',source,tmp_path/'out.pdf')
    assert report['restored']==1
    assert any('metadata' in n for n in report['notes'])


def test_text_only_document_does_not_fail(tmp_path):
    source=tmp_path/'empty.docx'
    with ZipFile(source,'w') as z:z.writestr('word/document.xml','<document/>')
    pdf_with(tmp_path/'in.pdf',artwork().resize((300,200)))
    assert restore(tmp_path/'in.pdf',source,tmp_path/'out.pdf')['restored']==0


def test_mac_adapter_argument_and_stdout_isolation(tmp_path,monkeypatch):
    import pixelkeeper.convert as module
    source=tmp_path/'spaces and quotes.docx';source.write_bytes(b'test')
    monkeypatch.setattr(module.sys,'platform','darwin')
    monkeypatch.setitem(sys.modules,'docx2pdf',SimpleNamespace())
    def run(args,**kwargs):
        assert args[:4]==[sys.executable,'-m','docx2pdf','--keep-active']
        assert kwargs['capture_output'] is True
        Path(args[-1]).write_bytes(b'export')
    monkeypatch.setattr(module.subprocess,'run',run)
    monkeypatch.setattr(module,'restore',lambda *a,**k:{'adapter':'mac'})
    assert convert(source,tmp_path/'out.pdf')=={'adapter':'mac'}


def test_libreoffice_private_profile_and_missing_output(tmp_path,monkeypatch):
    import pixelkeeper.convert as module
    source=tmp_path/'slides.pptx';source.write_bytes(b'test')
    monkeypatch.setattr(module.shutil,'which',lambda name:'/usr/bin/soffice')
    def run(args,**kwargs):
        assert args[1].startswith('-env:UserInstallation=file:')
        assert kwargs['timeout']==180
    monkeypatch.setattr(module.subprocess,'run',run)
    with pytest.raises(RuntimeError,match='did not produce'):
        convert(source,tmp_path/'out.pdf',engine='libreoffice')
