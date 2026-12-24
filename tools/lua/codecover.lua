-- Which code strings (menus, items, minigames) does the game read? Logs "TEXT <number>" once per string, for textcover.py.
--   emu.py build/houkago_en.nds --out DIR .. --script tools/lua/codecover.lua       (after tools/tour.py strings)
-- build/strings_code.lua, written from the build: MODULES[name] = {sign = {address, word, ..}, at = {[address] = number}, spans = {lo, hi, ..}}.
-- The overlays share one address range, so a read counts for the module whose signature is in RAM.
dofile(ROOT .. "build/strings_code.lua")
local rd32 = memory.readdwordunsigned or memory.readdword
local here, seen = {}, {}

local function loaded(m)
  for i = 1, #m.sign, 2 do if rd32(m.sign[i]) % 4294967296 ~= m.sign[i + 1] then return false end end
  return true
end

L.on_frame(function(n)
  if n % 5 == 1 then for name, m in pairs(MODULES) do here[name] = loaded(m) end end
end)
local function shown(a)
  for name, m in pairs(MODULES) do
    local id = here[name] and m.at[a]
    if id and not seen[id] then
      seen[id] = true
      L.log("TEXT " .. id)
    elseif id and L.text then
      L.text(tonumber(id, 16)) -- humanqa.py names a string on every read
    end
  end
end
local spans = {}
for _, m in pairs(MODULES) do
  for i = 1, #m.spans, 2 do spans[#spans + 1] = { m.spans[i], m.spans[i + 1] } end
end
table.sort(spans, function(a, b) return a[1] < b[1] end)
-- DeSmuME keeps one function an address, the last one registered: overlays that overlap must share a hook
local lo, hi
for _, s in ipairs(spans) do
  if hi and s[1] <= hi then hi = math.max(hi, s[2])
  else
    if hi then L.on_read(lo, hi, shown) end
    lo, hi = s[1], s[2]
  end
end
if hi then L.on_read(lo, hi, shown) end
