# Architecture and limitations

PixelKeeper operates after native document layout. It never reconstructs paragraphs, fonts, or tables. On Windows the Word backend uses `ExportAsFixedFormat2` print and image-quality options. macOS Word uses docx2pdf, and the optional LibreOffice backend uses its PDF export. Every backend then runs the same restoration pipeline as `restore`.

1. Read embedded raster images through OOXML part relationships (including slide and spreadsheet drawing parts), or a user-supplied image directory. External relationships are never fetched.
2. Apply rectangular source crops using OOXML percentages and integer pixel boundaries. Deduplicate identical pixel candidates.
3. Enumerate PDF image objects, including nested form resources. Compare aspect ratios and RGB thumbnails on white and black backgrounds. The black comparison prevents losing transparency accidentally.
4. Require normalized RMS error at most 0.045, aspect-ratio difference at most 2.5%, and a margin of at least 0.012 over the next candidate. Thresholds are heuristics, not proof of image identity. Similar figures may be skipped; smooth near-identical artwork can still be falsely matched.
5. Replace only images whose matched originals are larger in both dimensions. Preserve indirect references and drawing commands. Encode RGB samples with Flate compression, with a grayscale soft mask for transparency.
6. Reopen the temporary output and compare extracted text and page count before atomically replacing the destination. This structural check does not replace visual review.

`restored` in an inspection report means the number eligible for restoration; each row says `would_restore`. It refers to unique image objects. Shared PDF objects are replaced globally at all their existing placements.

## Supported boundaries

- Raster pixel dimensions are preserved after an existing crop; crop boundaries may round by one pixel.
- Color samples are converted to RGB/RGBA. Embedded ICC profiles, CMYK print workflows, HDR/16-bit precision, and exact compressed file bytes are not preserved. This is a screen/research-document tool, not a color-managed prepress system.
- OOXML effects, color adjustments, rotated/flipped pictures, nonrectangular geometry, and tiled fills are skipped. Vector SVG/EMF/WMF artwork is left to the document exporter.
- OOXML images rendered as vector paths, tiled PDF fragments, or flattened page composites cannot be restored automatically.
- A flat image directory has no crop metadata. Supply already-cropped originals when needed.
- Shared image references are processed once. Separate ambiguous originals are never resolved by filename or document ordering alone.
- Encrypted PDFs and PDFs containing interactive fields are rejected. Do not process signed documents: rewriting a PDF invalidates signatures and archival conformance is not certified.
- OOXML packages over 512 MiB uncompressed are rejected. Pillow's decompression-bomb protections remain enabled. These checks are not a sandbox: use trusted local documents.

The implementation isolates pypdf's private object-table mutation in `core.py`. The pypdf major version is bounded and regression tests cover shared image references and transparency; review this adapter before upgrading the dependency major version.
