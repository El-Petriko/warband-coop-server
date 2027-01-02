-- Warband Co-op Campaign — Sunucular arasi WSE2 lsqlite3 (WAL) IPC
-- Kurallar (Bolum 13): Lua 5.1/LuaJIT, os.execute/io.popen/os.getenv/ffi YOK,
-- resmi WSE2 lsqlite3 kutuphanesi kullanilir, tum giris noktalari pcall ile sarilidir.

local ok_sql, sqlite3 = pcall(require, "lsqlite3")

local M = {
  db = nil,
  db_path = "",
  role = "none",       -- "campaign" | "battle"
  my_slot = -1,
  last_hb = 0,
  last_err_time = -100,
  err_suppressed = 0,
  seen_slots = {},     -- [slot] = true (ilk baglantiyi tek kez loglamak icin)
  dlg = { line = {}, opts = {}, notes = {} },  -- kampanya: hazirlanan diyalog paketi
  dlg_items = {},      -- sahne: istemciye gidecek parcalar { code = no*16+ek, text = ... }
}

-- Komut kodlari (module_coop_constants.py ile birebir ayni)
local CMD_NONE      = 0
local CMD_START     = 1
local CMD_REINFORCE = 2
local CMD_END       = 3
local CMD_CRASH     = 4
local CMD_READY     = 5
local CMD_SOCIAL    = 6   -- Sahne -> Kampanya: oyuncu NPC islemi (a=uid, b=islem*65536+arg, c=merkez)
local CMD_SOCIAL_RES = 7  -- Kampanya -> Sahne: sonuc (a=uid, b=islem*10+basari, c=deger)
local CMD_DLG        = 8   -- Kampanya -> Sahne: diyalog paketi (a=uid, b=kapat*256+n, c=asker) + metin (dlgtext)
local CMD_DLG_START  = 9   -- Sahne -> Kampanya: diyalog baslat (a=uid, b=asker, c=merkez*8+sahne)
local CMD_DLG_CHOOSE = 10  -- Sahne -> Kampanya: secenek (a=uid, b=no)

local CMD_ORDER_SYNC = 11
local CMD_WORLD_SYNC = 12
local CMD_KINGDOM_REQ = 13
local CMD_WITHDRAW = 14  -- Iki yon: a=savas_id, b=parti sirasi, c=generation

local CMD_WARM = 15      -- Kampanya -> bos sahne sunucusu: a=sahne, onceden yukle

local FREE, RESERVED, LOADING, ACTIVE, COMPLETING, CLEANUP = 0, 1, 2, 3, 4, 5
local MAX_SLOTS = 12     -- coop_battle_max_slots ile ayni
local SPARE_SLOTS = 2    -- bosta en az bu kadar sahne sunucusu dursun; baslatici gerekince yenisini acar
-- A load ahead lasts some seconds, and an unsaved result can hold a server for minutes: it needs to leave only this many.
local WARM_SPARE = 1
local DLG_SEP = "\31"      -- paket icinde parca ayirici
local DLG_CHUNK = 120      -- ag mesaji basina en fazla bayt (UTF-8 karakter bolunmez)

