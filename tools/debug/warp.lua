-- Debug warp: from a cold boot, start any game state, .ws script or script system call on a new-game save block
-- (docs/re/scripts.md, docs/re/debug.md).
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='S_0010'" --frames 900 --sheet
--   SCENE: a row of SCENES below, else a state name (title, mg1..), else a script name (S_0010).
--   options, each --var NAME=VALUE: POKES="{[0x0206CE60]=1}" extra save bytes; VIEW="{{1,2},{op=0x502,..}}" string viewer:
--   shows each {speaker line, text line} of the scene's .mes, or the text system call given, in the game's own box and
--   shoots every page as v<item>_<page>.png (tools/debug/view.py builds the list)
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL: logs SCENE_OK/SCENE_FAIL each time the check flips.
-- How: the first pass of the state machine's dispatcher repoints the wanted state's table entry at a stub in unused RAM,
-- which runs the game's own new-game init, applies the pokes and enters the state. A second stub sits in the idle field
-- loop and runs any script function posted to a mailbox. tools/debug/stubs.py assembles both.

local rd, wr = memory.readbyteunsigned or memory.readbyte, memory.writebyte
local function rd16(a) return rd(a) + rd(a + 1) * 256 end
local function rd32(a) return rd16(a) + rd16(a + 2) * 65536 end
local function wr32(a, v)
  for i = 0, 3 do wr(a + i, v % 256); v = math.floor(v / 256) end
end

local NEXT, CUR, TABLE = 0x0206137D, 0x0206137F, 0x0204B7CC
local SCRIPT_NAME, STORY, VM_RUN = 0x0206CDE8, 0x020C83B4, 0x0206CA78
local MODE, COUNT = STORY + 0xC0, STORY + 0x70
local ENTER, MAIL, BOX, ENTRY, LIST = 0x02001000, 0x02001080, 0x02001100, 0x02001120, 0x02001200
local ENTER_CODE = { 0xE92D4001, 0xE59F0024, 0xE12FFF30, 0xE59F1020, 0xE4912004, 0xE4913004, 0xE3520000, 0x15C23000,
  0x1AFFFFFA, 0xE8BD4001, 0xE59F1008, 0xE591F000, 0x02024EC4, 0x02001200, 0x02001120 }
local MAIL_CODE = { 0xE92D500F, 0xE59FC044, 0xE59C0000, 0xE3500000, 0x0A00000B, 0xE3A01000, 0xE58C1000, 0xE59F3030,
  0xE59C1010, 0xE1C313BA, 0xE59C1014, 0xE1C313BC, 0xE59C0004, 0xE59C1008, 0xE59C200C, 0xE59F3014, 0xE12FFF33,
  0xE8BD500F, 0xE59F100C, 0xE12FFF11, 0x02001100, 0x0206CA44, 0x0201AE58, 0x0202BB90 }
local LOOP_CALL, LOOP_OLD, LOOP_NEW = 0x0207F838, 0xEBFEB0D4, 0xEBFE0610 -- bl 0202BB90 -> bl MAIL
local MAIN_CALL, MAIN_OLD, NOP = 0x0207F388, 0xEBFE6EB2, 0xE1A00000      -- the script's own start: bl 0201AE58
local INIT_CALL, INIT_OLD = 0x0207EEFC, 0xEBFE6FD5                       -- its set-up (label 0), same call in the loader

