"""Read embedded raster originals and their rectangular OOXML crops."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import posixpath
from zipfile import ZipFile

from defusedxml import ElementTree as ET
from PIL import Image, ImageOps

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
RASTER = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


@dataclass
class Candidate:
    name: str
    image: Image.Image
    digest: str


def candidate(name, image):
    image = image.convert("RGBA")
    digest = sha256(str(image.size).encode() + image.tobytes()).hexdigest()
    return Candidate(name, image, digest)


def decode(data):
    with Image.open(BytesIO(data)) as image:
        if getattr(image, "n_frames", 1) != 1:
            raise ValueError("Multi-frame images are not supported")
        return ImageOps.exif_transpose(image).convert("RGBA")


def load_sources(path):
    """Return unique candidates and diagnostics; never fetch external links."""
    path = Path(path)
    result, notes = [], []
    if path.is_dir() or path.suffix.lower() in RASTER:
        files = sorted(path.iterdir()) if path.is_dir() else [path]
        for file in files:
            if file.is_file() and file.suffix.lower() in RASTER:
                result.append(candidate(file.name, decode(file.read_bytes())))
    elif path.suffix.lower() in {'.hwpx', '.odt', '.odp', '.ods'}:
        prefix = 'BinData/' if path.suffix.lower() == '.hwpx' else 'Pictures/'
        with ZipFile(path) as archive:
            if sum(x.file_size for x in archive.infolist()) > 512 * 1024**2:
                raise ValueError('Archive uncompressed content exceeds 512 MiB')
            for name in sorted(archive.namelist()):
                if name.startswith(prefix) and PurePosixPath(name).suffix.lower() in RASTER:
                    result.append(candidate(name, decode(archive.read(name))))
        notes.append('Archive raster extraction only: HWPX/ODF crop and effect metadata are not applied; unmatched images stay unchanged')
    elif path.suffix.lower() in {".docx", ".pptx", ".xlsx"}:
        with ZipFile(path) as archive:
            if sum(x.file_size for x in archive.infolist()) > 512 * 1024**2:
                raise ValueError("OOXML uncompressed content exceeds 512 MiB")
            names = set(archive.namelist())
            for part in sorted(names):
                if not part.endswith(".xml") or "/_rels/" in part:
                    continue
                relpath = str(PurePosixPath(part).parent / "_rels" / (PurePosixPath(part).name + ".rels"))
                if relpath not in names:
                    continue
                rels = {}
                for rel in ET.fromstring(archive.read(relpath)):
                    if rel.get("TargetMode") != "External":
                        rels[rel.get("Id")] = posixpath.normpath(posixpath.join(posixpath.dirname(part), rel.get("Target", ""))).lstrip("/")
                tree = ET.fromstring(archive.read(part))
                parents = {child: parent for parent in tree.iter() for child in parent}
                for blip in tree.iter(A + "blip"):
                    target = rels.get(blip.get(R + "embed"))
                    if not target or target not in names:
                        continue
                    if PurePosixPath(target).suffix.lower() not in RASTER:
                        notes.append(f"Skipped non-raster image: {target}")
                        continue
                    fill = parents.get(blip)
                    picture = parents.get(fill)
                    if picture is None:
                        continue
                    # Only rectangular raster pictures; leave effects and shapes to the renderer.
                    tags = {node.tag for node in picture.iter()}
                    geometry = picture.find('.//' + A + 'prstGeom')
                    effects = any(tag in tags for tag in (A+'effectLst', A+'effectDag', A+'custGeom', A+'tile'))
                    transforms = list(picture.iter(A + 'xfrm'))
                    rotated = any(int(t.get('rot', '0')) != 0 or t.get('flipH') in ('1','true') or t.get('flipV') in ('1','true') for t in transforms)
                    edited = any(child.tag != A+'extLst' for child in blip)
                    if effects or rotated or edited or (geometry is not None and geometry.get('prst') != 'rect'):
                        notes.append(f"Skipped transformed/effected picture: {target}")
                        continue
                    image = decode(archive.read(target))
                    crop = fill.find(A + "srcRect")
                    if crop is not None:
                        l,t,r,b = [int(crop.get(k, '0')) / 100000 for k in ('l','t','r','b')]
                        if min(l,t,r,b) < 0 or l+r >= 1 or t+b >= 1:
                            notes.append(f"Skipped unsupported crop: {target}")
                            continue
                        width,height = image.size
                        image = image.crop((round(width*l),round(height*t),width-round(width*r),height-round(height*b)))
                        if image.width == 0 or image.height == 0:
                            notes.append(f'Skipped crop smaller than one pixel: {target}')
                            continue
                    result.append(candidate(f"{part}:{target}:{len(result)}", image))
    else:
        raise ValueError("Source must be DOCX/PPTX/XLSX/HWPX/ODT/ODP/ODS, a raster image, or image directory. Save legacy HWP as HWPX first.")
    unique = {c.digest: c for c in result}
    if not unique:
        if path.suffix.lower() in {'.docx','.pptx','.xlsx','.hwpx','.odt','.odp','.ods'}:
            notes.append('No supported raster originals found; PDF images are unchanged')
        else:
            raise ValueError("No supported raster originals found")
    return list(unique.values()), notes
