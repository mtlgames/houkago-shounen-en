-- Which story text does the game show? Logs "MES <script>:<line id>" (the id in script/*.json) for humanqa.py play;
-- tools/tour.py `convert` turns it into the numbers of build/strings.tsv.
local rd = memory.readbyteunsigned or memory.readbyte
local rd32 = memory.readdwordunsigned or memory.readdword
local seen = {}

-- the loaded script's name, from its header (docs/re/scripts.md; same as tools/debug/warp.lua)
local function script()
  local b, s = rd32(0x020C8654), ""
  if b < 0x02000000 or b >= 0x023FFF00 then return s end
  for i = 0, 15 do
    local c = rd(b + 0x38 + i)
    if c < 32 or c > 126 or c == 46 then break end -- 46: the dot of ".ws"
    s = s .. string.char(c)
  end
  return s
end

L.on_exec(0x0207ECE8, function()
  if rd32(0x0207ECE8) ~= 0xE92D000F then return end -- another overlay is loaded here
  local line = string.format("MES %s:%d", script(), memory.getregister("arm9.r0"))
  if L.event then L.event(line)
  elseif not seen[line] then
    seen[line] = true
    L.log(line)
  end
end)
