from io import BytesIO
from zipfile import ZipFile

from PIL import Image, ImageDraw
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
import pytest

from pixelkeeper.core import restore
from pixelkeeper.sources import load_sources


def artwork(color='navy'):
    im = Image.new('RGB',(1200,800),'white')
    d = ImageDraw.Draw(im)
    for x in range(30,1100,50):
        d.line((x,40,1200-x,740),fill=color,width=4)
    d.rectangle((120,150,400,350),fill='orange')
    return im


def pdf_with(path, image, repeated=False):
    c = Canvas(str(path))
    c.drawString(40,780,'Preserve this text and link')
    c.linkURL('https://example.org',(40,770,230,790))
    c.drawImage(ImageReader(image),(40),400,width=360,height=240,mask='auto')
    if repeated:
        c.showPage()
        c.drawImage(ImageReader(image),40,400,width=360,height=240,mask='auto')
    c.save()


def test_restore_preserves_pixels_text_links_and_shared_image(tmp_path):
    original = artwork(); original.save(tmp_path/'source.png')
    pdf_with(tmp_path/'in.pdf',original.resize((300,200)),True)
    report = restore(tmp_path/'in.pdf',tmp_path/'source.png',tmp_path/'out.pdf')
    assert report['restored'] == 1
    before,after = PdfReader(tmp_path/'in.pdf'),PdfReader(tmp_path/'out.pdf')
    assert [p.extract_text() for p in before.pages] == [p.extract_text() for p in after.pages]
    assert after.pages[0]['/Annots'][0].get_object()['/A']['/URI'] == 'https://example.org'
    for page in after.pages:
        assert page.images[0].image.convert('RGB').tobytes() == original.tobytes()


def test_unrelated_and_ambiguous_sources_are_not_replaced(tmp_path):
    originals = tmp_path/'sources'; originals.mkdir()
    im=artwork(); im.save(originals/'one.png')
    near=im.copy(); near.putpixel((10,10),(0,0,0)); near.save(originals/'two.png')
    pdf_with(tmp_path/'in.pdf',im.resize((300,200)))
    assert restore(tmp_path/'in.pdf',originals)['images'][0]['status'] == 'ambiguous'
    Image.new('RGB',(1200,800),'red').save(tmp_path/'other.png')
    assert restore(tmp_path/'in.pdf',tmp_path/'other.png')['restored'] == 0


@pytest.mark.parametrize('extension,prefix,part',[('docx','word','document.xml'),('pptx','ppt/slides','slide1.xml'),('xlsx','xl/drawings','drawing1.xml')])
def test_ooxml_crop_and_matching(tmp_path,extension,prefix,part):
    im=artwork(); buffer=BytesIO(); im.save(buffer,format='PNG')
    doc=tmp_path/f'source.{extension}'
    with ZipFile(doc,'w') as z:
        z.writestr(f'{prefix}/media/image.png',buffer.getvalue())
        z.writestr(f'{prefix}/_rels/{part}.rels','<Relationships><Relationship Id="r1" Target="media/image.png"/></Relationships>')
        z.writestr(f'{prefix}/{part}','''<root xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><pic><a:blipFill><a:blip r:embed="r1"/><a:srcRect t="10000" b="10000"/></a:blipFill><a:prstGeom prst="rect"/></pic></root>''')
    crop=im.crop((0,80,1200,720))
    candidates,_=load_sources(doc)
    assert candidates[0].image.size == crop.size
    pdf_with(tmp_path/'in.pdf',crop.resize((300,160)))
    assert restore(tmp_path/'in.pdf',doc,tmp_path/'out.pdf')['restored'] == 1


def test_transparency_preserved(tmp_path):
    im=artwork().convert('RGBA'); im.putalpha(128); im.save(tmp_path/'source.png')
    pdf_with(tmp_path/'in.pdf',im.resize((300,200)))
    assert restore(tmp_path/'in.pdf',tmp_path/'source.png',tmp_path/'out.pdf')['restored']==1
    out=PdfReader(tmp_path/'out.pdf').pages[0].images[0].image.convert('RGBA')
    assert out.tobytes()==im.tobytes()