-- ws: script to load; sub: the script it goes on to; still: skip its opening event; quiet: skip its map set-up too
-- (white background); op: system call to post once the field is idle (number, then ax, bx, cx, dx; a string is looked up
-- in the script's data); keys: presses after that; mash: press A until idle, or until sub is loaded; pokes: save bytes
local STATES = { title = 10, mg1 = 11, mg2 = 12, mg3 = 13, name = 14 }
local FULL = { [0x0206D1FC] = 0x0F, [0x0206D1FD] = 0x27 } -- 9999 yen, every item, card, cap, sweet and tape
for a = 0x0206D228, 0x0206D243 do FULL[a] = 0xFF end
for i = 0, 29 do -- match records, 3 games by 10 opponents: 99 wins, losses and draws (10 bits each)
  for b, v in ipairs({ 0x63, 0x8C, 0x31, 0x06 }) do FULL[0x0206D24C + i * 4 + b - 1] = v end
end
local VERSUS = { [0x0206CE16] = 1, [0x0206CE18] = 1, [0x0206CE1A] = 50 } -- variables 13-15: game, opponent, stake
local function page(...) -- the X menu, then moves, then A, then extra presses
  local k = { "x", 60 }
  for _, v in ipairs({ ... }) do k[#k + 1] = v; k[#k + 1] = v == "a" and 150 or 20 end -- a page drops keys while it opens
  return { ws = "S_0010", pokes = FULL, keys = k }
end
local SCENES = {
  menu = page(),
  menu_items = page("a"),
  menu_collection = page("right", "a"),
  menu_album = page("right", "right", "a"),
  menu_friends = page("down", "a"),
  menu_matches = page("down", "right", "a"),
  menu_clock = page("down", "right", "right", "a"),
  menu_caps = page("right", "a", "a"),
  menu_menko = page("right", "a", "right", "a"),
  menu_cars = page("right", "a", "down", "a"),
  menu_sweets = page("right", "a", "down", "right", "a"),
  menu_photo = page("right", "right", "a", "a"),
  menu_friend = page("down", "a", "a"),
  save = { ws = "S_0010", keys = { "start", 60 } },
  zoom = { ws = "S_0010", keys = { "select", 60 } },
  S_0020c = { ws = "S_0020c", sub = "S_0020_e01" }, -- these two go on to the next script at once
  S_nsd = { ws = "S_nsd", sub = "S_0150" },
  S_0140_e00 = { ws = "S_0140", sub = "S_0140_e00", still = true, op = { 0x1B, "data/S_0140_e00.ws" },
    pokes = { [0x0206CC64] = 3 } }, -- a classroom event for some story days only
  S_mg_start = { ws = "S_mg_start", pokes = VERSUS },
  S_mg_end = { ws = "S_mg_end", pokes = VERSUS },
  shop = { ws = "S_0050", quiet = true, op = { 0x0B0B } },
  radio = { ws = "S_0020", quiet = true, op = { 0x0B0C } },
  eremeka1 = { ws = "S_0050", quiet = true, op = { 0x0B0D } },
  eremeka2 = { ws = "S_0050", quiet = true, op = { 0x0B0E } },
}

-- play_N: the in-story minigames (op 0B03), each from the script that starts it
for id, ws in pairs({ [0] = "S_002a", "S_002a", "S_0210", "S_002a", "S_0050", "S_0241", "S_0241", "S_0230", "S_0050",
  "S_0060", "S_0250", "S_0250", "S_0122", "S_0122", "S_0123" }) do
  SCENES[string.format("play_%02d", id)] = { ws = ws, quiet = id < 5, still = true, op = { 0x0B03, id } }
end
-- day_NN: the morning script on day NN of the story (0 = 20 June, the first). It loads that day's opening place.
local PLACE = { [0] = "S_op", [5] = "S_0030", [12] = "S_0030", [19] = "S_0030", [26] = "S_0030", [27] = "S_0130",
  [30] = "S_0150", [31] = "S_0210" }
for d = 0, 31 do
  SCENES[string.format("day_%02d", d)] = { ws = "S_asa", sub = PLACE[d] or "S_0140", mash = true, pokes = {
    [0x0206CC60] = d <= 10 and 6 or 7, [0x0206CC61] = d <= 10 and 20 + d or d - 10, [0x0206CC64] = d } }
end

local def = SCENE and (SCENES[SCENE] or (STATES[SCENE] and { state = STATES[SCENE], pokes = SCENE:match("^mg") and FULL }) or { ws = SCENE })
if OP then def.op, def.still = OP, true end -- OP="{0x0A01,29}": a system call to make in the scene (0A01 event picture, 0A08 map; 0x73 = credits)
local state = def and (def.state or 9)
if VIEW then def.quiet, def.still = not INSCENE, true end -- INSCENE=true: the viewer in the script's own scene, set-up and all
local warped = def == nil -- no SCENE: only the flag check (scene_states.py --sav-cases)

local function install()
  local pokes = {}
  if def.ws then
    local s = "data/" .. def.ws .. ".ws"
    for i = 1, #s do pokes[SCRIPT_NAME + i - 1] = s:byte(i) end
    pokes[SCRIPT_NAME + #s] = 0
    -- what name entry would have set: the hero is Osamu (name, nickname), class 1, a dream
    local osamu = "\130\110\130\147\130\129\130\141\130\149" -- full-width letters, as the name entry types them
    for a, t in pairs({ [0x0206CC65] = osamu, [0x0206CDBE] = osamu,
      [0x0206CDCD] = "\130\80", [0x0206CDD0] = "\130\115\130\133\130\129\130\131\130\136\130\133\130\146" }) do
      for i = 1, #t do pokes[a + i - 1] = t:byte(i) end
    end
  end
  for a, v in pairs(def.pokes or {}) do pokes[a] = v end
  for a, v in pairs(POKES or {}) do pokes[a] = v end
  for a = ENTER, LIST + 0x800, 4 do
    if rd32(a) ~= 0 then L.fail(string.format("stub RAM in use at %08X", a)) end
  end
  for i, w in ipairs(ENTER_CODE) do wr32(ENTER + (i - 1) * 4, w) end
  for i, w in ipairs(MAIL_CODE) do wr32(MAIL + (i - 1) * 4, w) end
  local p, entry = LIST, TABLE + state * 4
  for a, v in pairs(pokes) do wr32(p, a); wr32(p + 4, v); p = p + 8 end
  wr32(ENTRY, rd32(entry))
  wr32(entry, ENTER)
  wr(NEXT, state)
end

L.on_exec(0x020157FC, function()
  if warped then return end
  warped = true
  install()
  L.log(string.format("WARP %s state %d frame %d", SCENE, state, L.frame or 0))
end)

-- the loaded script: buffer address, name from its header
local function buffer()
  local b = rd32(STORY + 0x2A0)
  return b >= 0x02000000 and b < 0x023FFF00 and b or nil
end
local function script()
  local b, s = buffer(), ""
  for i = 0, b and 15 or -1 do
    local c = rd(b + 0x38 + i)
    if c < 32 or c > 126 then break end
    s = s .. string.char(c)
  end
  return s
end

local function at(name) return script():sub(1, #name) == name end -- also in the script's own events (S_0140_e00)

-- offset of the wrapper function of one system call: it stores the op number in a slot, 0 in the next word and reads
-- [slot + 0x104]; the function starts after the previous ret (tools/wsdis.py does the same)
local function wrapper(op)
  local c = buffer() + 0x200
  for i = 0, rd32(c - 0x200 + 0x24) - 16 do
    if rd(c + i) == 0xC7 and rd(c + i + 1) == 6 and rd16(c + i + 4) == op and rd16(c + i + 6) == 0x06C7
      and rd16(c + i + 8) == rd16(c + i + 2) + 2 and rd16(c + i + 10) == 0 then
      local j = i
      while j > 0 and (rd(c + j - 1) ~= 0xC3 or rd(c + j - 2) == 0x8B) do j = j - 1 end -- 8B C3 is mov ax, bx
      return j
    end
  end
  L.fail(string.format("no wrapper for op %04X in %s", op, script()))
end
local function data_offset(s)
  local b = buffer()
  local code, data, size = rd32(b + 0x24), rd32(b + 0x28), rd32(b + 0x2C)
  local ds = b + 0x200 + code - code % 16
  for a = b + 0x200 + data, b + 0x200 + data + size - #s do
    local n = 0
    while n < #s and rd(a + n) == s:byte(n + 1) do n = n + 1 end
    if n == #s and rd(a + n) == 0 and rd(a - 1) == 0 then return a - ds end
  end
  L.fail("string not in " .. script() .. ": " .. s)
end
local function post(op, ax, bx, cx, dx)
  local args = { ax or 0, bx or 0, cx or 0, dx or 0 }
  for i, v in ipairs(args) do if type(v) == "string" then args[i] = data_offset(v) end end
  wr32(BOX + 4, wrapper(op)); wr32(BOX + 8, args[1]); wr32(BOX + 12, args[2])
  wr32(BOX + 16, args[3]); wr32(BOX + 20, args[4]); wr32(BOX, 1)
end

local function in_field() return rd(CUR) == 9 and rd32(LOOP_CALL) == LOOP_NEW end
local function idle() return in_field() and rd32(MODE) == 0 and rd32(COUNT) == 0 and rd32(BOX) == 0 and rd32(VM_RUN) == 0 end

local TALK = 0x020C84F4 -- dialogue box: +0 state (3 typing, 2 finished), +0x28 frames per character, +0x30 wait
local calm, started, vi, vt, page, framed = 0, false, 0, 0, 0, false
local function drive(n)
  if rd(CUR) == 9 and rd32(LOOP_CALL) == LOOP_OLD then -- overlay 1 just loaded, its loop not running yet
    if rd32(MAIN_CALL) ~= MAIN_OLD or rd32(INIT_CALL) ~= INIT_OLD then L.fail("unexpected code in overlay 1") end
    wr32(LOOP_CALL, LOOP_NEW)
    if def.quiet then wr32(MAIN_CALL, NOP) end
    if VIEW and not INSCENE then wr32(INIT_CALL, NOP) end -- a sub-script's set-up plays its event and unloads it
  end
  if (def.quiet or def.still) and not started and in_field() then
    wr32(STORY + 0x84, 9) -- the script's callback for its opening event; every script has a bare ret at 9
    if VIEW and not INSCENE then -- no set-up ran: the callbacks are all 0, and the loader leaves the VM running at address 0
      for _, o in ipairs({ 0x7C, 0x80, 0x90, 0x94, 0xAC, 0xB0, 0xB8, 0xBC }) do wr32(STORY + o, 9) end
      wr32(VM_RUN, 0)
    end
  end
  if state == 10 and n == 650 then L.press("t128,96", 6) end -- skip the title's intro
  calm = idle() and calm + 1 or 0
  if def.mash and in_field() and n % 24 == 0 and (def.sub and not at(def.sub) or not def.sub and not started) then
    L.press("a", 6)
  end
  if not started and calm >= 30 then
    started = true
    L.log("READY f" .. n)
    if def.op then post(unpack(def.op)) end
    for i = 1, #(def.keys or {}), 2 do L.press(def.keys[i], 6); L.press("-", def.keys[i + 1]) end
  end
  if VIEW and started then
    if framed then wr32(0x04000350, 0x001F0000) end -- 3D clear colour black: narration is white on the bare scene
    local mode, st, wait = rd32(MODE), rd32(TALK), VIEW[vi] and VIEW[vi].wait
    if wait and vt < wait + 30 then -- a call without a text box: shoot after so many frames
      local place = VIEW[vi].op == 3 or VIEW[vi].op == 0xB06 -- SELECT zooms the map in, which names the place
      vt = vt + 1
      if place and (vt == 2 or vt == wait) then L.press("select", 6) end
      if vt == wait then
        L.shot(string.format("v%05d_1.png", vi))
        L.log(string.format("VIEW f%d %d page 1", n, vi))
      end
      return
    end
    if (mode == 13 or mode == 2) and st == 3 then -- typing: one character a frame, no scripted waits
      wr32(TALK + 0x28, 0); wr32(TALK + 0x30, 0)
      -- 0506 takes a time to close by itself from the stack, which a posted call leaves to chance; a narration's is its own
      if VIEW[vi].op ~= 0x504 then wr32(TALK + 0x34, 0) end
      vt = 0
    elseif (mode == 13 and st == 2) or mode == 2 then -- box finished (dialogue), or a choice window sliding in
      vt = vt + 1
      if vt == (mode == 2 and 90 or VIEW[vi].op == 0x504 and 20 or 3) then -- choices slide in, narration (0x504) fades in
        page = page + 1
        L.shot(string.format("v%05d_%d.png", vi, page))
        L.log(string.format("VIEW f%d %d page %d", n, vi, page))
        if VIEW[vi].op == 0x504 then wr32(TALK, 0); wr32(MODE, 0) -- a narration takes no key and would stay for a minute
        else L.press("a", 4); L.press("-", 4) end
      elseif vt > 100 and vt % 12 == 0 and VIEW[vi].op ~= 0x504 then L.press("a", 4); L.press("-", 4) end
    elseif calm >= 2 then
      local v = VIEW[vi + 1]
      if v and v.op == 0x504 and not framed then -- the scripts call 0503 (2 = no box) before their narrations
        framed, calm = true, 0
        post(0x0503, 2)
        return
      end
      vi, vt, page = vi + 1, 0, 0
      if vi > #VIEW then
        if vi == #VIEW + 1 then L.log("VIEW done " .. #VIEW) end
        L.stop()
        return
      end
      post(v.op or 0x0501, unpack(v))
      calm = 0
    end
  end
end

local last, lastinfo
L.on_frame(function(n)
  if warped and def then drive(n) end
  local cur = rd(CUR)
  local info = string.format("state %d script %s mode %d", cur, cur == 9 and script() or "-", cur == 9 and rd32(MODE) or 0)
  if info ~= lastinfo then L.log("INFO f" .. n .. " " .. info); lastinfo = info end
  if SCENE_FLAG then
    local ok = warped and rd(SCENE_FLAG) == SCENE_VAL
    if ok and def then ok = cur == state and (state ~= 9 or at(def.sub or def.ws)) end
    if ok and def and (def.op or def.keys) then ok = started end
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
