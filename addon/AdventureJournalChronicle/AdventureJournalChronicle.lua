-- Adventure Journal Chronicle: a diary of the moments that matter, for the Adventure Journal.
--
-- What it keeps (per character, in AdventureJournalChronicleDB.chars["Name-Realm"].events):
--   login / logout, group / group_start / join / leave / group_end (who was in your group, when),
--   instance_enter / instance_exit (dungeon or raid, with the group), boss_kill / wipe,
--   bg_enter / bg_end (winner, the whole scoreboard if the game lets us read it) / bg_left,
--   pvp_fight (enemy players in one fight, with how each was seen; a fight with the same enemy within
--   5 minutes is the same fight after a reset, kept as one record with "resets", unless someone died
--   in between (you, or an enemy killed): then it is a new fight; after it, from the
--   game's damage meter: dmg_taken, dmg_by_me, dmg_by_others, dmg_to_me per enemy, killed_by), kill (a player killed by you or
--   your group), honor (the game's honorable-kill line), hk (your honorable kills counter went up),
--   duel_request / duel, death, level, loot (epic and better, your own), shot (every screenshot,
--   yours or automatic, with your target, your group and the players around you).
-- And everyone met, by name: AdventureJournalChronicleDB.people["Name-Realm"] = { c class, r race, l level,
--   g guild, f faction, first, last, lz last zone, src = { group = n, pvp = n, ... } }.
--
-- Every record has t (time()), d (local "YYYY-MM-DD HH:MM:SS", the same clock as the screenshot file
-- names), z zone, sz subzone, inst/it when inside an instance, at "mapID:x:y" (x, y in thousandths).
--
-- How a PvP record was seen (the "how" and "ev" fields), so the journal never makes a fight out of
-- someone who was only nearby. Only party_kill is proof; you_targeted / targeting_you are strong hints
-- (you may have been fighting a mob while that player was targeted), to be confirmed with the user
-- unless the same record has a kill, an hk or died:
--   you_targeted      you had that enemy player targeted while you were in combat
--   targeting_you     that enemy player had you targeted while you were in combat
--   group             a member of your group during the fight
--   nearby_in_combat  a friendly player near you (nameplate) who was in combat too
--   party_kill        the game said you or a group member killed that player
--   honor_message     the game's honorable-kill line (sent to everyone near, not proof of who fought)
--
-- This client (modern engine) hides some values from add-ons ("secret values") and blocks the
-- combat log (registering COMBAT_LOG_EVENT_UNFILTERED shows a "blocked" popup). So:
--   * the combat log is never registered;
--   * every value is checked (issecretvalue / canaccessvalue) before use; unreadable ones are left
--     out and counted per event (/ac shows the counts);
--   * every handler runs in pcall; the first error of each kind is printed in chat and /ac shows it.
-- Player chat: say, yell, emotes, party, raid, instance, guild and officer lines are kept in chars[...].chat
-- (setting "chat", on by default; /ac chat off). Never whispers or public channels. It stays on this PC and
-- in the player's own private journal; it is never published.
-- The game writes the saved file on /reload or logout.

local VERSION = "0.6.6"
local MAX_EVENTS, TRIM = 10000, 1000   -- per character; the oldest TRIM go when full
local SHOT_GAP = 20                    -- seconds between automatic screenshots of the same kind of moment
local MIN_GAP = 4                      -- seconds between any two automatic screenshots
-- Killing blows and honorable kills: solo or in a party, every one gets a picture (only the same kill
-- seen twice, as a killing blow and as an honorable kill, is skipped: PVP_SAME seconds). In a raid group
-- or a battleground (big fights, hundreds of kills) they share a budget: up to PVP_BURST pictures close
-- together, then one more every PVP_REFILL seconds, PVP_SPACING apart.
local PVP_KINDS = { killing_blow = true, honor_kill = true, pvp_death = true }
local PVP_BURST, PVP_REFILL, PVP_SPACING, PVP_SAME = 3, 120, 8, 2
local MERGE_GAP = 300                  -- a fight with the same enemy within 5 minutes continues the last one (a reset)
local MAX_NEARBY = 25                 -- players listed around a screenshot
local MAX_PLATES = 40
local MAX_SCORE = 80

local db, me, myKey
local fired, secrets, regFailed = {}, {}, {}
local current = "load"
local errors, lastError, warned = 0, nil, {}

local function say(text) print("|cffd4af37Adventure Journal Chronicle|r " .. text) end

local function report(where, err)
  errors = errors + 1
  lastError = date("%H:%M:%S") .. " " .. tostring(where) .. ": " .. tostring(err)
  if not warned[where] then
    warned[where] = true
    say("|cffff5555error|r " .. lastError .. "  (details: /ac status)")
  end
end

-- A value the game let us read plainly (not a secret value).
-- Asks the game first and compares nothing before that (comparing a secret value is not allowed).
local function plain(v)
  if issecretvalue then
    local ok, s = pcall(issecretvalue, v)
    if not ok or s then secrets[current] = (secrets[current] or 0) + 1; return false end
  end
  if v == nil then return false end
  if canaccessvalue then
    local ok, a = pcall(canaccessvalue, v)
    if not ok or not a then secrets[current] = (secrets[current] or 0) + 1; return false end
  end
  return true
end
local function str(v) if plain(v) and type(v) == "string" and v ~= "" then return v end end
local function num(v) if plain(v) and type(v) == "number" then return v end end
local function yes(v) return plain(v) and (v == true or v == 1) end

local function try(fn, ...)
  if type(fn) ~= "function" then return end
  local ok, a, b, c, d, e, f, g, h, i, j = pcall(fn, ...)
  if ok then return a, b, c, d, e, f, g, h, i, j end
end

local function later(sec, fn, where)
  C_Timer.After(sec, function()
    local ok, err = pcall(fn)
    if not ok then report(where or "timer", err) end
  end)
end

-- ---------- game text patterns (from the game's own strings, so any client language works) ----------
local MAGIC = "[%^%$%(%)%%%.%[%]%*%+%-%?]"
local patterns = {}
local function toPattern(fmt)
  if type(fmt) ~= "string" then return nil end
  if patterns[fmt] then return patterns[fmt][1], patterns[fmt][2] end
  local out, order, i, n = {}, {}, 1, 0
  while i <= #fmt do
    local pos, kind, nexti = fmt:match("^%%(%d)%$([sd])()", i)
    if not kind then kind, nexti = fmt:match("^%%([sd])()", i) end
    if kind then
      n = n + 1
      order[n] = tonumber(pos) or n
      out[#out + 1] = kind == "d" and "(%d+)" or "(.-)"
      i = nexti
    else
      local c = fmt:sub(i, i)
      if c:find(MAGIC) then c = "%" .. c end
      out[#out + 1] = c
      i = i + 1
    end
  end
  local p = "^" .. table.concat(out) .. "$"
  patterns[fmt] = { p, order }
  return p, order
end

-- The arguments of fmt found in text, by their position in fmt ({ [1] = ..., [2] = ... }), or nil.
local function parse(text, fmt)
  local p, order = toPattern(fmt)
  if not p then return nil end
  local caps = { text:match(p) }
  if #caps == 0 then return nil end
  local args = {}
  for k, v in ipairs(caps) do args[order[k] or k] = v end
  return args
end

-- ---------- where and who ----------
local function spot()
  local M = C_Map
  if not M then return nil end
  local id = num(try(M.GetBestMapForUnit, "player"))
  if not id then return nil end
  local pos = try(M.GetPlayerMapPosition, id, "player")
  local x, y
  if pos then x, y = try(pos.GetXY, pos) end
  x, y = num(x), num(y)
  if x and y then
    return string.format("%d:%d:%d", id, math.floor(x * 1000 + 0.5), math.floor(y * 1000 + 0.5))
  end
  return tostring(id)
end

local function instanceNow()
  local inside, kind = try(IsInInstance)
  kind = str(kind)
  if yes(inside) and kind and kind ~= "none" then
    return str((try(GetInstanceInfo))), kind
  end
end

local function add(kind, e)
  if not (db and myKey) then return nil end
  e = e or {}
  e.k = kind
  e.t = time()
  e.d = date("%Y-%m-%d %H:%M:%S")
  e.z = str((try(GetRealZoneText)))
  e.sz = str((try(GetSubZoneText)))
  local iname, ikind = instanceNow()
  if iname then e.inst, e.it = iname, ikind end
  local ok, at = pcall(spot)
  if ok then e.at = at end
  local list = db.chars[myKey].events
  list[#list + 1] = e
  if #list > MAX_EVENTS then
    local keep = {}
    for i = TRIM + 1, #list do keep[#keep + 1] = list[i] end
    db.chars[myKey].events = keep
  end
  return e
end

local function keyOf(p) return p.rl and (p.n .. "-" .. p.rl) or p.n end

-- A player unit as { n name, rl realm, c class, r race, l level, g guild, f faction }, or nil.
local function unitInfo(unit)
  if not yes(try(UnitExists, unit)) or not yes(try(UnitIsPlayer, unit)) then return nil end
  local name, realm = try(UnitName, unit)
  name, realm = str(name), str(realm)
  if not name or name == UNKNOWNOBJECT or name == UKNOWNBEING then return nil end
  local p = { n = name, rl = realm }
  local _, cls = try(UnitClass, unit); p.c = str(cls)
  local _, race = try(UnitRace, unit); p.r = str(race)
  local lvl = num((try(UnitLevel, unit)))
  if lvl and lvl > 0 then p.l = lvl end
  p.g = str((try(GetGuildInfo, unit)))
  p.f = str((try(UnitFactionGroup, unit)))
  return p
end

local function hostile(unit)
  return yes((try(UnitIsEnemy, "player", unit))) or yes((try(UnitCanAttack, "player", unit)))
end

-- Everyone met goes into the people list (never yourself).
local function remember(p, src)
  if not (db and p and p.n) then return end
  local k = keyOf(p)
  if k == myKey or p.n == me then return end
  local r = db.people[k]
  if not r then r = { first = time(), src = {} }; db.people[k] = r end
  r.last = time()
  r.lz = str((try(GetRealZoneText))) or r.lz
  if p.c then r.c = p.c end
  if p.r then r.r = p.r end
  if p.g then r.g = p.g end
  if p.f then r.f = p.f end
  if p.l and (not r.l or p.l > r.l) then r.l = p.l end
  r.src[src] = (r.src[src] or 0) + 1
end

local function copy(p)
  return { n = p.n, rl = p.rl, c = p.c, r = p.r, l = p.l, g = p.g, f = p.f }
end

-- ---------- screenshots ----------
local inBattleground   -- defined with the group code below
local lastShot, lastShotOf, pendingShot = 0, {}, nil
local pvpTokens, pvpTokensAt = PVP_BURST, 0

local function shoot(reason, important, delay)
  if not (db and db.settings.shots) then return end
  if reason ~= "test" and db.settings.shot[reason] == false then return end
  local now = GetTime()
  local big = PVP_KINDS[reason] and (inBattleground() or yes((try(IsInRaid))))
  if PVP_KINDS[reason] and not big then
    local same = reason == "pvp_death" and "pvp_death" or "pvp"   -- a kill and your death a moment apart: both
    if lastShotOf[same] and now - lastShotOf[same] < PVP_SAME then return end
    lastShotOf[same] = now
  elseif now - lastShot < MIN_GAP then
    return
  elseif PVP_KINDS[reason] then
    pvpTokens = math.min(PVP_BURST, pvpTokens + (now - pvpTokensAt) / PVP_REFILL)
    pvpTokensAt = now
    if pvpTokens < 1 then return end
    if lastShotOf.pvp and now - lastShotOf.pvp < PVP_SPACING then return end
    pvpTokens = pvpTokens - 1
    lastShotOf.pvp = now
  elseif not important then
    if lastShotOf[reason] and now - lastShotOf[reason] < SHOT_GAP then return end
    lastShotOf[reason] = now
  end
  lastShot = now
  later(delay or 0.6, function()
    pendingShot = { reason = reason, at = GetTime() }
    local ok, accepted = pcall(Screenshot)
    if not ok or accepted == false then
      pendingShot = nil
      add("shot_failed", { reason = reason, err = not ok and tostring(accepted) or nil })
    end
  end, "screenshot")
end

-- Players around you right now: target, mouseover and every nameplate.
local function nearby()
  local out, seen = {}, {}
  local function take(u)
    if #out >= MAX_NEARBY then return end
    local p = unitInfo(u)
    if not p or p.n == me then return end
    local k = keyOf(p)
    if seen[k] then return end
    seen[k] = true
    if hostile(u) then p.foe = true end
    out[#out + 1] = p
    remember(p, "near_shot")
  end
  take("target"); take("mouseover")
  for i = 1, MAX_PLATES do take("nameplate" .. i) end
  return #out > 0 and out or nil
end

-- ---------- group ----------
local roster, rosterReady, rescanTries = {}, false, 0

local function groupNow()
  local units = {}
  if yes((try(IsInRaid))) then
    local n = num((try(GetNumGroupMembers))) or 0
    for i = 1, math.min(n, 40) do units[#units + 1] = "raid" .. i end
  else
    for i = 1, 4 do units[#units + 1] = "party" .. i end
  end
  local now, missing = {}, false
  for _, u in ipairs(units) do
    if yes((try(UnitExists, u))) and not yes((try(UnitIsUnit, u, "player"))) then
      local p = unitInfo(u)
      if p then now[keyOf(p)] = p else missing = true end
    end
  end
  return now, missing
end

local function names(set)
  local t = {}
  for k in pairs(set) do t[#t + 1] = k end
  table.sort(t)
  return #t > 0 and t or nil
end

local function list(set)
  local t = {}
  for _, p in pairs(set) do t[#t + 1] = copy(p) end
  table.sort(t, function(a, b) return keyOf(a) < keyOf(b) end)
  return t
end

inBattleground = function()
  local _, kind = instanceNow()
  return kind == "pvp"
end

local scanGroup
scanGroup = function()
  if not db then return end
  local now, missing = groupNow()
  -- A name not loaded yet: look again in a moment rather than log a false leave.
  if missing and rescanTries < 3 then
    rescanTries = rescanTries + 1
    later(3, scanGroup, "group rescan")
    return
  end
  rescanTries = 0
  -- Battleground raids come and go by the dozen: the scoreboard at the end says who was there.
  if inBattleground() then roster, rosterReady = now, true; return end
  local had, has = next(roster) ~= nil, next(now) ~= nil
  if not rosterReady then
    rosterReady = true
    if has then add("group", { members = list(now), note = "already in this group when the add-on started" }) end
  elseif had and has then
    for k, p in pairs(now) do if not roster[k] then add("join", { who = copy(p) }) end end
    for k, p in pairs(roster) do if not now[k] then add("leave", { who = copy(p) }) end end
  elseif has then
    add("group_start", { members = list(now) })
  elseif had then
    add("group_end", { members = names(roster) })
  end
  for _, p in pairs(now) do remember(p, "group") end
  roster = now
end

-- ---------- PvP fights ----------
local fight, ticker, duel

local function note(set, p, how)
  local k = keyOf(p)
  local e = set[k]
  if not e then e = copy(p); e.how = {}; set[k] = e end
  e.how[how] = true
end

local function scanUnit(u)
  if not fight then return end
  local p = unitInfo(u)
  if not p or p.n == me then return end
  if hostile(u) then
    if yes((try(UnitIsUnit, u, "target"))) then note(fight.enemies, p, "you_targeted") end
    if yes((try(UnitIsUnit, u .. "target", "player"))) then note(fight.enemies, p, "targeting_you") end
  elseif yes((try(UnitAffectingCombat, u))) then
    note(fight.allies, p, roster[keyOf(p)] and "group" or "nearby_in_combat")
  end
end

local function scanFight()
  if not fight then return end
  scanUnit("target"); scanUnit("mouseover"); scanUnit("focus")
  for i = 1, MAX_PLATES do scanUnit("nameplate" .. i) end
  -- In a battleground the "group" is the whole raid: the scoreboard covers it.
  if not inBattleground() then
    for _, p in pairs(roster) do note(fight.allies, p, "group") end
  end
end

local function startFight()
  fight = { start = time(), enemies = {}, allies = {}, kills = {}, hk = 0, duel = duel and true or nil }
  scanFight()
  if ticker then ticker:Cancel() end
  ticker = C_Timer.NewTicker(1, function()
    current = "fight scan"
    local ok, err = pcall(scanFight)
    if not ok then report("fight scan", err) end
  end)
end

-- The pvp_fight record a new fight continues: the last one, ended at most MERGE_GAP seconds before
-- this fight began, with at least one of the same enemies (a "reset": you broke off and came back).
-- Never after someone died (you, or an enemy killed): that fight is over, the next one is new.
local function continuedFight(f, enemies)
  if f.duel then return nil end   -- every duel is its own fight
  local ev = db.chars[myKey].events
  for i = #ev, math.max(1, #ev - 300), -1 do
    local e = ev[i]
    if e.k == "pvp_fight" then
      if f.start - (e.t or 0) > MERGE_GAP or (e.duel and true) ~= (f.duel and true) then return nil end
      if e.died or e.kills or e.hk then return nil end
      for _, a in ipairs(e.enemies or {}) do
        for _, b in ipairs(enemies or {}) do
          if keyOf(a) == keyOf(b) then return e end
        end
      end
      return nil
    end
    if f.start - (e.t or 0) > MERGE_GAP then return nil end
    -- someone died after that fight and before this one began: it is over
    if (e.k == "kill" or e.k == "death") and (e.t or 0) < f.start then return nil end
  end
end

-- Adds the people of src into dst (lists of players with a "how" string), joining the how's.
local function mergePeople(dst, src)
  dst = dst or {}
  for _, p in ipairs(src or {}) do
    local found
    for _, q in ipairs(dst) do if keyOf(q) == keyOf(p) then found = q break end end
    if found then
      local set, out = {}, {}
      for h in (found.how or ""):gmatch("[^,]+") do set[h] = true end
      for h in (p.how or ""):gmatch("[^,]+") do set[h] = true end
      for h in pairs(set) do out[#out + 1] = h end
      table.sort(out)
      found.how = table.concat(out, ",")
      for _, k in ipairs({ "c", "r", "l", "g", "f" }) do if p[k] and not found[k] then found[k] = p[k] end end
    else
      dst[#dst + 1] = p
    end
  end
  return #dst > 0 and dst or nil
end

-- ---------- the game's damage meter (readable only out of combat) ----------
-- After each fight: how much damage each enemy player took (dmg_taken), how much of it was yours
-- (dmg_by_me) and from whom else (dmg_by_others), how much they did to you (dmg_to_me), and who landed
-- the hit that killed you (killed_by). Added up over the parts of a fight joined after a reset.
local function ourNames()
  local first, surname = try(UnitName, "player")
  first, surname = str(first), str(surname)
  if not first then return nil end
  local t = { [first] = true }
  if surname then t[first .. " " .. surname] = true end
  local pet = yes((try(UnitExists, "pet"))) and str((try(UnitName, "pet"))) or nil
  return t, pet
end

local function enemyByName(rec, name)
  for _, p in ipairs(rec.enemies or {}) do
    if name == p.n or (p.rl and name == p.n .. " " .. p.rl) or name == keyOf(p) then return p end
  end
end

-- Which reads are still wanted (only the newest per record runs, so nothing is counted twice) and the
-- newest meter session already read (each session is added once).
local wantRead = setmetatable({}, { __mode = "k" })
local meterSeen

local function sessionIDs()
  local M = C_DamageMeter
  if type(M) ~= "table" or not (M.GetAvailableCombatSessions and M.GetCombatSessionFromID
      and M.GetCombatSessionSourceFromID) then return nil end
  local ok, list = pcall(M.GetAvailableCombatSessions)
  if not ok or not plain(list) or type(list) ~= "table" then return nil end
  local ids = {}
  for _, s in ipairs(list) do
    local id = type(s) == "table" and num(s.sessionID)
    if id then ids[#ids + 1] = id end
  end
  table.sort(ids)
  return ids
end

-- A meter row's spell name (the game's name for its spellID), or nil.
local function spellName(sp)
  local id = type(sp) == "table" and num(sp.spellID)
  if not id then return nil end
  local n = C_Spell and C_Spell.GetSpellName and str((try(C_Spell.GetSpellName, id)))
  if not n and GetSpellInfo then n = str((try(GetSpellInfo, id))) end
  return n or ("spell " .. id)
end

-- Adds a row's amount to a per-spell table of a player: p[field][spell name].
local function addSpell(p, field, sp, amt)
  local n = spellName(sp)
  if not n then return end
  p[field] = p[field] or {}
  p[field][n] = (p[field][n] or 0) + math.floor(amt)
end

-- Adds one meter session to rec. Returns true when an enemy of rec was in it.
local function readSession(rec, getSession, getSource)
  local T = Enum.DamageMeterType
  local ok, session = pcall(getSession, T.EnemyDamageTaken)
  if not ok or not plain(session) or type(session) ~= "table" or not plain(session.combatSources)
      or type(session.combatSources) ~= "table" then return false end
  local mine, pet = ourNames()
  local function ours(who, d)
    return (mine and mine[who]) or (pet and who == pet and type(d) == "table" and yes(d.isPet))
  end
  local function rowsOf(...)
    local ok2, src = pcall(getSource, ...)
    if not ok2 or not plain(src) or type(src) ~= "table" or not plain(src.combatSpells)
        or type(src.combatSpells) ~= "table" then return {} end
    return src.combatSpells
  end
  local found = false
  for _, src in ipairs(session.combatSources) do
    local p = type(src) == "table" and enemyByName(rec, str(src.name))
    if p then
      found = true
      local took = num(src.totalAmount)
      if took then p.dmg_taken = (p.dmg_taken or 0) + math.floor(took) end
      local dt = num(src.deathTimeSeconds)
      if dt and dt > 0 then p.died = true end
      local guid, cid = str(src.sourceGUID), num(src.sourceCreatureID)
      if guid then
        for _, sp in ipairs(rowsOf(T.EnemyDamageTaken, guid, cid)) do
          local d = type(sp) == "table" and sp.combatSpellDetails
          local who = (type(d) == "table" and str(d.unitName)) or (type(sp) == "table" and str(sp.creatureName))
          local amt = type(sp) == "table" and num(sp.totalAmount)
          if who and amt then
            if ours(who, d) then
              p.dmg_by_me = (p.dmg_by_me or 0) + math.floor(amt)
              addSpell(p, "spells_by_me", sp, amt)
            else
              p.dmg_by_others = p.dmg_by_others or {}
              p.dmg_by_others[who] = (p.dmg_by_others[who] or 0) + math.floor(amt)
            end
          end
        end
      end
    end
  end
  local myGuid = str((try(UnitGUID, "player")))
  if myGuid and T.DamageTaken then
    for _, sp in ipairs(rowsOf(T.DamageTaken, myGuid)) do
      local d = type(sp) == "table" and sp.combatSpellDetails
      local who = (type(d) == "table" and str(d.unitName)) or (type(sp) == "table" and str(sp.creatureName))
      local amt = type(sp) == "table" and num(sp.totalAmount)
      local p = who and enemyByName(rec, who)
      if p and amt then
        found = true
        p.dmg_to_me = (p.dmg_to_me or 0) + math.floor(amt)
        addSpell(p, "spells_to_me", sp, amt)
      end
      if rec.died and who and type(sp) == "table" and yes(sp.isDeadly) then
        rec.killed_by = who
        rec.killing_spell = spellName(sp) or rec.killing_spell
      end
    end
  end
  -- Your own totals for every kind the meter counts (damage done, healing done, absorbs, interrupts...),
  -- each with its spells: whatever this game version offers, by the meter's own names.
  if found and myGuid then
    rec.me = rec.me or {}
    for kind, id in pairs(T) do
      if type(kind) == "string" and kind ~= "EnemyDamageTaken" then
        local rows, total = rowsOf(id, myGuid), 0
        local slot = rec.me[kind] or { total = 0, spells = {} }
        for _, sp in ipairs(rows) do
          local amt = type(sp) == "table" and num(sp.totalAmount)
          if amt and amt > 0 then
            total = total + amt
            local n = spellName(sp) or "?"
            slot.spells[n] = (slot.spells[n] or 0) + math.floor(amt)
          end
        end
        if total > 0 then
          slot.total = slot.total + math.floor(total)
          rec.me[kind] = slot
        end
      end
    end
    if not next(rec.me) then rec.me = nil end
  end
  return found
end

-- meter_parts = how many parts of the fight the meter gave numbers for; compare with resets + 1.
-- "ok (last part only)": this client can't list older parts, so earlier ones may be missing.
local function readMeter(rec, tok, tries)
  if wantRead[rec] ~= tok then return end
  local M = C_DamageMeter
  local T, S = Enum and Enum.DamageMeterType, Enum and Enum.DamageMeterSessionType
  if type(M) ~= "table" or not (T and S and M.GetCombatSessionFromType) then rec.meter = "none" return end
  if fight then return end   -- the meter is hidden in a fight; the next fight's end reads what is left
  if yes((try(InCombatLockdown))) then
    if tries < 5 then later(2, function() readMeter(rec, tok, tries + 1) end, "damage meter") end
    return
  end
  wantRead[rec] = nil
  current = "damage meter"
  local ids = sessionIDs()
  local parts = 0
  if ids and meterSeen then
    for _, id in ipairs(ids) do
      if id > meterSeen then
        meterSeen = id
        local got = readSession(rec,
          function(kind) return M.GetCombatSessionFromID(id, kind) end,
          function(...) return M.GetCombatSessionSourceFromID(id, ...) end)
        if got then parts = parts + 1 end
      end
    end
    if parts > 0 then rec.meter = "ok" end
  else
    local got = readSession(rec,
      function(kind) return M.GetCombatSessionFromType(S.Current, kind) end,
      function(...) return M.GetCombatSessionSourceFromType(S.Current, ...) end)
    if got then parts = 1; rec.meter = (rec.resets and "ok (last part only)") or "ok" end
  end
  if parts > 0 then rec.meter_parts = (rec.meter_parts or 0) + parts end
  rec.meter = rec.meter or "no numbers"
end

-- At login: the sessions already there belong to earlier play.
local function meterStart()
  local ids = sessionIDs()
  meterSeen = ids and (ids[#ids] or 0) or nil
end

-- ---------- score with every player you fought (kills, deaths, duels) ----------
-- chars[me].score["First Surname"] = { w = your wins, l = their wins, dw/dl = of which duels,
--   lastW = when you last beat them, lastL = when they last beat you, c, lv, g }
-- A win: your killing blow on them, or a duel you won. A loss: they killed you (the meter's killing
-- hit, else the only enemy who hurt you, else the only enemy in the fight), or a duel you lost.
-- Built from the saved records at login, then kept up to date. Shown on the tooltip, above the target
-- frame and on nameplates, coloured by how long ago you last beat them (so a player you just killed is
-- easy to spare).
local SCORE_V = 2
local scoreUI = {}   -- filled below: refresh functions for target frame and nameplates

local function fullName(p)
  if type(p) ~= "table" or not p.n then return nil end
  if p.rl and not p.n:find(" ") then return p.n .. " " .. p.rl end
  return p.n
end

local function scoreTable()
  local c = db and myKey and db.chars[myKey]
  if not c then return nil end
  c.score = c.score or {}
  return c.score
end

-- The score of a player by full name, or by first name when only that is known (duel messages).
local function scoreFind(name)
  local S = scoreTable()
  if not (S and name) then return nil end
  if S[name] then return S[name], name end
  if not name:find(" ") then
    -- only when one known player has that first name: two players called Tom can't be told apart
    local hit, hitKey
    for k, s in pairs(S) do
      if k:match("^(%S+)") == name then
        if hit then return nil end
        hit, hitKey = s, k
      end
    end
    return hit, hitKey
  end
end

local function scoreAdd(name, win, duel, t, info)
  local S = scoreTable()
  if not (S and name) then return end
  local s, key = scoreFind(name)
  if not s then key = name; s = { w = 0, l = 0 }; S[key] = s end
  if win then
    s.w = s.w + 1
    if duel then s.dw = (s.dw or 0) + 1 end
    s.lastW = math.max(s.lastW or 0, t)
  else
    s.l = s.l + 1
    if duel then s.dl = (s.dl or 0) + 1 end
    s.lastL = math.max(s.lastL or 0, t)
  end
  if type(info) == "table" then
    s.c = info.c or s.c
    s.lv = info.l or s.lv
    s.g = info.g or s.g
  end
end

-- Who killed you in a fight record: the meter's killing hit, else the one enemy who hurt you, else the
-- one enemy there. nil when it can't be told.
local function killerOf(rec)
  local list = rec.enemies or {}
  if rec.killed_by then
    for _, p in ipairs(list) do
      if rec.killed_by == p.n or rec.killed_by == fullName(p) then return p end
    end
  end
  local hurt
  for _, p in ipairs(list) do
    if (p.dmg_to_me or 0) > 0 then
      if hurt then hurt = false break end
      hurt = p
    end
  end
  if hurt then return hurt end
  if #list == 1 then return list[1] end
end

-- "First-Surname", "First Surname" and "First" all name yourself. Your surname is the second name the
-- game gives for you (UnitName); your saved key (myKey) is only your first name, so it can't be used.
local function isMe(name)
  if not name then return false end
  local n = name:gsub("%-", " "):lower()
  local first, surname = try(UnitName, "player")
  first, surname = str(first) or me, str(surname)
  if n == (first or ""):lower() or n == (me or ""):lower() then return true end
  return surname ~= nil and n == (first .. " " .. surname):lower()
end

-- The winner and loser of a duel result message, and whether the loser fled; nil when it isn't one.
local function parseDuel(text)
  local a = DUEL_WINNER_KNOCKOUT and parse(text, DUEL_WINNER_KNOCKOUT)
  local fled = false
  if not a and DUEL_WINNER_RETREAT then
    a = parse(text, DUEL_WINNER_RETREAT)
    fled = a ~= nil
  end
  if not a then return nil end
  return (a[1] or ""):gsub("%-", " "), ((a[2] or ""):gsub("%-", " ")), fled
end

-- From the records (at login, once per score version): every kill by you, every PvP death, every duel.
local function scoreRebuild()
  local c = db.chars[myKey]
  if c.scoreV == SCORE_V and c.score then return end
  c.score = {}
  for _, e in ipairs(c.events or {}) do
    if e.k == "kill" and (e.by == "me" or e.by == nil) and type(e.victim) == "table" then
      scoreAdd(fullName(e.victim), true, false, e.t or 0, e.victim)
    elseif e.k == "pvp_fight" and e.died and not e.duel then
      local p = killerOf(e)
      if p then scoreAdd(fullName(p), false, false, e.t or 0, p) end
    elseif e.k == "duel" and e.winner and e.loser then
      if e.won then scoreAdd(e.loser, true, true, e.t or 0) else scoreAdd(e.winner, false, true, e.t or 0) end
    elseif e.k == "duel_unread" and e.text then
      -- a result older versions could not tell was yours: read it again
      local w, l = parseDuel(e.text)
      if w and isMe(w) then scoreAdd(l, true, true, e.t or 0)
      elseif l and isMe(l) then scoreAdd(w, false, true, e.t or 0) end
    end
  end
  c.scoreV = SCORE_V
end

-- After a fight in which you died: score the killer once the meter had its say.
local function scoreDeath(rec)
  if not (rec and rec.died) or rec.duel or rec.scored then return end
  local p = killerOf(rec)
  if p then
    rec.scored = true
    scoreAdd(fullName(p), false, false, rec.t or time(), p)
    if scoreUI.refresh then scoreUI.refresh() end
  end
end

local function ago(sec)
  if sec < 3600 then return math.max(1, math.floor(sec / 60)) .. "m" end
  if sec < 86400 then return math.floor(sec / 3600) .. "h" end
  return math.floor(sec / 86400) .. "d"
end

-- How fresh your last win over them is: red under 1 hour (you just killed them: maybe let them be),
-- orange under 1 day, yellow under 1 week, white older; grey when you never beat them.
local function freshColor(s)
  if db and db.settings.scoreWhere and db.settings.scoreWhere.color == false then return "ffffffff" end
  if not s.lastW then return "ff9d9d9d" end
  local a = time() - s.lastW
  if a < 3600 then return "ffff3b30" elseif a < 86400 then return "ffff9500" elseif a < 7 * 86400 then return "ffffd60a" end
  return "ffffffff"
end

-- "2-1" (you first) and "killed 12m ago" / "you died 3h ago" for a score.
local function scoreText(s)
  local col = freshColor(s)
  local main = "|c" .. col .. s.w .. "-" .. s.l .. "|r"
  local note
  if s.lastW and (not s.lastL or s.lastW >= s.lastL) then
    note = "|c" .. col .. "killed " .. ago(time() - s.lastW) .. " ago|r"
  elseif s.lastL then
    note = "|cff9d9d9dbeat you " .. ago(time() - s.lastL) .. " ago|r"
  end
  return main, note
end

local function scoreForUnit(unit, where)
  if not (db and db.settings.showScore) then return nil end
  if where and db.settings.scoreWhere and db.settings.scoreWhere[where] == false then return nil end
  local p = unitInfo(unit)
  if not p or p.n == me then return nil end
  -- every other player has a score, 0-0 until you fight or duel them. With a surname known, only that
  -- exact player counts: "Tom Ash" never shows the score of "Tom Reed".
  local full = fullName(p)
  if full and full:find(" ") then return (scoreFind(full)) or { w = 0, l = 0 } end
  return (scoreFind(p.n)) or { w = 0, l = 0 }
end

-- Tooltip: one line under the player's name when you have a score with them.
do
  local function onTooltip(tt)
    if tt ~= GameTooltip then return end
    local ok, _, unit = pcall(tt.GetUnit, tt)
    unit = ok and str(unit)
    if not unit then return end
    local s = scoreForUnit(unit, "tooltip")
    if not s then return end
    local main, note = scoreText(s)
    local duel = ((s.dw or 0) + (s.dl or 0) > 0) and ("  |cff9d9d9d(duels " .. (s.dw or 0) .. "-" .. (s.dl or 0) .. ")|r") or ""
    tt:AddLine("|cffd4af37Score|r  " .. main .. "  " .. (note or "") .. duel)
    tt:Show()
  end
  local ok = pcall(function()
    if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall and Enum and Enum.TooltipDataType then
      TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Unit, function(tt)
        local ok2, err = pcall(onTooltip, tt)
        if not ok2 then report("score tooltip", err) end
      end)
    else
      GameTooltip:HookScript("OnTooltipSetUnit", function(tt) pcall(onTooltip, tt) end)
    end
  end)
  if not ok then regFailed[#regFailed + 1] = "score tooltip" end
end

-- A badge above the target frame's portrait.
local badge
local function targetBadge()
  if not badge then
    local parent = TargetFrame
    if not parent then return end
    local anchor = (TargetFrame.TargetFrameContainer and TargetFrame.TargetFrameContainer.Portrait) or TargetFramePortrait or TargetFrame
    badge = CreateFrame("Frame", nil, parent)
    badge:SetSize(90, 34)
    badge:SetPoint("BOTTOM", anchor, "TOP", 0, 4)
    badge:SetFrameStrata("HIGH")
    badge.main = badge:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    badge.main:SetPoint("TOP")
    badge.note = badge:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    badge.note:SetPoint("TOP", badge.main, "BOTTOM", 0, -1)
  end
  local s = yes((try(UnitIsPlayer, "target"))) and scoreForUnit("target", "target")
  if not s then badge:Hide() return end
  local main, note = scoreText(s)
  badge.main:SetText(main)
  badge.note:SetText(note or "")
  badge:Show()
end

-- A small score above every nameplate of a player you have a score with.
local plates = {}
local function plateScore(unit)
  local NP = C_NamePlate
  if not (NP and NP.GetNamePlateForUnit) then return end
  local plate = try(NP.GetNamePlateForUnit, unit)
  if not plate then return end
  local fs = plates[plate]
  local s = yes((try(UnitIsPlayer, unit))) and scoreForUnit(unit, "plates")
  if s and s.w + s.l == 0 then s = nil end   -- plates only for players you have fought (no 0-0 crowd)
  if not s then if fs then fs:Hide() end return end
  if not fs then
    fs = plate:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    fs:SetPoint("BOTTOM", plate, "TOP", 0, 2)
    plates[plate] = fs
  end
  local main = scoreText(s)
  fs:SetText(main)
  fs:Show()
end
local function plateHide(unit)
  local NP = C_NamePlate
  local plate = NP and NP.GetNamePlateForUnit and try(NP.GetNamePlateForUnit, unit)
  if plate and plates[plate] then plates[plate]:Hide() end
end

scoreUI.refresh = function()
  pcall(targetBadge)
  for i = 1, MAX_PLATES do
    local u = "nameplate" .. i
    if yes((try(UnitExists, u))) then pcall(plateScore, u) end
  end
end
scoreUI.target = function() local ok, err = pcall(targetBadge); if not ok then report("score badge", err) end end
scoreUI.plate = function(u) local ok, err = pcall(plateScore, u); if not ok then report("score nameplate", err) end end
scoreUI.plateGone = function(u) pcall(plateHide, u) end

local function finishFight()
  if ticker then ticker:Cancel(); ticker = nil end
  local f = fight
  fight = nil
  if not f or not next(f.enemies) then return end
  local function arr(set, src)
    local t = {}
    for _, p in pairs(set) do
      local how = {}
      for h in pairs(p.how) do how[#how + 1] = h end
      table.sort(how)
      p.how = table.concat(how, ",")
      t[#t + 1] = p
      remember(p, src)
    end
    return #t > 0 and t or nil
  end
  local enemies, allies = arr(f.enemies, "pvp_enemy"), arr(f.allies, "pvp_ally")
  local kills = #f.kills > 0 and f.kills or nil
  local rec = continuedFight(f, enemies)
  if rec then
    -- The same fight after a reset: one record, from the first start to this end.
    rec.resets = (rec.resets or 0) + 1
    rec.enemies = mergePeople(rec.enemies, enemies)
    rec.allies = mergePeople(rec.allies, allies)
    for _, k in ipairs(kills or {}) do
      rec.kills = rec.kills or {}
      rec.kills[#rec.kills + 1] = k
    end
    if f.hk > 0 then rec.hk = (rec.hk or 0) + f.hk end
    if f.died then rec.died = true end
    rec.t, rec.d = time(), date("%Y-%m-%d %H:%M:%S")
    rec.dur = rec.t - (rec.start or f.start)
  else
    rec = add("pvp_fight", {
      start = f.start, dur = time() - f.start, enemies = enemies, allies = allies,
      kills = kills, hk = f.hk > 0 and f.hk or nil, died = f.died, duel = f.duel,
    })
  end
  if rec then
    local tok = {}
    wantRead[rec] = tok
    later(1.5, function() readMeter(rec, tok, 0) end, "damage meter")
    later(4, function() scoreDeath(rec) end, "score")
  end
end

local lastHK
local function lifetimeHK() return num((try(GetPVPLifetimeStats))) end

-- ---------- battlegrounds and instances ----------
local bg, inst

local function charRec() return db and myKey and db.chars[myKey] end

local function readBoard()
  local rows = {}
  local n = num((try(GetNumBattlefieldScores))) or 0
  local myGUID = str((try(UnitGUID, "player")))
  local P = C_PvP
  for i = 1, math.min(n, MAX_SCORE) do
    local r
    local info = P and P.GetScoreInfo and try(P.GetScoreInfo, i)
    if type(info) == "table" then
      r = { n = str(info.name), c = str(info.classToken), r = str(info.raceName), team = num(info.faction),
            kb = num(info.killingBlows), hk = num(info.honorableKills), de = num(info.deaths),
            hon = num(info.honorGained), dmg = num(info.damageDone), heal = num(info.healingDone) }
      local g = str(info.guid)
      if g and myGUID and g == myGUID then r.me = true end
    else
      local name, kb, hk, de, hon, team, _, race, _, cls = try(GetBattlefieldScore, i)
      r = { n = str(name), kb = num(kb), hk = num(hk), de = num(de), hon = num(hon), team = num(team),
            r = str(race), c = str(cls) }
    end
    if r.n then
      if r.n == me or r.n == myKey then r.me = true end
      rows[#rows + 1] = r
      if not r.me then
        local nm, rl = r.n:match("^(.-)%-(.+)$")
        remember({ n = nm or r.n, rl = rl, c = r.c, f = r.team == 0 and "Horde" or r.team == 1 and "Alliance" or nil }, "bg")
      end
    end
  end
  return rows, n
end

local function bgLook()
  local iname, ikind = instanceNow()
  local name = ikind == "pvp" and iname or nil
  if bg and bg.n ~= name then
    if not bg.written then add("bg_left", { bg = bg.n, start = bg.start, note = "left before the end was recorded" }) end
    bg = nil
    charRec().bgNow = nil
  end
  if name and not bg then
    bg = { n = name, start = time(), side = str((try(UnitFactionGroup, "player"))) }
    charRec().bgNow = bg
    add("bg_enter", { bg = name, side = bg.side })
  end
end

local function bgEnd(winner, duration)
  if not bg then bgLook() end
  if not bg or bg.done then return end
  bg.done = true
  local w = num(winner)
  local side = bg.side
  local mine = num((try(GetBattlefieldArenaFaction))) or (side == "Horde" and 0) or (side == "Alliance" and 1) or nil
  local out
  if w and mine then out = (w == mine) and "win" or (w == 1 - mine) and "loss" or "draw" end
  local dur = num(duration)
  shoot("bg_end", true, 2.5)
  try(RequestBattlefieldScoreData)
  later(4, function()
    if not bg or bg.written then return end
    local rows, total = readBoard()
    add("bg_end", { bg = bg.n, start = bg.start, dur = dur, winner = w, out = out, side = side,
                    score = #rows > 0 and rows or nil, score_rows = total, score_readable = #rows })
    bg.written = true
  end, "bg scoreboard")
end

local function instLook()
  local iname, ikind = instanceNow()
  local name = (ikind and ikind ~= "pvp") and iname or nil
  if inst and inst ~= name then
    add("instance_exit", { left = inst })
    inst = nil
    charRec().instNow = nil
  end
  if name and not inst then
    inst = name
    charRec().instNow = name
    add("instance_enter", { kind = ikind, group = names(roster) })
  end
end

-- ---------- bosses ----------
local boss, bossKilled = nil, {}

local function bossKill(id, name, e)
  if id and bossKilled[id] and time() - bossKilled[id] < 30 then return end
  if id then bossKilled[id] = time() end
  e.boss, e.id, e.group = name, id, names(roster)
  add("boss_kill", e)
  shoot("boss_kill", true, 1.2)
end

-- ---------- loot ----------
local COLOR_Q = { ["9d9d9d"] = 0, ffffff = 1, ["1eff00"] = 2, ["0070dd"] = 3, a335ee = 4, ff8000 = 5, e6cc80 = 6 }
local function linkQuality(link)
  local q = link:match("|cnIQ(%d)")
  if q then return tonumber(q) end
  local hex = link:match("|c%x%x(%x%x%x%x%x%x)")
  return hex and COLOR_Q[hex:lower()]
end

-- ---------- events ----------
local H = {}

-- The game's own combat log file (<WoW>/Logs/WoWCombatLog-*.txt, what /combatlog writes and Warcraft Logs
-- reads). Add-ons can't read the combat log in game on this client, but the game can still write it to a
-- file; the journal reads that file afterwards for hit-by-hit numbers. The game turns it off at every
-- logout, so it is turned on again at every login (setting "combatLog").
local combatLogState = "not checked yet"
local function startCombatLog()
  if not db then return end
  if type(LoggingCombat) ~= "function" then combatLogState = "not in this game version" return end
  local okNow, isOn = pcall(LoggingCombat)
  isOn = okNow and yes(isOn)
  if not db.settings.combatLog then
    if isOn then pcall(LoggingCombat, false) end
    combatLogState = "off (setting)"
    return
  end
  if isOn then combatLogState = "on" return end
  local ok, err = pcall(LoggingCombat, true)
  local ok2, now = pcall(LoggingCombat)
  combatLogState = (ok and ok2 and yes(now)) and "on" or ("could not be turned on: " .. tostring(ok and now or err))
  add("combatlog", { state = combatLogState })
end

-- The game's own PvP statistics (the achievement panel's Statistics tab, where this client has one):
-- every statistic whose name mentions killing blows or honorable kills, e.g. "Total Killing Blows".
-- Found by name, so no statistic numbers are guessed. Kept in chars[me].stats = { name = value }.
local statsState = "not read yet"
local function readStats()
  if not db then return end
  if type(GetStatisticsCategoryList) ~= "function" or type(GetStatistic) ~= "function" then
    statsState = "this game version has no statistics"
    return
  end
  local cats = try(GetStatisticsCategoryList)
  if type(cats) ~= "table" then statsState = "statistics unreadable" return end
  local out, n = {}, 0
  for _, cat in ipairs(cats) do
    local count = num((try(GetCategoryNumAchievements, cat))) or 0
    for i = 1, count do
      local id, name = try(GetAchievementInfo, cat, i)
      id, name = num(id), str(name)
      if id and name and (name:lower():find("killing blow") or name:lower():find("honorable kill")) then
        local v = try(GetStatistic, id)
        v = str(v) or (num(v) and tostring(num(v)))
        if v then
          out[name] = tonumber((v:gsub("[^%d]", ""))) or v
          n = n + 1
        end
      end
    end
  end
  local c = db.chars[myKey]
  if n > 0 then c.stats, c.statsAt = out, date("%Y-%m-%d %H:%M:%S") end
  statsState = n > 0 and (n .. " found") or "no killing blow statistics in this game version"
end

H.PLAYER_LOGIN = function()
  AdventureJournalChronicleDB = type(AdventureJournalChronicleDB) == "table" and AdventureJournalChronicleDB or {}
  db = AdventureJournalChronicleDB
  db.v = 1
  db.settings = type(db.settings) == "table" and db.settings or {}
  if db.settings.shots == nil then db.settings.shots = true end
  db.settings.shot = type(db.settings.shot) == "table" and db.settings.shot or {}
  if db.settings.loginLine == nil then db.settings.loginLine = true end
  if db.settings.combatLog == nil then db.settings.combatLog = true end
  if db.settings.showScore == nil then db.settings.showScore = true end
  -- chatV: chat became on by default (0.6.1); 0.6.0 had saved it off without asking, so turn it on once.
  local chatNew = db.settings.chatV ~= 1
  if chatNew then db.settings.chat = true; db.settings.chatV = 1 end
  db.settings.scoreWhere = type(db.settings.scoreWhere) == "table" and db.settings.scoreWhere or {}
  db.chars = db.chars or {}
  db.people = db.people or {}
  me = str((try(UnitName, "player"))) or "player"
  local realm = str((try(GetNormalizedRealmName)))
  myKey = realm and (me .. "-" .. realm) or me
  db.chars[myKey] = db.chars[myKey] or { events = {} }
  local c = db.chars[myKey]
  local _, cls = try(UnitClass, "player")
  add("login", { level = num((try(UnitLevel, "player"))), class = str(cls), addon = VERSION })
  lastHK = lifetimeHK()
  local okS, errS = pcall(scoreRebuild)
  if not okS then report("score", errS) end
  local okM, errM = pcall(meterStart)
  if not okM then report("damage meter", errM) end
  -- A /reload inside a battleground or dungeon keeps the one in progress.
  local iname, ikind = instanceNow()
  if type(c.bgNow) == "table" and ikind == "pvp" and c.bgNow.n == iname then bg = c.bgNow else c.bgNow = nil end
  if c.instNow and ikind and ikind ~= "pvp" and c.instNow == iname then inst = c.instNow else c.instNow = nil end
  if chatNew then
    say("now also keeps the chat you see (say, yell, emotes, party, raid, guild; never whispers or public " ..
      "channels) so your journal can tell who said what. It stays on your computer and in your private journal; " ..
      "nobody else sees it, not even on a shared journal page or website. Turn it off: /ac chat off")
  end
  if db.settings.loginLine then say(VERSION .. " is recording" .. (db.settings.chat and ", chat too" or "") .. ". Options: /ac") end
end

H.PLAYER_LOGOUT = function()
  finishFight()
  pcall(readStats)
  add("logout")
end

H.PLAYER_ENTERING_WORLD = function()
  later(1.5, function() bgLook(); instLook(); scanGroup() end, "entering world")
  later(2, startCombatLog, "combat log")
  later(6, readStats, "statistics")
end

H.ZONE_CHANGED_NEW_AREA = function()
  later(1, function() bgLook(); instLook() end, "zone change")
end

H.GROUP_ROSTER_UPDATE = function() later(0.5, scanGroup, "group") end

H.PLAYER_REGEN_DISABLED = function() startFight() end
H.PLAYER_REGEN_ENABLED = function() finishFight() end
H.PLAYER_TARGET_CHANGED = function()
  scoreUI.target()
  if fight then scanUnit("target") end
  local p = unitInfo("target")
  if p then remember(p, "target") end
end
H.NAME_PLATE_UNIT_ADDED = function(unit)
  unit = str(unit)
  if not unit then return end
  if fight then scanUnit(unit) end
  scoreUI.plate(unit)
end
H.NAME_PLATE_UNIT_REMOVED = function(unit) unit = str(unit); if unit then scoreUI.plateGone(unit) end end

H.PARTY_KILL = function(attacker, target)
  local victimGUID = str(target)
  if not victimGUID or not victimGUID:find("^Player%-") then return end
  local _, cls, _, race, _, name, realm = try(GetPlayerInfoByGUID, victimGUID)
  name = str(name)
  if not name then return end
  local victim = { n = name, rl = str(realm), c = str(cls), r = str(race) }
  local by
  local a = str(attacker)
  if a and a == str((try(UnitGUID, "player"))) then
    by = "me"
  elseif a then
    local _, _, _, _, _, an = try(GetPlayerInfoByGUID, a)
    by = str(an)
  end
  add("kill", { victim = victim, by = by, ev = "party_kill" })
  remember(victim, "killed")
  if fight then fight.kills[#fight.kills + 1] = { victim = keyOf(victim), by = by } end
  if by == "me" then
    shoot("killing_blow", false, 0.4)
    scoreAdd(fullName(victim), true, false, time(), victim)
    scoreUI.refresh()
  end
end

H.CHAT_MSG_COMBAT_HONOR_GAIN = function(text)
  text = str(text)
  if not text then return end
  local a = COMBATLOG_HONORGAIN and parse(text, COMBATLOG_HONORGAIN)
  if a then
    add("honor", { victim = a[1], rank = a[2], honor = tonumber(a[3]), ev = "honor_message" })
    return
  end
  a = COMBATLOG_HONORGAIN_NO_RANK and parse(text, COMBATLOG_HONORGAIN_NO_RANK)
  if a then add("honor", { victim = a[1], honor = tonumber(a[2]), ev = "honor_message" }) end
end

H.PLAYER_PVP_KILLS_CHANGED = function()
  local n = lifetimeHK()
  if n and lastHK then
    if n > lastHK then
      add("hk", { n = n - lastHK, total = n })
      if fight then fight.hk = fight.hk + (n - lastHK) end
      shoot("honor_kill", false, 0.4)
    end
  elseif not n then
    add("hk", { note = "the counter could not be read" })
    shoot("honor_kill", false, 0.4)
  end
  lastHK = n or lastHK
end

H.PLAYER_DEAD = function()
  local enemies
  if fight then
    fight.died = true
    scanFight()
    for k, p in pairs(fight.enemies) do
      if p.how.targeting_you then enemies = enemies or {}; enemies[#enemies + 1] = k end
    end
  end
  add("death", { enemies_targeting_you = enemies })
  -- Killed in a fight with enemy players: a picture of the moment (not for a mob or a fall).
  if fight and next(fight.enemies) then shoot("pvp_death", true, 0.3) end
end

H.DUEL_REQUESTED = function(name)
  duel = { from = str(name), t = time() }
  add("duel_request", { from = duel.from })
end
-- When a duel ends the game sends its result as a system message ("A has defeated B in a duel"),
-- just before or after DUEL_FINISHED. A duel whose result could not be read still leaves a trace: a
-- "duel_unread" record says why (the message was hidden from add-ons, or worded differently), so the
-- next fix is made from the record, not a guess.
local duelGot, duelNote = 0, nil   -- when your last duel result was read; why the last one was not
local function noteDuel(why, text) duelNote = { t = time(), why = why, text = text } end
H.DUEL_FINISHED = function()
  local fin = time()
  local from = duel and duel.from
  later(2, function() duel = nil end)
  later(4, function()
    if duelGot >= fin - 10 then return end
    local n = duelNote and duelNote.t >= fin - 10 and duelNote or {}
    add("duel_unread", { why = n.why or "no result message", text = n.text, from = from })
  end)
end

H.CHAT_MSG_SYSTEM = function(text)
  local raw = text
  text = str(text)
  if not text then
    if raw ~= nil and (duel or fight) then noteDuel("result message hidden from add-ons") end
    return
  end
  local winner, loser, fled = parseDuel(text)
  if not winner then
    if text:lower():find("duel") then noteDuel("result not understood", text) end
    return
  end
  local won = isMe(winner)
  if not won and not isMe(loser) then   -- someone else's duel nearby
    noteDuel("result names neither side as you", text)
    return
  end
  duelGot = time()
  if fight then fight.duel = true end   -- a duel you challenged to has no DUEL_REQUESTED: mark it now
  add("duel", { winner = winner, loser = loser, won = won, fled = fled or nil })
  if won then scoreAdd(loser, true, true, time()) else scoreAdd(winner, false, true, time()) end
  scoreUI.refresh()
  shoot("duel_end", true, 0.5)
end

-- ---------- chat you witness (setting "chat": on by default, /ac chat off) ----------
-- Say, yell, emotes, party, raid, instance, guild and officer lines, as they reach your chat. Never
-- whispers, never public channels (General, Trade, ...). Kept apart from the events, in
-- chars[...].chat = { { t, d, ch, n sender, m text, lang, z, sz }, ... }, the oldest dropped past MAX_CHAT.
local MAX_CHAT, CHAT_TRIM = 20000, 2000
local CHAT_KINDS = {
  CHAT_MSG_SAY = "say", CHAT_MSG_YELL = "yell", CHAT_MSG_EMOTE = "emote", CHAT_MSG_TEXT_EMOTE = "emote",
  CHAT_MSG_PARTY = "party", CHAT_MSG_PARTY_LEADER = "party", CHAT_MSG_RAID = "raid",
  CHAT_MSG_RAID_LEADER = "raid", CHAT_MSG_RAID_WARNING = "raid_warning",
  CHAT_MSG_INSTANCE_CHAT = "instance", CHAT_MSG_INSTANCE_CHAT_LEADER = "instance",
  CHAT_MSG_GUILD = "guild", CHAT_MSG_OFFICER = "officer",
}
local chatCount = 0
local function chatLine(event, text, sender, lang)
  if not db.settings.chat then return end
  text = str(text)
  if not text then return end
  local c = db.chars[myKey]
  c.chat = type(c.chat) == "table" and c.chat or {}
  local list = c.chat
  list[#list + 1] = {
    t = time(), d = date("%Y-%m-%d %H:%M:%S"), ch = CHAT_KINDS[event], n = str(sender), m = text,
    lang = str(lang), z = str((try(GetRealZoneText))), sz = str((try(GetSubZoneText))),
  }
  chatCount = chatCount + 1
  if #list > MAX_CHAT then
    local keep = {}
    for i = CHAT_TRIM + 1, #list do keep[#keep + 1] = list[i] end
    c.chat = keep
  end
end
for event in pairs(CHAT_KINDS) do
  H[event] = function(text, sender, lang) chatLine(event, text, sender, lang) end
end

H.PVP_MATCH_COMPLETE = function(winner, duration) bgEnd(winner, duration) end
H.UPDATE_BATTLEFIELD_STATUS = function() later(1, bgLook, "bg status") end

H.ENCOUNTER_START = function(id, name)
  boss = { id = num(id), n = str(name), start = time() }
end
H.ENCOUNTER_END = function(id, name, diff, size, success)
  id, name = num(id), str(name)
  local e = { diff = num(diff), size = num(size) }
  if boss and boss.id and boss.id == id then e.dur = time() - boss.start end
  boss = nil
  if plain(success) and (success == 1 or success == true) then
    bossKill(id, name, e)
  else
    e.boss, e.id, e.group = name, id, names(roster)
    add("wipe", e)
  end
end
H.BOSS_KILL = function(id, name) bossKill(num(id), str(name), { ev = "boss_kill_event" }) end

H.PLAYER_LEVEL_UP = function(level) add("level", { level = num(level) }) end

H.CHAT_MSG_LOOT = function(text)
  text = str(text)
  if not text then return end
  local a = LOOT_ITEM_SELF_MULTIPLE and parse(text, LOOT_ITEM_SELF_MULTIPLE)
  if not a and LOOT_ITEM_SELF then a = parse(text, LOOT_ITEM_SELF) end
  if not a or not a[1] then return end
  local link = a[1]
  local q = num((select(3, try(GetItemInfo, link)))) or linkQuality(link)
  if not q or q < 4 then return end   -- epic, legendary, artifact
  add("loot", { item = link:match("%[(.-)%]") or link, q = q, count = tonumber(a[2]) })
  if q >= 4 then shoot("epic_loot", true, 0.8) end
end

H.SCREENSHOT_SUCCEEDED = function()
  local reason = "manual"
  if pendingShot and GetTime() - pendingShot.at < 5 then reason = pendingShot.reason end
  pendingShot = nil
  local e = { reason = reason, group = names(roster), nearby = nearby() }
  local t = unitInfo("target")
  if t then
    e.target = t
  elseif yes((try(UnitExists, "target"))) then
    e.target_npc = str((try(UnitName, "target")))
  end
  add("shot", e)
end
H.SCREENSHOT_FAILED = function() add("shot_failed", { reason = pendingShot and pendingShot.reason }); pendingShot = nil end

-- ---------- wiring ----------
local frame = CreateFrame("Frame")
frame:SetScript("OnEvent", function(_, event, ...)
  fired[event] = (fired[event] or 0) + 1
  current = event
  local h = H[event]
  if not h then return end
  if event ~= "PLAYER_LOGIN" and not db then return end
  local ok, err = pcall(h, ...)
  if not ok then report(event, err) end
end)
for event in pairs(H) do
  local ok = pcall(frame.RegisterEvent, frame, event)
  if not ok then regFailed[#regFailed + 1] = event end
end
table.sort(regFailed)

-- ---------- status, test and recent records (shared by the options panel and /ac) ----------
local SHOT_KINDS = {
  { "boss_kill",    "A boss is killed (dungeon or raid)" },
  { "bg_end",       "A battleground ends (scoreboard on screen)" },
  { "killing_blow", "You land the killing blow on an enemy player" },
  { "honor_kill",   "You get an honorable kill in the open world" },
  { "duel_end",     "One of your duels ends" },
  { "epic_loot",    "You loot an epic or legendary item" },
  { "pvp_death",    "An enemy player kills you" },
}

local function summary(e)
  local bits = { e.d or "?", e.k or "?" }
  local function who(p)
    if type(p) ~= "table" then return tostring(p) end
    return (p.n or "?") .. (p.l and (" " .. p.l) or "") .. (p.c and (" " .. p.c) or "")
  end
  if e.who then bits[#bits + 1] = who(e.who) end
  if e.victim then bits[#bits + 1] = who(e.victim) end
  if e.boss then bits[#bits + 1] = e.boss end
  if e.bg then bits[#bits + 1] = e.bg .. (e.out and (" " .. e.out) or "") end
  if e.enemies then bits[#bits + 1] = #e.enemies .. " enemies" end
  if e.resets then bits[#bits + 1] = e.resets .. " reset" .. (e.resets > 1 and "s" or "") end
  if e.reason then bits[#bits + 1] = e.reason end
  if e.item then bits[#bits + 1] = e.item end
  if e.winner and e.loser then bits[#bits + 1] = e.winner .. " beat " .. e.loser end
  if e.z then bits[#bits + 1] = "(" .. e.z .. ")" end
  return table.concat(bits, "  ")
end

local function statusLines()
  local lines = {}
  local people = 0
  for _ in pairs(db.people) do people = people + 1 end
  lines[#lines + 1] = "Records for " .. myKey .. ": " .. #db.chars[myKey].events ..
      "     Players known: " .. people .. "     Errors: " .. errors
  lines[#lines + 1] = "Chat for the journal: " .. (db.settings.chat and ("on, " .. chatCount .. " lines this session") or "off (/ac chat on to keep it)")
  lines[#lines + 1] = "Combat log file: " .. combatLogState .. "     Statistics: " .. statsState
  local st = db.chars[myKey].stats
  if st then
    local parts = {}
    for k, v in pairs(st) do parts[#parts + 1] = k .. " " .. tostring(v) end
    table.sort(parts)
    lines[#lines + 1] = table.concat(parts, ", ")
  end
  if lastError then lines[#lines + 1] = "|cffff5555Last error:|r " .. lastError end
  if #regFailed > 0 then lines[#lines + 1] = "Not in this game version: " .. table.concat(regFailed, ", ") end
  local seen = {}
  for ev in pairs(H) do seen[#seen + 1] = ev end
  table.sort(seen)
  local parts = {}
  for _, ev in ipairs(seen) do
    if fired[ev] then
      parts[#parts + 1] = ev .. " " .. fired[ev] .. (secrets[ev] and (" (" .. secrets[ev] .. " hidden)") or "")
    end
  end
  lines[#lines + 1] = "Game events seen: " .. (#parts > 0 and table.concat(parts, ", ") or "none yet")
  return lines
end

local function runTest()
  local out = {}
  local t = unitInfo("target")
  out[#out + 1] = "Test - target: " .. (t and (keyOf(t) .. ", class " .. tostring(t.c) .. ", level " ..
      tostring(t.l) .. ", guild " .. tostring(t.g)) or "no player targeted")
  local g = names(roster)
  out[#out + 1] = "Test - group: " .. (g and table.concat(g, ", ") or "none")
  local near = nearby()
  out[#out + 1] = "Test - players around you: " .. (near and #near or 0)
  out[#out + 1] = "Test - honorable kills counter: " .. tostring(lifetimeHK() or "hidden by the game")
  pendingShot = { reason = "test", at = GetTime() }
  local okShot, accepted = pcall(Screenshot)
  out[#out + 1] = "Test - screenshot: " .. ((okShot and accepted ~= false) and "taken" or ("failed " .. tostring(accepted)))
  return out
end

-- ---------- History page (Esc > Options > AddOns > Adventure Journal Chronicle > History) ----------
-- Everything recorded, newest first, in plain sentences: who you fought, who was in your group,
-- which dungeon and with whom, bosses, battlegrounds, duels, epic loot, levels.
local FILTERS = {
  { "All", nil },
  { "PvP", { pvp_fight = 1, kill = 1, duel = 1, duel_unread = 1, death = 1 } },
  { "Groups & dungeons", { group = 1, group_start = 1, join = 1, leave = 1, group_end = 1,
      instance_enter = 1, instance_exit = 1, boss_kill = 1, wipe = 1 } },
  { "Battlegrounds", { bg_enter = 1, bg_end = 1, bg_left = 1 } },
  { "Loot & levels", { loot = 1, level = 1 } },
}
local MAX_LINES = 400

local function classColored(text, cls)
  if cls then
    local ok, col = pcall(function() return C_ClassColor and C_ClassColor.GetClassColor(cls) end)
    if ok and col and col.WrapTextInColorCode then
      local ok2, s = pcall(col.WrapTextInColorCode, col, text)
      if ok2 and s then return s end
    end
  end
  return text
end

local function className(cls)
  if not cls then return nil end
  local n = LOCALIZED_CLASS_NAMES_MALE and LOCALIZED_CLASS_NAMES_MALE[cls]
  return n or (cls:sub(1, 1) .. cls:sub(2):lower())
end

-- "Victarian (Paladin 29, <Sojourn>)" in class color; a plain name string stays as it is.
local function person(p, short)
  if type(p) ~= "table" then return tostring(p or "?") end
  local name = classColored(p.n or "?", p.c)
  if short then return name end
  local bits = {}
  if p.c then bits[#bits + 1] = className(p.c) .. (p.l and (" " .. p.l) or "") elseif p.l then bits[#bits + 1] = "level " .. p.l end
  if p.g then bits[#bits + 1] = "<" .. p.g .. ">" end
  return #bits > 0 and (name .. " (" .. table.concat(bits, ", ") .. ")") or name
end

local function people(listOf, short)
  if type(listOf) ~= "table" or #listOf == 0 then return nil end
  local t = {}
  for _, p in ipairs(listOf) do t[#t + 1] = person(p, short) end
  return table.concat(t, ", ")
end

local function bareNames(listOf)   -- lists of plain "Name-Realm" strings
  if type(listOf) ~= "table" or #listOf == 0 then return nil end
  local t = {}
  for _, k in ipairs(listOf) do t[#t + 1] = (tostring(k):gsub("%-.*$", "")) end
  return table.concat(t, ", ")
end

local function where(e)
  local z = e.inst or e.z
  if not z then return "" end
  return "  |cff888888" .. z .. ((e.sz and not e.inst) and (", " .. e.sz) or "") .. "|r"
end

local QCOLOR = { [4] = "ffa335ee", [5] = "ffff8000", [6] = "ffe6cc80", [7] = "ff00ccff" }

-- One plain sentence for a record, or nil for records the history leaves out (login, honor lines...).
local function describe(e)
  local k = e.k
  if k == "pvp_fight" then
    local s = (e.duel and "Duel fight with " or "PvP fight with ") .. (people(e.enemies) or "?")
    local extra = {}
    if e.resets then extra[#extra + 1] = e.resets .. (e.resets == 1 and " reset" or " resets") end
    local dealt, taken = 0, 0
    for _, p in ipairs(e.enemies or {}) do
      dealt = dealt + (p.dmg_by_me or 0)
      taken = taken + (p.dmg_to_me or 0)
    end
    if dealt > 0 then extra[#extra + 1] = "you dealt " .. dealt end
    if taken > 0 then extra[#extra + 1] = "you took " .. taken end
    if e.kills then extra[#extra + 1] = #e.kills .. (#e.kills == 1 and " kill" or " kills") end
    if e.died then extra[#extra + 1] = "|cffff5555you died|r" .. (e.killed_by and (" (" .. e.killed_by .. ")") or "") end
    if e.dur and e.dur > 0 then extra[#extra + 1] = (e.dur >= 60 and (math.floor(e.dur / 60) .. " min") or (e.dur .. " s")) end
    if e.allies then extra[#extra + 1] = "with " .. people(e.allies, true) end
    return s .. (#extra > 0 and (" - " .. table.concat(extra, ", ")) or "") .. where(e)
  elseif k == "kill" then
    local v = person(e.victim)
    return ((e.by == "me" or not e.by) and "You killed " or (tostring(e.by):gsub("%-.*$", "") .. " killed ")) .. v .. where(e)
  elseif k == "duel" then
    return "Duel: " .. (e.winner or "?") .. " beat " .. (e.loser or "?") .. (e.fled and " (fled)" or "") .. where(e)
  elseif k == "duel_unread" then
    return "Duel ended, result not read (" .. (e.why or "?") .. ")" .. where(e)
  elseif k == "death" then
    local by = people(e.enemies_targeting_you, true)
    return "|cffff5555You died|r" .. (by and (" - enemies on you: " .. by) or "") .. where(e)
  elseif k == "group_start" or k == "group" then
    return "Group: " .. (people(e.members) or "?") .. where(e)
  elseif k == "join" then
    return person(e.who) .. " joined the group" .. where(e)
  elseif k == "leave" then
    return person(e.who, true) .. " left the group" .. where(e)
  elseif k == "group_end" then
    return "Group ended" .. (bareNames(e.members) and (" (" .. bareNames(e.members) .. ")") or "")
  elseif k == "instance_enter" then
    local g = bareNames(e.group)
    return "|cffffd100Entered " .. (e.inst or "?") .. "|r" .. (g and (" with " .. g) or " alone")
  elseif k == "instance_exit" then
    return "Left " .. (e.left or "?")
  elseif k == "boss_kill" then
    local g = bareNames(e.group)
    return "|cffffd100Boss killed: " .. (e.boss or "?") .. "|r" .. (g and (" with " .. g) or "") .. where(e)
  elseif k == "wipe" then
    return "Wipe on " .. (e.boss or "?") .. where(e)
  elseif k == "bg_enter" then
    return "Joined " .. (e.bg or "a battleground") .. (e.side and (" (" .. e.side .. ")") or "")
  elseif k == "bg_end" then
    local out = e.out == "win" and "|cff55ff55won|r" or e.out == "loss" and "|cffff5555lost|r" or e.out or "ended"
    return (e.bg or "Battleground") .. ": " .. out .. (e.score_rows and (" - " .. e.score_rows .. " players on the scoreboard") or "")
  elseif k == "bg_left" then
    return "Left " .. (e.bg or "a battleground") .. " before the end"
  elseif k == "level" then
    return "|cffffd100Reached level " .. tostring(e.level or "?") .. "|r" .. where(e)
  elseif k == "loot" and (e.q or 0) >= 4 then
    return "Looted |c" .. (QCOLOR[e.q] or "ffffffff") .. "[" .. tostring(e.item or "?") .. "]|r" ..
        ((e.count and e.count > 1) and (" x" .. e.count) or "") .. where(e)
  elseif k == "shot" and e.reason and e.reason ~= "test" then
    local t = e.target and person(e.target, true) or e.target_npc
    return "|cff888888Screenshot (" .. e.reason:gsub("_", " ") .. ")" .. (t and (", target " .. t) or "") .. "|r"
  end
  return nil
end

local hist = CreateFrame("Frame", "AdventureJournalChronicleHistory")
hist.name, hist.parent = "History", "Adventure Journal Chronicle"
local histBuilt, histText, histChild, histScroll, histFilter, filterButtons = false, nil, nil, nil, 1, {}
local histRefresh

local function histBuild()
  if histBuilt or not db then return end
  histBuilt = true
  local title = hist:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
  title:SetPoint("TOPLEFT", 16, -16)
  title:SetText("Adventure Journal Chronicle - History")
  local sub = hist:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
  sub:SetPoint("TOPLEFT", 16, -40)
  sub:SetText("Everything recorded for this character, newest first.")
  local x = 16
  for i, f in ipairs(FILTERS) do
    local b = CreateFrame("Button", nil, hist, "UIPanelButtonTemplate")
    local w = 30 + #f[1] * 7
    b:SetSize(w, 22)
    b:SetPoint("TOPLEFT", x, -60)
    b:SetText(f[1])
    b:SetScript("OnClick", function()
      histFilter = i
      local ok, err = pcall(histRefresh)
      if not ok then report("history", err) end
    end)
    filterButtons[i] = b
    x = x + w + 4
  end
  histScroll = CreateFrame("ScrollFrame", nil, hist, "UIPanelScrollFrameTemplate")
  histScroll:SetPoint("TOPLEFT", 16, -92)
  histScroll:SetPoint("BOTTOMRIGHT", -32, 12)
  histChild = CreateFrame("Frame", nil, histScroll)
  histChild:SetSize(600, 10)
  histScroll:SetScrollChild(histChild)
  histText = histChild:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
  histText:SetPoint("TOPLEFT", 0, 0)
  histText:SetJustifyH("LEFT")
  histText:SetJustifyV("TOP")
  if histText.SetSpacing then histText:SetSpacing(3) end
end

histRefresh = function()
  if not (histBuilt and db) then return end
  for i, b in ipairs(filterButtons) do
    if i == histFilter then b:LockHighlight() else b:UnlockHighlight() end
  end
  local w = histScroll:GetWidth()
  if w and w > 50 then histChild:SetWidth(w); histText:SetWidth(w - 4) else histText:SetWidth(600) end
  local only = FILTERS[histFilter][2]
  local events = db.chars[myKey].events
  local lines, day = {}, nil
  for i = #events, 1, -1 do
    if #lines >= MAX_LINES then break end
    local e = events[i]
    if not only or only[e.k] then
      local ok, s = pcall(describe, e)
      if ok and s then
        local d = type(e.d) == "string" and e.d:sub(1, 10) or "?"
        if d ~= day then
          day = d
          lines[#lines + 1] = (#lines > 0 and "\n" or "") .. "|cffd4af37" .. d .. "|r"
        end
        local hm = type(e.d) == "string" and e.d:sub(12, 16) or "--:--"
        lines[#lines + 1] = "|cffaaaaaa" .. hm .. "|r  " .. s
      end
    end
  end
  histText:SetText(#lines > 0 and table.concat(lines, "\n") or "Nothing here yet.")
  histChild:SetHeight(math.max(10, (histText:GetStringHeight() or 0) + 12))
end

local histSince = 0
hist:SetScript("OnShow", function()
  local ok, err = pcall(histBuild)
  if not ok then report("history", err) end
  ok, err = pcall(histRefresh)
  if not ok then report("history", err) end
end)
hist:SetScript("OnUpdate", function(_, elapsed)
  histSince = histSince + elapsed
  if histSince > 5 then histSince = 0; pcall(histRefresh) end
end)

-- ---------- options panel (Esc > Options > AddOns > Adventure Journal Chronicle) ----------
local panel = CreateFrame("Frame", "AdventureJournalChronicleOptions")
panel.name = "Adventure Journal Chronicle"
local category, built, refresh, lastTest = nil, false, nil, nil
local boxes, statusText, recentText = {}, nil, nil
-- Everything on the page sits in a scrolling area, so a long status or record list never runs off it.
local host = panel

local function label(font, text)
  local fs = host:CreateFontString(nil, "ARTWORK", font)
  fs:SetJustifyH("LEFT")
  fs:SetText(text or "")
  return fs
end

local function checkbox(x, y, text, get, set, sub)
  local cb = CreateFrame("CheckButton", nil, host, "UICheckButtonTemplate")
  cb:SetSize(24, 24)
  cb:SetPoint("TOPLEFT", x, y)
  cb.fs = label("GameFontHighlight", text)
  cb.fs:SetPoint("LEFT", cb, "RIGHT", 4, 1)
  cb.fs:SetWidth(560 - x)
  cb.get, cb.sub = get, sub
  cb:SetScript("OnClick", function(self)
    local ok, err = pcall(set, self:GetChecked() and true or false)
    if not ok then report("options", err) end
    pcall(refresh)
  end)
  boxes[#boxes + 1] = cb
  return cb
end

local function button(text, width, onClick)
  local b = CreateFrame("Button", nil, host, "UIPanelButtonTemplate")
  b:SetSize(width, 22)
  b:SetText(text)
  b:SetScript("OnClick", function()
    local ok, err = pcall(onClick)
    if not ok then report("options", err) end
    pcall(refresh)
  end)
  return b
end

local function build()
  if built or not db then return end
  built = true
  local scroll = CreateFrame("ScrollFrame", nil, panel, "UIPanelScrollFrameTemplate")
  scroll:SetPoint("TOPLEFT", 0, -4)
  scroll:SetPoint("BOTTOMRIGHT", -28, 4)
  host = CreateFrame("Frame", nil, scroll)
  host:SetSize(640, 800)
  scroll:SetScrollChild(host)
  panel.scroll = scroll
  local title = label("GameFontNormalLarge", "Adventure Journal Chronicle")
  title:SetPoint("TOPLEFT", 16, -16)
  local ver = label("GameFontDisableSmall", "version " .. VERSION)
  ver:SetPoint("LEFT", title, "RIGHT", 8, 0)
  local by = label("GameFontNormal", "Made by Kyuzo Valarei")
  by:SetTextColor(1, 0.486, 0.039)  -- druid orange (#FF7C0A)
  by:SetPoint("TOPRIGHT", host, "TOPRIGHT", -16, -19)
  local desc = label("GameFontHighlightSmall", "Keeps a diary of your adventures: who was in your group, " ..
      "battlegrounds and their scoreboard, PvP fights, kills, duels, boss kills, epic loot, and who was " ..
      "around for every screenshot. The game saves it when you /reload or log out.")
  desc:SetPoint("TOPLEFT", 16, -42)
  desc:SetWidth(600)

  local h1 = label("GameFontNormal", "Automatic screenshots")
  h1:SetPoint("TOPLEFT", 16, -84)
  checkbox(16, -104, "Take a screenshot at big moments",
    function() return db.settings.shots end, function(v) db.settings.shots = v end)
  local y = -130
  for _, kind in ipairs(SHOT_KINDS) do
    local key = kind[1]
    checkbox(44, y, kind[2],
      function() return db.settings.shot[key] ~= false end, function(v) db.settings.shot[key] = v end, true)
    y = y - 24
  end

  local note = label("GameFontDisableSmall", "PvP pictures: solo or in a party, every kill and every death. In a raid group or a battleground: up to 3 close together, then one every 2 minutes, so big fights do not flood your Screenshots folder.")
  note:SetPoint("TOPLEFT", 44, y - 2)
  note:SetWidth(560)
  y = y - 22
  local h2 = label("GameFontNormal", "Chat and combat log")
  h2:SetPoint("TOPLEFT", 16, y - 10)
  checkbox(16, y - 30, "Show a line in chat when you log in",
    function() return db.settings.loginLine end, function(v) db.settings.loginLine = v end)
  checkbox(16, y - 54, "Write the game's combat log file (Logs folder, like /combatlog) every time you log in",
    function() return db.settings.combatLog end, function(v) db.settings.combatLog = v; startCombatLog() end)
  checkbox(16, y - 78, "Keep the chat you see for your journal (say, yell, emotes, party, raid, guild; never whispers or public channels; private, never published)",
    function() return db.settings.chat end, function(v) db.settings.chat = v end)
  y = y - 24

  local h5 = label("GameFontNormal", "PvP score")
  h5:SetPoint("TOPLEFT", 16, y - 88)
  checkbox(16, y - 108, "Show your score with players you fought (your wins - theirs; kills and duels)",
    function() return db.settings.showScore end, function(v) db.settings.showScore = v; scoreUI.refresh() end)
  local scoreOn = function() return db.settings.showScore end
  local sy = y - 132
  for _, w in ipairs({
    { "tooltip", "In the tooltip when your mouse is over them" },
    { "target",  "Above their portrait when you target them" },
    { "plates",  "Above their nameplate" },
    { "color",   "Colour by how long ago you last killed them (red: under an hour, orange: today, yellow: this week)" },
  }) do
    local key = w[1]
    checkbox(44, sy, w[2], function() return db.settings.scoreWhere[key] ~= false end,
      function(v) db.settings.scoreWhere[key] = v; scoreUI.refresh() end, scoreOn)
    sy = sy - 24
  end

  local h3 = label("GameFontNormal", "Status")
  h3:SetPoint("TOPLEFT", 16, sy - 14)
  local test = button("Run a test", 110, function() lastTest = runTest() end)
  test:SetPoint("LEFT", h3, "RIGHT", 16, 0)
  local again = button("Refresh", 80, function() end)
  again:SetPoint("LEFT", test, "RIGHT", 6, 0)
  statusText = label("GameFontHighlightSmall")
  statusText:SetPoint("TOPLEFT", h3, "BOTTOMLEFT", 0, -8)
  statusText:SetWidth(600)

  local h4 = label("GameFontNormal", "Recent records")
  h4:SetPoint("TOPLEFT", statusText, "BOTTOMLEFT", 0, -14)
  recentText = label("GameFontHighlightSmall")
  recentText:SetPoint("TOPLEFT", h4, "BOTTOMLEFT", 0, -8)
  recentText:SetWidth(600)
end

refresh = function()
  if not (built and db) then return end
  for _, cb in ipairs(boxes) do
    cb:SetChecked(cb.get() and true or false)
    if cb.sub then
      local on
      if type(cb.sub) == "function" then on = cb.sub() and true or false else on = db.settings.shots and true or false end
      if on then cb:Enable() else cb:Disable() end
      cb.fs:SetAlpha(on and 1 or 0.45)
    end
  end
  local lines = statusLines()
  for _, l in ipairs(lastTest or {}) do lines[#lines + 1] = l end
  statusText:SetText(table.concat(lines, "\n"))
  local events, recent = db.chars[myKey].events, {}
  for i = #events, 1, -1 do
    if #recent >= 8 then break end
    local ok, s = pcall(describe, events[i])
    if ok and s then recent[#recent + 1] = "|cffaaaaaa" .. (events[i].d or ""):sub(12, 16) .. "|r  " .. s end
  end
  recentText:SetText((#recent > 0 and table.concat(recent, "\n") or "Nothing recorded yet.") ..
      "\n\n|cff888888Everything: the History page under Adventure Journal Chronicle, or /ac history.|r")
  -- the scrolling area is as tall as its content
  local top, bottom = host:GetTop(), recentText:GetBottom()
  if top and bottom then host:SetHeight(math.max(200, top - bottom + 24)) end
  local w = panel.scroll and panel.scroll:GetWidth()
  if w and w > 100 then host:SetWidth(w) end
end

local sinceRefresh = 0
panel:SetScript("OnShow", function()
  local ok, err = pcall(build)
  if not ok then report("options", err) end
  pcall(refresh)
end)
panel:SetScript("OnUpdate", function(_, elapsed)
  sinceRefresh = sinceRefresh + elapsed
  if sinceRefresh > 2 then sinceRefresh = 0; pcall(refresh) end
end)

local histCategory
do
  local ok, err = pcall(function()
    if Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory then
      category = Settings.RegisterCanvasLayoutCategory(panel, "Adventure Journal Chronicle")
      if Settings.RegisterCanvasLayoutSubcategory then
        histCategory = Settings.RegisterCanvasLayoutSubcategory(category, hist, "History")
      end
      Settings.RegisterAddOnCategory(category)
    elseif InterfaceOptions_AddCategory then
      InterfaceOptions_AddCategory(panel)
      InterfaceOptions_AddCategory(hist)
    end
  end)
  if not ok then report("options panel", err) end
end

local function openOptions(which)
  local cat, frame = category, panel
  if which == "history" then cat, frame = histCategory or category, hist end
  if cat and Settings and Settings.OpenToCategory then
    local id = (cat.GetID and cat:GetID()) or cat.ID
    if pcall(Settings.OpenToCategory, id) then return end
  end
  if InterfaceOptionsFrame_OpenToCategory then
    pcall(InterfaceOptionsFrame_OpenToCategory, frame)
    pcall(InterfaceOptionsFrame_OpenToCategory, frame)
  end
end

-- ---------- /ac ----------
SLASH_ADVENTUREJOURNALCHRONICLE1 = "/ac"
SLASH_ADVENTUREJOURNALCHRONICLE2 = "/chronicle"
SlashCmdList.ADVENTUREJOURNALCHRONICLE = function(input)
  local ok, err = pcall(function()
    local cmd, arg = (input or ""):lower():match("^%s*(%S*)%s*(.-)%s*$")
    if not db then say("not ready yet.") return end
    if cmd == "" or cmd == "options" then
      openOptions()
    elseif cmd == "history" or cmd == "h" then
      openOptions("history")
    elseif cmd == "status" then
      for _, l in ipairs(statusLines()) do say(l) end
    elseif cmd == "last" then
      local events = db.chars[myKey].events
      local n = tonumber(arg) or 8
      for i = math.max(1, #events - n + 1), #events do say(summary(events[i])) end
    elseif cmd == "test" then
      lastTest = runTest()
      for _, l in ipairs(lastTest) do say(l) end
    elseif cmd == "shots" then
      if arg == "on" then db.settings.shots = true elseif arg == "off" then db.settings.shots = false end
      say("automatic screenshots: " .. (db.settings.shots and "ON" or "OFF"))
    elseif cmd == "chat" then
      if arg == "on" then db.settings.chat = true elseif arg == "off" then db.settings.chat = false end
      local n = type(db.chars[myKey].chat) == "table" and #db.chars[myKey].chat or 0
      say("chat for the journal: " .. (db.settings.chat and "ON" or "OFF") .. " (" .. n .. " lines kept; never whispers or public channels)")
    else
      say("/ac  options   |   /ac history   |   /ac status   |   /ac last [n]   |   /ac test   |   /ac shots on|off   |   /ac chat on|off")
    end
  end)
  if not ok then report("/ac", err) end
end
