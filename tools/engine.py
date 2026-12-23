"""ARM patch: proportional Latin text in every renderer of the game (docs/re/font.md). Needs keystone-engine.

`patch(files, code, original)` changes unpacked contents in place: files["font12.char"] and the code modules in SITES.
All renderers share one glyph lookup and one blit, so two hooks there cover them; the rest are places that count characters
to centre a text or to step the pen.
"""
import struct

from keystone import KS_ARCH_ARM, KS_MODE_ARM, Ks

import latin

ARM9, OVERLAY = 0x02000000, 0x020755C0
# The game's code table wastes half of its 14 KB (u32 for 16-bit codes). It becomes u16; the rest holds what is new.
TABLE, TABLE_END = 0x020513AC, 0x020513AC + 4 * latin.GLYPHS
WIDTHS = TABLE + 2 * latin.GLYPHS + 2
HOOKS = WIDTHS + latin.CODES
STRINGS = 0x02054200  # .. TABLE_END: room for ARM9 strings that grow (gametext.code_insert)
LINE = 216  # px; a character that starts here or later is followed by a line break, like the 19th of the original

ASM = f"""
cur: .word 0          @ character looked up last, its width
curw: .word 0
last: .word 0         @ character drawn before it: address, x the game gave, y, width, canvas
basex: .word 0
lasty: .word 0
lastw: .word 0
canvas: .word 0
off: .word 0          @ px to add to the game's x: what the characters before it on the line saved

@ r1, r2 = lead and trail byte -> r0 glyph (-1: none), r1 width
index:
  subs r3, r1, #{latin.FIRST_LEAD}
  blo kanji
  sub r2, r2, #0x40
  cmp r2, #0x40
  subhs r2, r2, #1
  mov r0, #188
  mla r0, r3, r0, r2
  ldr r1, ={WIDTHS}
  ldrb r1, [r1, r0]
  ldr r2, ={latin.GLYPHS}
  add r0, r0, r2
  bx lr
kanji:
  push {{r4, r5}}
  orr r2, r2, r1, lsl #8
  mov r0, #0
  ldr r3, ={latin.GLYPHS - 1}
  ldr r5, ={TABLE}
find:
  cmp r0, r3
  bgt missing
  add r1, r0, r3
  lsr r1, r1, #1
  lsl r4, r1, #1
  ldrh r4, [r5, r4]
  cmp r4, r2
  addlo r0, r1, #1
  subhi r3, r1, #1
  bne find
  mov r0, r1
  b found
missing:
  mvn r0, #0
found:
  mov r1, #12
  pop {{r4, r5}}
  bx lr

@ replaces the lookup: r0 = address of a character -> glyph
lookup:
  push {{r4, lr}}
  ldr r4, =cur
  str r0, [r4]
  ldrb r1, [r0]
  ldrb r2, [r0, #1]
  bl index
  str r1, [r4, #4]
  pop {{r4, pc}}

@ in front of the blit: r0 = x, r1 = y, [sp] = canvas. The game steps x by a full cell (12 px, choices 13) for each
@ character; when this one follows the last one, move it left by what that one did not use.
blit:
  push {{r4, r5, r6, r7, lr}}
  ldr r4, =cur
  ldr r5, [r4]
  ldr r6, [r4, #8]
  ldr r7, [r4, #24]
  ldr ip, [sp, #20]
  cmp ip, r7
  bne fresh
  ldr r7, [r4, #12]
  sub r7, r0, r7        @ r7 = step
  cmp r5, r6
  bne other
  add ip, r7, #1        @ the same character again: its shadow is drawn at x + 1, y + 1
  cmp ip, #2
  bls apply
  b step
other:
  sub ip, r5, r6
  cmp ip, #2
  blo fresh
  cmp ip, #18
  bhi fresh
  add r6, r6, #2        @ only control codes may lie between the two
between:
  cmp r6, r5
  bhs step
  ldrb ip, [r6], #1
  sub ip, ip, #0x21
  cmp ip, #0x5D
  bls between
  b fresh
step:
  ldr ip, [r4, #16]
  cmp ip, r1
  bne fresh
  cmp r7, #12
  cmpne r7, #13
  bne fresh
  ldr r6, [r4, #28]
  ldr ip, [r4, #20]
  add r6, r6, ip
  sub r6, r6, r7
  b store
fresh:
  mov r6, #0
store:
  str r6, [r4, #28]
  str r5, [r4, #8]
  str r0, [r4, #12]
  str r1, [r4, #16]
  ldr ip, [r4, #4]
  str ip, [r4, #20]
  ldr ip, [sp, #20]
  str ip, [r4, #24]
apply:
  ldr r6, [r4, #28]
  add r0, r0, r6
  pop {{r4, r5, r6, r7, lr}}
  push {{r0, r1, r2, r3}}
  b #{0x02024A98}

@ width of the character at r0; keeps every register but r0
width:
  push {{r1, r2, r3, lr}}
  ldrb r1, [r0]
  ldrb r2, [r0, #1]
  bl index
  mov r0, r1
  pop {{r1, r2, r3, pc}}

@ width of the text at r0 up to its end
pixels:
  push {{r4, r5, lr}}
  mov r4, r0
  mov r5, #0
pixel:
  ldrb r0, [r4]
  cmp r0, #0
  beq measured
  cmp r0, #0x81
  addlo r4, r4, #1
  blo pixel
  mov r0, r4
  bl width
  add r5, r5, r0
  add r4, r4, #2
  b pixel
measured:
  mov r0, r5
  pop {{r4, r5, pc}}

@ in place of strlen where the game centres a text or puts something behind it with 6 px a byte: width / 6, rounded up
bytes6:
  push {{lr}}
  bl pixels
  add r0, r0, #5
  ldr r1, =10923
  mul r2, r0, r1
  lsr r0, r2, #16
  pop {{pc}}

pen:                    @ dialogue: r0 += width of the character just drawn (context +0x18 counts px, not characters)
  push {{r1, lr}}
  ldr r1, =curw
  ldr r1, [r1]
  add r0, r0, r1
  pop {{r1, pc}}
plate_pen:              @ speaker name
  push {{r0, lr}}
  ldr r0, =curw
  ldr r0, [r0]
  add sb, sb, r0
  pop {{r0, pc}}
plate_r7:               @ r0 = sl + width of the character before r7 (inserted name) or r4 (text)
  push {{lr}}
  sub r0, r7, #2
  bl width
  add r0, r0, sl
  pop {{pc}}
plate_r4:
  push {{lr}}
  sub r0, r4, #2
  bl width
  add r0, r0, sl
  pop {{pc}}
plate_size:             @ r1 = size of the name plate, 1 to 11 cells of 13 px, for sl px
  push {{r0, r2, lr}}
  add r0, sl, #12
  ldr r1, =5042
  mul r2, r0, r1
  lsr r1, r2, #16
  cmp r1, #11
  movhi r1, #11
  pop {{r0, r2, pc}}
choice:                 @ r0 = r8 + width of the character before r4
  push {{lr}}
  sub r0, r4, #2
  bl width
  add r0, r0, r8
  pop {{pc}}

@ narration: r0 = context. Its +0x84 = what centres the line at +0x14 round x = 134, as the game's table does
narration:
  push {{r4, r5, r6, lr}}
  mov r6, r0
  ldr r4, [r6, #0x14]
  mov r5, #0
char:
  ldrb r0, [r4]
  cmp r0, #0
  cmpne r0, #0x0A
  beq line
  cmp r0, #0x21
  beq mark
  cmp r0, #0x81
  addlo r4, r4, #1
  blo char
  mov r0, r4
  bl width
  add r5, r5, r0
  add r4, r4, #2
  b char
mark:
  ldrb r0, [r4, #1]!
  cmp r0, #0x81
  bhs name
letters:                @ !co15: two letters, then digits
  add r4, r4, #2
digits:
  ldrb r0, [r4]
  sub r0, r0, #0x30
  cmp r0, #9
  addls r4, r4, #1
  bls digits
  b char
name:                   @ !name!
  mov r1, #0
key:
  ldrb r0, [r4, r1]
  cmp r0, #0
  beq char
  add r1, r1, #1
  cmp r0, #0x21
  bne key
  mov r0, r4
  add r4, r4, r1
  sub r1, r1, #1
  bl #{0x02085944}
  cmp r0, #22
  movhi r0, #48
  bhi known
  bl #{0x020882C8}
  ldr r0, ={0x020C8548}
  bl pixels
known:
  add r5, r5, r0
  b char
line:
  rsb r0, r5, #212
  asr r0, r0, #1
  str r0, [r6, #0x84]
  pop {{r4, r5, r6, pc}}

@ copies the text at r0 up to @, NUL or 31 characters into linebuf; r0 = what follows
split:
  ldr r1, =linebuf
  mov r2, #0
half:
  ldrb r3, [r0]
  cmp r3, #0
  beq full
  cmp r3, #0x40
  addeq r0, r0, #1
  beq full
  cmp r2, #62
  bhs full
  strb r3, [r1, r2]
  ldrb r3, [r0, #1]
  add r2, r2, #1
  strb r3, [r1, r2]
  add r2, r2, #1
  add r0, r0, #2
  b half
full:
  mov r3, #0
  strb r3, [r1, r2]
  bx lr
line_r0:
  ldr r0, =linebuf
  bx lr
line_r3:
  ldr r3, =linebuf
  bx lr
linebuf:
""" + "  .word 0\n" * 16 + "end:\n"

