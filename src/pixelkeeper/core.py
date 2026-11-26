"""Conservative visual matching and lossless PDF image stream replacement."""

import json
import math
import os
from pathlib import Path
import tempfile

from PIL import Image, ImageChops, ImageStat
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject, NumberObject

from .sources import load_sources


def thumbnail(image, background):
    rgba = image.convert("RGBA")
    canvas = Image.new("RGBA", rgba.size, background)
    canvas.alpha_composite(rgba)
    return canvas.convert("RGB").resize((96, 96), Image.Resampling.LANCZOS)


def distance(a, b):
    # Comparing on black and white prevents opaque lookalikes matching transparent artwork.
    scores = []
    for background in ("white", "black"):
        diff = ImageChops.difference(thumbnail(a, background), thumbnail(b, background))
        scores.append(math.sqrt(sum(v*v for v in ImageStat.Stat(diff).rms)/3)/255)
    return max(scores)


def stream(image, gray=False):
    image = image.convert("L" if gray else "RGB")
    obj = DecodedStreamObject()
    obj.set_data(image.tobytes())
    obj.update({NameObject('/Type'):NameObject('/XObject'), NameObject('/Subtype'):NameObject('/Image'),
                NameObject('/Width'):NumberObject(image.width), NameObject('/Height'):NumberObject(image.height),
                NameObject('/ColorSpace'):NameObject('/DeviceGray' if gray else '/DeviceRGB'),
                NameObject('/BitsPerComponent'):NumberObject(8)})
    return obj.flate_encode()


def restore(pdf, source, output=None, *, overwrite=False, max_error=0.045, margin=0.012):
    """Analyze or restore. With output=None, return a dry-run report without writing.

    A match is a heuristic, not a semantic guarantee. Review the rendered output.
    Only strictly larger originals with a unique low-error match are restored.
    """
    if not 0 < max_error <= 0.15 or not 0 < margin <= 0.15:
        raise ValueError("Matching thresholds must be positive and at most 0.15")
    pdf, source = Path(pdf).resolve(), Path(source).resolve()
    output = Path(output).resolve() if output is not None else None
    if output and output.suffix.lower() != '.pdf':
        raise ValueError('Output must have a .pdf extension')
    if output and (output == source or output == pdf):
        raise ValueError("Output must differ from both inputs")
    if output and output.exists() and any(os.path.samefile(output, p) for p in (source,pdf)):
        raise ValueError('Output must not be a hard link to an input')
    if output and output.exists() and not overwrite:
        raise FileExistsError(output)
    originals, notes = load_sources(source)
    reader = PdfReader(pdf)
    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported")
    if reader.get_fields():
        raise ValueError("Interactive or signed forms are not supported")
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    report = {"schema_version":1,"mode":"restore" if output else "inspect", "pages":len(reader.pages),
              "candidates":len(originals),"restored":0,"images":[],"notes":notes}
    seen = set()
    for pn, page in enumerate(writer.pages, 1):
        for item in page.images:
            ref = item.indirect_reference
            if ref is None:
                report['notes'].append(f"Page {pn}: inline image skipped")
                continue
            identity = (ref.idnum, ref.generation)
            if identity in seen:
                continue
            seen.add(identity)
            image = item.image
            if image is None:
                continue
            row = {"page":pn,"object":ref.idnum,"before":list(image.size),"status":"unmatched"}
            report['images'].append(row)
            obj = ref.get_object()
            if obj.get('/ImageMask') or obj.get('/Mask') or obj.get('/Decode'):
                row['status'] = 'unsupported_mask_or_decode'
                continue
            scored = []
            for original in originals:
                ratio = (original.image.width/original.image.height)/(image.width/image.height)
                if abs(ratio-1) <= 0.025:
                    scored.append((distance(image, original.image), original))
            scored.sort(key=lambda x:x[0])
            if not scored:
                continue
            score, best = scored[0]
            row['error'] = round(score,6)
            if score > max_error:
                continue
            if len(scored)>1 and scored[1][0]-score < margin:
                row['status'] = 'ambiguous'
                continue
            row['source'] = best.name
            row['after'] = list(best.image.size)
            if best.image.width <= image.width or best.image.height <= image.height:
                row['status'] = 'already_sufficient'
                continue
            row['status'] = 'restored' if output else 'would_restore'
            report['restored'] += 1
            if output:
                replacement = stream(best.image)
                alpha = best.image.getchannel('A')
                if alpha.getextrema() != (255,255):
                    replacement[NameObject('/SMask')] = writer._add_object(stream(alpha, gray=True))
                # Retain the indirect identity, so every occurrence and nested form keeps its placement.
                replacement.indirect_reference = ref
                writer._objects[ref.idnum-1] = replacement
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        handle, tmp = tempfile.mkstemp(suffix='.pdf', dir=output.parent)
        os.close(handle)
        try:
            writer.write(tmp)
            check = PdfReader(tmp)
            if len(check.pages) != len(reader.pages) or [p.extract_text() for p in check.pages] != [p.extract_text() for p in reader.pages]:
                raise RuntimeError("Output text/page verification failed")
            if output.exists() and not overwrite:
                raise FileExistsError(output)
            if overwrite:
                os.replace(tmp, output)
            else:
                # Atomic no-clobber publication: a concurrent creator must not be overwritten.
                os.link(tmp, output)
        finally:
            Path(tmp).unlink(missing_ok=True)
    return report


def write_report(report, path):
    Path(path).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n', encoding='utf-8')
