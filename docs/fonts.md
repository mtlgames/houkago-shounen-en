# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/helvR10.bdf | X.Org font-adobe-75dpi, Adobe Helvetica Medium 10 pt | Adobe/DEC permissive (text in the file's header): use, copy, modify and sell, if the notice goes along | yes, with the notice in the release's readme | all text in boxes and menus (`tools/latin.py`) | none; printable ASCII only is read |
