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
NICKS = 0x02054260   # 23 names of 16 bytes: how friends call each character (gametext.nicknames)
MEMO = NICKS + 23 * 16  # 256 bytes: a friend memo with its names put in
STRINGS = MEMO + 256  # .. TABLE_END: room for ARM9 strings that grow (gametext.code_insert)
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
lastg: .word 0        @ its glyph
curg: .word 0         @ glyph looked up last

@ r1, r2 = lead and trail byte -> r0 glyph (-1: none), r1 width
index:
  orr r0, r2, r1, lsl #8
  ldr r3, =0x817C       @ full-width letters, digits and hyphen: names typed by the player
  cmp r0, r3
  ldreq r0, ={latin.CELLS.index("-")}
  beq glyph
  cmp r1, #0x82
  bne cell
  sub r3, r2, #0x4F
  cmp r3, #0x4B
  bhi cell
  cmp r2, #0x81
  subhs r3, r3, #1
  ldr r0, ={latin.CELLS.index("0")}
  add r0, r0, r3
  b glyph
capitals:               @ a page of the name entry opens on its A-Z tab: forget small letters, as a change of tab does. r0 = tab
  ldr r1, =0x02087580
  ldr r1, [r1, #0xc]
  mov r2, #0
  strb r2, [r1, #0xd6]
  b 0x020812F0
raw:                    @ the name entry steps 12 px a letter: replaces its lookup, keeps full-width letters
  push {{r4, lr}}
  ldr r4, =cur
  str r0, [r4]
  ldrb r1, [r0]
  ldrb r2, [r0, #1]
  bl cell
  str r1, [r4, #4]
  pop {{r4, pc}}
cell:
  subs r3, r1, #{latin.FIRST_LEAD}
  blo kanji
  sub r2, r2, #0x40
  cmp r2, #0x40
  subhs r2, r2, #1
  mov r0, #188
  mla r0, r3, r0, r2
glyph:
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
  str r0, [r4, #36]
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
  bhi step              @ not if it is another one or on another line: some renderers copy each character to the same address
  ldr r6, [r4, #36]
  ldr ip, [r4, #32]
  cmp r6, ip
  bne fresh
  ldr ip, [r4, #16]
  sub ip, r1, ip
  add ip, ip, #1
  cmp ip, #2
  bls apply
  b fresh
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
  ldr r6, [r4, #36]
  str r6, [r4, #32]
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
  sub r0, r7, #2
  b plate_add
plate_r4:
  sub r0, r4, #2
plate_add:
  push {{lr}}
  bl width
  add r0, r0, sl
  pop {{pc}}
plate_size:             @ r1 = size of the name plate, 1 to 11 cells of 13 px, for sl px; sb (the pen) += half of what is left
  add r3, sl, #12
  ldr r1, =5042
  mul r2, r3, r1
  lsr r1, r2, #16
  cmp r1, #11
  movhi r1, #11
  mov r2, #13
  mul r3, r1, r2
  subs r3, r3, sl
  addpl sb, sb, r3, asr #1
  bx lr
choice:                 @ r0 = r8 + width of the character before r4
  push {{lr}}
  sub r0, r4, #2
  bl width
  add r0, r0, r8
  pop {{pc}}

@ narration: r0 = context. Its +0x84 = what centres the line at +0x14 round x = 134, as the game's table does
narration:
  push {{r4, lr}}
  mov r4, r0
  ldr r0, [r4, #0x14]
  bl measure
  rsb r0, r0, #212
  asr r0, r0, #1
  str r0, [r4, #0x84]
  pop {{r4, pc}}

@ width of the story text at r0 up to its line's end: codes take no room, a !name! that of its value
measure:
  push {{r4, r5, lr}}
  mov r4, r0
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
  mov r0, r5
  pop {{r4, r5, pc}}
row_pen:                @ row of a choice: sl += width of the character just drawn
  push {{r0, lr}}
  ldr r0, =curw
  ldr r0, [r0]
  add sl, sl, r0
  pop {{r0, pc}}

@ copies the text at r0 up to @, *, NUL or 31 characters into linebuf; r0 = what follows
split:
  ldr r1, =linebuf
  mov r2, #0
half:
  ldrb r3, [r0]
  cmp r3, #0
  beq full
  cmp r3, #0x40
  cmpne r3, #0x2A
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

memo_r0:
  ldr r0, ={MEMO}
  bx lr
memo_r4:
  ldr r4, ={MEMO}
  bx lr

@ the game cut a name after one or two characters and put a suffix behind it. r0 = where to, r1 = number of the name
nick3:
  mov r1, #3
nick:
  push {{r0, r1, r2, lr}}
  ldr r2, ={0x0206CC65}  @ a friend the player renamed is called by the new name
  rsb r3, r1, r1, lsl #4
  add r0, r2, r3
  str r0, [sp, #8]
  ldr r2, ={0x0204BD48}
  add r1, r2, r1, lsl #4
  bl #{0x02041458}
  cmp r0, #0
  pop {{r0, r1, r2, lr}}
  ldr r3, ={NICKS}
  addeq r1, r3, r1, lsl #4
  movne r1, r2
  b #{0x02041598}
linebuf:
""" + "  .word 0\n" * 16 + "placebuf:\n" + "  .word 0\n" * 6 + "end:\n"  # placebuf: as long as the stack copy it is filled from

ROWS, ROW = 0x128, 42  # the six names a menu list shows: offset in its struct (they were at 0x18, 18 bytes each), bytes each
SHOWN = ROWS + 6 * ROW  # in the same struct: 256 bytes, a copy of the description or memo shown (was at 0x84, 164 bytes)
STRLEN = "bl #0x20414b4"
ASK = 61, 39 # px of ", is it, dearie?" and of 'Oh? "' + '"?', the shop's questions around a name (tests/test_engine.py)
# {module: {address: (instruction there, the one that replaces it)}}. "b"/"bl" with a name goes to that hook.
SITES = {
    "arm9": {
        0x020247F8: ("push {r3, r4, r5, r6, r7, lr}", "b lookup"),
        0x02024A94: ("push {r0, r1, r2, r3}", "b blit"),
        # choices and banners, 0x020263DC: centred round x = 113
        0x0202645C: ("add r0, r8, #1", "bl choice"),
        0x02026488: ("sub r7, r7, #7", "nop"),
        0x020264B0: ("cmp r7, #0xf4", "cmp r7, #0x1a0"),  # 18 characters at most: 32
        0x02026554: ("mov r1, #0xd", "mov r1, #1"),
        # place name
        **{a: (STRLEN, "bl pixels") for a in (0x0202BA9C, 0x0202BB18)},  # centred to the px, not in steps of 6
        **{a: ("rsb r0, r0, #0x14", "rsb r0, r0, #0x78") for a in (0x0202BAA0, 0x0202BB1C)},
        **{a: ("mov r2, #6", "mov r2, #1") for a in (0x0202BACC, 0x0202BB5C)},
        # its buffer: 21 bytes and then a field whose loss hangs the game; a 7-letter name and "'s Room" are 22 and a NUL
        **{a: ("word 0x02070C22", "word placebuf") for a in (0x0201B05C, 0x0201DB80, 0x0202BB84)},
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
        0x02086168: ("mov r0, #0xd", "add r0, sl, sb"),  # a plate at the right: the mirror image
        0x0208616C: ("smulbb r0, sl, r0", "nop"),
        0x02086170: ("rsb sb, r0, #0xf4", "rsb sb, r0, #0x100"),
        **{a: ("add sb, sb, #0xd", "bl plate_pen") for a in (0x020862C0, 0x020863C4, 0x020863F4)},
        0x02086418: ("push {r4, r5, r6, r7, r8, sb, sl, lr}", "b narration"),
        # a friend's name on the plate under the picture
        0x02097030: ("bl #0x2043904", "bl pixels"),
        0x02097034: ("mov r1, #6", "mov r1, #1"),
        # rows of a choice, 0x02087F90: sb = width in px, sl = pen from 40, centred in the row at x = 131
        0x020880F4: ("add r0, sb, sb, lsr #31", "ldr r0, [sp, #0x3c]"),
        0x020880F8: ("asr r0, r0, #1", "bl measure"),
        **{a: ("mov r1, #6", "asr r1, sb, #1") for a in (0x020881F8, 0x0208827C)},
        **{a: ("smulbb r1, sb, r1", "nop") for a in (0x020881FC, 0x02088280)},
        **{a: ("add r1, r1, #0x54", "add r1, r1, #0x5b") for a in (0x02088204, 0x02088288)},
        **{a: ("add sl, sl, #0xd", "bl row_pen") for a in (0x02088218, 0x02088298)},
        # nicknames
        **{a: ("mov r1, r5", "mov r1, r7") for a in (0x02085AB4, 0x02085AD4)},
        0x02085AB8: ("mov r2, #3", "bl nick"),
        0x02085AD8: ("mov r2, #5", "bl nick"),
        **{a: ("bl #0x2041544", "b #0x2085aec") for a in (0x02085ABC, 0x02085ADC)},
        **{a + k: ("add r4, r4, #1", "nop") for a in (0x02099FA0, 0x0209A09C, 0x0209A148, 0x0209A414) for k in (0, 4)},
        **{a: ("bl #0x20438d8", "bl nick3") for a in (0x02099FB0, 0x0209A0AC, 0x0209A158, 0x0209A424)},
        0x0209AA88: ("add r0, r5, #2", "mov r0, r5"),
        0x0209AA8C: ("ldr r1, [pc, #8]", "mov r1, r4"),
        0x0209AA90: ("bl #0x2041598", "bl nick"),
        # menus that centre a text or put the next one behind it
        0x020AAD70: (STRLEN, "bl bytes6"),
        # what the shopkeeper says, centred to the px. {strlen: its "times 6"}
        **{k: v for a, six in {0x020A4DA4: 0x020A4DC0, 0x020A4E1C: 0x020A4E34, 0x020A4EC4: 0x020A4EE8, 0x020A4F80: 0x020A4FA4,
                               0x020A503C: 0x020A5060, 0x020A50F4: 0x020A5114}.items()
           for k, v in ((a, (STRLEN, "bl pixels")), (a + 4, ("rsb r0, r0, #0x20", "rsb r0, r0, #0xc0")),
                        (six, ("mov r0, #6", "mov r0, #1")))},
        0x020A5168: ("rsb r0, r0, #0x20", "mov r0, #0"),  # its second line is placed from the first one's x: starts there
        # the shop's two questions with a name in them: centred and put together to the px. ASK = px of the rest of each.
        **{a: (STRLEN, "bl pixels") for a in (0x020A4B64, 0x020A4BEC, 0x020A4C6C, 0x020A4CD4, 0x020A4D4C)},
        0x020A4B68: ("add r0, r0, #0xe", f"add r0, r0, #{ASK[0]}"),
        0x020A4C70: ("add r0, r0, #0xa", f"add r0, r0, #{ASK[1]}"),
        **{a: ("rsb r0, r0, #0x20", "rsb r0, r0, #0xc0") for a in (0x020A4B6C, 0x020A4C74)},
        **{a: ("mov r0, #6", "mov r0, #1") for a in (0x020A4B80, 0x020A4BF8, 0x020A4C88, 0x020A4CE0, 0x020A4D58)},
        # menu lists: six name slots of 17 letters and a NUL ran into each other. New ones behind the struct.
        0x0208EA48: ("word 0x126", f"word {SHOWN + 256}"),
        **{a: ("add r0, r0, #0x84", f"add r0, r0, #{SHOWN}") for a in (0x02096988, 0x02096B1C, 0x02097168)},
        **{a: ("add r1, r1, #0x84", f"add r1, r1, #{SHOWN}") for a in (0x02096864, 0x02096A60, 0x02096FF8)},
        # the memo was put together in 164 bytes of stack
        **{a: ("add r0, sp, #0xb8", "bl memo_r0") for a in (0x020971E8, 0x02097224, 0x0209723C)},
        0x02097244: ("add r4, sp, #0xb8", "bl memo_r4"),
        **{a: ("add r3, r0, #0x18", f"add r3, r0, #{ROWS}") for a in (0x0209440C, 0x0209445C, 0x020944AC, 0x020944FC)},
        **{a: ("add r2, r0, #0x18", f"add r2, r0, #{ROWS}") for a in (0x0209454C, 0x020945CC, 0x02094620, 0x02094674)},
        **{a + 8: ("mov r0, #0x12", f"mov r0, #{ROW}") for a in (
            0x0209440C, 0x0209445C, 0x020944AC, 0x020944FC, 0x0209454C, 0x020945CC, 0x02094620, 0x02094674)},
        0x020965DC: ("add r1, r0, #0x18", f"add r1, r0, #{ROWS}"),
        0x020965E0: ("mov r0, #0x12", f"mov r0, #{ROW}"),
        **{a: ("add ip, r3, #0x18", f"add ip, r3, #{ROWS}") for a in (0x0209475C, 0x020976C8)},
        **{a + 4: ("mov r3, #0x12", f"mov r3, #{ROW}") for a in (0x0209475C, 0x020976C8)},
        0x020964C4: ("bgt #0x2096578", "nop"),  # no more than 11 characters from x = 126
        **{a: ("cmp r0, #0x100", "cmp r0, #0x200") for a in (0x020A8370, 0x020AAE0C)},  # shop rows, song titles: ended at 12 px a character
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
    2: {
        # file menu, help: a copy loop over 7 characters a line, 16 bytes of stack; r4 = which of the texts at sp + 0x14
        0x02078804: ("mov r5, #0", "add r5, sp, #0x14"),
        0x02078808: ("b #0x207880c", "ldr r0, [r5, r4, lsl #2]"),
        0x0207880C: ("b #0x20788d4", "bl split"),
        0x02078810: ("lsl r1, r4, #2", "str r0, [r5, r4, lsl #2]"),
        0x02078814: ("add r0, sp, #0x14", "b #0x207891c"),
        0x02078940: ("add r3, sp, #4", "bl line_r3"),
        0x020783E0: ("cmp r5, #0xb", "cmp r5, #30"),  # reward card: characters a line
        0x0207825C: ("bl #0x2043904", "bl pixels"),  # its name, centred to the px
        0x02078264: ("rsb r1, r0, #0xb", "rsb r1, r0, #0x42"),
        0x02078268: ("mov r0, #6", "mov r0, #1"),
        # name and nickname: full-width letters in the grid, start on the tab with A-Z (2), not hiragana (0)
        0x02077504: ("bl #0x20247f8", "bl raw"),
        0x0207D98C: ("mov r0, #0", "mov r0, #2"),
        0x0207D990: ("bl #0x20812f0", "bl capitals"),
        0x0207D994: ("mov r0, #6", "mov r0, #8"),  # its button, and that button's picture
        0x0207D9A0: ("ldrb r1, [r1, #0x4d]", "ldrb r1, [r1, #0x65]"),
    },
    6: {  # the same screen for the names and dreams of the friends
        0x020797CC: ("bl #0x20247f8", "bl raw"),
        0x02076A3C: ("mov r0, #4", "mov r0, #6"),
        0x02076A6C: ("mov r1, #0", "mov r1, #2"),
    },
    # minigames: a nickname; the description of a car or card, the same loop over 8 characters a line, 0x14 bytes of stack
    **{mod: {
        nick: ("bl #0x20414dc", "bl nick3"),
        nick + 12: ("bl #0x2041484", "nop"),
        a: ("add r0, sp, #8", "mov r0, r4"),
        a + 8: ("bl #0x20438d8", "mov r4, r0"),
        a + 0xC: ("mov r6, #0", f"b #{a + 0xA4}"),
        a + 0xA4: ("add r0, sp, #8", "bl line_r0"),
        a + 0xB8: ("add r0, sp, #8", "bl line_r0"),
        a + 4: (f"ldr r1, [pc, #{lit}]", "bl split"),
    } for mod, a, lit, nick in ((3, 0x0207F848, 0x110, 0x0208110C), (4, 0x0207CBBC, 0x110, 0x0207E430),
                                (5, 0x0207CA48, 0x110, 0x0207E394))},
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
        return labels[arg] if arg in labels else int(arg, 0)
    if arg in labels:
        text = f"{op} #{labels[arg]}"
    raw = Ks(KS_ARCH_ARM, KS_MODE_ARM).asm(text, at)[0]
    if not raw or len(raw) != 4:
        raise ValueError(f"not one instruction: {text}")
    return int.from_bytes(raw, "little")


def patch(files, code, original, nicks):
    """original = the ARM9 of the dump: longer strings may already sit on the table's end in code["arm9"].
    nicks = the 23 nicknames, bytes."""
    arm9 = bytearray(code["arm9"])
    table = struct.unpack_from(f"<{latin.GLYPHS}I", original, TABLE - ARM9)
    if list(table) != sorted(table) or table[-1] >= latin.FIRST_LEAD << 8:
        raise ValueError("no glyph code table")
    blob, names = assemble()
    new = struct.pack(f"<{latin.GLYPHS}H2x", *table) + latin.widths() + blob
    if TABLE + len(new) > NICKS:
        raise ValueError(f"hooks end at {TABLE + len(new):#x}")
    if max(map(len, nicks)) > 15:
        raise ValueError(f"nickname over 15 bytes: {max(nicks, key=len)!r}")
    new = new.ljust(NICKS - TABLE, b"\0") + b"".join(n.ljust(16, b"\0") for n in nicks)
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
