-- Log where every text lands: one line per different run of characters a renderer draws on one row (docs/re/font.md).
-- DeSmuME QA fork, English builds only (reads the state of tools/engine.py's blit hook).
--   emu.py build/marker.nds --out DIR --script tools/lua/boxlog.lua      tools/debug/boxlog.py reads the log
-- "B f<frame> <renderer> <x> <y> <x after the last character> <first characters, hex>"
local rd = memory.readbyteunsigned or memory.readbyte
local rd32 = memory.readdwordunsigned or memory.readdword
local reg = memory.getregister
local CUR, CURW = 0x02053CBC, 0x02053CC0 -- engine.py: HOOKS
local run, seen, last = nil, {}, 0

local function flush()
  if run then
    local s = string.format("%08X %d %d %d %s", run.lr, run.x, run.y, run.right, table.concat(run.text))
    if not seen[s] then
      seen[s] = true
      L.log(string.format("B f%d %s", run.frame, s))
    end
    run = nil
  end
end

-- the instruction after the hook: x is final here
L.on_exec(0x02024A98, function()
  local x, y, lr, p = reg("arm9.r0"), reg("arm9.r1"), reg("arm9.r14"), rd32(CUR)
  if x >= 0x80000000 then x = x - 0x100000000 end
  if y >= 0x80000000 then y = y - 0x100000000 end
  if p < 0x01FF0000 or p > 0x027FFFFF and p < 0x027C0000 then return end
  local w, c = rd32(CURW), string.format("%02X%02X", rd(p), rd(p + 1))
  local f = L.frame or 0
  if run and lr == run.lr and x == run.lx - 1 and y == run.ly - 1 and c == run.c then -- the text over its shadow
    return
  end
  if not (run and lr == run.lr and y == run.ly and x >= run.right - 1 and x <= run.right + 2 and f <= last + 12) then
    flush()
    run = { lr = lr, x = x, y = y, frame = f, text = {} }
  end
  run.lx, run.ly, run.right, run.c = x, y, x + w, c
  run.text[#run.text + 1] = c
  last = f
end)
L.on_frame(function() if run and (L.frame or 0) > last + 12 then flush() end end)