local HEARTBEAT_TTL = 25   -- saniye (harita yuklemesi 10 sn'yi gecebilir; sahte cokme olmasin): bu sure boyunca kalp atisi gelmezse slot dusmus sayilir

local WARMING = 2          -- slots.idle: 0 = in use or starting up, 1 = idle, WARMING = idle and loading a scene ahead
local WARM_TTL = 10        -- seconds: a loading worker is silent. One silent for longer may be dead, a battle does not wait for it

-- Measured (docs/l11h-lupta.md): a scene loaded ahead stands after 6-8 s, a battle started directly after ~3.8 s.
local WARM_MS, DIRECT_MS = 8000, 3800

local function now_sec()
  return os.time()
end

local function log_msg(msg)
  if print then
    print("[COOP-LUA] " .. tostring(msg))
  end
end

local function log_err(msg)
  local t = now_sec()
  if t - M.last_err_time >= 10 then
    local extra = M.err_suppressed > 0 and (" (ozet=" .. tostring(M.err_suppressed) .. ")") or ""
    log_msg("HATA: " .. tostring(msg) .. extra)
    M.last_err_time = t
    M.err_suppressed = 0
  else
    M.err_suppressed = M.err_suppressed + 1
  end
end

local function add_missing_columns(db, name, definitions)
  local info = db:prepare("PRAGMA table_info(" .. name .. ");")
  if not info then return false end
  local present = {}
  local rc = info:step()
  while rc == sqlite3.ROW do
    present[info:get_value(1)] = true
    rc = info:step()
  end
  info:finalize()
  if rc ~= sqlite3.DONE then return false end
  for _, column in ipairs(definitions) do
    if not present[column] then
      local sql = "ALTER TABLE " .. name .. " ADD COLUMN " .. column .. " INTEGER NOT NULL DEFAULT 0;"
      if db:exec(sql) ~= sqlite3.OK then return false end
    end
  end
  return true
end

local function migrate(db)
  if db:exec([[
    PRAGMA busy_timeout=1000;
    PRAGMA journal_mode=WAL;
    PRAGMA synchronous=NORMAL;
    PRAGMA temp_store=MEMORY;
    PRAGMA cache_size=-8000;
  ]]) ~= sqlite3.OK then return false end
  if db:exec("BEGIN IMMEDIATE;") ~= sqlite3.OK then return false end
  local ok = db:exec([[
    CREATE TABLE IF NOT EXISTS slots (
      slot INTEGER PRIMARY KEY,
      busy INTEGER NOT NULL DEFAULT 0,
      battle_id INTEGER NOT NULL DEFAULT 0,
      heartbeat INTEGER NOT NULL DEFAULT 0,
      state INTEGER NOT NULL DEFAULT 0,
      generation INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS tx_log (
      uid INTEGER NOT NULL,
      req_id INTEGER NOT NULL,
      kind INTEGER NOT NULL DEFAULT 0,
      status INTEGER NOT NULL DEFAULT 1,
      ts INTEGER NOT NULL DEFAULT 0,
      PRIMARY KEY (uid, req_id)
    );
    CREATE INDEX IF NOT EXISTS idx_tx_log_ts ON tx_log(ts);
    CREATE TABLE IF NOT EXISTS slotscene (
      slot INTEGER PRIMARY KEY,
      scene INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS scene_presence (
      slot INTEGER NOT NULL, uid INTEGER NOT NULL,
      battle_id INTEGER NOT NULL, generation INTEGER NOT NULL,
      worker INTEGER NOT NULL, seen INTEGER NOT NULL,
      PRIMARY KEY (slot, uid)
    );
    CREATE TABLE IF NOT EXISTS dlgtext (
      eid INTEGER PRIMARY KEY,
      payload TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS events (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      target TEXT NOT NULL,
      slot INTEGER NOT NULL,
      cmd INTEGER NOT NULL,
      a INTEGER NOT NULL DEFAULT 0,
      b INTEGER NOT NULL DEFAULT 0,
      c INTEGER NOT NULL DEFAULT 0
    );
    CREATE TRIGGER IF NOT EXISTS cleanup_event_dialog AFTER DELETE ON events
      BEGIN DELETE FROM dlgtext WHERE eid=OLD.id; END;
    DELETE FROM dlgtext WHERE NOT EXISTS (SELECT 1 FROM events WHERE id=eid);
  ]]) == sqlite3.OK
  ok = ok
    and add_missing_columns(db, "slots", {"state", "generation", "worker", "idle", "world_id"})
    and add_missing_columns(db, "events", {"generation"})
    and db:exec("CREATE INDEX IF NOT EXISTS idx_events_target_id ON events(target, id);") == sqlite3.OK
  if ok and db:exec("COMMIT;") == sqlite3.OK then return true end
  local err = db:errmsg()
  db:exec("ROLLBACK;")
  log_err("SQLite migrasyonu geri alindi: " .. tostring(err))
  return false
end

local function open_db()
  if M.db then return true end
  if not ok_sql or not sqlite3 then
    log_err("lsqlite3 yuklenemedi: " .. tostring(sqlite3))
    return false
  end
  local path = "%storage%/coop_battle_ipc.db"
  local db, code, errmsg = sqlite3.open(path)
  if not db then
    log_err("SQLite acilamadi (" .. path .. "): " .. tostring(errmsg or code))
    return false
  end
  if not migrate(db) then
    log_err("SQLite semasi hazir degil: " .. tostring(db:errmsg()))
    db:close()
    return false
  end
  M.db = db
  M.db_path = path
  return true
end

local function exec_sql(sql)
  if not M.db then return false end
  local rc = M.db:exec(sql)
  if rc ~= sqlite3.OK then
    log_err("SQL hata (" .. tostring(rc) .. "): " .. tostring(M.db:errmsg()))
    return false
  end
  return true
end

-- nil = no row; nil, true = the read itself failed, so nothing may be decided (or thrown away) from it.
local function query(columns, sql, ...)
  local stmt = M.db:prepare(sql)
  if not stmt then
    log_err("SQL read failed: " .. tostring(M.db:errmsg()))
    return nil, true
  end
  stmt:bind_values(...)
  local rc = stmt:step()
  local row
  if rc == sqlite3.ROW then
    row = {}
    for i = 1, columns do row[i] = stmt:get_value(i - 1) end
  end
  local failed = rc ~= sqlite3.ROW and rc ~= sqlite3.DONE
  if failed then log_err("SQL read failed (" .. tostring(rc) .. "): " .. tostring(M.db:errmsg())) end
  stmt:finalize()
  return row, failed
end

local function write(sql, ...)
  local stmt = M.db:prepare(sql)
  if not stmt then return nil end
  stmt:bind_values(...)
  local rc = stmt:step()
  stmt:finalize()
  if rc ~= sqlite3.DONE then return nil end
  return M.db:changes()
end

local function transaction(fn, retry_busy)
  if not M.db then return nil end
  local rc = M.db:exec("BEGIN IMMEDIATE;")
  if rc ~= sqlite3.OK then
    if not retry_busy or rc ~= (sqlite3.BUSY or 5) then
      log_err("SQL hata (" .. tostring(rc) .. "): " .. tostring(M.db:errmsg()))
    end
    return nil
  end
  local ok, result = pcall(fn)
  if ok and result and exec_sql("COMMIT;") then return result end
  exec_sql("ROLLBACK;")
  if not ok then log_err(result) end
  return nil
end

-- A mission trigger must retry a contended write on another tick.
local function scene_write(fn, ...)
  if not exec_sql("PRAGMA busy_timeout=0;") then return nil end
  local ok, result = pcall(fn, ...)
  exec_sql("PRAGMA busy_timeout=1000;")
  if not ok then
    log_err(result)
    return nil
  end
  return result
end

local function next_event(target, after)
  return query(7, "SELECT id, cmd, a, b, c, slot, generation FROM events WHERE target = ? AND id > ? ORDER BY id LIMIT 1;", target, after or 0)
end

local function delete_event(id)
  return write("DELETE FROM events WHERE id = ?;", id) == 1
end

local function push_event(target, slot, cmd, a, b, c, generation)
  if not M.db then return false end
  local stmt = M.db:prepare("INSERT INTO events (target, slot, cmd, a, b, c, generation) VALUES (?, ?, ?, ?, ?, ?, ?);")
  if not stmt then
    log_err("INSERT hazirlanamadi: " .. tostring(M.db:errmsg()))
    return false
  end
  stmt:bind_values(target, tonumber(slot) or 0, tonumber(cmd) or 0, tonumber(a) or 0, tonumber(b) or 0, tonumber(c) or 0, generation or 0)
  local rc = stmt:step()
  stmt:finalize()
  if rc ~= sqlite3.DONE then
    log_err("INSERT basarisiz: " .. tostring(M.db:errmsg()))
    return false
  end
  return true
end

-- Metinli olay: once olay, sonra ayni kimlikle metin (atomik islem, hata olursa ROLLBACK)
local function push_event_text(target, slot, cmd, a, b, c, text)
  if not M.db then return false end
  local began = exec_sql("BEGIN IMMEDIATE;")
  if not began then return false end
  local ok = push_event(target, slot, cmd, a, b, c)
  if ok then
    local eid = M.db:last_insert_rowid()
    local st = M.db:prepare("INSERT OR REPLACE INTO dlgtext (eid, payload) VALUES (?, ?);")
    if st then
      st:bind_values(eid, tostring(text or ""))
      local rc = st:step()
      st:finalize()
      if rc ~= sqlite3.DONE then
        log_err("dlgtext INSERT basarisiz: " .. tostring(M.db:errmsg()))
        ok = false
      end
    else
      ok = false
    end
  end
  if ok then
    if not exec_sql("COMMIT;") then
      exec_sql("ROLLBACK;")
      return false
    end
  else
    exec_sql("ROLLBACK;")
  end
  return ok
end

local function consume_scene_event(id, has_text)
  if not has_text then return scene_write(delete_event, id) end
  return scene_write(transaction, function()
    local row = query(1, "SELECT payload FROM dlgtext WHERE eid=?;", id)
    if not delete_event(id) or write("DELETE FROM dlgtext WHERE eid=?;", id) == nil then return nil end
    return row and tostring(row[1]) or ""
  end, true)
end

local function split_plain(s, sep)
  local res = {}
  local pos = 1
  while true do
    local i = string.find(s, sep, pos, true)
    if not i then
      table.insert(res, string.sub(s, pos))
      break
    end
    table.insert(res, string.sub(s, pos, i - 1))
    pos = i + #sep
  end
  return res
end

-- UTF-8 karakterini bolmeden en fazla n baytlik parcalara ayir
local function chunks(s, n)
  local res = {}
  local len = #s
  local pos = 1
  if len == 0 then return { "" } end
  while pos <= len do
    local e = pos + n - 1
    if e >= len then
      e = len
    else
      while e > pos do
        local nb = string.byte(s, e + 1)
        if nb and nb >= 0x80 and nb < 0xC0 then e = e - 1 else break end
      end
    end
    table.insert(res, string.sub(s, pos, e))
    pos = e + 1
  end
  return res
end

-- ===================== KAMPANYA SUNUCUSU TARAFI =====================

local function slot_row(slot)
  return query(8, "SELECT state,battle_id,generation,worker,idle,heartbeat,busy,world_id FROM slots WHERE slot=?;", slot)
end

local function valid_slot(slot)
  return type(slot) == "number" and slot >= 0 and slot < MAX_SLOTS and slot == math.floor(slot)
end

local function matching(row, bid, generation)
  return row and generation and generation > 0 and row[2] == bid and row[3] == generation
end

local function live(row)
  return row[6] >= now_sec() - HEARTBEAT_TTL
end

local function free_if_idle(slot)
  return write("UPDATE slots SET state=0,busy=0,battle_id=0 WHERE slot=? AND state=? AND idle=1;", slot, CLEANUP) ~= nil
end

local function queue_crash(slot, row)
  if row[1] == COMPLETING or row[1] == CLEANUP or row[1] == FREE then return true end
  return write("UPDATE slots SET state=? WHERE slot=?;", COMPLETING, slot) == 1
    and push_event("campaign", slot, CMD_CRASH, slot, row[2], 0, row[3])
end

function M.campaign_init()
  if not open_db() then return 0 end
  M.role, M.campaign_cursor, M.campaign_worlds = "campaign", 0, {}
  return 1
end

-- The Warband save is the authority for which generation belongs to this world.
function M.campaign_recover(slot, bid, generation, world_id)
  if not valid_slot(slot) or not open_db() then return -1 end
  world_id = world_id or 0
  M.campaign_worlds = M.campaign_worlds or {}
  M.campaign_worlds[slot] = world_id
  return transaction(function()
    local row, failed = slot_row(slot)
    if failed then return nil end
    if not row or row[7] == 0 then return 0 end
    if matching(row, bid, generation) and row[8] == world_id then
      if not queue_crash(slot, row) then return nil end
      return row[1] == CLEANUP and 0 or 1
    end
    if write("UPDATE events SET target='orphaned' WHERE target='campaign' AND slot=? AND cmd IN (?,?);", slot, CMD_END, CMD_CRASH) == nil
      or write("DELETE FROM events WHERE slot=? AND target<>'orphaned';", slot) == nil
      or write("UPDATE slots SET state=? WHERE slot=?;", CLEANUP, slot) == nil
      or not free_if_idle(slot) then return nil end
    log_msg("Eslesen kampanya kaydi yok; varsa sonuc arsivlendi: slot=" .. slot .. " gen=" .. row[3])
    return 0
  end) or -1
end

-- How many scene servers this world needs right now. The launcher reads the file and starts the missing ones.
function M.scene_pool_tick()
  local seen = now_sec() - HEARTBEAT_TTL
  local alive = query(1, "SELECT COUNT(*) FROM slots WHERE worker>0 AND heartbeat>=?;", seen)
  local free = query(1, "SELECT COUNT(*) FROM slots WHERE state=0 AND busy=0 AND worker>0 AND heartbeat>=?;", seen)
  if not alive or not free then return -1 end
  local want = math.min(MAX_SLOTS, alive[1] + math.max(0, SPARE_SLOTS - free[1]))
  if want == M.pool_want then return want end
  local ok = pcall(function()
    local file = assert(io.open("%storage%/coop_scene_pool.txt", "wb"))
    file:write(tostring(want))
    file:close()
  end)
  if ok then M.pool_want = want end
  return want
end

function M.campaign_poll()
  if not open_db() then return CMD_NONE, 0, 0, 0, 0, 0 end
  if now_sec() ~= M.last_expiry_scan then
    M.last_expiry_scan = now_sec()
    M.scene_pool_tick()
    local expired = query(1, "SELECT slot FROM slots WHERE state IN (1,2,3) AND heartbeat<? LIMIT 1;", now_sec() - HEARTBEAT_TTL)
    if expired then
      transaction(function()
        local row = slot_row(expired[1])
        return row and (live(row) or queue_crash(expired[1], row))
      end)
    end
  end
  local event = next_event("campaign", M.campaign_cursor) or next_event("campaign")
  if not event then return CMD_NONE, 0, 0, 0, 0, 0 end
  local id, cmd, a, b, c, slot, generation = unpack(event)
  M.campaign_cursor = id
  if cmd == CMD_READY or cmd == CMD_END or cmd == CMD_CRASH then
    local row, failed = slot_row(slot)
    if failed then return CMD_NONE, 0, 0, 0, 0, 0 end -- the event stays queued and comes back
    local expected = cmd == CMD_READY and ACTIVE or COMPLETING
    if not matching(row, b, generation) or row[8] ~= ((M.campaign_worlds or {})[slot] or 0) or row[1] ~= expected or (cmd == CMD_READY and not live(row)) then
      if cmd == CMD_END or cmd == CMD_CRASH then
        write("UPDATE events SET target='orphaned' WHERE id=?;", id)
      else
        delete_event(id)
      end
      return CMD_NONE, 0, 0, 0, 0, 0
    end
    return cmd, slot, b, c, generation, id
  end
  if not delete_event(id) then return CMD_NONE, 0, 0, 0, 0, 0 end
  return cmd, a, b, c, slot, 0
end

function M.campaign_ack(id, slot, bid, generation)
  if not valid_slot(slot) then return 0 end
  if not open_db() then return 0 end
  return transaction(function()
    local event = query(1, "SELECT cmd FROM events WHERE id=? AND target='campaign' AND slot=? AND b=? AND generation=?;", id, slot, bid, generation)
    if not event then return nil end
    local cmd = event[1]
    if cmd == CMD_READY then return delete_event(id) and 1 or nil end
    local row = slot_row(slot)
    if (cmd ~= CMD_END and cmd ~= CMD_CRASH) or not matching(row, bid, generation) or row[8] ~= ((M.campaign_worlds or {})[slot] or 0) or row[1] ~= COMPLETING then return nil end
    if write("UPDATE slots SET state=? WHERE slot=?;", CLEANUP, slot) ~= 1
      or not delete_event(id) or not free_if_idle(slot) then return nil end
    return 1
  end) or 0
end

-- A worker that has the scene, else one that is loading it (campaign_warm), else any idle one. One that still needs
-- longer than a direct start goes last: it is taken only when nobody else is free.
function M.campaign_find_free(want_scene, keep_scene)
  if not open_db() then return -1 end
  local asked = M.warm_at and M.warm_at[want_scene]
  local slow = asked and (now_sec() - asked) * 1000 < WARM_MS - DIRECT_MS and WARMING or -1
  local row = query(1, [[SELECT s.slot FROM slots s LEFT JOIN slotscene c ON c.slot=s.slot
    WHERE s.state=0 AND s.busy=0
      AND ((s.idle=1 AND s.heartbeat>=?) OR (s.idle=? AND c.scene=? AND s.heartbeat>=?))
    ORDER BY CASE WHEN s.idle=? THEN 4 WHEN c.scene=? THEN s.idle-1 WHEN c.scene=? THEN 3 ELSE 2 END,
      CASE WHEN s.slot=0 AND ?<>? THEN 1 ELSE 0 END, s.slot LIMIT 1;]],
    now_sec() - HEARTBEAT_TTL, WARMING, want_scene, now_sec() - WARM_TTL, slow, want_scene, keep_scene, want_scene, keep_scene)
  return row and row[1] or -1
end

-- A battle is likely: let an idle worker load the scene now. While it loads only a battle
-- in that same scene can take it. battle_idle makes it available for all again. WARM_SPARE workers stay free meanwhile.
-- Returns the slot, -1 = nothing to do.
function M.campaign_warm(scene, keep_scene)
  if type(scene) ~= "number" or scene <= 0 or not open_db() then return -1 end
  local seen = now_sec() - HEARTBEAT_TTL
  local slot = transaction(function()
    local there = query(1, [[SELECT 1 FROM slots s JOIN slotscene c ON c.slot=s.slot
      WHERE s.state=0 AND s.busy=0 AND s.heartbeat>=? AND c.scene=? LIMIT 1;]], seen, scene)
    if there then return -1 end -- loaded, or still loading: its scene is written down below
    local free = query(1, "SELECT COUNT(*) FROM slots WHERE state=0 AND idle=1 AND busy=0 AND heartbeat>=?;", seen)
    if not free or free[1] <= WARM_SPARE then return -1 end
    local row = query(1, [[SELECT s.slot FROM slots s LEFT JOIN slotscene c ON c.slot=s.slot
      WHERE s.state=0 AND s.idle=1 AND s.busy=0 AND s.heartbeat>=?
      ORDER BY CASE WHEN c.scene=? THEN 0 ELSE 1 END, s.slot DESC LIMIT 1;]], seen, keep_scene)
    if not row or write("UPDATE slots SET idle=? WHERE slot=? AND state=0 AND idle=1 AND busy=0;", WARMING, row[1]) ~= 1
      or write("INSERT OR REPLACE INTO slotscene(slot,scene) VALUES (?,?);", row[1], scene) == nil then return nil end
    return push_event("battle_" .. row[1], row[1], CMD_WARM, scene, 0, 0, 0) and row[1] or nil
  end, true) or -1
  if slot >= 0 then M.warm_at = M.warm_at or {}; M.warm_at[scene] = now_sec() end
  return slot
end

function M.campaign_count_ready()
  if not open_db() then return 0 end
  local row = query(1, "SELECT COUNT(*) FROM slots WHERE worker>0 AND heartbeat>=?;", now_sec() - HEARTBEAT_TTL)
  return row and row[1] or 0
end

function M.campaign_reserve(slot, bid, world_id)
  if not valid_slot(slot) or bid <= 0 or not open_db() then return 0 end
  world_id = world_id or 0
  local generation = transaction(function()
    if write([[UPDATE slots SET state=?,busy=1,battle_id=?,world_id=?,generation=generation+1
      WHERE slot=? AND state=0 AND idle>0 AND busy=0 AND heartbeat>=? AND generation<2147483647;]],
      RESERVED, bid, world_id, slot, now_sec() - HEARTBEAT_TTL) ~= 1 then return nil end
    if write("DELETE FROM scene_presence WHERE slot=?;", slot) == nil then return nil end
    local row = slot_row(slot)
    return row and row[3]
  end) or 0
  if generation > 0 then
    M.campaign_worlds = M.campaign_worlds or {}
    M.campaign_worlds[slot] = world_id
  end
  return generation
end

function M.campaign_send_start(slot, bid, generation)
  if not valid_slot(slot) then return 0 end
  if not open_db() then return 0 end
  return transaction(function()
    if write([[UPDATE slots SET state=?,idle=0 WHERE slot=? AND battle_id=? AND generation=? AND state=? AND heartbeat>=?;]],
      LOADING, slot, bid, generation, RESERVED, now_sec() - HEARTBEAT_TTL) ~= 1 then return nil end
    return push_event("battle_" .. slot, slot, CMD_START, bid, 0, 0, generation) and 1 or nil
  end) or 0
end

function M.campaign_is_ready(slot, bid, generation)
  if not valid_slot(slot) then return 0 end
  if not open_db() then return 0 end
  local row = slot_row(slot)
  return matching(row, bid, generation) and row[8] == ((M.campaign_worlds or {})[slot] or 0) and row[1] == ACTIVE and live(row) and 1 or 0
end

-- Presence is asserted by the scene server after admission and START membership.
function M.campaign_scene_presence(slot, bid, generation, uid)
  if M.campaign_is_ready(slot, bid, generation) ~= 1 or uid <= 0 then return 0 end
  local row = query(1, [[SELECT 1 FROM scene_presence p JOIN slots s ON p.slot=s.slot
    WHERE p.slot=? AND p.uid=? AND p.battle_id=? AND p.generation=?
      AND p.worker=s.worker AND p.seen>=?;]], slot, uid, bid, generation, now_sec() - HEARTBEAT_TTL)
  return row and 1 or 0
end

function M.battle_scene_presence(bid, generation, uid)
  if not M.worker or uid <= 0 or not open_db() then return 0 end
  return scene_write(write, [[INSERT OR REPLACE INTO scene_presence(slot,uid,battle_id,generation,worker,seen)
    SELECT slot,?,battle_id,generation,worker,? FROM slots
    WHERE slot=? AND worker=? AND battle_id=? AND generation=? AND state=?;]],
    uid, now_sec(), M.my_slot, M.worker, bid, generation, ACTIVE) or 0
end

function M.campaign_send_reinforce(slot, bid, party_idx, side, generation)
  if not valid_slot(slot) then return 0 end
  if not open_db() then return 0 end
  return transaction(function()
    if M.campaign_is_ready(slot, bid, generation) ~= 1 then return nil end
    return push_event("battle_" .. slot, slot, CMD_REINFORCE, bid, party_idx, side, generation) and 1 or nil
  end) or 0
end

-- Kampanya -> Savas: oyuncu haritaya dondu ama partisi hala savasta gorunuyor
function M.campaign_send_withdraw(slot, bid, party_idx, generation)
  if not valid_slot(slot) then return 0 end
  if not open_db() then return 0 end
  return transaction(function()
    if M.campaign_is_ready(slot, bid, generation) ~= 1 then return nil end
    return push_event("battle_" .. slot, slot, CMD_WITHDRAW, bid, party_idx, generation, generation) and 1 or nil
  end) or 0
end

function M.campaign_cancel(slot, bid, generation)
  if not valid_slot(slot) then return 0 end
  if not open_db() then return 0 end
  return transaction(function()
    local row = slot_row(slot)
    if not matching(row, bid, generation) or row[1] > LOADING then return nil end
    return queue_crash(slot, row) and 1 or nil
  end) or 0
end

-- A worker may die after publishing its complete result file and before END.
function M.campaign_promote_result(id, slot, bid, generation, winner)
  if not valid_slot(slot) then return 0 end
  if (winner ~= 0 and winner ~= 1) or not open_db() then return 0 end
  return transaction(function()
    local row = slot_row(slot)
    if not matching(row, bid, generation) or row[1] ~= COMPLETING then return nil end
    return write([[UPDATE events SET cmd=?,c=? WHERE id=? AND target='campaign'
      AND slot=? AND b=? AND generation=? AND cmd=?;]],
      CMD_END, winner, id, slot, bid, generation, CMD_CRASH) == 1 and 1 or nil
  end) or 0
end

-- Sign of life for the launcher, which restarts a silent server. loading=true: silence is expected for a while.
local function alive(loading)
  local now = now_sec()
  if not loading and now - (M.last_alive or 0) < 3 then return end
  M.last_alive = now
  pcall(function()
    local file = assert(io.open("%storage%/coop_alive_" .. M.my_slot .. ".txt", "wb"))
    file:write(now, loading and " 1" or " 0")
    file:close()
  end)
end

local function battle_heartbeat()
  local now = now_sec()
  alive()
  if now - M.last_hb < 3 then return end
  if scene_write(write, "UPDATE slots SET heartbeat=? WHERE slot=? AND worker=?;", now, M.my_slot, M.worker) == 1 then
    M.last_hb = now
  end
end

function M.battle_init(slot)
  if not valid_slot(slot) or not open_db() then return 0 end
  if M.my_slot == slot then
    battle_heartbeat()
    return 1
  end
  local worker = transaction(function()
    if write("INSERT OR IGNORE INTO slots(slot) VALUES (?);", slot) == nil then return nil end
    local row = slot_row(slot)
    if not row then return nil end
    if row[7] == 1 and row[1] == FREE then
      if write("UPDATE slots SET state=? WHERE slot=?;", CLEANUP, slot) == nil then return nil end
    elseif not queue_crash(slot, row) then return nil end
    if write("UPDATE slots SET worker=worker+1,idle=0,heartbeat=? WHERE slot=?;", now_sec(), slot) ~= 1
      or write("DELETE FROM events WHERE target=?;", "battle_" .. slot) == nil then return nil end
    return row[4] + 1
  end)
  if not worker then return 0 end
  M.role, M.my_slot, M.worker = "battle", slot, worker
  M.bid, M.generation, M.ending, M.idle_mission, M.warming = 0, 0, false, false, false
  M.last_hb = now_sec()
  return 1
end

function M.battle_poll()
  if not M.worker then return CMD_NONE, 0, 0, 0, 0, 0 end
  battle_heartbeat()
  local row = slot_row(M.my_slot)
  if not row then return CMD_NONE, 0, 0, 0, 0, 0 end
  if M.generation > 0 and not M.ending
    and (row[4] ~= M.worker or not matching(row, M.bid, M.generation) or row[1] >= COMPLETING) then
    return CMD_CRASH, M.bid, 0, 0, M.my_slot, M.generation
  end
  if row[4] ~= M.worker then return CMD_NONE, 0, 0, 0, 0, 0 end
  local event = next_event("battle_" .. M.my_slot)
  if not event then
    if M.idle_mission and row[5] == 0 and row[1] == CLEANUP then M.battle_release() end
    return CMD_NONE, 0, 0, 0, 0, 0
  end
  local id, cmd, a, b, c, slot, generation = unpack(event)
  -- The scene is still loading for this battle: START waits, or the mission would be started twice.
  if cmd == CMD_START and M.warming then return CMD_NONE, 0, 0, 0, 0, 0 end
  local payload = consume_scene_event(id, cmd == CMD_DLG)
  if not payload then return CMD_NONE, 0, 0, 0, 0, 0 end
  if cmd == CMD_START then
    if M.generation ~= 0 or not matching(row, a, generation) or row[1] ~= LOADING then
      return CMD_NONE, 0, 0, 0, 0, 0
    end
    M.bid, M.generation, M.ending, M.idle_mission = a, generation, false, false
  elseif cmd == CMD_WARM then
    if M.generation ~= 0 then return CMD_NONE, 0, 0, 0, 0, 0 end
    M.warming = true
  elseif cmd == CMD_REINFORCE or cmd == CMD_WITHDRAW then
    if M.ending or generation ~= M.generation or not matching(row, a, generation) or row[1] ~= ACTIVE then
      return CMD_NONE, 0, 0, 0, 0, 0
    end
  elseif cmd == CMD_DLG then
    local parts = split_plain(payload, DLG_SEP)
    local items = {}
    for pi = 1, #parts do
      local idx = (pi == 1) and 254 or (pi - 2)
      local ch = chunks(parts[pi], DLG_CHUNK)
      for ci = 1, #ch do
        table.insert(items, {code = idx * 16 + (ci > 1 and 1 or 0), text = ch[ci]})
      end
    end
    M.dlg_items = items
  end
  if cmd == CMD_START or cmd == CMD_WARM then alive(true) end
  return cmd, a, b, c, slot, generation
end

function M.battle_dlg_count()
  return #M.dlg_items
end

function M.battle_dlg_code(k)
  local it = M.dlg_items[(tonumber(k) or 0) + 1]
  if not it then return 0 end
  return it.code
end

function M.battle_dlg_text(k)
  local it = M.dlg_items[(tonumber(k) or 0) + 1]
  if not it then return "" end
  return it.text
end

function M.battle_send_dlg_start(uid, troop, packed)
  if not M.db and not open_db() then return 0 end
  if M.my_slot < 0 then return 0 end
  if push_event("campaign", M.my_slot, CMD_DLG_START, uid, troop, packed) then return 1 end
  return 0
end

function M.battle_send_dlg_choose(uid, idx)
  if not M.db and not open_db() then return 0 end
  if M.my_slot < 0 then return 0 end
  if push_event("campaign", M.my_slot, CMD_DLG_CHOOSE, uid, idx, 0) then return 1 end
  return 0
end

-- ===================== KAMPANYA: DIYALOG PAKETI =====================

function M.dlg_clear()
  M.dlg = { line = {}, opts = {}, notes = {} }
  return 1
end

function M.dlg_add_line(s)
  table.insert(M.dlg.line, tostring(s or ""))
  return 1
end

function M.dlg_add_opt(s)
  table.insert(M.dlg.opts, tostring(s or ""))
  return 1
end

function M.dlg_add_note(s)
  table.insert(M.dlg.notes, tostring(s or ""))
  return 1
end

-- Menu koprusu: adim sirasinda biriken bildirimler (her biri tek ag mesajina sigar)
-- A message carries 299 bytes: a longer note goes as several, cut between words.
local function note_pieces()
  local out = {}
  for _, note in ipairs(M.dlg.notes) do
    local rest = (string.gsub(note, DLG_SEP, " "))
    while #rest > 290 do
      local head = string.match(string.sub(rest, 1, 291), "^(.+) ") or chunks(rest, 290)[1]
      table.insert(out, head)
      rest = (string.gsub(string.sub(rest, #head + 1), "^ ", ""))
    end
    table.insert(out, rest)
  end
  return out
end

function M.mnu_note_count()
  return #note_pieces()
end

function M.mnu_note(k)
  return note_pieces()[(tonumber(k) or 0) + 1] or ""
end

function M.mnu_note_clear()
  M.dlg.notes = {}
  return 1
end

function M.campaign_send_dlg(slot, uid, b, c)
  if not valid_slot(slot) then return 0 end
  if not M.db and not open_db() then return 0 end
  slot = tonumber(slot) or -1
  local text = table.concat(M.dlg.line, "^^")
  if #M.dlg.notes > 0 then
    text = text .. "^^(" .. table.concat(M.dlg.notes, ")^(") .. ")"
  end
  local parts = { (string.gsub(text, DLG_SEP, " ")) }
  for i = 1, #M.dlg.opts do
    table.insert(parts, (string.gsub(M.dlg.opts[i], DLG_SEP, " ")))
  end
  local payload = table.concat(parts, DLG_SEP)
  if push_event_text("battle_" .. tostring(slot), slot, CMD_DLG, uid, b, c, payload) then return 1 end
  return 0
end

local function battle_transition(bid, generation, current_state, new_state, cmd, value)
  if not M.worker or M.ending or bid ~= M.bid or generation ~= M.generation then return 0 end
  return scene_write(transaction, function()
    if write([[UPDATE slots SET state=?,heartbeat=? WHERE slot=? AND worker=?
      AND state=? AND battle_id=? AND generation=?;]],
      new_state, now_sec(), M.my_slot, M.worker, current_state, bid, generation) ~= 1 then return nil end
    return push_event("campaign", M.my_slot, cmd, M.my_slot, bid, value, generation) and 1 or nil
  end, true) or 0
end

function M.battle_send_ready(bid, generation)
  return battle_transition(bid, generation, LOADING, ACTIVE, CMD_READY, 0)
end

-- Savas -> Kampanya: oyuncu ayrildi, savas suruyor. Kilit meseleyse 0 doner, sahne yeniden dener.
function M.battle_send_withdraw(bid, party_idx, generation)
  if not M.worker or M.ending or bid ~= M.bid or generation ~= M.generation then return 0 end
  return scene_write(transaction, function()
    local row = slot_row(M.my_slot)
    if not matching(row, bid, generation) or row[4] ~= M.worker or row[1] ~= ACTIVE then return nil end
    return push_event("campaign", M.my_slot, CMD_WITHDRAW, bid, party_idx, generation, generation) and 1 or nil
  end, true) or 0
end

function M.battle_send_social(uid, packed, center)
  if not M.db and not open_db() then return 0 end
  if M.my_slot < 0 then return 0 end
  if push_event("campaign", M.my_slot, CMD_SOCIAL, uid, packed, center) then return 1 end
  return 0
end

-- Kampanya -> Sahne: NPC isleminin sonucu
function M.campaign_send_social_res(slot, uid, code, value)
  if not valid_slot(slot) then return 0 end
  if not M.db and not open_db() then return 0 end
  slot = tonumber(slot) or -1
  if push_event("battle_" .. tostring(slot), slot, CMD_SOCIAL_RES, uid, code, value) then return 1 end
  return 0
end

function M.battle_send_end(bid, winner, generation)
  if winner ~= 0 and winner ~= 1 then return 0 end
  local ok = battle_transition(bid, generation, ACTIVE, COMPLETING, CMD_END, winner)
  if ok == 1 then M.ending = true end
  return ok
end

function M.battle_release()
  if not M.worker then return 0 end
  return scene_write(transaction, function()
    local row = slot_row(M.my_slot)
    if not row or row[4] ~= M.worker then return nil end
    if M.generation > 0 and not matching(row, M.bid, M.generation) then return nil end
    if row[1] == LOADING or row[1] == ACTIVE then return nil end
    if write("UPDATE slots SET idle=1,heartbeat=? WHERE slot=?;", now_sec(), M.my_slot) ~= 1
      or not free_if_idle(M.my_slot) then return nil end
    return 1
  end, true) or 0
end

function M.battle_idle(scene_id)
  if not M.worker then return 0 end
  local recorded = scene_write(write, [[INSERT OR REPLACE INTO slotscene(slot,scene)
    SELECT slot,? FROM slots WHERE slot=? AND worker=?;]], scene_id, M.my_slot, M.worker)
  if recorded ~= 1 then return 0 end
  M.warming = false
  if M.battle_release() ~= 1 then return 0 end
  M.bid, M.generation, M.ending, M.idle_mission = 0, 0, false, true
  return 1
end

local function ensure_v19_tables()
  if not M.db then return false end
  M.db:exec([[
    CREATE TABLE IF NOT EXISTS kv_payload (
      eid INTEGER NOT NULL,
      k TEXT NOT NULL,
      v TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_kv_eid ON kv_payload(eid);
  ]])
  return true
end

local function push_event_kv(target, slot, cmd, a, b, c, kv_list)
  if not M.db and not open_db() then return false end
  ensure_v19_tables()
  local began = exec_sql("BEGIN IMMEDIATE;")
  if not began then return false end
  local ok = push_event(target, slot, cmd, a, b, c)
  if ok and type(kv_list) == "table" then
    local eid = M.db:last_insert_rowid()
    local st = M.db:prepare("INSERT INTO kv_payload (eid, k, v) VALUES (?, ?, ?);")
    if st then
      for i = 1, #kv_list do
        local row = kv_list[i]
        if type(row) == "table" then
          st:bind_values(eid, tostring(row[1] or ""), tostring(row[2] or ""))
          local rc = st:step()
          if rc ~= sqlite3.DONE then
            log_err("kv_payload INSERT basarisiz: " .. tostring(M.db:errmsg()))
            ok = false
            break
          end
          st:reset()
        end
      end
      st:finalize()
    else
      ok = false
    end
  end
  if ok then
    if not exec_sql("COMMIT;") then
      exec_sql("ROLLBACK;")
      return false
    end
  else
    exec_sql("ROLLBACK;")
  end
  return ok
end

local function take_event_kv(eid)
  local out = {}
  if not M.db or not eid then return out end
  ensure_v19_tables()
  local st = M.db:prepare("SELECT k, v FROM kv_payload WHERE eid = ?;")
  if st then
    st:bind_values(eid)
    while st:step() == sqlite3.ROW do
      local k = tostring(st:get_value(0) or "")
      local v = tostring(st:get_value(1) or "")
      if k ~= "" then out[k] = v end
    end
    st:finalize()
  end
  local del = M.db:prepare("DELETE FROM kv_payload WHERE eid = ?;")
  if del then
    del:bind_values(eid)
    del:step()
    del:finalize()
  end
  return out
end

M.last_kv = {}

function M.kv_get(key, default_val)
  if M.last_kv and M.last_kv[tostring(key)] ~= nil then
    return M.last_kv[tostring(key)]
  end
  return tostring(default_val or "")
end

-- Savas sunucusu -> Kampanya: cephe/birlik emri bildirimi (cmd = 11)
function M.battle_send_tactical_order(battle_id, side, grp, ord)
  if not M.db and not open_db() then return 0 end
  if M.my_slot < 0 then return 0 end
  local packed = (tonumber(side) or 0) * 16 + (tonumber(grp) or 0)
  if push_event("campaign", M.my_slot, CMD_ORDER_SYNC, tonumber(battle_id) or 0, packed, tonumber(ord) or 0) then
    return 1
  end
  return 0
end

-- Kampanya -> Savas: destek / taraf / lord-vasal-dirlik durum guncellemesi (cmd = 12)
function M.campaign_send_world_sync(slot, uid, code, val)
  if not valid_slot(slot) then return 0 end
  if not M.db and not open_db() then return 0 end
  slot = tonumber(slot) or -1
  if push_event("battle_" .. tostring(slot), slot, CMD_WORLD_SYNC, tonumber(uid) or 0, tonumber(code) or 0, tonumber(val) or 0) then
    return 1
  end
  return 0
end

-- Sahne -> Kampanya: krallik / parali asker kontrat / vasallik / dirlik talebi (cmd = 13)
function M.battle_send_kingdom_req(uid, req_type, arg1, arg2)
  if not M.db and not open_db() then return 0 end
  if M.my_slot < 0 then return 0 end
  local packed = (tonumber(req_type) or 0) * 65536 + ((tonumber(arg1) or 0) % 65536)
  if push_event("campaign", M.my_slot, CMD_KINGDOM_REQ, tonumber(uid) or 0, packed, tonumber(arg2) or 0) then
    return 1
  end
  return 0
end

-- ===================== v20: KAMPANYA HARITASI DOGRUDAN DIYALOG PARCALAYICI =====================
M.map_dlg_items = {}

function M.dlg_map_build()
  local text = table.concat(M.dlg.line, "^^")
  if #M.dlg.notes > 0 then
    text = text .. "^^(" .. table.concat(M.dlg.notes, ")^(") .. ")"
  end
  local parts = { (string.gsub(text, DLG_SEP, " ")) }
  for i = 1, #M.dlg.opts do
    table.insert(parts, (string.gsub(M.dlg.opts[i], DLG_SEP, " ")))
  end
  local items = {}
  for pi = 1, #parts do
    local idx = (pi == 1) and 254 or (pi - 2)
    local ch = chunks(parts[pi], DLG_CHUNK)
    for ci = 1, #ch do
      local app = (ci > 1) and 1 or 0
      table.insert(items, { code = idx * 16 + app, text = ch[ci] })
    end
  end
  M.map_dlg_items = items
  return #items
end

function M.dlg_map_count()
  return #M.map_dlg_items
end

function M.dlg_map_code(k)
  local it = M.map_dlg_items[(tonumber(k) or 0) + 1]
  if not it then return 0 end
  return it.code
end

function M.dlg_map_text(k)
  local it = M.map_dlg_items[(tonumber(k) or 0) + 1]
  if not it then return "" end
  return it.text
end

-- v41: Oyuncularin yazdiklari. Harita (kaynak 0) ve her sahne (yuva + 1) ayni tabloya yazar, herkes otekilerin satirini okur.
-- Bir satir kaybolabilir, savasin olaylarini hic etkilemez: ayri tablo, beklemeyen yazma.
local CHAT_KEEP = 200
local function chat_ready()
  if M.chat_cursor then return true end
  if not M.db then return false end
  if not exec_sql("CREATE TABLE IF NOT EXISTS chat_line (id INTEGER PRIMARY KEY AUTOINCREMENT, src INTEGER NOT NULL, kind INTEGER NOT NULL DEFAULT 0, who TEXT NOT NULL, body TEXT NOT NULL);") then return false end
  local row = query(1, "SELECT COALESCE(MAX(id), 0) FROM chat_line;")
  if not row then return false end
  M.chat_cursor = tonumber(row[1]) or 0
  return true
end

function M.chat_put(src, kind, who, body)
  if not chat_ready() then return 0 end
  local done = scene_write(write, "INSERT INTO chat_line(src, kind, who, body) VALUES (?, ?, ?, ?);",
    tonumber(src) or 0, tonumber(kind) or 0, string.sub(tostring(who or ""), 1, 96), string.sub(tostring(body or ""), 1, 240))
  if done ~= 1 then return 0 end
  scene_write(write, "DELETE FROM chat_line WHERE id <= (SELECT MAX(id) FROM chat_line) - ?;", CHAT_KEEP)
  return 1
end

-- 0 = yeni satir yok, yoksa tur + 1, ad, yazi
function M.chat_next(src)
  if not chat_ready() then return 0, "", "" end
  local row = query(4, "SELECT id, kind, who, body FROM chat_line WHERE id > ? AND src <> ? ORDER BY id LIMIT 1;", M.chat_cursor, tonumber(src) or 0)
  if not row then return 0, "", "" end
  M.chat_cursor = tonumber(row[1]) or M.chat_cursor
  return (tonumber(row[2]) or 0) + 1, tostring(row[3]), tostring(row[4])
end

-- Faz 2: Atomik SQLite tx_log idempotency & crash-recovery kaydi
function M.tx_record(uid, req_id, kind)
  if not M.db and not open_db() then return 0 end
  uid = tonumber(uid) or 0
  req_id = tonumber(req_id) or 0
  kind = tonumber(kind) or 0
  if uid <= 0 or req_id <= 0 then return 0 end
  if M.db:exec("BEGIN IMMEDIATE;") ~= sqlite3.OK then return 0 end
  local st = M.db:prepare("INSERT OR IGNORE INTO tx_log (uid, req_id, kind, status, ts) VALUES (?, ?, ?, 1, ?);")
  if not st then
    M.db:exec("ROLLBACK;")
    return 0
  end
  st:bind_values(uid, req_id, kind, now_sec())
  local rc = st:step()
  st:finalize()
  if rc ~= sqlite3.DONE then
    M.db:exec("ROLLBACK;")
    return 0
  end
  local ch = M.db:changes()
  if M.db:exec("COMMIT;") ~= sqlite3.OK then
    M.db:exec("ROLLBACK;")
    return 0
  end
  return (ch > 0) and 1 or 0
end

return M
