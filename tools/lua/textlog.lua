-- Log every text the game draws or fetches (docs/re/text.md). DeSmuME QA fork.
--   emu.py ROM --out DIR --route R --script tools/lua/textlog.lua
-- Lines: "G f<frame> <caller> <hex>"  one run of glyphs drawn by one renderer (caller = return address of the lookup)
--        "M f<frame> <id> <addr>"     message fetched by .mes line id (ovl1 0x0207ECE8)
local rd = memory.readbyteunsigned or memory.readbyte
local rd32 = memory.readdwordunsigned or memory.readdword
local caller, run, from, last = 0, {}, 0, -10
local seen = {}
local function flush()
  if #run > 0 then
    local key = string.format("%08X %s", caller, table.concat(run))
    if not seen[key] then
      seen[key] = true
      L.log(string.format("G f%d %s", from, key))
    end
    run = {}
  end
end
L.on_exec(0x020247F8, function()
  local p, lr, f = memory.getregister("arm9.r0"), memory.getregister("arm9.r14"), L.frame or 0
  if p < 0x02000000 or p > 0x023FFFFF then return end
  if lr ~= caller or f > last + 12 then flush(); caller, from = lr, f end
  last = f
  run[#run + 1] = string.format("%02X%02X", rd(p), rd(p + 1))
end)
L.on_exec(0x0207ECE8, function()
  if rd32(0x0207ECE8) ~= 0xE92D000F then return end  -- another overlay is loaded here
  L.log(string.format("M f%d %d", L.frame or 0, memory.getregister("arm9.r0")))
end)
L.on_frame(function() if (L.frame or 0) > last + 12 then flush() end end)
