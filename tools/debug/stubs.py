"""Print the ARM stubs of tools/debug/warp.lua as Lua word lists (needs keystone-engine). Paste after a change here."""
import struct

from keystone import KS_ARCH_ARM, KS_MODE_ARM, Ks

ENTER = 0x02001000    # state-table entry: new-game init, save pokes, then the state itself
MAIL = 0x02001080     # replaces `bl 0x0202BB90` at 0x0207F838, the idle field loop: runs a posted script call
ENTER_ASM = """
push {r0, lr}
ldr r0, =0x02024EC4
blx r0
ldr r1, =0x02001200
loop:
ldr r2, [r1], #4
ldr r3, [r1], #4
cmp r2, #0
strbne r3, [r2]
bne loop
pop {r0, lr}
ldr r1, =0x02001120
ldr pc, [r1]
"""
MAIL_ASM = """
push {r0, r1, r2, r3, ip, lr}
ldr ip, =0x02001100
ldr r0, [ip]
cmp r0, #0
beq done
mov r1, #0
str r1, [ip]
ldr r3, =0x0206CA44
ldr r1, [ip, #16]
strh r1, [r3, #0x3a]
ldr r1, [ip, #20]
strh r1, [r3, #0x3c]
ldr r0, [ip, #4]
ldr r1, [ip, #8]
ldr r2, [ip, #12]
ldr r3, =0x0201AE58
blx r3
done:
pop {r0, r1, r2, r3, ip, lr}
ldr r1, =0x0202BB90
bx r1
"""

for name, at, asm in (("ENTER", ENTER, ENTER_ASM), ("MAIL", MAIL, MAIL_ASM)):
    b = bytes(Ks(KS_ARCH_ARM, KS_MODE_ARM).asm(asm, at)[0])
    w = struct.unpack(f"<{len(b) // 4}I", b)
    print(name, hex(at), "ends", hex(at + len(b)))
    print(", ".join(f"0x{x:08X}" for x in w))
bl = 0xEB000000 | (((MAIL - 0x0207F838 - 8) >> 2) & 0xFFFFFF)
print(f"bl MAIL at 0207F838: 0x{bl:08X}")
