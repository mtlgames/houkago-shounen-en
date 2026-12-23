# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [text.md](text.md) | encoding, text locations and counts, `.ws` pointers, control codes, names | verified |
| [scripts.md](scripts.md) | `.ws` script code and system calls, story state in RAM, save file | verified |
| [debug.md](debug.md) | warp, scene list, string viewer, save editor | verified |
| [font.md](font.md) | glyph table, lookup, renderers | verified |
| [engine.md](engine.md) | English letters, ARM hooks, name entry, buffers that limit text | verified |
| [containers.md](containers.md) | header, overlays, LZ10, WDFF archives, free space, debug leftovers, prior work | verified; RAM free space a guess |
| [graphics.md](graphics.md), [graphics.tsv](graphics.tsv) | every tile-drawn or textured Japanese element | sources verified; a proof shot per scene in `work/states/` (debug.md) |
