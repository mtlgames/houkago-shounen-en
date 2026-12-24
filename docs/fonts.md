# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/helvR10.bdf | X.Org font-adobe-75dpi, Adobe Helvetica Medium 10 pt | Adobe/DEC permissive (text in the file's header): use, copy, modify and sell, if the notice goes along | yes, with the notice in the release's readme | all text in boxes and menus (`tools/latin.py`) | none; printable ASCII only is read |
| fonts/helvB10.bdf, helvR08.bdf, helvB08.bdf | X.Org font-adobe-75dpi, Adobe Helvetica Bold 10 pt, Medium 8 pt, Bold 8 pt | as helvR10 | yes, with the notice | buttons, bars and labels drawn as graphics (`tools/draw.py`) | none |
| fonts/FiraSansCondensed-Medium.ttf | Google Fonts, Fira Sans Condensed | SIL OFL 1.1 (`FiraSansCondensed-OFL.txt`) | yes | credits, farewells, print and signs | none |
| fonts/Knewave-Regular.ttf | Google Fonts, Knewave | SIL OFL 1.1 (`Knewave-OFL.txt`) | yes | brush and pack lettering | none |
| fonts/PatrickHand-Regular.ttf | Google Fonts, Patrick Hand | SIL OFL 1.1 (`PatrickHand-OFL.txt`) | yes | handwriting, maps | none |
