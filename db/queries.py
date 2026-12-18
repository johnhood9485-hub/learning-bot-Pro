from . import pool as P

GUILD_COLS = {"student_role", "teacher_role", "mod_role", "rules_ch", "register_ch", "ask_ch",
              "announce_ch", "staff_ch", "rules_msg", "panel_msg", "rules_text", "daily_limit"}

# ---------- guilds ----------
async def get_guild(gid):
    return await P.pool.fetchrow("SELECT * FROM guild_settings WHERE guild_id=$1", gid)

async def upsert_guild(gid, **f):
    f = {k: v for k, v in f.items() if k in GUILD_COLS}
    if not f:
        return
    cols = list(f)
    ph = ",".join(f"${i + 2}" for i in range(len(cols)))
    upd = ",".join(f"{c}=EXCLUDED.{c}" for c in cols)
    await P.pool.execute(
        f"INSERT INTO guild_settings(guild_id,{','.join(cols)}) VALUES($1,{ph}) "
        f"ON CONFLICT(guild_id) DO UPDATE SET {upd}", gid, *f.values())

async def delete_guild(gid):
    await P.pool.execute("DELETE FROM guild_settings WHERE guild_id=$1", gid)
    await P.pool.execute("DELETE FROM students WHERE guild_id=$1", gid)
    await P.pool.execute("DELETE FROM teacher_requests WHERE guild_id=$1", gid)

# ---------- students / teachers ----------
async def save_student(gid, uid, name, cls):
    await P.pool.execute(
        """INSERT INTO students(guild_id,discord_id,full_name,class_name) VALUES($1,$2,$3,$4)
           ON CONFLICT(guild_id,discord_id) DO UPDATE
           SET full_name=EXCLUDED.full_name, class_name=EXCLUDED.class_name""", gid, uid, name, cls)

async def add_request(message_id, gid, uid, name, subjects):
    await P.pool.execute(
        "INSERT INTO teacher_requests(message_id,guild_id,user_id,full_name,subjects) VALUES($1,$2,$3,$4,$5)",
        message_id, gid, uid, name, subjects)

async def get_request(message_id):
    return await P.pool.fetchrow("SELECT * FROM teacher_requests WHERE message_id=$1", message_id)

async def has_pending(gid, uid):
    return await P.pool.fetchval(
        "SELECT 1 FROM teacher_requests WHERE guild_id=$1 AND user_id=$2 AND status='pending'", gid, uid)

async def set_request_status(message_id, status):
    await P.pool.execute("UPDATE teacher_requests SET status=$2 WHERE message_id=$1", message_id, status)

# ---------- users / usage / history ----------
async def get_user(uid):
    return await P.pool.fetchrow(
        """INSERT INTO users(discord_id) VALUES($1)
           ON CONFLICT(discord_id) DO UPDATE SET discord_id=EXCLUDED.discord_id RETURNING *""", uid)

async def set_pref(uid, persona=None, subject=None):
    await get_user(uid)
    await P.pool.execute(
        "UPDATE users SET persona=COALESCE($2,persona), subject=COALESCE($3,subject) WHERE discord_id=$1",
        uid, persona, subject)

async def use_quota(uid, limit):
    """Atomic daily counter. Returns used count, or None when the limit is reached."""
    return await P.pool.fetchval(
        """INSERT INTO usage_daily(discord_id, requests) VALUES($1,1)
           ON CONFLICT(discord_id, day) DO UPDATE SET requests=usage_daily.requests+1
           WHERE usage_daily.requests < $2 RETURNING requests""", uid, limit)

async def refund_quota(uid):
    await P.pool.execute(
        "UPDATE usage_daily SET requests=GREATEST(requests-1,0) WHERE discord_id=$1 AND day=current_date", uid)

async def save_history(uid, kind, subject, question, answer, tokens):
    await P.pool.execute(
        "INSERT INTO history(discord_id,kind,subject,question,answer,tokens) VALUES($1,$2,$3,$4,$5,$6)",
        uid, kind, subject, question[:1000], answer, tokens)
    await P.pool.execute("UPDATE users SET xp=xp+5 WHERE discord_id=$1", uid)
    await P.pool.execute(
        "UPDATE usage_daily SET tokens=tokens+$2 WHERE discord_id=$1 AND day=current_date", uid, tokens)

async def recent_history(uid, n=5):
    return await P.pool.fetch(
        "SELECT kind,subject,question FROM history WHERE discord_id=$1 ORDER BY created_at DESC LIMIT $2", uid, n)

async def user_stats(uid):
    u = await get_user(uid)
    today = await P.pool.fetchval(
        "SELECT requests FROM usage_daily WHERE discord_id=$1 AND day=current_date", uid) or 0
    return u, today