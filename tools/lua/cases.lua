-- Many short routes from one point of one run (tools/screens.py). DeSmuME QA fork: savestates from Lua.
--   AT     frame of the start point; its savestate is DIR/at.dst
--   CASES  { { name = "a", copy = { {to, from}, .. }, keys = { "a", 150, "*", "-", 20, "*" } }, .. }
-- Each case goes back to the start point, copies the 32-bit words (another entry of a pointer table, say), then plays its keys:
-- a button (or "-") and the frames until the next one; "*" shoots <name>_<n>.png. The run ends after the last case.
local rd32, wr32 = memory.readdwordunsigned or memory.readdword, memory.writedword
local k, t, events, last = 0, nil, {}, 0

local function start(case)
  for _, c in ipairs(case.copy or {}) do c.v = c[3] or rd32(c[2]) end
  for _, c in ipairs(case.copy or {}) do wr32(c[1], c.v) end
  events, t = {}, 0
  local at, n, i = 1, 0, 1
  while i <= #case.keys do
    if case.keys[i] == "*" then
      n, i = n + 1, i + 1
      events[at] = string.format("%s_%02d.png", case.name, n)
    else
      local hold = math.min(6, case.keys[i + 1])
      L.press(case.keys[i], hold)
      if case.keys[i + 1] > hold then L.press("-", case.keys[i + 1] - hold) end
      at, i = at + case.keys[i + 1], i + 2
    end
  end
  last = at
end

L.on_frame(function(n)
  if n < AT then return end
  if n == AT then L.save_state("at.dst") end
  if t then
    t = t + 1
    if events[t] then L.shot(events[t]); L.log("SHOT f" .. n .. " " .. events[t]) end
    if t <= last then return end
  end
  k = k + 1
  if not CASES[k] then L.log("CASES done"); L.stop(); return end
  if k > 1 then L.load_state("at.dst") end
  start(CASES[k])
end)