ROWS, ROW = 0x128, 42  # the six names a menu list shows: offset in its struct (they were at 0x18, 18 bytes each), bytes each
STRLEN = "bl #0x20414b4"
# {module: {address: (instruction there, the one that replaces it)}}. "b"/"bl" with a name goes to that hook.
SITES = {
    "arm9": {
        0x020247F8: ("push {r3, r4, r5, r6, r7, lr}", "b lookup"),
        0x02024A94: ("push {r0, r1, r2, r3}", "b blit"),
        # choices and banners, 0x020263DC: centred round x = 113
        0x0202645C: ("add r0, r8, #1", "bl choice"),
        0x02026488: ("sub r7, r7, #7", "nop"),
        0x02026554: ("mov r1, #0xd", "mov r1, #1"),
        # place name
        0x0202BA9C: (STRLEN, "bl bytes6"),
        0x0202BB18: (STRLEN, "bl bytes6"),
    },
    1: {
        0x02084268: ("mov r0, #0xc", "mov r0, #1"),  # x of a column: columns are px now
        **{a: ("add r0, r0, #1", "bl pen") for a in (0x02084538, 0x02084748, 0x02085CBC, 0x02085E58)},
        **{a: ("cmp r1, #0x12", f"cmp r1, #{LINE - 1}") for a in (0x02084540, 0x02084750, 0x02085CC4, 0x02085E60)},
        # speaker name plate, 0x02085E80
        0x0208600C: ("add r0, sl, #1", "bl plate_r7"),
        0x020860FC: ("add r0, sl, #1", "bl plate_r4"),
        0x0208611C: ("add r0, sl, #1", "bl plate_r4"),
        0x02086138: ("mov r1, sl", "bl plate_size"),
        0x02086168: ("mov r0, #0xd", "mov r0, #1"),
        **{a: ("add sb, sb, #0xd", "bl plate_pen") for a in (0x020862C0, 0x020863C4, 0x020863F4)},
        0x02086418: ("push {r4, r5, r6, r7, r8, sb, sl, lr}", "b narration"),
        # menus that centre a text or put the next one behind it
        **{a: (STRLEN, "bl bytes6") for a in (
            0x020A4B64, 0x020A4BEC, 0x020A4C6C, 0x020A4CD4, 0x020A4D4C, 0x020A4DA4, 0x020A4E1C, 0x020A4EC4, 0x020A4F80,
            0x020A503C, 0x020A50F4, 0x020A5164, 0x020AAD70)},
        # menu lists: six name slots of 17 letters and a NUL ran into each other. New ones behind the struct.
        0x0208EA48: ("word 0x126", f"word {ROWS + 6 * ROW}"),
        **{a: ("add r3, r0, #0x18", f"add r3, r0, #{ROWS}") for a in (0x0209440C, 0x0209445C, 0x020944AC, 0x020944FC)},
        **{a: ("add r2, r0, #0x18", f"add r2, r0, #{ROWS}") for a in (0x0209454C, 0x020945CC, 0x02094620, 0x02094674)},
        **{a + 8: ("mov r0, #0x12", f"mov r0, #{ROW}") for a in (
            0x0209440C, 0x0209445C, 0x020944AC, 0x020944FC, 0x0209454C, 0x020945CC, 0x02094620, 0x02094674)},
        0x020965DC: ("add r1, r0, #0x18", f"add r1, r0, #{ROWS}"),
        0x020965E0: ("mov r0, #0x12", f"mov r0, #{ROW}"),
        **{a: ("add ip, r3, #0x18", f"add ip, r3, #{ROWS}") for a in (0x0209475C, 0x020976C8)},
        **{a + 4: ("mov r3, #0x12", f"mov r3, #{ROW}") for a in (0x0209475C, 0x020976C8)},
        0x020964C4: ("bgt #0x2096578", "nop"),  # no more than 11 characters from x = 126
        # descriptions: characters a line (0x0209A964, by page). English breaks its lines itself, with @.
        **{a: ("mov r0, #7", "mov r0, #16") for a in (0x0209A9A0, 0x0209A9A8, 0x0209A9B0, 0x0209A9C0, 0x0209A9C8)},
        0x0209A9B8: ("mov r0, #8", "mov r0, #16"),
        # album and collection, one item: name and description went through 20 bytes of stack, 8 characters a line
        0x0208AEB8: ("add r0, sp, #0x10", "mov r0, r6"),
        0x0208AEBC: ("ldr r1, [pc, #0x138]", "bl split"),
        0x0208AEC0: ("bl #0x20438d8", "mov r6, r0"),
        0x0208AEC4: ("mov r8, #0", "b #0x208af5c"),
        **{a: ("add r0, sp, #0x10", "bl line_r0") for a in (0x0208AF5C, 0x0208A898, 0x0208AAD8)},
        **{a: ("add r3, sp, #0x10", "bl line_r3") for a in (0x0208AF9C, 0x0208AFCC, 0x0208A8B4, 0x0208AAF4)},
        0x0208DB98: ("add r0, sp, #0x14", "mov r0, r4"),
        0x0208DB9C: ("ldr r1, [pc, #0x14c]", "bl split"),
        0x0208DBA0: ("bl #0x20438d8", "mov r4, r0"),
        0x0208DBA4: ("mov r5, #0", "b #0x208dc3c"),
        0x0208DC3C: ("add r0, sp, #0x14", "bl line_r0"),
        **{a: ("add r3, sp, #0x14", "bl line_r3") for a in (0x0208DC7C, 0x0208DCAC)},
        **{a: ("add r0, sp, #0x27", "bl line_r0") for a in (0x0208DAB4, 0x0208DAFC)},
        **{a: ("add r3, sp, #0x27", "bl line_r3") for a in (0x0208DAD0, 0x0208DB18)},
    },
}


