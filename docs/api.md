# Python API and reports

```python
from pixelkeeper.core import restore
from pixelkeeper.convert import convert

report = restore("export.pdf", "document.docx")  # Inspect without writing
report = restore("export.pdf", "document.docx", "preserved.pdf")
report = convert("document.docx", "converted.pdf", engine="auto")
```

Output paths require a `.pdf` extension and must differ from inputs, including hard-link aliases. Existing files require `overwrite=True`. Reports are returned as dictionaries. `inspect` leaves documents unchanged; the CLI can optionally write a separate JSON report using `--report`.

`restored` counts unique eligible/replaced image objects, not pages or occurrences. Per-image statuses are `would_restore`, `restored`, `already_sufficient`, `unmatched`, `ambiguous`, or `unsupported_mask_or_decode`. Notes explain skipped source formats. A count of zero is valid and does not certify image quality.

Without overwrite permission, publication uses an atomic hard link to prevent concurrent file creation from being overwritten. The destination filesystem must support hard links (for example, NTFS, APFS, or ext4). For a filesystem without that support, write to a supported local filesystem first and copy the verified output manually.

Native renderers can display dialogs or differ in pagination and fonts. Review the rendered result; text/page checks alone do not establish visual correctness.