def test_no_overwrite_and_dry_run(tmp_path):
    im=artwork(); im.save(tmp_path/'source.png'); pdf_with(tmp_path/'in.pdf',im.resize((300,200)))
    before=(tmp_path/'in.pdf').read_bytes()
    assert restore(tmp_path/'in.pdf',tmp_path/'source.png')['restored']==1
    with pytest.raises(ValueError): restore(tmp_path/'in.pdf',tmp_path/'source.png',tmp_path/'in.pdf',overwrite=True)
    (tmp_path/'out.pdf').write_bytes(b'keep')
    with pytest.raises(FileExistsError): restore(tmp_path/'in.pdf',tmp_path/'source.png',tmp_path/'out.pdf')
    assert (tmp_path/'out.pdf').read_bytes()==b'keep'
    assert (tmp_path/'in.pdf').read_bytes()==before


def test_second_pass_does_not_reencode(tmp_path):
    im=artwork(); im.save(tmp_path/'source.png'); pdf_with(tmp_path/'in.pdf',im)
    assert restore(tmp_path/'in.pdf',tmp_path/'source.png')['images'][0]['status']=='already_sufficient'


def test_nested_form_image_is_restored_and_renderable(tmp_path):
    import pypdfium2 as pdfium
    im=artwork(); im.save(tmp_path/'original.png')
    c=Canvas(str(tmp_path/'in.pdf'))
    c.beginForm('figure')
    c.drawImage(ImageReader(im.resize((300,200))),40,400,width=360,height=240)
    c.endForm();c.doForm('figure');c.save()
    assert restore(tmp_path/'in.pdf',tmp_path/'original.png',tmp_path/'out.pdf')['restored']==1
    with pdfium.PdfDocument(tmp_path/'out.pdf') as doc:
        assert doc[0].render().to_pil().size[0]>0


def test_cli_rejects_report_collision_before_writing(tmp_path):
    import subprocess,sys
    im=artwork();im.save(tmp_path/'source.png');pdf_with(tmp_path/'in.pdf',im.resize((300,200)))
    result=subprocess.run([sys.executable,'-m','pixelkeeper','restore',str(tmp_path/'in.pdf'),'--source',str(tmp_path/'source.png'),'-o',str(tmp_path/'out.pdf'),'--report',str(tmp_path/'out.pdf')],capture_output=True)
    assert result.returncode==1
    assert not (tmp_path/'out.pdf').exists()


def test_encrypted_pdf_rejected(tmp_path):
    from pypdf import PdfWriter
    im=artwork();im.save(tmp_path/'source.png')
    writer=PdfWriter();writer.add_blank_page(100,100);writer.encrypt('test-password');writer.write(tmp_path/'locked.pdf')
    with pytest.raises(ValueError,match='Encrypted'):
        restore(tmp_path/'locked.pdf',tmp_path/'source.png')


def test_input_hardlink_and_wrong_extension_rejected(tmp_path):
    import os
    im=artwork();im.save(tmp_path/'source.png');pdf_with(tmp_path/'in.pdf',im.resize((300,200)))
    os.link(tmp_path/'in.pdf',tmp_path/'alias.pdf')
    with pytest.raises(ValueError,match='hard link'):
        restore(tmp_path/'in.pdf',tmp_path/'source.png',tmp_path/'alias.pdf',overwrite=True)
    with pytest.raises(ValueError,match='extension'):
        restore(tmp_path/'in.pdf',tmp_path/'source.png',tmp_path/'out.png')


def test_invalid_pdf_cli_returns_concise_error(tmp_path):
    import subprocess,sys
    artwork().save(tmp_path/'source.png');(tmp_path/'bad.pdf').write_bytes(b'not a PDF')
    result=subprocess.run([sys.executable,'-m','pixelkeeper','inspect',str(tmp_path/'bad.pdf'),'--source',str(tmp_path/'source.png')],capture_output=True,text=True)
    assert result.returncode==1
    assert 'Traceback' not in result.stderr