def assemble():
    """(machine code, {label: address})"""
    ks = Ks(KS_ARCH_ARM, KS_MODE_ARM)
    source = "\n".join(line.split("@")[0] for line in ASM.splitlines())
    blob = bytes(ks.asm(source, HOOKS)[0])
    names = [line[:-1] for line in source.split() if line.endswith(":")]
    # keystone gives no symbol table: assemble a word per label behind the code and read the addresses back
    more = bytes(ks.asm(source + "\n.ltorg\nsymbols:\n" + "".join(f".word {n}\n" for n in names), HOOKS)[0])
    labels = dict(zip(names, struct.unpack(f"<{len(names)}I", more[-4 * len(names):])))
    # keystone drops a line it can't read (`ldr r1, =#5`) without a word: count them
    lines = sum(bool(s.strip()) and ":" not in s for s in source.splitlines()) + labels["index"] // 4 - HOOKS // 4
    if labels["end"] - HOOKS != 4 * lines:
        raise ValueError(f"{lines} source lines, {(labels['end'] - HOOKS) // 4} words")
    return blob, labels


def word(text, at, labels):
    """An instruction, or "word N", as a 32-bit number."""
    op, _, arg = text.partition(" ")
    if op == "word":
        return int(arg, 0)
    if arg in labels:
        text = f"{op} #{labels[arg]}"
    raw = Ks(KS_ARCH_ARM, KS_MODE_ARM).asm(text, at)[0]
    if not raw or len(raw) != 4:
        raise ValueError(f"not one instruction: {text}")
    return int.from_bytes(raw, "little")


