# Graphics text

`graphics.tsv` is the survey, one row per element: `id`, `tier` (`ui`, `scene` = lettering inside a picture or 3D
texture, `dead` = never shown), `where`, `sources` (`archive:map|cell<member>` or `archive:<texture name>`), `jp`.
`test_graphics_survey_sources` proves that every source exists.

How it was made: `tools/gfx.py dump` rendered every map, texture and cell set of all 974 archives (2,561 distinct
images) and the sheets (`tools/gfxsheet.py`) were read by eye. Screens past the opening were not visited, so `where` is
a **guess** for those, from the archive's name. `jp` was read by eye; small lettering may hold misreadings.

Not covered: images built by code at run time, and `dlp_icon` (download-play icon). Phase 8's tour must catch those.
A Japanese row found later gets added to the TSV.