def patch(files, code, original):
    """original = the ARM9 of the dump: longer strings may already sit on the table's end in code["arm9"]."""
    arm9 = bytearray(code["arm9"])
    table = struct.unpack_from(f"<{latin.GLYPHS}I", original, TABLE - ARM9)
    if list(table) != sorted(table) or table[-1] >= latin.FIRST_LEAD << 8:
        raise ValueError("no glyph code table")
    blob, names = assemble()
    new = struct.pack(f"<{latin.GLYPHS}H2x", *table) + latin.widths() + blob
    if TABLE + len(new) > STRINGS:
        raise ValueError(f"hooks end at {TABLE + len(new):#x}")
    arm9[TABLE - ARM9:STRINGS - ARM9] = new.ljust(STRINGS - TABLE, b"\0")
    code["arm9"] = bytes(arm9)
    for mod, sites in SITES.items():
        b, base = bytearray(code[mod]), ARM9 if mod == "arm9" else OVERLAY
        for at, (old, to) in sites.items():
            if struct.unpack_from("<I", b, at - base)[0] != word(old, at, names):
                raise ValueError(f"unexpected code at {at:08x}, want {old}")
            struct.pack_into("<I", b, at - base, word(to, at, names))
        code[mod] = bytes(b)
    files["font12.char"] = files["font12.char"] + latin.glyphs()
